import os

# team settings
team = 12
clinic_name = f"MediBook-{team}"

# service settings
service_name = "notification"
host = os.getenv("NOTIFICATION_HOST", "0.0.0.0")
port = int(os.getenv("NOTIFICATION_PORT", "5005"))
debug = False

# database
db_config = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "clinic_user"),
    "password": os.getenv("DB_PASSWORD", "Clinic_12_pass"),
    "database": os.getenv("DB_NAME", "clinic_system"),
}

# service urls
appointment_url = os.getenv("APPOINTMENT_SERVICE_URL", "http://localhost:5001")
doctor_url = os.getenv("DOCTOR_SERVICE_URL", "http://localhost:5002")
billing_url = os.getenv("BILLING_SERVICE_URL", "http://localhost:5003")
patient_url = os.getenv("PATIENT_SERVICE_URL", "http://localhost:5004")

timeout = 3