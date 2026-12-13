import requests
from flask import current_app, request
from flask_restful import Resource
from sqlalchemy.exc import IntegrityError
import re
from urllib.parse import quote

from errors import error_response
from extensions import db
from models import Patient


PHONE_REGEX_PATTERN = re.compile(r"^01\d{9}$")
EMAIL_REGEX_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")


class Health(Resource):
    def get(self):
        return {"service": "patient", "status": "UP"}, 200


def get_patient_by_id(patient_id):
    patient = db.session.get(Patient, patient_id)
    if patient is None:
        return None, error_response("PATIENT_NOT_FOUND", "Patient not found", 404)
    return patient, None


class RegisterPatient(Resource):
    def post(self):
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return error_response("VALIDATION_ERROR", "JSON object is required", 400)

        name = data.get("name")
        email = data.get("email")
        phone = data.get("phone")
        password = data.get("password")
        insurance_plan_code = data.get("insurance_plan_code")

        if not isinstance(name, str) or not name.strip():
            return error_response("VALIDATION_ERROR", "Name is required", 400)
        if not isinstance(email, str) or not EMAIL_REGEX_PATTERN.fullmatch(email):
            return error_response("VALIDATION_ERROR", "A valid email is required", 400)
        if not isinstance(phone, str) or not PHONE_REGEX_PATTERN.fullmatch(phone):
            return error_response("VALIDATION_ERROR","Phone number must be 11 digits and begin with 01",400,)
        if not isinstance(password, str) or len(password) < 6:
            return error_response("VALIDATION_ERROR","Password must be at least 6 characters",400,)
        
        if Patient.query.filter_by(email=email).first() is not None:
            return error_response("EMAIL_EXISTS", "Email already registered", 409)

        if insurance_plan_code is not None:
            if not isinstance(insurance_plan_code, str) or not insurance_plan_code:
                return error_response("VALIDATION_ERROR", "Invalid insurance plan code", 400)
            try:
                response = requests.get(
                    "{}/api/billing/plans/{}".format(
                        current_app.config["BILLING_SERVICE_URL"].rstrip("/"),
                        quote(insurance_plan_code, safe=""),
                    ),
                    timeout=3,
                )
            except requests.RequestException:
                return error_response("SERVICE_UNAVAILABLE", "Billing service is unavailable", 503)
            if response.status_code == 404:
                return error_response("INVALID_INSURANCE_PLAN", "Unknown insurance plan", 400)
            if response.status_code != 200:
                return error_response("SERVICE_UNAVAILABLE", "Billing service is unavailable", 503)

        patient = Patient(
            name=name.strip(),
            email=email.strip(),
            phone=phone.strip(),
            insurance_plan_code=insurance_plan_code.strip() if insurance_plan_code else None,
        )
        patient.set_password(password)
        db.session.add(patient)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            if Patient.query.filter_by(email=email).first() is not None:
                return error_response("EMAIL_EXISTS", "Email already registered", 409)
            raise

        return {
            "patient_id": patient.patient_id,
            "name": patient.name,
            "email": patient.email,
        }, 201


class PatientLogin(Resource):
    def post(self):
        data = request.get_json(silent=True)
        email = data.get("email") if isinstance(data, dict) else None
        password = data.get("password") if isinstance(data, dict) else None
        if not isinstance(email, str) or not isinstance(password, str):
            return error_response("INVALID_CREDENTIALS", "Invalid email or password", 401)

        patient = Patient.query.filter_by(email=email).first()
        if patient is None or not patient.check_password(password):
            return error_response("INVALID_CREDENTIALS", "Invalid email or password", 401)
        return {"patient_id": patient.patient_id, "name": patient.name}, 200


class PatientProfile(Resource):
    def get(self, patient_id):
        patient, error = get_patient_by_id(patient_id)
        if error:
            return error
        return patient.get_patient_data(), 200


class PatientAppointments(Resource):
    def get(self, patient_id):
        patient, error = get_patient_by_id(patient_id)
        if error:
            return error

        try:
            response = requests.get(
                "{}/api/appointments".format(
                    current_app.config["APPOINTMENT_SERVICE_URL"].rstrip("/"),
                ),
                params={"patient_id": patient_id},
                timeout=3,
            )
            if response.status_code != 200:
                return error_response("SERVICE_UNAVAILABLE","Appointment service is unavailable",503,)
            
            appointments = response.json()
        except (requests.RequestException, ValueError):
            return error_response("SERVICE_UNAVAILABLE","Appointment service is unavailable",503,)

        result = patient.get_patient_data()
        result["appointments"] = appointments
        return result, 200


class IncrementCompletedVisits(Resource):
    def put(self, patient_id):
        patient , error = get_patient_by_id(patient_id)
        if error or patient is None:
            return error
        patient.completed_visits += 1
        db.session.commit()

        return {
            "patient_id": patient.patient_id,
            "completed_visits": patient.completed_visits,
        }, 200