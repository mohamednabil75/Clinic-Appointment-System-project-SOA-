# MediBook-12 database (MySQL 8.0)

Database name: `clinic_system` (port 3306). All 5 services share it, but every table
is owned by exactly one service (section 4 of the project document).

| File | What it does | Run as |
|---|---|---|
| schema.sql | Drops and recreates `clinic_system` with all 7 tables | root |
| sample_data.sql | 5 doctors, 20 slots, 3 insurance plans | root |
| create_user.sql | Limited user `clinic_user` (SELECT, INSERT, UPDATE only) | root |
| verify.sql | Checks: 7 tables, 5 doctors, 20 slots, 3 plans, user grants | root |

## Setup (Windows, from the repo root)
    mysql -u root -p < database\schema.sql
    mysql -u root -p < database\sample_data.sql
    mysql -u root -p < database\create_user.sql
    mysql -u root -p < database\verify.sql

Every service's `config.py` uses user `clinic_user` with password `Clinic_12_pass`.
If you change the password, change it in `create_user.sql` and in all 5 `config.py` files.

Patients are NOT inserted with SQL: create at least 3 (no insurance, BASIC, GOLD)
through `POST /api/patients/register` so their passwords are hashed.

To reset everything (all slots back to AVAILABLE, no appointments), run
schema.sql and sample_data.sql again.
