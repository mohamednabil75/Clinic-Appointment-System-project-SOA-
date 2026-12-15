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

Phase 3 endpoints
    PUT  /api/appointments/<appointment_id>/cancel
    PUT  /api/appointments/<appointment_id>/complete
    GET  /api/appointments?doctor_id=<doctor_id>&date=YYYY-MM-DD
"""

from datetime import datetime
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


def update_appointment_status(appointment_id, status, expected_status=None):
    """
    Update an appointment's status in the database.
    When expected_status is given, updates atomically only from that status.
    Returns affected rowcount.
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        try:
            if expected_status is not None:
                cursor.execute(
                    "UPDATE appointments SET status = %s WHERE appointment_id = %s AND status = %s",
                    (status, appointment_id, expected_status),
                )
            else:
                cursor.execute(
                    "UPDATE appointments SET status = %s WHERE appointment_id = %s",
                    (status, appointment_id),
                )
            affected = cursor.rowcount
            conn.commit()
            return affected
        except mysql.connector.Error:
            conn.rollback()
            raise
        finally:
            cursor.close()
    finally:
        conn.close()


def send_notification(appointment_id, notification_type):
    """Send a notification via Notification Service; returns 'SENT' or 'FAILED'."""
    notification_base = config.NOTIFICATION_SERVICE_URL.rstrip("/")
    try:
        resp = requests.post(
            f"{notification_base}/api/notifications/send",
            json={"appointment_id": appointment_id, "type": notification_type},
            timeout=config.COMPOSITE_TIMEOUT_SECONDS,
        )
        if resp.status_code in (200, 201):
            return "SENT"
        app.logger.warning(
            "Notification service returned HTTP %s for appointment %s (%s)",
            resp.status_code,
            appointment_id,
            notification_type,
        )
    except requests.RequestException as exc:
        app.logger.warning(
            "Notification service failed for appointment %s (%s): %s",
            appointment_id,
            notification_type,
            exc,
        )
    return "FAILED"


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
    notification_status = send_notification(appointment_id, "CONFIRMED")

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


