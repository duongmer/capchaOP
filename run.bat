@echo off
chcp 65001 >nul
cd /d "%~dp0"
title He Thong Nhan Dien CAPTCHA OCR - Trinh Khoi Chay Nhanh

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" main.py %*
) else (
    python main.py %*
)

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [!] Chuong trinh ket thuc voi ma loi %ERRORLEVEL%.
    pause
)
