@echo off
setlocal EnableDelayedExpansion

set "APP=C:\Program Files\Apache Software Foundation\Tomcat 11.0\webapps\clinic"
set "OUT=%APP%\WEB-INF\classes"
set "LIB=C:\Program Files\Apache Software Foundation\Tomcat 11.0\lib"

if not exist "%OUT%" mkdir "%OUT%"
set "SOURCES=%TEMP%\clinic-java-sources-%RANDOM%.txt"
if exist "%SOURCES%" del /q "%SOURCES%"
for %%F in ("%APP%\controller\*.java") do (
    set "SOURCE=%%~fF"
    echo "!SOURCE:\=\\!">>"%SOURCES%"
)

javac -cp "%LIB%\*;%OUT%" -d "%OUT%" @"%SOURCES%"
set "COMPILE_ERROR=%ERRORLEVEL%"
del /q "%SOURCES%" >nul 2>nul
if not "%COMPILE_ERROR%"=="0" exit /b %COMPILE_ERROR%

pause