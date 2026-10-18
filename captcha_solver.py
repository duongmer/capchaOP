import sys
import io
import os
import time
import warnings
import random

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import onnxruntime
import cv2
import numpy as np
import ddddocr
from PIL import Image

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service

# import pandas as pd
# from webdriver_manager.chrome import ChromeDriverManager

warnings.filterwarnings("ignore", category=DeprecationWarning)


class CaptchaCracker:
    def __init__(self):
        self.start_time = time.time()
        self.driver = self.__get_driver()

        # 1. Khởi tạo ddddocr
        self.ocr = ddddocr.DdddOcr(show_ad=False)
        # 2. Khóa bộ ký tự: chỉ chữ cái & số
        self.ocr.set_ranges("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")

    @staticmethod
    def __get_driver(incognito=False, port_rotate=False):
        chrome_options = webdriver.ChromeOptions()
        if incognito:
            chrome_options.add_argument("--incognito")

        driver = webdriver.Chrome(options=chrome_options)
        return driver

    def preprocess_image(self, image_bytes):
        """Dùng OpenCV tiền xử lý và lọc nhiễu ảnh"""
        try:
            nparr = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_GRAYSCALE)

            # 1. Nhị phân hóa (tách đen trắng)
            _, thresh = cv2.threshold(img, 180, 255, cv2.THRESH_BINARY)

            # 2. Khử chấm nhiễu li ti
            denoised = cv2.medianBlur(thresh, 3)

            _, buffer = cv2.imencode('.png', denoised)
            return buffer.tobytes()
        except Exception as e:
            print(f"Lỗi tiền xử lý OpenCV: {e}")
            return image_bytes

    def __ocr_image(self, image_bytes):
        """Nhận diện ký tự sau khi làm sạch ảnh"""
        try:
            cleaned_bytes = self.preprocess_image(image_bytes)
            text = self.ocr.classification(cleaned_bytes)
            return text.strip()
        except Exception as e:
            print(f"Lỗi OCR: {e}")
            return None

    def solve(self, url, captcha_xpath, input_xpath, submit_xpath,
              username_xpath=None, username=None,
              password_xpath=None, password=None,
              max_retries=3):
        """
        Tự động điền form đăng nhập, giải captcha và login vào hệ thống
        """
        self.driver.maximize_window()
        self.driver.get(url)
        time.sleep(2)

        for attempt in range(1, max_retries + 1):
            print(f"--- Lần thử {attempt}/{max_retries} ---")
            try:
                # 1. Tự động điền Username (nếu có cấu hình)
                if username_xpath and username:
                    user_elem = self.driver.find_element(By.XPATH, username_xpath)
                    user_elem.clear()
                    user_elem.send_keys(username)

                # 2. Tự động điền Password (nếu có cấu hình)
                if password_xpath and password:
                    pass_elem = self.driver.find_element(By.XPATH, password_xpath)
                    pass_elem.clear()
                    pass_elem.send_keys(password)

                # 3. Lấy ảnh Captcha và nhận diện
                captcha_elem = self.driver.find_element(By.XPATH, captcha_xpath)
                self.driver.execute_script("arguments[0].scrollIntoView();", captcha_elem)
                time.sleep(0.5)

                screenshot_bytes = captcha_elem.screenshot_as_png
                answer = self.__ocr_image(screenshot_bytes)
                print(f"Kết quả nhận diện Captcha: {answer}")

                if not answer:
                    print("Không nhận diện được ký tự, thử lại...")
                    continue

                # 4. Điền mã Captcha vào ô
                captcha_input = self.driver.find_element(By.XPATH, input_xpath)
                captcha_input.clear()
                captcha_input.send_keys(answer)

                # 5. Bấm nút Đăng nhập / Submit
                submit_button = self.driver.find_element(By.XPATH, submit_xpath)
                submit_button.click()
                time.sleep(2)

                # 6. Kiểm tra kết quả phản hồi của trang web
                # Kiểm tra xem có hiển thị Dashboard hay thông báo thành công không
                is_logged_in = False
                try:
                    dashboard_elem = self.driver.find_element(By.ID, "dashboard")
                    if dashboard_elem.is_displayed():
                        is_logged_in = True
                except Exception:
                    pass

                try:
                    result_text = self.driver.find_element(By.ID, "result").text
                    print(f"Phản hồi từ trang web: {result_text}")
                    if "thành công" in result_text.lower() or "correct" in result_text.lower():
                        is_logged_in = True
                except Exception:
                    pass

                if is_logged_in:
                    print("=> [THÀNH CÔNG] Đã tự động đăng nhập vào hệ thống!")
                    time.sleep(5)  # Giữ màn hình 5s cho người dùng quan sát
                    break
                else:
                    print("=> Đăng nhập chưa thành công, chuẩn bị thử lại...")

            except Exception as e:
                print(f"Lỗi thao tác: {e}")
                time.sleep(1)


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
