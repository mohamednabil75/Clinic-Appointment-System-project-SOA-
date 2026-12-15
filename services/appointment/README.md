# Appointment Service (port 5001) - MediBook-12

Owns the table `appointments`. Orchestrates Patient, Doctor & Schedule, Billing,
and Notification services for appointment booking (Phase 2).
Approach: official (`mysql-connector-python` with hand-written SQL).

## Run (Windows)

```powershell
cd services\appointment
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

## Test

```powershell
cd services\appointment
python -m unittest test_appointment.py -v
```

## External Dependencies

- **MySQL 8** (`clinic_system` database initialized via `database/schema.sql`)
- **Patient Service** (default `http://localhost:5004`) — `GET /api/patients/{patient_id}`
- **Doctor & Schedule Service** (default `http://localhost:5002`) — `GET /api/slots/{slot_id}`, `GET /api/doctors/{doctor_id}`, `PUT /api/slots/{slot_id}/reserve`, `PUT /api/slots/{slot_id}/release`
- **Billing Service** (default `http://localhost:5003`) — `POST /api/billing/invoices`
- **Notification Service** (default `http://localhost:5005`) — `POST /api/notifications/send`

## Environment Variables

All defaults live in `config.py` and can be overridden via environment variables:

| Variable | Default | Description |
|---|---|---|
| `APPOINTMENT_HOST` | `0.0.0.0` | Bind host |
| `APPOINTMENT_PORT` | `5001` | Service port |
| `DB_HOST` | `localhost` | MySQL host |
| `DB_PORT` | `3306` | MySQL port |
| `DB_USER` | `clinic_user` | MySQL user |
| `DB_PASSWORD` | `Clinic_12_pass` | MySQL password |
| `DB_NAME` | `clinic_system` | MySQL database name |
| `PATIENT_SERVICE_URL` | `http://localhost:5004` | Patient Service base URL |
| `DOCTOR_SERVICE_URL` | `http://localhost:5002` | Doctor & Schedule Service base URL |
| `BILLING_SERVICE_URL` | `http://localhost:5003` | Billing Service base URL |
| `NOTIFICATION_SERVICE_URL` | `http://localhost:5005` | Notification Service base URL |
| `REQUEST_TIMEOUT_SECONDS` | `3` | Timeout for single-hop external calls |
| `COMPOSITE_TIMEOUT_SECONDS` | `15` | Timeout for multi-hop calls (Billing, Notification) |

## Endpoints

| Method | Path | Description | Error Codes |
|---|---|---|---|
| `GET` | `/health` | Health check | - |
| `POST` | `/api/appointments/book` | Book an appointment (Phase 2) | `400`, `404`, `409`, `503` |
| `GET` | `/api/appointments/{appointment_id}` | Get appointment by ID | `400`, `404`, `503` |
| `GET` | `/api/appointments?patient_id=3` | List patient appointments (newest first) | `400`, `503` |
| `GET` | `/api/appointments?doctor_id=1&date=YYYY-MM-DD` | List doctor appointments on date (Phase 3 F1) | `400`, `503` |
| `PUT` | `/api/appointments/{appointment_id}/cancel` | Cancel a CONFIRMED appointment (Phase 3) | `400`, `404`, `409`, `503` |
| `PUT` | `/api/appointments/{appointment_id}/complete` | Complete a CONFIRMED appointment (Phase 3) | `400`, `404`, `409`, `503` |

Every error returns:
```json
{
  "error": {
    "code": "...",
    "message": "..."
  }
}
```

### `POST /api/appointments/book`

Request:
```json
{
  "patient_id": 3,
  "doctor_id": 1,
  "slot_id": 2,
  "reason": "Regular checkup"
}
```

Response (`201 Created`):
```json
{
  "appointment_id": 15,
  "status": "CONFIRMED",
  "doctor": {
    "doctor_id": 1,
    "name": "Dr. Mona Khaled",
    "room": "A-101"
  },
  "slot": {
    "slot_id": 2,
    "slot_date": "2026-12-27",
    "start_time": "10:30"
  },
  "invoice": {
    "total": 135.0,
    "insurance_covered": 432.0,
    "booking_fee": 32.0
  },
  "notification": "SENT"
}
```

