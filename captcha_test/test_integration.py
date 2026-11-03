"""
File: captcha_test/test_integration.py
Mục đích:
    Kiểm thử tự động toàn diện hệ thống Đăng nhập CAPTCHA OCR trên localhost:8000:
    1. Kiểm tra API Backend:
       - GET /api/captcha: Cấp ảnh CAPTCHA và cookie session.
       - POST /api/ocr-solve: Tự động giải mã CAPTCHA bằng OpenCV + Tesseract OCR.
       - POST /api/login (thất bại): Nhập sai mã, kiểm tra giới hạn số lần thử và tự làm mới.
       - POST /api/login (thành công): Nhập đúng mã, xác thực thành công.
       - POST /api/logout: Đăng xuất và dọn dẹp phiên.
    2. Kiểm tra Trình duyệt (Selenium Trực tiếp):
       - Mở giao diện localhost:8000.
       - Nhấn nút '⚡ Tự Động OCR & Đăng Nhập'.
       - Kiểm tra tự động điền mã và chuyển Dashboard trên cùng 1 trang (không mở tab mới).
"""

import sys
import time
import json
import urllib.request
import urllib.parse
from http.cookiejar import CookieJar

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_URL = "http://127.0.0.1:8000"


def chay_kiem_thu_api():
    print("=" * 65)
    print("  BẮT ĐẦU KIỂM THỬ TOÀN DIỆN CÁC API BACKEND")
    print("=" * 65)

    cj = CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

    # 1. Kiểm tra GET /api/captcha
    print("\n[1] Kiểm tra GET /api/captcha...")
    req = urllib.request.Request(f"{BASE_URL}/api/captcha")
    resp = opener.open(req)
    img_data = resp.read()
    content_type = resp.headers.get("Content-Type")
    print(f"    - Mã HTTP: {resp.status}")
    print(f"    - Content-Type: {content_type}")
    print(f"    - Kích thước ảnh: {len(img_data)} bytes")
    cookies_found = [c.name + "=" + c.value for c in cj]
    print(f"    - Cookies đã nhận: {cookies_found}")
    assert resp.status == 200, "Lỗi: Không tải được ảnh CAPTCHA"
    assert "image/png" in content_type, "Lỗi: Content-Type không phải PNG"
    assert len(img_data) > 1000, "Lỗi: Dữ liệu ảnh quá nhỏ"

    # 2. Kiểm tra POST /api/ocr-solve
    print("\n[2] Kiểm tra POST /api/ocr-solve (Tự động chạy OpenCV + Tesseract)...")
    req = urllib.request.Request(
        f"{BASE_URL}/api/ocr-solve",
        data=b"{}",
        headers={"Content-Type": "application/json"}
    )
    resp = opener.open(req)
    ocr_data = json.loads(resp.read().decode("utf-8"))
    print(f"    - Phản hồi từ OCR API: {ocr_data}")
    assert ocr_data.get("success") is True, f"Lỗi: OCR không thành công: {ocr_data}"
    ma_ocr = ocr_data.get("captcha")
    print(f"    - Mã CAPTCHA nhận diện được: '{ma_ocr}'")
    assert ma_ocr.lower() == "7ubtbg", f"Lỗi: Mã OCR '{ma_ocr}' không khớp chuẩn '7ubtBG'"

    # 3. Kiểm tra POST /api/login với CAPTCHA SAI (Thử giới hạn số lần)
    print("\n[3] Kiểm tra POST /api/login với CAPTCHA SAI...")
    for i in range(1, 4):
        payload = json.dumps({
            "username": "admin",
            "password": "123456",
            "captcha": "SAI_ROII"
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{BASE_URL}/api/login",
            data=payload,
            headers={"Content-Type": "application/json"}
        )
        resp = opener.open(req)
        fail_data = json.loads(resp.read().decode("utf-8"))
        print(f"    - Thử sai lần {i}: {fail_data.get('error')} | Khóa={fail_data.get('locked')}")
        if i < 3:
            assert fail_data.get("locked") is False, "Lỗi: Chưa đủ 3 lần mà đã bị khóa"
        else:
            assert fail_data.get("locked") is True, "Lỗi: Sau 3 lần phải bị khóa"

    # 4. Làm mới CAPTCHA để mở khóa
    print("\n[4] Làm mới CAPTCHA bằng GET /api/captcha để reset lần thử...")
    req = urllib.request.Request(f"{BASE_URL}/api/captcha?t={int(time.time()*1000)}")
    resp = opener.open(req)
    assert resp.status == 200

    # 5. Kiểm tra POST /api/login với THÔNG TIN ĐÚNG & CAPTCHA CHÍNH XÁC
    print("\n[5] Kiểm tra POST /api/login với thông tin ĐÚNG và CAPTCHA chuẩn...")
    payload = json.dumps({
        "username": "admin",
        "password": "123456",
        "captcha": ma_ocr
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE_URL}/api/login",
        data=payload,
        headers={"Content-Type": "application/json"}
    )
    resp = opener.open(req)
    login_data = json.loads(resp.read().decode("utf-8"))
    print(f"    - Phản hồi Đăng nhập: {login_data}")
    assert login_data.get("success") is True, f"Lỗi: Đăng nhập thất bại: {login_data}"
    print("    => Backend xác thực thành công!")

    # 6. Kiểm tra GET /api/session
    print("\n[6] Kiểm tra GET /api/session...")
    req = urllib.request.Request(f"{BASE_URL}/api/session")
    resp = opener.open(req)
    sess_data = json.loads(resp.read().decode("utf-8"))
    print(f"    - Trạng thái phiên: {sess_data}")
    assert sess_data.get("logged_in") is True, "Lỗi: Phiên phải ở trạng thái logged_in = True"

    # 7. Kiểm tra POST /api/logout
    print("\n[7] Kiểm tra POST /api/logout...")
    req = urllib.request.Request(
        f"{BASE_URL}/api/logout",
        data=b"{}",
        headers={"Content-Type": "application/json"}
    )
    resp = opener.open(req)
    logout_data = json.loads(resp.read().decode("utf-8"))
    print(f"    - Phản hồi Đăng xuất: {logout_data}")
    assert logout_data.get("success") is True

    print("\n" + "=" * 65)
    print("  KẾT QUẢ: TẤT CẢ 7 BÀI TEST API ĐỀU ĐẠT CHUẨN 100%!")
    print("=" * 65)


def chay_kiem_thu_selenium():
    print("\n" + "=" * 65)
    print("  BẮT ĐẦU KIỂM THỬ GIAO DIỆN BẰNG SELENIUM (CHẾ ĐỘ TỰ ĐỘNG)")
    print("=" * 65)

    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC

    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--window-size=1280,800")

    driver = webdriver.Chrome(options=chrome_options)
    try:
        driver.get(BASE_URL)
        print("    - Đã truy cập:", driver.title)
        assert "Đăng Nhập" in driver.title

        # Tìm các phần tử giao diện
        user_input = driver.find_element(By.ID, "username")
        pass_input = driver.find_element(By.ID, "password")
        captcha_input = driver.find_element(By.ID, "captchaInput")
        auto_btn = driver.find_element(By.ID, "autoOcrBtn")

        print(f"    - Giá trị mặc định: Username={user_input.get_attribute('value')}, Pass={pass_input.get_attribute('value')}")
        print(f"    - Giá trị Captcha ban đầu: '{captcha_input.get_attribute('value')}'")

        # Bấm nút '⚡ Tự Động OCR & Đăng Nhập'
        print("    - Đang click nút '⚡ Tự Động OCR & Đăng Nhập'...")
        auto_btn.click()

        # Đợi ô captcha được tự động điền
        WebDriverWait(driver, 10).until(
            lambda d: len(d.find_element(By.ID, "captchaInput").get_attribute("value").strip()) > 0
        )
        ma_da_dien = driver.find_element(By.ID, "captchaInput").get_attribute("value").strip()
        print(f"    - Hệ thống đã tự động điền vào ô CAPTCHA: '{ma_da_dien}'")
        assert ma_da_dien.lower() == "7ubtbg"

        # Đợi màn hình chuyển sang Dashboard (không reload, không mở tab mới)
        print("    - Chờ Dashboard hiển thị...")
        WebDriverWait(driver, 10).until(
            lambda d: d.find_element(By.ID, "dashboard").is_displayed()
        )
        dashboard_text = driver.find_element(By.ID, "dashboard").text
        print("    - Nội dung Dashboard hiển thị:")
        for line in dashboard_text.splitlines():
            print(f"      | {line}")

        assert "ĐĂNG NHẬP THÀNH CÔNG" in dashboard_text
        print("    => Selenium kiểm thử thành công: Đăng nhập tự động OCR hoạt động mượt mà!")
    finally:
        driver.quit()


if __name__ == "__main__":
    import socket
    import subprocess

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_dang_chay = False
    try:
        s.connect(("127.0.0.1", 8000))
        server_dang_chay = True
        s.close()
    except Exception:
        server_dang_chay = False

    server_process = None
    if not server_dang_chay:
        print("[*] Chưa có server tại port 8000. Đang tự động khởi động server.py...")
        # Lấy đường dẫn file server.py
        import os
        thu_muc_hien_tai = os.path.dirname(os.path.abspath(__file__))
        file_server = os.path.join(thu_muc_hien_tai, "server.py")
        server_process = subprocess.Popen([sys.executable, file_server])
        time.sleep(2)

    try:
        chay_kiem_thu_api()
        chay_kiem_thu_selenium()
    finally:
        if server_process:
            print("\n[*] Dọn dẹp và dừng máy chủ kiểm thử...")
            server_process.terminate()
            server_process.wait()

