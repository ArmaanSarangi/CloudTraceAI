@echo off
cd /d "%~dp0"
start "" http://localhost:8760
python app.py
pause
