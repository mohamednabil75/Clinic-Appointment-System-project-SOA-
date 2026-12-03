# Appointment Service (port 5001) - MediBook-12

Owns the table `appointments`. Orchestrates Patient, Doctor & Schedule, Billing
and Notification (book / cancel / complete come in Phases 2 and 3).
Approach: official (mysql-connector-python with hand-written SQL).

## Run (Windows)
    cd services\appointment
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    python app.py

Settings (DB password, port, service URLs, TEAM_NUMBER = 12) are in `config.py`.

## Endpoints (Phase 1)
| Method | Path | Errors |
|---|---|---|
| GET | /health | - |

Every error returns `{"error": {"code": "...", "message": "..."}}`.
