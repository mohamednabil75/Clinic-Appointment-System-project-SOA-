"""Billing configuration for MediBook team 12."""
import os

TEAM_NUMBER = 12
CLINIC_NAME = f"MediBook-{TEAM_NUMBER}"
BOOKING_FEE = 20 + TEAM_NUMBER
LOYALTY_THRESHOLD = 3 + (TEAM_NUMBER % 3)
LOYALTY_DISCOUNT_PERCENT = 10

SERVICE_NAME = "billing"
HOST = os.getenv("BILLING_HOST", "0.0.0.0")
PORT = int(os.getenv("BILLING_PORT", "5003"))

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "clinic_user"),
    "password": os.getenv("DB_PASSWORD", "Clinic_12_pass"),
    "database": os.getenv("DB_NAME", "clinic_system"),
}
DOCTOR_SERVICE_URL = os.getenv("DOCTOR_SERVICE_URL", "http://localhost:5002")
PATIENT_SERVICE_URL = os.getenv("PATIENT_SERVICE_URL", "http://localhost:5004")
APPOINTMENT_SERVICE_URL = os.getenv("APPOINTMENT_SERVICE_URL", "http://localhost:5001")
REQUEST_TIMEOUT_SECONDS = 3
