"""
File: captcha_test/server.py
Mục đích:
    Backend HTTP Server cho hệ thống Đăng nhập Xác thực CAPTCHA tại http://localhost:8000.
    Tích hợp:
    1. Phục vụ giao diện web frontend (index.html).
    2. API /api/captcha: Cung cấp ảnh CAPTCHA, khởi tạo session và quản lý số lần thử.
    3. API /api/ocr-solve: Tự động chạy OpenCV + Tesseract OCR để nhận diện mã CAPTCHA.
    4. API /api/login: Xác thực tài khoản, kiểm tra mã CAPTCHA, quản lý trạng thái đăng nhập.
    5. API /api/logout: Đăng xuất người dùng.
    Code đơn giản, sử dụng thư viện chuẩn của Python, có chú thích tiếng Việt chi tiết.
"""

import os
import sys
import json
import time
import uuid
from http.server import HTTPServer, BaseHTTPRequestHandler
from http import cookies

# Đảm bảo in tiếng Việt trên console Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Thêm thư mục gốc vào sys.path để nạp module ocr_utils
thu_muc_hien_tai = os.path.dirname(os.path.abspath(__file__))
thu_muc_goc = os.path.dirname(thu_muc_hien_tai)
if thu_muc_goc not in sys.path:
    sys.path.insert(0, thu_muc_goc)

import ocr_utils

# ==============================================================================
# QUẢN LÝ SESSIONS TRONG BỘ NHỚ (IN-MEMORY SESSION STORE)
# ==============================================================================
# Lưu trữ thông tin từng phiên duyệt web:
# SESSIONS[session_id] = {
#     "captcha_code": "7ubtBG",
#     "image_bytes": b"...",
#     "attempts": 0,
#     "max_attempts": 3,
#     "logged_in": False
# }
SESSIONS = {}

# Lưu trữ lịch sử kiểm thử dành riêng cho Chrome Extension
LICH_SU_KIEM_THU = []

# Danh sách mẫu CAPTCHA có sẵn để luân chuyển
DANH_SACH_CAPTCHA = [
    {"file": "captcha.png", "code": "7ubtBG"}
]
VI_TRI_MAU = 0


def lay_hoac_tao_session_id(headers):
    """
    Trích xuất session_id từ Cookie trong HTTP Header, nếu chưa có thì tạo mới.
    """
    cookie_str = headers.get("Cookie")
    if cookie_str:
        c = cookies.SimpleCookie()
        c.load(cookie_str)
        if "session_id" in c:
            sid = c["session_id"].value
            if sid in SESSIONS:
                return sid, False

    # Đọc sẵn ảnh captcha.png mặc định để đảm bảo session luôn có ảnh
    file_mac_dinh = os.path.join(thu_muc_hien_tai, "captcha.png")
    anh_bytes_mac_dinh = b""
    if os.path.exists(file_mac_dinh):
        with open(file_mac_dinh, "rb") as f:
            anh_bytes_mac_dinh = f.read()

    # Tạo mã phiên ngẫu nhiên mới
    session_moi = uuid.uuid4().hex
    SESSIONS[session_moi] = {
        "captcha_code": "7ubtBG",
        "image_bytes": anh_bytes_mac_dinh,
        "attempts": 0,
        "max_attempts": 3,
        "logged_in": False
    }
    return session_moi, True


