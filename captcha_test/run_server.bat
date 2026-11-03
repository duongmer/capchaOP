@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo =====================================================================
echo   KHOI DONG HE THONG CAPTCHA OCR LOGIN SERVER TAI LOCALHOST:8000
echo =====================================================================
echo.
py -3.11 server.py
if %ERRORLEVEL% NEQ 0 (
    python server.py
)
pause
