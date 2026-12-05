import argparse
import base64
import os
import sys
import time
import urllib.parse
import urllib.request
import warnings

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

warnings.filterwarnings("ignore")

THU_MUC_GOC = os.path.dirname(os.path.abspath(__file__))
if THU_MUC_GOC not in sys.path:
    sys.path.insert(0, THU_MUC_GOC)

import env_bootstrap
env_bootstrap.tu_dong_dung_venv(__file__)

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
except ImportError:
    print("[!] Chưa cài đặt thư viện 'selenium'. Hãy chạy: python main.py --install")
    sys.exit(1)

try:
    import ocr_utils
except ImportError as exc:
    print(f"[!] Thiếu thư viện xử lý ảnh ({exc}). Hãy chạy: python main.py --install")
    sys.exit(1)


def dam_bao_server_noi_bo(url: str):
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    port = parsed.port or 8000
    if host not in ("localhost", "127.0.0.1"):
        return None

    health_url = f"http://127.0.0.1:{port}/api/health"
    try:
        with urllib.request.urlopen(health_url, timeout=1.5) as resp:
            if resp.status == 200:
                return None
    except Exception:
        pass

    print(f"[*] Phát hiện máy chủ {url} chưa bật -> Tự động khởi động Backend Server ngầm tại cổng {port}...")
    thu_muc_goc = os.path.dirname(os.path.abspath(__file__))
    thu_muc_server = os.path.join(thu_muc_goc, "captcha_test")
    if thu_muc_server not in sys.path:
        sys.path.insert(0, thu_muc_server)

    import server as local_server
    httpd = local_server.khoi_dong_server_ngam(cong=port)
    time.sleep(0.4)
    return httpd


class CaptchaCracker:

    def __init__(self, headless: bool = False, engine: str = "auto"):
        self.engine = engine
        self.driver = self._khoi_tao_driver(headless=headless)

    @staticmethod
    def _khoi_tao_driver(headless: bool = False):
        chrome_options = webdriver.ChromeOptions()
        if headless:
            chrome_options.add_argument("--headless=new")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--log-level=3")
        return webdriver.Chrome(options=chrome_options)

    def lay_du_lieu_anh_captcha(self, captcha_elem):
        try:
            js_script = """
            var img = arguments[0];
            if (img.tagName && img.tagName.toLowerCase() === 'img' && img.complete && img.naturalWidth > 0) {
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
        return captcha_elem.screenshot_as_png

    def nhan_dien_captcha_bytes(self, image_bytes):
        try:
            ket_qua, _ = ocr_utils.giai_ma_captcha_toan_dien(
                image_bytes,
                psm_chinh=7,
                engine=self.engine
            )
            return ket_qua
        except Exception as e:
            print(f"[!] Lỗi khi xử lý OCR: {e}")
            return None

    def solve(self, url, captcha_xpath, input_xpath, submit_xpath,
              username_xpath=None, username=None,
              password_xpath=None, password=None,
              max_retries=3, observe_seconds=3.0):
        print(f"[*] Mở trang web kiểm thử: {url}")
        self.driver.get(url)
        wait = WebDriverWait(self.driver, 10)
        wait.until(EC.presence_of_element_located((By.XPATH, captcha_xpath)))

        for attempt in range(1, max_retries + 1):
            print(f"\n--- Lần thử {attempt}/{max_retries} ---")
            try:
                if username_xpath and username:
                    user_elem = wait.until(EC.element_to_be_clickable((By.XPATH, username_xpath)))
                    user_elem.clear()
                    user_elem.send_keys(username)

                if password_xpath and password:
                    pass_elem = wait.until(EC.element_to_be_clickable((By.XPATH, password_xpath)))
                    pass_elem.clear()
                    pass_elem.send_keys(password)

                captcha_elem = wait.until(EC.visibility_of_element_located((By.XPATH, captcha_xpath)))
                WebDriverWait(self.driver, 5).until(
                    lambda d: d.execute_script(
                        "return arguments[0].complete && (arguments[0].naturalWidth || 0) > 0;",
                        captcha_elem
                    )
                )

                image_bytes = self.lay_du_lieu_anh_captcha(captcha_elem)
                answer = self.nhan_dien_captcha_bytes(image_bytes)
                print(f"[+] Kết quả nhận diện OCR ({self.engine}): '{answer}'")

                if not answer:
                    print("[-] Không nhận diện được ký tự nào, đổi ảnh CAPTCHA và thử lại...")
                    self._thu_doi_anh_moi()
                    continue

                captcha_input = wait.until(EC.element_to_be_clickable((By.XPATH, input_xpath)))
                captcha_input.clear()
                captcha_input.send_keys(answer)

                submit_button = wait.until(EC.element_to_be_clickable((By.XPATH, submit_xpath)))
                submit_button.click()

                time.sleep(0.8)

                is_logged_in = False
                try:
                    dashboard_elem = self.driver.find_element(By.ID, "dashboard")
                    if dashboard_elem.is_displayed():
                        is_logged_in = True
                except Exception:
                    pass

                try:
                    result_text = self.driver.find_element(By.ID, "result").text.strip()
                    if result_text:
                        print(f"[i] Phản hồi từ trang web: {result_text}")
                    if "thành công" in result_text.lower() or "correct" in result_text.lower():
                        is_logged_in = True
                except Exception:
                    pass

                if is_logged_in:
                    print("\n" + "=" * 55)
                    print("=> [THÀNH CÔNG] ĐÃ KIỂM THỬ ĐĂNG NHẬP TỰ ĐỘNG THÀNH CÔNG!")
                    print("=" * 55)
                    if observe_seconds > 0:
                        time.sleep(observe_seconds)
                    return True

                print("=> Đăng nhập chưa thành công, làm mới CAPTCHA để thử lại...")
                self._thu_doi_anh_moi()

            except Exception as e:
                print(f"[!] Lỗi thao tác: {e}")
                time.sleep(0.5)

        print("[X] Đã hết số lần thử tối đa.")
        return False

    def _thu_doi_anh_moi(self):
        try:
            refresh_btn = self.driver.find_element(By.ID, "refreshBtn")
            refresh_btn.click()
            time.sleep(0.6)
        except Exception:
            pass


def main():
    parser = argparse.ArgumentParser(description="Chạy Selenium kiểm thử đăng nhập nội bộ với OCR")
    parser.add_argument("--url", default="http://localhost:8000", help="Địa chỉ trang kiểm thử nội bộ")
    parser.add_argument("--headless", action="store_true", help="Chạy Chrome ẩn (không hiện cửa sổ)")
    parser.add_argument("--retries", type=int, default=3, help="Số lần thử tối đa (mặc định: 3)")
    parser.add_argument("--engine", default="auto", choices=["auto", "deep", "tesseract"],
                        help="Chọn OCR Engine sử dụng (mặc định: auto)")
    args = parser.parse_args()

    bg_server = dam_bao_server_noi_bo(args.url)
    cracker = None
    try:
        cracker = CaptchaCracker(headless=args.headless, engine=args.engine)
        cracker.solve(
            url=args.url,
            username_xpath='//*[@id="username"]',
            username="admin",
            password_xpath='//*[@id="password"]',
            password="123456",
            captcha_xpath='//*[@id="captcha"]',
            input_xpath='//*[@id="captchaInput"]',
            submit_xpath='//*[@id="submitBtn"]',
            max_retries=args.retries,
            observe_seconds=0.5 if args.headless else 3.0
        )
    finally:
        if cracker is not None:
            cracker.driver.quit()
        if bg_server is not None:
            bg_server.shutdown()
            bg_server.server_close()


if __name__ == "__main__":
    main()