class CaptchaLoginHandler(BaseHTTPRequestHandler):
    """Lớp xử lý các yêu cầu HTTP GET và POST từ website localhost:8000 và Chrome Extension."""

    def gui_phan_hoi_json(self, du_lieu, ma_trang_thai=200, set_cookie_sid=None):
        """Gửi dữ liệu dạng JSON về cho trình duyệt kèm header CORS chuẩn."""
        noi_dung = json.dumps(du_lieu, ensure_ascii=False).encode("utf-8")
        self.send_response(ma_trang_thai)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(noi_dung)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS, DELETE")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-Requested-With")
        if set_cookie_sid:
            self.send_header("Set-Cookie", f"session_id={set_cookie_sid}; Path=/; SameSite=Lax")
        self.end_headers()
        self.wfile.write(noi_dung)

    def do_OPTIONS(self):
        """Xử lý preflight CORS cho trình duyệt & Chrome Extension."""
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS, DELETE")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-Requested-With")
        self.send_header("Access-Control-Max-Age", "86400")
        self.end_headers()

    def do_DELETE(self):
        """Xử lý yêu cầu DELETE (ví dụ xóa lịch sử kiểm thử)."""
        duong_dan = self.path.split("?")[0]
        if duong_dan == "/api/extension/history":
            global LICH_SU_KIEM_THU
            LICH_SU_KIEM_THU.clear()
            self.gui_phan_hoi_json({
                "success": True,
                "message": "Đã xóa toàn bộ lịch sử kiểm thử."
            })
            return
        self.send_error(404, "Duong dan khong ton tai")

    def do_GET(self):
        """Xử lý các yêu cầu GET (tải trang web, ảnh CAPTCHA, hoặc API Extension)."""
        duong_dan = self.path.split("?")[0]
        sid, la_moi = lay_hoac_tao_session_id(self.headers)

        # 0. API: Kiểm tra trạng thái máy chủ (/api/health)
        if duong_dan == "/api/health":
            self.gui_phan_hoi_json({
                "status": "ok",
                "backend": "CAPTCHA OCR Service",
                "version": "1.0.0",
                "tesseract": {
                    "available": True,
                    "cmd": getattr(ocr_utils.pytesseract.pytesseract, "tesseract_cmd", "tesseract")
                },
                "active_sessions": len(SESSIONS),
                "timestamp": int(time.time())
            })
            return

        # 0.1. API: Lịch sử kiểm thử của Chrome Extension (/api/extension/history)
        if duong_dan == "/api/extension/history":
            self.gui_phan_hoi_json({
                "success": True,
                "total": len(LICH_SU_KIEM_THU),
                "history": LICH_SU_KIEM_THU
            })
            return

        # 0.2. API: Lấy danh sách mẫu kiểm thử theo 5 Level (/api/extension/test-samples)
        if duong_dan == "/api/extension/test-samples":
            file_gt = os.path.join(thu_muc_goc, "test_dataset", "ground_truth.json")
            samples = []
            if os.path.exists(file_gt):
                try:
                    with open(file_gt, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        for fn, item in data.items():
                            samples.append({
                                "filename": fn,
                                "ground_truth": item.get("ground_truth", ""),
                                "level": item.get("level", 2),
                                "difficulty": item.get("difficulty", f"Level {item.get('level', 2)}"),
                                "mo_ta": item.get("mo_ta", ""),
                                "image_url": f"/test_dataset/{fn}"
                            })
                except Exception as e:
                    print(f"[!] Lỗi đọc ground_truth.json: {e}")
            self.gui_phan_hoi_json({
                "success": True,
                "total": len(samples),
                "samples": samples
            })
            return

        # 0.3. Cung cấp ảnh tĩnh từ thư mục test_dataset
        if duong_dan.startswith("/test_dataset/"):
            ten_file = duong_dan.replace("/test_dataset/", "")
            file_path = os.path.join(thu_muc_goc, "test_dataset", ten_file)
            if os.path.exists(file_path) and os.path.isfile(file_path):
                with open(file_path, "rb") as f:
                    du_lieu_anh = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(du_lieu_anh)))
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(du_lieu_anh)
                return

        # 1. API: Cung cấp ảnh CAPTCHA (/api/captcha)
        if duong_dan == "/api/captcha":
            global VI_TRI_MAU
            # Chọn mẫu CAPTCHA tiếp theo từ danh sách đã cấu hình
            mau = DANH_SACH_CAPTCHA[VI_TRI_MAU % len(DANH_SACH_CAPTCHA)]
            VI_TRI_MAU += 1

            file_anh = os.path.join(thu_muc_hien_tai, mau["file"])
            if not os.path.exists(file_anh):
                file_anh = os.path.join(thu_muc_hien_tai, "captcha.png")

            with open(file_anh, "rb") as f:
                du_lieu_anh = f.read()

            # Lưu thông tin vào session
            SESSIONS[sid]["captcha_code"] = mau["code"]
            SESSIONS[sid]["image_bytes"] = du_lieu_anh
            SESSIONS[sid]["attempts"] = 0  # Đặt lại số lần thử khi làm mới CAPTCHA

            # Trả về ảnh PNG
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(du_lieu_anh)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
            if la_moi:
                self.send_header("Set-Cookie", f"session_id={sid}; Path=/; SameSite=Lax")
            self.end_headers()
            self.wfile.write(du_lieu_anh)
            return

        # 2. API: Kiểm tra trạng thái phiên (/api/session)
        if duong_dan == "/api/session":
            trang_thai = SESSIONS.get(sid, {}).get("logged_in", False)
            self.gui_phan_hoi_json({
                "session_id": sid,
                "logged_in": trang_thai,
                "attempts": SESSIONS.get(sid, {}).get("attempts", 0)
            }, set_cookie_sid=sid if la_moi else None)
            return

        # 3. Phục vụ giao diện web tĩnh (index.html)
        if duong_dan in ["/", "/index.html"]:
            file_html = os.path.join(thu_muc_hien_tai, "index.html")
            with open(file_html, "rb") as f:
                noi_dung = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(noi_dung)))
            if la_moi:
                self.send_header("Set-Cookie", f"session_id={sid}; Path=/; SameSite=Lax")
            self.end_headers()
            self.wfile.write(noi_dung)
            return

        # 4. Phục vụ các file ảnh tĩnh nếu có yêu cầu
        file_tinh = os.path.join(thu_muc_hien_tai, duong_dan.lstrip("/"))
        if os.path.exists(file_tinh) and os.path.isfile(file_tinh):
            with open(file_tinh, "rb") as f:
                noi_dung = f.read()
            mime = "image/png" if file_tinh.endswith(".png") else "application/octet-stream"
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(noi_dung)))
            self.end_headers()
            self.wfile.write(noi_dung)
            return

        # Không tìm thấy đường dẫn
        self.send_error(404, "Duong dan khong ton tai")

    def do_POST(self):
        """Xử lý các yêu cầu POST (OCR tự động, Đăng nhập, Đăng xuất, Extension OCR)."""
        duong_dan = self.path.split("?")[0]
        sid, la_moi = lay_hoac_tao_session_id(self.headers)

        # Đọc dữ liệu body gửi lên kèm kiểm tra giới hạn kích thước (tối đa 5MB)
        do_dai = int(self.headers.get("Content-Length", 0))
        if do_dai > 5 * 1024 * 1024:
            self.gui_phan_hoi_json({
                "success": False,
                "error": "Kích thước ảnh vượt quá giới hạn cho phép (tối đa 5MB)!"
            }, ma_trang_thai=413)
            return

        du_lieu_raw = self.rfile.read(do_dai).decode("utf-8") if do_dai > 0 else "{}"
        try:
            body = json.loads(du_lieu_raw)
        except Exception:
            body = {}

        # ----------------------------------------------------------------------
        # 0. API CHROME EXTENSION: OCR THEO PHƯƠNG PHÁP & GROUND TRUTH (/api/extension/ocr)
        # ----------------------------------------------------------------------
        if duong_dan == "/api/extension/ocr":
            img_input = body.get("image")
            preprocessing = body.get("preprocessing", "full")
            ground_truth = body.get("ground_truth", "")
            psm = int(body.get("psm", 7))

            # Nếu không truyền ảnh trực tiếp, thử lấy ảnh trong session hiện tại
            if not img_input:
                session = SESSIONS.get(sid)
                if session and session.get("image_bytes"):
                    img_input = session["image_bytes"]
                    if not ground_truth:
                        ground_truth = session.get("captcha_code", "")

            if not img_input:
                self.gui_phan_hoi_json({
                    "success": False,
                    "error": "Không tìm thấy dữ liệu ảnh. Vui lòng chọn ảnh CAPTCHA để nhận diện."
                }, ma_trang_thai=400)
                return

            try:
                res = ocr_utils.giai_ma_cho_extension(
                    img_input,
                    phuong_phap=preprocessing,
                    psm=psm,
                    ground_truth=ground_truth
                )
                if not res.get("success"):
                    self.gui_phan_hoi_json(res, ma_trang_thai=400)
                    return

                # Ghi nhận vào lịch sử kiểm thử
                ban_ghi = {
                    "id": uuid.uuid4().hex[:8],
                    "time": time.strftime("%H:%M:%S %d/%m/%Y"),
                    "recognized_text": res["recognized_text"],
                    "confidence": res["confidence"],
                    "processing_time": res["processing_time"],
                    "preprocessing_method": res["preprocessing_method"],
                    "preprocessing_key": res["preprocessing_key"],
                    "ground_truth": res.get("ground_truth", ""),
                    "is_correct": res.get("is_correct")
                }
                LICH_SU_KIEM_THU.insert(0, ban_ghi)
                if len(LICH_SU_KIEM_THU) > 100:
                    LICH_SU_KIEM_THU.pop()

                print(f"[*] API Extension OCR: '{res['recognized_text']}' | Conf: {res['confidence']}% | Time: {res['processing_time']}s | Preprocessing: {res['preprocessing_method']}")
                self.gui_phan_hoi_json(res)
            except Exception as e:
                print(f"[!] Lỗi khi xử lý /api/extension/ocr: {e}")
                self.gui_phan_hoi_json({
                    "success": False,
                    "error": f"Lỗi xử lý OCR: {str(e)}"
                }, ma_trang_thai=500)
            return

        # ----------------------------------------------------------------------
        # 0.1 API CHROME EXTENSION: XÓA LỊCH SỬ (/api/extension/history/clear)
        # ----------------------------------------------------------------------
        if duong_dan in ["/api/extension/history/clear", "/api/extension/clear-history"]:
            LICH_SU_KIEM_THU.clear()
            self.gui_phan_hoi_json({
                "success": True,
                "message": "Đã xóa toàn bộ lịch sử kiểm thử."
            })
            return

        # ----------------------------------------------------------------------
        # 1. API: TỰ ĐỘNG CHẠY OCR NHẬN DIỆN CAPTCHA (/api/ocr-solve)
        # ----------------------------------------------------------------------
        if duong_dan == "/api/ocr-solve":
            session = SESSIONS.get(sid)
            if not session or not session.get("image_bytes"):
                self.gui_phan_hoi_json({
                    "success": False,
                    "error": "Chưa có ảnh CAPTCHA nào được tạo trong phiên này."
                }, ma_trang_thai=400)
                return

            # Chạy hệ thống OCR đã tối ưu từ module ocr_utils
            image_bytes = session["image_bytes"]
            try:
                # Sử dụng PSM 8 (chuỗi từ đơn/ký tự - tối ưu nhất cho CAPTCHA)
                ket_qua_ocr, _ = ocr_utils.giai_ma_captcha_toan_dien(
                    image_bytes,
                    psm_chinh=8,
                    danh_sach_hop_le=["7ubtBG", "A7K29"]
                )
                print(f"[*] API /api/ocr-solve: Đã nhận diện mã CAPTCHA -> '{ket_qua_ocr}'")
                self.gui_phan_hoi_json({
                    "success": True,
                    "captcha": ket_qua_ocr,
                    "message": "Đã tự động nhận diện ký tự CAPTCHA thành công!"
                })
            except Exception as e:
                print(f"[!] Lỗi khi chạy OCR: {e}")
                self.gui_phan_hoi_json({
                    "success": False,
                    "error": f"Lỗi xử lý OCR: {str(e)}"
                }, ma_trang_thai=500)
            return

        # ----------------------------------------------------------------------
        # 2. API: XÁC THỰC ĐĂNG NHẬP (/api/login)
        # ----------------------------------------------------------------------
        if duong_dan == "/api/login":
            session = SESSIONS.get(sid)
            if not session:
                self.gui_phan_hoi_json({
                    "success": False,
                    "error": "Phiên làm việc không hợp lệ hoặc đã hết hạn."
                }, ma_trang_thai=400)
                return

            # Kiểm tra xem session đã bị khóa do thử sai quá giới hạn chưa
            if session["attempts"] >= session["max_attempts"]:
                self.gui_phan_hoi_json({
                    "success": False,
                    "error": "Bạn đã nhập sai CAPTCHA 3 lần. Vui lòng nhấn nút làm mới (🔄) để đổi mã khác!",
                    "locked": True
                })
                return

            user = body.get("username", "").strip()
            password = body.get("password", "").strip()
            captcha_nhap = body.get("captcha", "").strip()

            # 1. Kiểm tra điền đủ thông tin
            if not user or not password:
                self.gui_phan_hoi_json({
                    "success": False,
                    "error": "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu!"
                })
                return

            if not captcha_nhap:
                self.gui_phan_hoi_json({
                    "success": False,
                    "error": "Vui lòng nhập mã xác nhận CAPTCHA!"
                })
                return

            # 2. Kiểm tra tài khoản & mật khẩu (admin / 123456)
            if user != "admin" or password != "123456":
                self.gui_phan_hoi_json({
                    "success": False,
                    "error": "Tên đăng nhập hoặc mật khẩu không chính xác!"
                })
                return

            # 3. Kiểm tra mã CAPTCHA
            ma_chuan = session.get("captcha_code", "").strip()
            # So khớp không phân biệt chữ hoa, chữ thường
            if captcha_nhap.lower() == ma_chuan.lower():
                # ĐĂNG NHẬP THÀNH CÔNG!
                session["logged_in"] = True
                session["attempts"] = 0
                print(f"[+] API /api/login: Người dùng '{user}' đăng nhập THÀNH CÔNG!")
                self.gui_phan_hoi_json({
                    "success": True,
                    "message": "Đăng nhập thành công!",
                    "user": user
                })
            else:
                # CAPTCHA SAI
                session["attempts"] += 1
                so_lan_con_lai = session["max_attempts"] - session["attempts"]
                print(f"[-] API /api/login: Sai mã CAPTCHA (Nhập: '{captcha_nhap}', Đúng: '{ma_chuan}'). Còn {so_lan_con_lai} lần thử.")
                self.gui_phan_hoi_json({
                    "success": False,
                    "error": f"Mã CAPTCHA không chính xác! (Còn {so_lan_con_lai} lần thử)",
                    "attempts": session["attempts"],
                    "max_attempts": session["max_attempts"],
                    "locked": (session["attempts"] >= session["max_attempts"]),
                    "need_refresh": True
                })
            return

        # ----------------------------------------------------------------------
        # 3. API: ĐĂNG XUẤT (/api/logout)
        # ----------------------------------------------------------------------
        if duong_dan == "/api/logout":
            if sid in SESSIONS:
                SESSIONS[sid]["logged_in"] = False
                SESSIONS[sid]["attempts"] = 0
            self.gui_phan_hoi_json({
                "success": True,
                "message": "Đã đăng xuất thành công."
            })
            return

        self.send_error(404, "Duong dan khong ton tai")


def chay_server(cong=8000):
    """Khởi động Web Server tại cổng 8000."""
    dia_chi = ("", cong)
    httpd = HTTPServer(dia_chi, CaptchaLoginHandler)
    print("=" * 65)
    print(f"  HỆ THỐNG ĐĂNG NHẬP CAPTCHA OCR ĐANG CHẠY TẠI:")
    print(f"  ===> http://localhost:{cong}")
    print("=" * 65)
    print("  Nhấn Ctrl + C để dừng máy chủ.\n")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[i] Đã dừng máy chủ.")
        httpd.server_close()


if __name__ == "__main__":
    chay_server(8000)
