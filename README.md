kích hoạt môi trường ảo:

```powershell
# Kích hoạt venv (nếu dùng PowerShell)
.\venv\Scripts\Activate.ps1

# Cài đặt các thư viện cần thiết
pip install -r requirements.txt
```
---
Dự án đã tích hợp sẵn trang web demo mô phỏng form đăng nhập và xác thực captcha tại thư mục `captcha_test`.

Mở Terminal thứ nhất (hoặc nhấp đúp file `captcha_test\run_server.bat`):
```powershell
cd captcha_test
python -m http.server 8000
```
*(Giữ nguyên cửa sổ Terminal này để server duy trì hoạt động tại `http://localhost:8000`)*

Mở Terminal thứ hai tại thư mục gốc `E:\captcha-solver`:
```powershell
python captcha_solver.py
```
