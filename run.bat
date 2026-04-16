@echo off
chcp 65001 >nul
echo ============================================
echo   Systeme de Detection de Sac Oublie
echo ============================================
echo.

echo [1/2] Demarrage du serveur Flask (dashboard web)...
start "Flask Server" python flask_app\app.py

echo  Attente du demarrage Flask...
timeout /t 3 /nobreak >nul

echo [2/2] Demarrage de l'interface de detection...
echo.
echo  Dashboard web disponible sur : http://localhost:5000
echo.
python interface\interface.py

pause
