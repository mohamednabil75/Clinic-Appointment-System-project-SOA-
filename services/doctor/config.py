"""
Doctor & Schedule Service - configuration.
Every setting the service needs lives here (ground rule 6: no hard-coded values in app.py).
"""

# ---- Team parameters (section 3 of the project document) ----
TEAM_NUMBER = 12                                  # T: change it here only
CLINIC_NAME = f"MediBook-{TEAM_NUMBER}"           # MediBook-12
BOOKING_FEE = 20 + TEAM_NUMBER                    # 32 EGP (used by Billing, kept for consistency)
LOYALTY_THRESHOLD = 3 + (TEAM_NUMBER % 3)         # 3 visits (used by Billing)

# ---- This service ----
SERVICE_NAME = "doctor"
HOST = "0.0.0.0"
PORT = 5002
DEBUG = True

# ---- Database (MySQL 8) ----
DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "clinic_user",
    "password": "Clinic_12_pass",                 # same password as in database/create_user.sql
    "database": "clinic_system",
}

# ---- Other services: this service calls none of them ----
