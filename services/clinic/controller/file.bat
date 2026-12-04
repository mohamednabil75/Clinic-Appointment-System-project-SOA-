@echo off

set "APP=C:\Program Files\Apache Software Foundation\Tomcat 11.0\webapps\clinic"
set "OUT=%APP%\WEB-INF\classes"
set "LIB=C:\Program Files\Apache Software Foundation\Tomcat 11.0\lib"

if not exist "%OUT%" mkdir "%OUT%"
javac -cp "%LIB%\*;%OUT%" -d "%OUT%" "%APP%\controller\ApiHelper.java" "%APP%\controller\RegisterServlet.java"
javac -cp "%LIB%\*;%OUT%" -d "%OUT%" "%APP%\controller\ApiHelper.java" "%APP%\controller\LoginServlet.java"
javac -cp "%LIB%\*;%OUT%" -d "%OUT%" "%APP%\controller\ApiHelper.java" "%APP%\controller\SlotsServlet.java"

if errorlevel 1 exit /b 1

pause