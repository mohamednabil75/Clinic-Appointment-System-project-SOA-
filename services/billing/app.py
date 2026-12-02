from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

import mysql.connector
import requests
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

import config
from pricing import calculate_price

app = Flask(__name__)
app.json.sort_keys = False
CENT = Decimal("0.01")


def error_response(status, code, message):
    return jsonify({"error": {"code": code, "message": message}}), status


def valid_id(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def json_ids(*fields):
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or any(not valid_id(data.get(f)) for f in fields):
        return None, error_response(400, "VALIDATION_ERROR", "Positive integer IDs are required: " + ", ".join(fields))
    return data, None


def dec(value):
    return Decimal(str(value))


def rounded(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def json_money(value):
    return float(rounded(dec(value)))


def db_conn():
    return mysql.connector.connect(**config.DB_CONFIG)


def fetch_one(sql, parameters):
    connection = db_conn()
    try:
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(sql, parameters)
            return cursor.fetchone()
        finally:
            cursor.close()
    finally:
        connection.close()


def request_json(url, entity_name):
    try:
        response = requests.get(url, timeout=config.REQUEST_TIMEOUT_SECONDS)
    except requests.RequestException:
        return None, error_response(503, "SERVICE_UNAVAILABLE", f"{entity_name} service is unavailable")

    if response.status_code == 404:
        return None, error_response(404, "NOT_FOUND", f"{entity_name} not found")
    if response.status_code != 200:
        return None, error_response(503, "SERVICE_UNAVAILABLE", f"{entity_name} service is unavailable")
    try:
        body = response.json()
        if not isinstance(body, dict):
            raise ValueError("Expected a JSON object")
        return body, None
    except ValueError:
        return None, error_response(503, "SERVICE_UNAVAILABLE", f"{entity_name} service returned invalid JSON")


def plan_as_json(row):
    return {
        "plan_code": row["plan_code"],
        "plan_name": row["plan_name"],
        "coverage_percent": json_money(row["coverage_percent"]),
        "max_coverage": json_money(row["max_coverage"]),
    }


def calculate(patient_id, doctor_id):
    """Build a quote using REST for patient/doctor and Billing-owned plans table."""
    doctor, failure = request_json(
        f"{config.DOCTOR_SERVICE_URL.rstrip('/')}/api/doctors/{doctor_id}", "Doctor"
    )
    if failure:
        return None, failure
    patient, failure = request_json(
        f"{config.PATIENT_SERVICE_URL.rstrip('/')}/api/patients/{patient_id}", "Patient"
    )
    if failure:
        return None, failure

    try:
        fee = rounded(dec(doctor["consultation_fee"]))
        visits = patient["completed_visits"]
        if not valid_id(visits) and visits != 0:
            raise ValueError("invalid completed_visits")
        if fee < 0:
            raise ValueError("negative consultation fee")
        plan_code = patient.get("insurance_plan_code")
        coverage_percent = Decimal("0")
        max_coverage = Decimal("0")
        if plan_code:
            plan = fetch_one(
                "SELECT plan_code, plan_name, coverage_percent, max_coverage "
                "FROM insurance_plans WHERE plan_code = %s", (plan_code,)
            )
            if plan is None:
                return None, error_response(404, "NOT_FOUND", "Patient insurance plan not found")
            coverage_percent = dec(plan["coverage_percent"])
            max_coverage = dec(plan["max_coverage"])
            if coverage_percent < 0 or coverage_percent > 100 or max_coverage < 0:
                raise ValueError("invalid insurance plan values")
        values = calculate_price(
            fee, visits, coverage_percent, max_coverage,
            config.BOOKING_FEE, config.LOYALTY_THRESHOLD,
            config.LOYALTY_DISCOUNT_PERCENT,
        )
    except (ValueError, InvalidOperation, TypeError, KeyError) as exc:
        return None, error_response(503, "SERVICE_UNAVAILABLE", f"Invalid data returned by another service: {exc}")

    return {
        "patient_id": patient_id,
        "doctor_id": doctor_id,
        "consultation_fee": json_money(values["consultation_fee"]),
        "loyalty_discount": json_money(values["loyalty_discount"]),
        "insurance_plan": plan_code,
        "insurance_covered": json_money(values["insurance_covered"]),
        "booking_fee": json_money(values["booking_fee"]),
        "total": json_money(values["total"]),
    }, None


def invoice_as_json(row):
    return {
        "invoice_id": row["invoice_id"],
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "consultation_fee": json_money(row["consultation_fee"]),
        "loyalty_discount": json_money(row["loyalty_discount"]),
        "insurance_covered": json_money(row["insurance_covered"]),
        "booking_fee": json_money(row["booking_fee"]),
        "total": json_money(row["total"]),
        "status": row["status"],
    }


@app.get("/health")
def health():
    return jsonify({"service": "billing", "status": "UP"})


@app.get("/api/billing/plans/<plan_code>")
def get_plan(plan_code):
    plan = fetch_one(
        "SELECT plan_code, plan_name, coverage_percent, max_coverage "
        "FROM insurance_plans WHERE plan_code = %s", (plan_code,)
    )
    if plan is None:
        return error_response(404, "NOT_FOUND", "Insurance plan not found")
    return jsonify(plan_as_json(plan))


@app.post("/api/billing/quote")
def quote():
    data, failure = json_ids("patient_id", "doctor_id")
    if failure:
        return failure
    breakdown, failure = calculate(data["patient_id"], data["doctor_id"])
    if failure:
        return failure
    return jsonify(breakdown)


@app.post("/api/billing/invoices")
def create_invoice():
    data, failure = json_ids("appointment_id", "patient_id", "doctor_id")
    if failure:
        return failure
    appointment_id, patient_id, doctor_id = (data[k] for k in ("appointment_id", "patient_id", "doctor_id"))
    existing = fetch_one("SELECT invoice_id FROM invoices WHERE appointment_id = %s", (appointment_id,))
    if existing:
        return error_response(409, "INVALID_STATUS", "Appointment already has an invoice")

    appointment, failure = request_json(
        f"{config.APPOINTMENT_SERVICE_URL.rstrip('/')}/api/appointments/{appointment_id}", "Appointment"
    )
    if failure:
        return failure
    if appointment.get("patient_id") != patient_id or appointment.get("doctor_id") != doctor_id:
        return error_response(400, "VALIDATION_ERROR", "Appointment patient_id or doctor_id does not match")
    if appointment.get("status") != "CONFIRMED":
        return error_response(409, "INVALID_STATUS", "Appointment must be CONFIRMED")

    breakdown, failure = calculate(patient_id, doctor_id)
    if failure:
        return failure

    connection = db_conn()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                "INSERT INTO invoices (appointment_id, patient_id, consultation_fee, loyalty_discount, "
                "insurance_covered, booking_fee, total) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (appointment_id, patient_id, breakdown["consultation_fee"], breakdown["loyalty_discount"],
                 breakdown["insurance_covered"], breakdown["booking_fee"], breakdown["total"]),
            )
            invoice_id = cursor.lastrowid
            connection.commit()
        except mysql.connector.IntegrityError as exc:
            connection.rollback()
            if getattr(exc, "errno", None) == 1062:
                return error_response(409, "INVALID_STATUS", "Appointment already has an invoice")
            raise
        finally:
            cursor.close()
    finally:
        connection.close()
    return jsonify({"invoice_id": invoice_id, "appointment_id": appointment_id,
                    "status": "ISSUED", **breakdown}), 201


