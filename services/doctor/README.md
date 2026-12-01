# Doctor & Schedule Service (port 5002) - MediBook-12

Owns the tables `doctors` and `slots`. Calls no other service.
Approach: official (mysql-connector-python with hand-written SQL).

## Run (Windows)
    cd services\doctor
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    python app.py

Settings (DB password, port, TEAM_NUMBER = 12) are in `config.py`.

## Endpoints
| Method | Path | Errors |
|---|---|---|
| GET | /health | - |
| GET | /api/doctors?specialty=ENT | - |
| GET | /api/doctors/{doctor_id} | 404 |
| GET | /api/doctors/{doctor_id}/slots?date=YYYY-MM-DD | 404, 400 bad date |
| GET | /api/slots/{slot_id} | 404 |
| PUT | /api/slots/{slot_id}/reserve | 404, 409 SLOT_NOT_AVAILABLE |
| PUT | /api/slots/{slot_id}/release | 404, 409 INVALID_STATUS |

Reserve and release are a single atomic UPDATE checked with `rowcount`,
so two patients booking the same slot at the same moment can never both succeed.
