"""
Appointment Service - configuration.
Every setting lives here (ground rule 6: no hard-coded values in app.py).
"""
import os

# ---- Team parameters (section 3 of the project document) ----
TEAM_NUMBER = 12                                  # T: change it here only
CLINIC_NAME = f"MediBook-{TEAM_NUMBER}"           # MediBook-12

# ---- This service ----
SERVICE_NAME = "appointment"
HOST = os.getenv("APPOINTMENT_HOST", "0.0.0.0")
PORT = int(os.getenv("APPOINTMENT_PORT", "5001"))
DEBUG = True

# ---- Database (MySQL 8): this service owns only the `appointments` table ----
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "clinic_user"),
    "password": os.getenv("DB_PASSWORD", "Clinic_12_pass"),
    "database": os.getenv("DB_NAME", "clinic_system"),
}

# ---- Other services this one will call (used from Phase 2) ----
PATIENT_SERVICE_URL = os.getenv("PATIENT_SERVICE_URL", "http://localhost:5004")
DOCTOR_SERVICE_URL = os.getenv("DOCTOR_SERVICE_URL", "http://localhost:5002")
BILLING_SERVICE_URL = os.getenv("BILLING_SERVICE_URL", "http://localhost:5003")
NOTIFICATION_SERVICE_URL = os.getenv("NOTIFICATION_SERVICE_URL", "http://localhost:5005")
REQUEST_TIMEOUT_SECONDS = int(os.getenv("REQUEST_TIMEOUT_SECONDS", "3"))  # ground rule 5
COMPOSITE_TIMEOUT_SECONDS = int(os.getenv("COMPOSITE_TIMEOUT_SECONDS", "15"))
