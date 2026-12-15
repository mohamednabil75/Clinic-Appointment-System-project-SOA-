@echo off
set "SERVICES=./services"

start "Appointment Service" /D "%SERVICES%\appointment" cmd /c python app.py
start "Doctor Service"      /D "%SERVICES%\doctor"      cmd /c python app.py
start "Billing Service"     /D "%SERVICES%\billing"     cmd /c python app.py
start "Patient Service"     /D "%SERVICES%\patient"     cmd /c python app.py
start "Notification Service" /D "%SERVICES%\notification" cmd /c python app.py