@app.route("/api/appointments/<int:appointment_id>/cancel", methods=["PUT"])
def cancel_appointment(appointment_id):
    if appointment_id <= 0:
        return error_response(400, "VALIDATION_ERROR", "appointment_id must be a positive integer")

    notification_type = request.args.get("notification_type", "CANCELLED")
    if notification_type not in ("CANCELLED", "RESCHEDULED"):
        return error_response(
            400, "VALIDATION_ERROR", "notification_type must be CANCELLED or RESCHEDULED"
        )

    row = fetch_one(
        "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, "
        "created_at, updated_at FROM appointments WHERE appointment_id = %s",
        (appointment_id,),
    )
    if row is None:
        return error_response(404, "NOT_FOUND", f"Appointment {appointment_id} not found")

    if row["status"] != "CONFIRMED":
        return error_response(
            409, "INVALID_STATUS", f"Cannot cancel appointment with status {row['status']}"
        )

    doctor_base = config.DOCTOR_SERVICE_URL.rstrip("/")
    billing_base = config.BILLING_SERVICE_URL.rstrip("/")
    slot_id = row["slot_id"]

    # 1. Release the reserved slot in Doctor & Schedule Service
    try:
        slot_resp = requests.put(
            f"{doctor_base}/api/slots/{slot_id}/release",
            timeout=config.REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        app.logger.warning("Doctor slot release failed for slot %s: %s", slot_id, exc)
        return error_response(503, "SERVICE_UNAVAILABLE", "Doctor service is unavailable")

    if slot_resp.status_code not in (200, 201):
        return error_response(503, "SERVICE_UNAVAILABLE", "Failed to release appointment slot")

    # 2. Cancel the invoice in Billing Service (re-reserve slot if Billing fails)
    try:
        bill_resp = requests.put(
            f"{billing_base}/api/billing/invoices/{appointment_id}/cancel",
            timeout=config.REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        app.logger.warning("Billing cancel failed for appointment %s: %s", appointment_id, exc)
        try:
            requests.put(
                f"{doctor_base}/api/slots/{slot_id}/reserve",
                timeout=config.REQUEST_TIMEOUT_SECONDS,
            )
        except requests.RequestException:
            pass
        return error_response(503, "SERVICE_UNAVAILABLE", "Billing service is unavailable")

    if bill_resp.status_code not in (200, 201):
        try:
            requests.put(
                f"{doctor_base}/api/slots/{slot_id}/reserve",
                timeout=config.REQUEST_TIMEOUT_SECONDS,
            )
        except requests.RequestException:
            pass
        return error_response(503, "SERVICE_UNAVAILABLE", "Failed to cancel appointment invoice")

    # 3. Atomically update appointment status to CANCELLED
    affected = update_appointment_status(appointment_id, "CANCELLED", expected_status="CONFIRMED")
    if affected == 0:
        return error_response(409, "INVALID_STATUS", "Appointment is no longer CONFIRMED")

    # 4. Send cancellation or reschedule notification (non-fatal)
    notification_status = send_notification(appointment_id, notification_type)

    updated = fetch_one(
        "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, "
        "created_at, updated_at FROM appointments WHERE appointment_id = %s",
        (appointment_id,),
    )
    payload = appointment_to_json(updated)
    payload["notification"] = notification_status
    return jsonify(payload), 200


@app.route("/api/appointments/<int:appointment_id>/complete", methods=["PUT"])
def complete_appointment(appointment_id):
    if appointment_id <= 0:
        return error_response(400, "VALIDATION_ERROR", "appointment_id must be a positive integer")

    row = fetch_one(
        "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, "
        "created_at, updated_at FROM appointments WHERE appointment_id = %s",
        (appointment_id,),
    )
    if row is None:
        return error_response(404, "NOT_FOUND", f"Appointment {appointment_id} not found")

    if row["status"] != "CONFIRMED":
        return error_response(
            409, "INVALID_STATUS", f"Cannot complete appointment with status {row['status']}"
        )

    # Atomically claim CONFIRMED -> COMPLETED so concurrent calls cannot double-increment visits
    affected = update_appointment_status(appointment_id, "COMPLETED", expected_status="CONFIRMED")
    if affected == 0:
        return error_response(409, "INVALID_STATUS", "Appointment is no longer CONFIRMED")

    patient_base = config.PATIENT_SERVICE_URL.rstrip("/")
    patient_id = row["patient_id"]

    # Increment patient's completed_visits in Patient Service; revert status on failure
    try:
        visit_resp = requests.put(
            f"{patient_base}/api/patients/{patient_id}/visits",
            timeout=config.REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        app.logger.warning("Patient visits increment failed for patient %s: %s", patient_id, exc)
        update_appointment_status(appointment_id, "CONFIRMED", expected_status="COMPLETED")
        return error_response(503, "SERVICE_UNAVAILABLE", "Patient service is unavailable")

    if visit_resp.status_code not in (200, 201):
        update_appointment_status(appointment_id, "CONFIRMED", expected_status="COMPLETED")
        return error_response(503, "SERVICE_UNAVAILABLE", "Failed to increment patient completed visits")

    try:
        visits_data = visit_resp.json()
        completed_visits = visits_data.get("completed_visits") if isinstance(visits_data, dict) else None
    except ValueError:
        completed_visits = None

    # Send COMPLETED notification (non-fatal)
    notification_status = send_notification(appointment_id, "COMPLETED")

    updated = fetch_one(
        "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, "
        "created_at, updated_at FROM appointments WHERE appointment_id = %s",
        (appointment_id,),
    )
    payload = appointment_to_json(updated)
    if completed_visits is not None:
        payload["completed_visits"] = completed_visits
    payload["notification"] = notification_status
    return jsonify(payload), 200


@app.route("/api/appointments", methods=["GET"])
def list_appointments():
    has_patient = "patient_id" in request.args
    has_doctor = "doctor_id" in request.args
    has_date = "date" in request.args

    patient_id = None
    if has_patient:
        patient_id = request.args.get("patient_id", type=int)
        if patient_id is None or patient_id <= 0:
            return error_response(
                400, "VALIDATION_ERROR", "patient_id query parameter must be a positive integer"
            )

    if has_doctor or has_date:
        if not (has_doctor and has_date):
            return error_response(
                400, "VALIDATION_ERROR", "Both doctor_id and date query parameters are required"
            )
        doctor_id = request.args.get("doctor_id", type=int)
        if doctor_id is None or doctor_id <= 0:
            return error_response(
                400, "VALIDATION_ERROR", "doctor_id query parameter must be a positive integer"
            )
        date_str = (request.args.get("date") or "").strip()
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            return error_response(
                400, "VALIDATION_ERROR", "date query parameter must be in YYYY-MM-DD format"
            )

        if has_patient:
            rows = fetch_all(
                "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, "
                "created_at, updated_at FROM appointments "
                "WHERE doctor_id = %s AND patient_id = %s "
                "ORDER BY appointment_id ASC",
                (doctor_id, patient_id),
            )
        else:
            rows = fetch_all(
                "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, "
                "created_at, updated_at FROM appointments "
                "WHERE doctor_id = %s "
                "ORDER BY appointment_id ASC",
                (doctor_id,),
            )

        if not rows:
            return jsonify([]), 200

        doctor_base = config.DOCTOR_SERVICE_URL.rstrip("/")
        patient_base = config.PATIENT_SERVICE_URL.rstrip("/")

        slots_by_id = {}
        for r in rows:
            sid = r["slot_id"]
            if sid in slots_by_id:
                continue
            slot_data, err = call_external_json("GET", f"{doctor_base}/api/slots/{sid}", "Doctor")
            if err:
                # 404 on an orphaned slot means it won't match; 503 means Doctor Service is down
                if err[1] == 404:
                    slots_by_id[sid] = None
                    continue
                return err
            slots_by_id[sid] = slot_data

        matched = []
        for r in rows:
            slot_data = slots_by_id.get(r["slot_id"])
            if slot_data and slot_data.get("slot_date") == date_str:
                matched.append((r, slot_data))

        if not matched:
            return jsonify([]), 200

        patients_by_id = {}
        for r, _ in matched:
            pid = r["patient_id"]
            if pid in patients_by_id:
                continue
            patient_data, err = call_external_json(
                "GET", f"{patient_base}/api/patients/{pid}", "Patient"
            )
            if err:
                if err[1] == 404:
                    patients_by_id[pid] = None
                    continue
                return err
            patients_by_id[pid] = patient_data

        matched.sort(key=lambda pair: (pair[1].get("start_time") or "", pair[0]["appointment_id"]))

        result = []
        for r, slot_data in matched:
            patient_data = patients_by_id.get(r["patient_id"])
            item = appointment_to_json(r)
            item["patient_name"] = patient_data.get("name") if patient_data else None
            item["slot_date"] = slot_data.get("slot_date")
            item["start_time"] = slot_data.get("start_time")
            result.append(item)
        return jsonify(result), 200

    if not has_patient:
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
