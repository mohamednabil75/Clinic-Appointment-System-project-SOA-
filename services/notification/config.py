import os

# team settings
team = 12
clinic_name = f"MediBook-{team}"

# service settings
service_name = "notification"
host = "127.0.0.1"
port = 5005
debug = False

# database
db_config = {
    "host": "localhost",
    "port": 3306,
    "user": "clinic_user",
    "password": os.getenv("DB_PASSWORD", ""),
    "database": "clinic_system"
}

# service urls
appointment_url = "http://localhost:5001"
doctor_url = "http://localhost:5002"
billing_url = "http://localhost:5003"
patient_url = "http://localhost:5004"

timeout = 3