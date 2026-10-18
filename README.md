kích hoạt môi trường ảo:

```powershell
# Kích hoạt venv (nếu dùng PowerShell)
.\venv\Scripts\Activate.ps1

# Cài đặt các thư viện cần thiết
pip install -r requirements.txt
```
---
trang nayf ddeer test`captcha_test`.

chay jtrang nay ddau tien `captcha_test\run_server.bat`):
```powershell
cd captcha_test
python -m http.server 8000
```
*( `http://localhost:8000`)*

Mở Terminal thứ hai tại thư mục gốc `E:\captcha-solver`:
```powershell
python captcha_solver.py
```
