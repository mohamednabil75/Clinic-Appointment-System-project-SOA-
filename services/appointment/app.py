"""
MediBook - Appointment Service (port 5001)

Owns the table: appointments.
Orchestrates the other services (book, cancel, complete) - added in Phases 2 and 3.

Phase 1 endpoints
    GET /health

Phase 2 endpoints
    POST /api/appointments/book
    GET  /api/appointments/<appointment_id>
    GET  /api/appointments?patient_id=<patient_id>
"""

import mysql.connector
import requests
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

import config

app = Flask(__name__)
app.json.sort_keys = False          # keep the JSON keys in the order we write them

MAX_REASON_LENGTH = 255


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------

def get_connection():
    """Open a new MySQL connection using the settings in config.py."""
    return mysql.connector.connect(**config.DB_CONFIG)


def error_response(status, code, message):
    """Ground rule 3: one error format for every error."""
    return jsonify({"error": {"code": code, "message": message}}), status


def is_positive_int(value):
    """Return True if value is a strictly positive integer (excluding bool)."""
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def appointment_to_json(row):
    """Serialize an appointments table row to JSON."""
    created_at = row.get("created_at")
    updated_at = row.get("updated_at")
    return {
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "doctor_id": row["doctor_id"],
        "slot_id": row["slot_id"],
        "reason": row["reason"],
        "status": row["status"],
        "created_at": created_at.isoformat() if hasattr(created_at, "isoformat") else created_at,
        "updated_at": updated_at.isoformat() if hasattr(updated_at, "isoformat") else updated_at,
    }


def call_external_json(method, url, entity_name, json_body=None, not_found_msg=None, timeout=None):
    """
    Call an external service and return (data, error_tuple).
    Maps connection/timeout/unexpected errors to 503 SERVICE_UNAVAILABLE.
    """
    try:
        resp = requests.request(
            method,
            url,
            json=json_body,
            timeout=timeout if timeout is not None else config.REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        app.logger.warning("%s request failed: %s", entity_name, exc)
        return None, error_response(503, "SERVICE_UNAVAILABLE", f"{entity_name} service is unavailable")

    if resp.status_code == 404:
        return None, error_response(404, "NOT_FOUND", not_found_msg or f"{entity_name} not found")

    if resp.status_code == 409:
        return None, error_response(409, "SLOT_NOT_AVAILABLE", f"{entity_name} conflict")

    if resp.status_code not in (200, 201):
        return None, error_response(503, "SERVICE_UNAVAILABLE", f"{entity_name} service is unavailable")

    try:
        data = resp.json()
    except ValueError:
        return None, error_response(503, "SERVICE_UNAVAILABLE", f"{entity_name} service returned invalid JSON")

    if not isinstance(data, dict):
        return None, error_response(503, "SERVICE_UNAVAILABLE", f"{entity_name} service returned invalid response")

    return data, None


def fetch_one(sql, params):
    """Run a SELECT that returns at most one row (as a dict)."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, params)
            return cursor.fetchone()
        finally:
            cursor.close()
    finally:
        conn.close()


def fetch_all(sql, params=()):
    """Run a SELECT that returns many rows (as dicts)."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, params)
            return cursor.fetchall()
        finally:
            cursor.close()
    finally:
        conn.close()


def insert_appointment(patient_id, doctor_id, slot_id, reason):
    """Persist a new CONFIRMED appointment and return its generated appointment_id."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO appointments (patient_id, doctor_id, slot_id, reason, status) "
                "VALUES (%s, %s, %s, %s, 'CONFIRMED')",
                (patient_id, doctor_id, slot_id, reason),
            )
            appointment_id = cursor.lastrowid
            conn.commit()
            return appointment_id
        except mysql.connector.Error:
            conn.rollback()
            raise
        finally:
            cursor.close()
    finally:
        conn.close()


def update_appointment_status(appointment_id, status):
    """Update an appointment's status in the database."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE appointments SET status = %s WHERE appointment_id = %s",
                (status, appointment_id),
            )
            conn.commit()
        except mysql.connector.Error:
            conn.rollback()
            raise
        finally:
            cursor.close()
    finally:
        conn.close()