### `GET /api/appointments/{appointment_id}`

Response (`200 OK`):
```json
{
  "appointment_id": 15,
  "patient_id": 3,
  "doctor_id": 1,
  "slot_id": 2,
  "reason": "Regular checkup",
  "status": "CONFIRMED",
  "created_at": "2026-12-13T10:00:00",
  "updated_at": "2026-12-13T10:00:00"
}
```

### `GET /api/appointments?patient_id=3`

Returns a `200 OK` JSON array of appointment objects for the specified patient, ordered newest first (`ORDER BY created_at DESC, appointment_id DESC`).

## Booking Workflow & Compensation

1. Validate `patient_id`, `doctor_id`, `slot_id` (positive integers) and `reason` (non-empty string, max 255 chars).
2. Verify patient exists via `GET /api/patients/{patient_id}`.
3. Verify slot exists via `GET /api/slots/{slot_id}`, confirm `slot.doctor_id == doctor_id`, and fetch doctor info via `GET /api/doctors/{doctor_id}`.
4. Atomically reserve the slot via `PUT /api/slots/{slot_id}/reserve` (`409` if already booked).
5. Insert the appointment into `appointments` with `status = 'CONFIRMED'`.
6. Create the invoice via `POST /api/billing/invoices`.
   - **Compensation on Billing failure**: release the reserved slot via `PUT /api/slots/{slot_id}/release`, update the appointment status to `CANCELLED`, and return `503 SERVICE_UNAVAILABLE`.
7. Send confirmation notification via `POST /api/notifications/send` with `{"appointment_id": ..., "type": "CONFIRMED"}`.
   - **Non-fatal on Notification failure**: if Notification Service fails, the booking still succeeds (`201 Created`) with `"notification": "FAILED"`.
8. Return `201 Created` with the booking summary.

## Cancellation Flow (`PUT /api/appointments/{appointment_id}/cancel`)

1. Verify the appointment exists (`404` if not found) and has status `CONFIRMED` (`409 INVALID_STATUS` otherwise).
2. Release the slot via `PUT /api/slots/{slot_id}/release` (`503` on failure).
3. Cancel the invoice via `PUT /api/billing/invoices/{appointment_id}/cancel` (re-reserves the slot and returns `503` on failure).
4. Atomically update appointment status to `CANCELLED` (`WHERE status = 'CONFIRMED'`).
5. Send a `CANCELLED` notification via `POST /api/notifications/send` (non-fatal: `"notification": "FAILED"` if unreachable). For rescheduling, pass `?notification_type=RESCHEDULED` so the old appointment receives a `RESCHEDULED` notification instead.
6. Return `200 OK` with the updated appointment.

## Completion Flow (`PUT /api/appointments/{appointment_id}/complete`)

1. Verify the appointment exists (`404` if not found) and has status `CONFIRMED` (`409 INVALID_STATUS` otherwise).
2. Atomically transition status `CONFIRMED` → `COMPLETED` so repeated/concurrent calls cannot double-increment visits.
3. Increment patient completed visits via `PUT /api/patients/{patient_id}/visits` (reverts status to `CONFIRMED` and returns `503` on failure).
4. Send `COMPLETED` notification via `POST /api/notifications/send` (non-fatal: `"notification": "FAILED"` if unreachable).
5. Return `200 OK` with the updated appointment and `completed_visits`.

## Doctor Dashboard Retrieval (`GET /api/appointments?doctor_id=1&date=YYYY-MM-DD`)

1. Validate `doctor_id` (positive integer) and `date` (`YYYY-MM-DD`).
2. Query `appointments` for `doctor_id` (no direct queries to other services' tables).
3. Fetch slot details via `GET /api/slots/{slot_id}` and filter by `slot_date == date`.
4. Fetch patient names via `GET /api/patients/{patient_id}`, sort by `start_time`, and return `200 OK`.
