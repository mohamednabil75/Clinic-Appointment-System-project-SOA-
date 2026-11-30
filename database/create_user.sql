-- Run once as root. Change the password and put the same one in each config.py
CREATE USER IF NOT EXISTS 'clinic_user'@'localhost' IDENTIFIED BY 'Clinic_12_pass';
GRANT SELECT, INSERT, UPDATE ON clinic_system.* TO 'clinic_user'@'localhost';
FLUSH PRIVILEGES;