def compensate_booking(appointment_id, slot_id):
    """
    Compensate after a failed Billing invoice creation:
    1. Release the reserved slot in Doctor & Schedule Service.
    2. Mark the created appointment as CANCELLED.
    3. Best-effort cancel any invoice if Billing timed out after creating it.
    """
    doctor_base = config.DOCTOR_SERVICE_URL.rstrip("/")
    billing_base = config.BILLING_SERVICE_URL.rstrip("/")
    try:
        resp = requests.put(
            f"{doctor_base}/api/slots/{slot_id}/release",
            timeout=config.REQUEST_TIMEOUT_SECONDS,
        )
        if resp.status_code not in (200, 201):
            app.logger.error(
                "Compensation: failed to release slot %s (HTTP %s)", slot_id, resp.status_code
            )
    except requests.RequestException as exc:
        app.logger.error("Compensation: error releasing slot %s: %s", slot_id, exc)

    try:
        update_appointment_status(appointment_id, "CANCELLED")
    except mysql.connector.Error as exc:
        app.logger.error(
            "Compensation: failed to cancel appointment %s: %s", appointment_id, exc
        )

    try:
        requests.put(
            f"{billing_base}/api/billing/invoices/{appointment_id}/cancel",
            timeout=config.REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException:
        pass


def validate_booking_request(data):
    """Validate POST /api/appointments/book payload. Returns (cleaned_tuple, error_tuple)."""
    if not isinstance(data, dict):
        return None, error_response(400, "VALIDATION_ERROR", "JSON object is required")

    required = ("patient_id", "doctor_id", "slot_id", "reason")
    missing = [f for f in required if f not in data]
    if missing:
        return None, error_response(
            400, "VALIDATION_ERROR", f"Missing required fields: {', '.join(missing)}"
        )

    patient_id = data.get("patient_id")
    doctor_id = data.get("doctor_id")
    slot_id = data.get("slot_id")
    reason = data.get("reason")

    if not is_positive_int(patient_id):
        return None, error_response(400, "VALIDATION_ERROR", "patient_id must be a positive integer")
    if not is_positive_int(doctor_id):
        return None, error_response(400, "VALIDATION_ERROR", "doctor_id must be a positive integer")
    if not is_positive_int(slot_id):
        return None, error_response(400, "VALIDATION_ERROR", "slot_id must be a positive integer")

    if not isinstance(reason, str) or not reason.strip():
        return None, error_response(400, "VALIDATION_ERROR", "reason must be a non-empty string")
    cleaned_reason = reason.strip()
    if len(cleaned_reason) > MAX_REASON_LENGTH:
        return None, error_response(
            400, "VALIDATION_ERROR", f"reason must not exceed {MAX_REASON_LENGTH} characters"
        )

    return (patient_id, doctor_id, slot_id, cleaned_reason), None


# ----------------------------------------------------------------------
# Error handlers: always JSON, never an HTML error page
# ----------------------------------------------------------------------

@app.errorhandler(HTTPException)
def handle_http_error(e):
    codes = {400: "VALIDATION_ERROR", 404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}
    return error_response(e.code, codes.get(e.code, "ERROR"), e.description)


@app.errorhandler(mysql.connector.Error)
def handle_db_error(e):
    app.logger.error("Database error: %s", e)
    return error_response(503, "SERVICE_UNAVAILABLE", "Database is not available")


@app.errorhandler(Exception)
def handle_unexpected_error(e):
    app.logger.exception("Unexpected error")
    return error_response(500, "INTERNAL_ERROR", "Unexpected server error")


# ----------------------------------------------------------------------
# Endpoints
# ----------------------------------------------------------------------

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": config.SERVICE_NAME, "status": "UP"}), 200


@app.route("/api/appointments/book", methods=["POST"])
def book_appointment():
    # Step 1: Validate the request
    data = request.get_json(silent=True)
    cleaned, err = validate_booking_request(data)
    if err:
        return err
    patient_id, doctor_id, slot_id, reason = cleaned

    patient_base = config.PATIENT_SERVICE_URL.rstrip("/")
    doctor_base = config.DOCTOR_SERVICE_URL.rstrip("/")
    billing_base = config.BILLING_SERVICE_URL.rstrip("/")
    notification_base = config.NOTIFICATION_SERVICE_URL.rstrip("/")

    # Step 2: Verify the patient
    _, err = call_external_json(
        "GET",
        f"{patient_base}/api/patients/{patient_id}",
        "Patient",
        not_found_msg=f"Patient {patient_id} not found",
    )
    if err:
        return err

    # Step 3: Verify the slot and doctor ownership
    slot, err = call_external_json(
        "GET",
        f"{doctor_base}/api/slots/{slot_id}",
        "Doctor",
        not_found_msg=f"Slot {slot_id} not found",
    )
    if err:
        return err

    if slot.get("doctor_id") != doctor_id:
        return error_response(
            400, "VALIDATION_ERROR", f"Slot {slot_id} does not belong to doctor {doctor_id}"
        )

    doctor, err = call_external_json(
        "GET",
        f"{doctor_base}/api/doctors/{doctor_id}",
        "Doctor",
        not_found_msg=f"Doctor {doctor_id} not found",
    )
    if err:
        return err

    # Step 4: Reserve the slot atomically via Doctor & Schedule Service
    reserved_slot, err = call_external_json(
        "PUT",
        f"{doctor_base}/api/slots/{slot_id}/reserve",
        "Doctor",
        not_found_msg=f"Slot {slot_id} not found",
    )
    if err:
        return err

    # Step 5: Persist the appointment before calling Billing or Notification
    try:
        appointment_id = insert_appointment(patient_id, doctor_id, slot_id, reason)
    except mysql.connector.Error:
        # Release the reserved slot so it is not orphaned if DB insert fails
        try:
            requests.put(
                f"{doctor_base}/api/slots/{slot_id}/release",
                timeout=config.REQUEST_TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            app.logger.error("Failed to release slot %s after DB error: %s", slot_id, exc)
        raise

    # Step 6: Create the invoice in Billing Service (compensate on failure)
    invoice, err = call_external_json(
        "POST",
        f"{billing_base}/api/billing/invoices",
        "Billing",
        json_body={
            "appointment_id": appointment_id,
            "patient_id": patient_id,
            "doctor_id": doctor_id,
        },
        timeout=config.COMPOSITE_TIMEOUT_SECONDS,
    )
    if err:
        compensate_booking(appointment_id, slot_id)
        return error_response(
            503,
            "SERVICE_UNAVAILABLE",
            "Billing service failed; booking has been cancelled and slot released",
        )

    # Step 7: Send confirmation notification (non-fatal on failure)
    notification_status = "FAILED"
    try:
        notif_resp = requests.post(
            f"{notification_base}/api/notifications/send",
            json={"appointment_id": appointment_id, "type": "CONFIRMED"},
            timeout=config.COMPOSITE_TIMEOUT_SECONDS,
        )
        if notif_resp.status_code in (200, 201):
            notification_status = "SENT"
        else:
            app.logger.warning(
                "Notification service returned HTTP %s for appointment %s",
                notif_resp.status_code,
                appointment_id,
            )
    except requests.RequestException as exc:
        app.logger.warning(
            "Notification service failed for appointment %s: %s", appointment_id, exc
        )

    # Step 8: Return the booking response
    return jsonify({
        "appointment_id": appointment_id,
        "status": "CONFIRMED",
        "doctor": {
            "doctor_id": doctor.get("doctor_id", doctor_id),
            "name": doctor.get("name"),
            "room": doctor.get("room"),
        },
        "slot": {
            "slot_id": reserved_slot.get("slot_id", slot_id),
            "slot_date": reserved_slot.get("slot_date"),
            "start_time": reserved_slot.get("start_time"),
        },
        "invoice": {
            "total": invoice.get("total"),
            "insurance_covered": invoice.get("insurance_covered"),
            "booking_fee": invoice.get("booking_fee"),
        },
        "notification": notification_status,
    }), 201


@app.route("/api/appointments/<int:appointment_id>", methods=["GET"])
def get_appointment(appointment_id):
    if appointment_id <= 0:
        return error_response(400, "VALIDATION_ERROR", "appointment_id must be a positive integer")

    row = fetch_one(
        "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, "
        "created_at, updated_at FROM appointments WHERE appointment_id = %s",
        (appointment_id,),
    )
    if row is None:
        return error_response(404, "NOT_FOUND", f"Appointment {appointment_id} not found")
    return jsonify(appointment_to_json(row)), 200


@app.route("/api/appointments", methods=["GET"])
def list_appointments():
    patient_id = request.args.get("patient_id", type=int)
    if patient_id is None or patient_id <= 0:
        return error_response(
            400, "VALIDATION_ERROR", "patient_id query parameter must be a positive integer"
        )

    rows = fetch_all(
        "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, "
        "created_at, updated_at FROM appointments WHERE patient_id = %s "
        "ORDER BY created_at DESC, appointment_id DESC",
        (patient_id,),
    )
    return jsonify([appointment_to_json(row) for row in rows]), 200


if __name__ == "__main__":
    print(f"{config.CLINIC_NAME} - Appointment Service on port {config.PORT}")
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
