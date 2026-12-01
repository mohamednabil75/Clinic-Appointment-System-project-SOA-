"""
MediBook - Doctor & Schedule Service (port 5002)

Owns the tables: doctors, slots.
Calls no other service.

Endpoints
    GET  /health
    GET  /api/doctors?specialty=ENT
    GET  /api/doctors/<doctor_id>
    GET  /api/doctors/<doctor_id>/slots?date=2026-12-27
    GET  /api/slots/<slot_id>
    PUT  /api/slots/<slot_id>/reserve
    PUT  /api/slots/<slot_id>/release
"""

from datetime import datetime, date, timedelta
from decimal import Decimal

import mysql.connector
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

import config

app = Flask(__name__)
app.json.sort_keys = False          # keep the JSON keys in the order we write them


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------

def get_connection():
    """Open a new MySQL connection using the settings in config.py."""
    return mysql.connector.connect(**config.DB_CONFIG)


def error_response(status, code, message):
    """Ground rule 3: one error format for every error."""
    return jsonify({"error": {"code": code, "message": message}}), status


def money(value):
    """DECIMAL -> float rounded to 2 decimals (ground rule 2)."""
    return round(float(value), 2) if value is not None else None


def format_time(value):
    """TIME comes back as timedelta -> 'HH:MM'."""
    if isinstance(value, timedelta):
        return (datetime.min + value).strftime("%H:%M")
    return str(value)[:5]


def format_date(value):
    """DATE comes back as datetime.date -> 'YYYY-MM-DD'."""
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def doctor_to_json(row):
    return {
        "doctor_id": row["doctor_id"],
        "name": row["name"],
        "specialty": row["specialty"],
        "consultation_fee": money(row["consultation_fee"]),
        "room": row["room"],
    }


def slot_to_json(row):
    return {
        "slot_id": row["slot_id"],
        "doctor_id": row["doctor_id"],
        "slot_date": format_date(row["slot_date"]),
        "start_time": format_time(row["start_time"]),
        "status": row["status"],
    }


def fetch_one(sql, params):
    """Run a SELECT that returns at most one row (as a dict)."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params)
        return cursor.fetchone()
    finally:
        conn.close()


def fetch_all(sql, params=()):
    """Run a SELECT that returns many rows (as dicts)."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        conn.close()


def find_slot(slot_id):
    return fetch_one(
        "SELECT slot_id, doctor_id, slot_date, start_time, status "
        "FROM slots WHERE slot_id = %s",
        (slot_id,),
    )


def change_slot_status(slot_id, from_status, to_status):
    """
    Atomic status change in ONE statement.
    Returns the number of rows changed (1 = success, 0 = not found or wrong status).
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE slots SET status = %s WHERE slot_id = %s AND status = %s",
            (to_status, slot_id, from_status),
        )
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()


# ----------------------------------------------------------------------
# Error handlers: always JSON, never an HTML error page
# ----------------------------------------------------------------------

@app.errorhandler(HTTPException)
def handle_http_error(e):
    codes = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED", 400: "VALIDATION_ERROR"}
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


@app.route("/api/doctors", methods=["GET"])
def list_doctors():
    specialty = request.args.get("specialty", "").strip()
    sql = "SELECT doctor_id, name, specialty, consultation_fee, room FROM doctors"
    params = ()
    if specialty:
        sql += " WHERE specialty = %s"
        params = (specialty,)
    sql += " ORDER BY doctor_id"
    rows = fetch_all(sql, params)
    return jsonify([doctor_to_json(r) for r in rows]), 200


@app.route("/api/doctors/<int:doctor_id>", methods=["GET"])
def get_doctor(doctor_id):
    row = fetch_one(
        "SELECT doctor_id, name, specialty, consultation_fee, room "
        "FROM doctors WHERE doctor_id = %s",
        (doctor_id,),
    )
    if row is None:
        return error_response(404, "NOT_FOUND", f"Doctor {doctor_id} not found")
    return jsonify(doctor_to_json(row)), 200


@app.route("/api/doctors/<int:doctor_id>/slots", methods=["GET"])
def get_doctor_slots(doctor_id):
    doctor = fetch_one("SELECT doctor_id FROM doctors WHERE doctor_id = %s", (doctor_id,))
    if doctor is None:
        return error_response(404, "NOT_FOUND", f"Doctor {doctor_id} not found")

    sql = ("SELECT slot_id, doctor_id, slot_date, start_time, status FROM slots "
           "WHERE doctor_id = %s AND status = 'AVAILABLE'")
    params = [doctor_id]

    date_text = request.args.get("date", "").strip()
    if date_text:
        try:
            datetime.strptime(date_text, "%Y-%m-%d")
        except ValueError:
            return error_response(400, "VALIDATION_ERROR",
                                  "date must be in the format YYYY-MM-DD")
        sql += " AND slot_date = %s"
        params.append(date_text)

    sql += " ORDER BY slot_date, start_time"
    rows = fetch_all(sql, tuple(params))
    return jsonify([slot_to_json(r) for r in rows]), 200


@app.route("/api/slots/<int:slot_id>", methods=["GET"])
def get_slot(slot_id):
    row = find_slot(slot_id)
    if row is None:
        return error_response(404, "NOT_FOUND", f"Slot {slot_id} not found")
    return jsonify(slot_to_json(row)), 200


@app.route("/api/slots/<int:slot_id>/reserve", methods=["PUT"])
def reserve_slot(slot_id):
    # Business rule: reserve in ONE statement, then check rowcount (no read-then-write).
    changed = change_slot_status(slot_id, "AVAILABLE", "BOOKED")
    if changed == 0:
        # Nothing changed: either the slot does not exist, or it is already booked.
        if find_slot(slot_id) is None:
            return error_response(404, "NOT_FOUND", f"Slot {slot_id} not found")
        return error_response(409, "SLOT_NOT_AVAILABLE", f"Slot {slot_id} is already booked")
    return jsonify(slot_to_json(find_slot(slot_id))), 200


@app.route("/api/slots/<int:slot_id>/release", methods=["PUT"])
def release_slot(slot_id):
    changed = change_slot_status(slot_id, "BOOKED", "AVAILABLE")
    if changed == 0:
        if find_slot(slot_id) is None:
            return error_response(404, "NOT_FOUND", f"Slot {slot_id} not found")
        return error_response(409, "INVALID_STATUS", f"Slot {slot_id} is not booked")
    return jsonify(slot_to_json(find_slot(slot_id))), 200


if __name__ == "__main__":
    print(f"{config.CLINIC_NAME} - Doctor & Schedule Service on port {config.PORT}")
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
