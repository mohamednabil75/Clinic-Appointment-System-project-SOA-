
from flask import Flask, jsonify, request
import mysql.connector
import requests
import config

app = Flask(__name__)


# db connection
def get_db():
    return mysql.connector.connect(**config.db_config)


# error response
def error(code, message, status):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status


# error handlers
@app.errorhandler(404)
def not_found(e):
    return error("NOT_FOUND", "Endpoint not found", 404)


@app.errorhandler(405)
def method_not_allowed(e):
    return error("METHOD_NOT_ALLOWED", "Method not allowed", 405)


@app.errorhandler(mysql.connector.Error)
def db_error(e):
    print(e)
    return error("SERVICE_UNAVAILABLE", "Database unavailable", 503)


@app.errorhandler(500)
def server_error(e):
    print(e.original_exception)
    return error("INTERNAL_ERROR", "Internal server error", 500)


# call other services
def get_data(url):
    try:
        res = requests.get(url, timeout=config.timeout)

        if res.status_code == 404:
            return None, error("NOT_FOUND", "Record not found", 404)

        if res.status_code != 200:
            return None, error("SERVICE_UNAVAILABLE", "Service unavailable", 503)

        data = res.json()

        if not isinstance(data, dict):
            return None, error("SERVICE_UNAVAILABLE", "Invalid service response", 503)

        return data, None

    except (requests.exceptions.RequestException, ValueError):
        return None, error("SERVICE_UNAVAILABLE", "Service unavailable", 503)


# health check
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "service": config.service_name,
        "status": "UP"
    }), 200


# get notifications
@app.route("/api/notifications", methods=["GET"])
def get_notifications():
    patient_id = request.args.get("patient_id", type=int)

    if patient_id is None or patient_id <= 0:
        return error("VALIDATION_ERROR", "Invalid patient id", 400)

    conn = get_db()
    cur = conn.cursor(dictionary=True)

    try:
        cur.execute(
            """
            SELECT * FROM notification_log
            WHERE patient_id = %s
            ORDER BY sent_at DESC, notification_id DESC
            """,
            (patient_id,)
        )

        logs = cur.fetchall()

        for log in logs:
            if log["sent_at"]:
                log["sent_at"] = log["sent_at"].isoformat()

        return jsonify(logs), 200

    finally:
        cur.close()
        conn.close()


# send notifications
@app.route("/api/notifications/send", methods=["POST"])
def send_notification():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error("VALIDATION_ERROR", "Invalid request body", 400)

    appointment_id = data.get("appointment_id")
    notification_type = data.get("type")

    types = ["CONFIRMED", "CANCELLED", "COMPLETED", "RESCHEDULED"]

    if type(appointment_id) is not int or appointment_id <= 0:
        return error("VALIDATION_ERROR", "Invalid appointment id", 400)

    if notification_type not in types:
        return error("VALIDATION_ERROR", "Invalid notification type", 400)

    # get appointment
    appointment, err = get_data(
        f"{config.appointment_url}/api/appointments/{appointment_id}"
    )

    if err:
        return err

    patient_id = appointment["patient_id"]
    doctor_id = appointment["doctor_id"]
    slot_id = appointment["slot_id"]

    # get patient
    patient, err = get_data(
        f"{config.patient_url}/api/patients/{patient_id}"
    )

    if err:
        return err

    # get doctor
    doctor, err = get_data(
        f"{config.doctor_url}/api/doctors/{doctor_id}"
    )

    if err:
        return err

    # get slot
    slot, err = get_data(
        f"{config.doctor_url}/api/slots/{slot_id}"
    )

    if err:
        return err

    # message details
    name = patient["name"]
    email = patient["email"]
    phone = patient["phone"]
    doctor_name = doctor["name"]
    room = doctor["room"]
    date = slot["slot_date"]
    time = slot["start_time"]
    status = notification_type.lower()

    subject = f"[{config.clinic_name}] Appointment #{appointment_id} {status}"

    email_msg = (
        f"Dear {name}, your appointment with {doctor_name} "
        f"on {date} at {time}, room {room}, is {status}."
    )

    sms_msg = (
        f"{config.clinic_name}: Appt #{appointment_id} "
        f"{status} {date} {time}."
    )

    # get invoice for confirmed appointments
    if notification_type == "CONFIRMED":
        invoice, err = get_data(
            f"{config.billing_url}/api/billing/invoices/{appointment_id}"
        )

        if err:
            return err

        total = float(invoice["total"])

        email_msg += f" Amount due: {total:.2f} EGP."
        sms_msg += f" Pay {total:.2f} EGP."

    # save messages
    conn = get_db()
    cur = conn.cursor()

    try:
        sql = """
            INSERT INTO notification_log
            (appointment_id, patient_id, channel, type, message)
            VALUES (%s, %s, %s, %s, %s)
        """

        cur.execute(sql, (
            appointment_id,
            patient_id,
            "EMAIL",
            notification_type,
            email_msg
        ))

        cur.execute(sql, (
            appointment_id,
            patient_id,
            "SMS",
            notification_type,
            sms_msg
        ))

        conn.commit()

    except mysql.connector.Error:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()

    # simulate sending
    print(f"EMAIL TO: {email}")
    print(f"Subject: {subject}")
    print(f"Body: {email_msg}")
    print(f"SMS TO: {phone} | {sms_msg}")

    return jsonify({"logged": 2}), 201


if __name__ == "__main__":
    app.run(
        host=config.host,
        port=config.port,
        debug=config.debug,
        threaded=True
    )
