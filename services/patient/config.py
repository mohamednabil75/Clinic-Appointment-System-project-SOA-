import os

class Config:
    DB_USER = os.getenv("DB_USER", "clinic_user")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "Clinic_12_pass")
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "3306")
    DB_NAME = os.getenv("DB_NAME", "clinic_system")

    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    BILLING_SERVICE_URL = os.getenv(
        "BILLING_SERVICE_URL", "http://localhost:5003"
    )
    APPOINTMENT_SERVICE_URL = os.getenv(
        "APPOINTMENT_SERVICE_URL", "http://localhost:5002"
    )
    PORT = int(os.getenv("PORT", "5004"))