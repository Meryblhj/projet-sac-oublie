@echo off
chcp 65001 >nul
echo [Flask] Demarrage sur http://localhost:5000
python flask_app\app.py
pause
