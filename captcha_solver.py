"""
File: captcha_solver.py
Mục đích:
    Tự động hóa đăng nhập web và giải mã CAPTCHA chữ/số bằng Selenium và AI Vision OCR.
    Code đơn giản, dễ đọc, phù hợp cho người mới học Python.
"""

import sys
import os
import time
import base64
import warnings
import cv2
import numpy as np

# Đảm bảo in tiếng Việt trên console Windows chuẩn Unicode
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from selenium import webdriver
from selenium.webdriver.common.by import By

import ocr_utils

warnings.filterwarnings("ignore")


class CaptchaCracker:
    """
    Lớp quản lý trình duyệt Selenium và giải mã CAPTCHA tự động.
    """
    def __init__(self, headless=False):
        """Khởi tạo trình duyệt Chrome."""
        self.start_time = time.time()
        self.driver = self.__khoi_tao_driver(headless=headless)

    @staticmethod
    def __khoi_tao_driver(headless=False):
        """Cấu hình và bật trình duyệt Chrome."""
        chrome_options = webdriver.ChromeOptions()
        if headless:
            chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        driver = webdriver.Chrome(options=chrome_options)
        return driver

    def lay_du_lieu_anh_captcha(self, captcha_elem):
        """
        Lấy dữ liệu ảnh CAPTCHA:
        - Ưu tiên: Trích xuất ảnh gốc ở độ phân giải tự nhiên (naturalWidth/Height) qua Canvas HTML5
          để giữ nguyên độ nét, tránh bị CSS làm co nhỏ hoặc méo chữ.
        - Dự phòng: Nếu phần tử không phải thẻ <img> thì dùng screenshot_as_png.
        """
        try:
            js_script = """
            var img = arguments[0];
            if (img.tagName && img.tagName.toLowerCase() === 'img') {
                var canvas = document.createElement('canvas');
                canvas.width = img.naturalWidth || img.width;
                canvas.height = img.naturalHeight || img.height;
                var ctx = canvas.getContext('2d');
                ctx.drawImage(img, 0, 0);
                return canvas.toDataURL('image/png').substring(22);
            }
            return null;
            """
            base64_data = self.driver.execute_script(js_script, captcha_elem)
            if base64_data:
                return base64.b64decode(base64_data)
        except Exception:
            pass

        # Phương án dự phòng chuẩn Selenium
        return captcha_elem.screenshot_as_png

    def nhan_dien_captcha_bytes(self, image_bytes):
        """
        Nhận diện ký tự CAPTCHA từ ảnh dạng bytes bằng AI Vision Smart Router
        (kết hợp CaptchaNet, TrOCR và Tesseract).
        Đầu vào:
            image_bytes: Mảng byte ảnh.
        Đầu ra:
            Chuỗi ký tự đã nhận diện.
        """
        try:
            # Sử dụng engine='auto' để Smart Router tự động chọn mô hình tối ưu
            ket_qua, _ = ocr_utils.giai_ma_captcha_toan_dien(
                image_bytes,
                psm_chinh=7,
                engine="auto"
            )
            return ket_qua
        except Exception as e:
            print(f"[!] Lỗi khi xử lý OCR: {e}")
            return None

    def solve(self, url, captcha_xpath, input_xpath, submit_xpath,
              username_xpath=None, username=None,
              password_xpath=None, password=None,
              max_retries=3):
        """
        Tự động điền form đăng nhập, giải CAPTCHA và login vào hệ thống web.
        """
        print(f"[*] Mở trang web: {url}")
        self.driver.maximize_window()
        self.driver.get(url)
        time.sleep(2)

        for attempt in range(1, max_retries + 1):
            print(f"\n--- Lần thử {attempt}/{max_retries} ---")
            try:
                # 1. Tự động điền Username (nếu có)
                if username_xpath and username:
                    user_elem = self.driver.find_element(By.XPATH, username_xpath)
                    user_elem.clear()
                    user_elem.send_keys(username)

                # 2. Tự động điền Password (nếu có)
                if password_xpath and password:
                    pass_elem = self.driver.find_element(By.XPATH, password_xpath)
                    pass_elem.clear()
                    pass_elem.send_keys(password)

                # 3. Lấy ảnh CAPTCHA từ phần tử web
                captcha_elem = self.driver.find_element(By.XPATH, captcha_xpath)
                self.driver.execute_script("arguments[0].scrollIntoView();", captcha_elem)
                time.sleep(0.5)

                image_bytes = self.lay_du_lieu_anh_captcha(captcha_elem)

                # 4. Giải mã ảnh CAPTCHA bằng AI Vision Smart Router
                answer = self.nhan_dien_captcha_bytes(image_bytes)
                print(f"[+] Kết quả nhận diện CAPTCHA: '{answer}'")

                if not answer:
                    print("[-] Không nhận diện được ký tự nào, thử lại...")
                    continue

                # 5. Điền mã CAPTCHA vào ô input
                captcha_input = self.driver.find_element(By.XPATH, input_xpath)
                captcha_input.clear()
                captcha_input.send_keys(answer)

                # 6. Nhấn nút Đăng nhập / Submit
                submit_button = self.driver.find_element(By.XPATH, submit_xpath)
                submit_button.click()
                time.sleep(2)

                # 7. Kiểm tra kết quả phản hồi của trang web
                is_logged_in = False

                # Kiểm tra giao diện Dashboard sau login
                try:
                    dashboard_elem = self.driver.find_element(By.ID, "dashboard")
                    if dashboard_elem.is_displayed():
                        is_logged_in = True
                except Exception:
                    pass

                # Kiểm tra thông báo kết quả trên trang
                try:
                    result_text = self.driver.find_element(By.ID, "result").text
                    print(f"[i] Phản hồi từ trang web: {result_text}")
                    if "thành công" in result_text.lower() or "correct" in result_text.lower():
                        is_logged_in = True
                except Exception:
                    pass

                if is_logged_in:
                    print("\n" + "=" * 55)
                    print("=> [THÀNH CÔNG] ĐÃ TỰ ĐỘNG GIẢI CAPTCHA VÀ ĐĂNG NHẬP!")
                    print("=" * 55)
                    time.sleep(4)  # Dừng màn hình 4 giây để người dùng quan sát
                    return True
                else:
                    print("=> Đăng nhập chưa thành công, chuẩn bị thử lại...")

            except Exception as e:
                print(f"[!] Lỗi thao tác: {e}")
                time.sleep(1)

        print("[X] Đã hết số lần thử tối đa.")
        return False


if __name__ == "__main__":
    crack = CaptchaCracker()
    try:
        crack.solve(
            url="http://localhost:8000",
            username_xpath='//*[@id="username"]',       # XPath ô Tên đăng nhập
            username="admin",                           # Tên tài khoản
            password_xpath='//*[@id="password"]',       # XPath ô Mật khẩu
            password="123456",                          # Mật khẩu
            captcha_xpath='//*[@id="captcha"]',         # XPath ảnh captcha
            input_xpath='//*[@id="captchaInput"]',      # XPath ô nhập mã captcha
            submit_xpath='//*[@id="submitBtn"]',        # XPath nút Đăng nhập
            max_retries=3
        )
    finally:
        crack.driver.quit()