@app.get("/api/billing/invoices/<int:appointment_id>")
def get_invoice(appointment_id):
    row = fetch_one("SELECT * FROM invoices WHERE appointment_id = %s", (appointment_id,))
    if row is None:
        return error_response(404, "NOT_FOUND", "Invoice not found")
    return jsonify(invoice_as_json(row))


@app.put("/api/billing/invoices/<int:appointment_id>/cancel")
def cancel_invoice(appointment_id):
    connection = db_conn()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute("UPDATE invoices SET status = 'CANCELLED' "
                           "WHERE appointment_id = %s AND status = 'ISSUED'", (appointment_id,))
            if cursor.rowcount == 1:
                connection.commit()
            else:
                connection.rollback()
                row = fetch_one("SELECT status FROM invoices WHERE appointment_id = %s", (appointment_id,))
                if row is None:
                    return error_response(404, "NOT_FOUND", "Invoice not found")
                return error_response(409, "INVALID_STATUS", "Invoice is already cancelled")
        finally:
            cursor.close()
    finally:
        connection.close()
    return jsonify({"appointment_id": appointment_id, "status": "CANCELLED"})


@app.errorhandler(HTTPException)
def http_error(exc):
    status = exc.code or 500
    return error_response(status, "NOT_FOUND" if status == 404 else "VALIDATION_ERROR" if status == 400 else "ERROR", exc.description)


@app.errorhandler(mysql.connector.Error)
def mysql_error(exc):
    app.logger.error("MySQL error (%s)", type(exc).__name__)
    return error_response(503, "SERVICE_UNAVAILABLE", "Billing database is unavailable")


@app.errorhandler(Exception)
def unexpected_error(exc):
    app.logger.exception("Unexpected billing error")
    return error_response(500, "INTERNAL_ERROR", "Unexpected billing error")


if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT)
