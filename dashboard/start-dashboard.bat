@echo off
REM Start the local Animation Generator dashboard (Windows). Double-click this file.
cd /d "%~dp0"
where py >nul 2>nul && (py -3 server.py %*) || (python server.py %*)
if errorlevel 1 (echo. & echo Python 3 is required: https://www.python.org/downloads/ & pause)
