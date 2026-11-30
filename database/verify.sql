-- Run after schema + sample data to check that everything is in place
USE clinic_system;
SHOW TABLES;                                             -- expect 7 tables
SELECT COUNT(*) AS doctors_count FROM doctors;           -- expect 5
SELECT COUNT(*) AS slots_count FROM slots;               -- expect 20
SELECT COUNT(*) AS plans_count FROM insurance_plans;     -- expect 3
SELECT d.name, s.slot_date, s.start_time, s.status
FROM slots s JOIN doctors d ON d.doctor_id = s.doctor_id
ORDER BY s.slot_id;
SHOW GRANTS FOR 'clinic_user'@'localhost';               -- expect SELECT, INSERT, UPDATE
