# MediBook-12 — Billing Service (port 5003)

## Purpose
Owns **insurance_plans** and **invoices** only. Patient, doctor, and appointment
information is fetched using their HTTP APIs, never by querying their tables.

## Run
From `services/billing`:

```powershell
python -m pip install -r requirements.txt
python app.py
```

Requires MySQL `clinic_system` initialized by `database/schema.sql` and
`database/sample_data.sql`, and the Patient Service (5004) and Doctor Service
(5002) running. Invoice creation also requires Appointment Service (5001).

Configuration is in `config.py`; environment variables override connection
settings. Team number is 12: booking fee 32 EGP, threshold 3 visits.

## API
- GET `/health`
- GET `/api/billing/plans/BASIC` (or GOLD, STAFF)
- POST `/api/billing/quote` with `{"patient_id":1,"doctor_id":1}`
- POST `/api/billing/invoices` with `{"appointment_id":1,"patient_id":1,"doctor_id":1}`
- GET `/api/billing/invoices/1`
- PUT `/api/billing/invoices/1/cancel`

All errors use `{"error":{"code":"...","message":"..."}}`.
`quote` is read-only. Invoice `appointment_id` is UNIQUE, duplicate issues return
409. Cancelling an already cancelled invoice returns 409.

## Data flow
1. Get doctor from Doctor Service: `/api/doctors/{id}`
2. Get patient from Patient Service: `/api/patients/{id}`
3. If insured, read plan from Billing-owned `insurance_plans`
4. Calculate loyalty discount then insurance coverage, add booking fee
5. Optionally verify appointment and save an invoice in Billing-owned table

For compatibility with the assignment, the invoice endpoint verifies the
appointment's ID, patient, doctor, and CONFIRMED status through Appointment REST.
If the Appointment Service isn't ready, quote/plans/health can still be tested.

## Important
- `POST /api/billing/invoices` is called by the Appointment Service *after*
  saving the appointment.
- The SQL schema must already exist; Billing creates no tables.
- No payment processing is performed; Billing calculates fees and manages invoices.
