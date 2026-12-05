import argparse
import importlib.util
import os
import shutil
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

THU_MUC_GOC = os.path.dirname(os.path.abspath(__file__))
if THU_MUC_GOC not in sys.path:
    sys.path.insert(0, THU_MUC_GOC)

import env_bootstrap
env_bootstrap.tu_dong_dung_venv(__file__, luon_uu_tien_venv=True)


def _da_cai_goi(ten_module: str) -> bool:
    return importlib.util.find_spec(ten_module) is not None


def _tim_tesseract() -> str:
    env_cmd = os.environ.get("TESSERACT_CMD", "").strip()
    if env_cmd and os.path.exists(env_cmd):
        return env_cmd
    which_cmd = shutil.which("tesseract")
    if which_cmd:
        return which_cmd
    for p in (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
        os.path.expandvars(r"%LOCALAPPDATA%\Tesseract-OCR\tesseract.exe"),
        r"C:\Tesseract-OCR\tesseract.exe",
        r"D:\Tesseract-OCR\tesseract.exe",
        r"E:\Tesseract-OCR\tesseract.exe",
    ):
        if p and os.path.exists(p):
            return p
    return ""


def kiem_tra_moi_truong(in_chi_tiet: bool = True):
    goi_cot_loi = {
        "cv2": "opencv-python",
        "numpy": "numpy",
        "PIL": "Pillow",
        "pytesseract": "pytesseract",
    }
    thieu_cot_loi = [ten_pip for mod, ten_pip in goi_cot_loi.items() if not _da_cai_goi(mod)]
    co_selenium = _da_cai_goi("selenium")
    co_torch = _da_cai_goi("torch")
    duong_dan_tess = _tim_tesseract()
    duong_dan_weights = os.path.join(THU_MUC_GOC, "models", "captchanet_best.pt")
    co_weights = os.path.exists(duong_dan_weights)

    if in_chi_tiet:
        print("=" * 68)
        print("  TRẠNG THÁI MÔI TRƯỜNG HỆ THỐNG CAPTCHA OCR")
        print("=" * 68)
        print(f"  - Python hiện tại   : {sys.version.split()[0]} ({sys.executable})")
        if not thieu_cot_loi:
            print("  - Thư viện cốt lõi  : [SẴN SÀNG] (OpenCV, NumPy, Pillow, Pytesseract)")
        else:
            print(f"  - Thư viện cốt lõi  : [CHƯA ĐỦ] Thiếu: {', '.join(thieu_cot_loi)}")

        if duong_dan_tess:
            print(f"  - Tesseract-OCR     : [SẴN SÀNG] ({duong_dan_tess})")
        else:
            print("  - Tesseract-OCR     : [CHƯA TÌM THẤY] (Cài tại https://github.com/UB-Mannheim/tesseract/wiki)")

        if co_torch and co_weights:
            print("  - Deep CaptchaNet   : [SẴN SÀNG] (PyTorch + models/captchanet_best.pt)")
        elif co_weights:
            print("  - Deep CaptchaNet   : [CHƯA CÀI PYTORCH] (Chọn [5] để cài đặt)")
        else:
            print("  - Deep CaptchaNet   : [CHƯA CÓ TRỌNG SỐ]")

        print(f"  - Selenium Browser  : {'[SẴN SÀNG]' if co_selenium else '[CHƯA CÀI]'}")
        print("=" * 68)

    return {
        "san_sang_chay": (len(thieu_cot_loi) == 0 and (bool(duong_dan_tess) or (co_torch and co_weights))),
        "thieu_cot_loi": thieu_cot_loi,
        "duong_dan_tess": duong_dan_tess,
        "co_torch": co_torch,
        "co_selenium": co_selenium,
    }


def cai_dat_thu_vien():
    print("\n[*] Đang cài đặt các thư viện cơ bản (OpenCV, NumPy, Pillow, Pytesseract, Selenium)...")
    r1 = subprocess.run([
        sys.executable, "-m", "pip", "install",
        "opencv-python>=4.8.0", "numpy>=1.24.0", "Pillow>=10.0.0",
        "pytesseract>=0.3.10", "selenium>=4.10.0",
    ])
    print("\n[*] Đang cài đặt PyTorch CPU cho mô hình Deep CaptchaNet...")
    r2 = subprocess.run([
        sys.executable, "-m", "pip", "install", "torch",
        "--index-url", "https://download.pytorch.org/whl/cpu",
    ])
    ok = (r1.returncode == 0 and r2.returncode == 0)
    if ok:
        print("\n[+] Cài đặt toàn bộ thư viện hoàn tất thành công!")
    else:
        print("\n[!] Cài đặt chưa hoàn tất. Vui lòng kiểm tra kết nối mạng.")
    return ok


def _dam_bao_thu_vien_truoc_khi_chay() -> bool:
    tt = kiem_tra_moi_truong(in_chi_tiet=False)
    if not tt["thieu_cot_loi"]:
        return True
    print(f"\n[!] Máy chưa cài các thư viện cốt lõi: {', '.join(tt['thieu_cot_loi'])}")
    chon = input("Bạn có muốn cài tự động ngay bây giờ không? (Y/n): ").strip().lower()
    if chon in ("", "y", "yes", "c", "co"):
        return cai_dat_thu_vien()
    return False


def khoi_dong_web_server(cong: int = 8000, mo_trinh_duyet: bool = True):
    if not _dam_bao_thu_vien_truoc_khi_chay():
        return
    thu_muc_server = os.path.join(THU_MUC_GOC, "captcha_test")
    if thu_muc_server not in sys.path:
        sys.path.insert(0, thu_muc_server)
    import server as web_server
    web_server.chay_server(cong=cong, mo_trinh_duyet=mo_trinh_duyet)


def chay_benchmark(engine: str = "auto"):
    if not _dam_bao_thu_vien_truoc_khi_chay():
        return
    import danh_gia_ocr
    danh_gia_ocr.chay_danh_gia(engine=engine)


def nhan_dien_mot_anh(duong_dan_anh: str = "", engine: str = "auto"):
    if not _dam_bao_thu_vien_truoc_khi_chay():
        return
    import cv2
    import numpy as np
    import ocr_utils

    if not duong_dan_anh:
        mac_dinh = os.path.join(THU_MUC_GOC, "captcha_test", "captcha.png")
        nhap = input(f"Nhập đường dẫn ảnh (Enter để dùng mẫu '{mac_dinh}'): ").strip().strip('"')
        duong_dan_anh = nhap or mac_dinh

    if not os.path.isabs(duong_dan_anh):
        duong_dan_anh = os.path.join(THU_MUC_GOC, duong_dan_anh)

    if not os.path.exists(duong_dan_anh):
        print(f"[!] Không tìm thấy tệp ảnh: {duong_dan_anh}")
        return

    ket_qua, cac_buoc = ocr_utils.giai_ma_captcha_toan_dien(duong_dan_anh, engine=engine)
    chi_tiet = ocr_utils.giai_ma_cho_extension(duong_dan_anh, phuong_phap="clean", engine=engine)

    print("\n" + "=" * 60)
    print(f"  Tệp ảnh        : {duong_dan_anh}")
    print(f"  Kết quả OCR    : {ket_qua or '(Không nhận diện được)'}")
    print(f"  Độ tin cậy     : {chi_tiet.get('confidence', 0.0)}%")
    print(f"  Engine sử dụng : {chi_tiet.get('engine_used', engine)}")
    print(f"  Thời gian xử lý: {round(chi_tiet.get('processing_time', 0.0) * 1000, 1)} ms")

    if cac_buoc:
        ds_khung = []
        nhan_buoc = [
            ("anh_goc", "1. Anh goc"),
            ("anh_grayscale", "2. Grayscale"),
            ("anh_khu_nhieu", "3. Bilateral"),
            ("anh_threshold", "4. Binary Clean"),
            ("anh_ocr", f"5. OCR: {ket_qua or '?'}"),
        ]
        cao_chuan = 90
        for khoa, tieu_de in nhan_buoc:
            img = cac_buoc.get(khoa)
            if img is None:
                continue
            if len(img.shape) == 2:
                img_bgr = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
            else:
                img_bgr = img.copy()
            h, w = img_bgr.shape[:2]
            w_moi = max(140, int(round(w * (cao_chuan / float(max(1, h))))))
            resized = cv2.resize(img_bgr, (w_moi, cao_chuan), interpolation=cv2.INTER_CUBIC)
            khung = np.full((cao_chuan + 34, w_moi + 16, 3), 248, dtype=np.uint8)
            cv2.putText(khung, tieu_de, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (30, 41, 59), 1, cv2.LINE_AA)
            khung[28:28 + cao_chuan, 8:8 + w_moi] = resized
            cv2.rectangle(khung, (7, 27), (8 + w_moi, 28 + cao_chuan), (200, 205, 215), 1)
            ds_khung.append(khung)

        if ds_khung:
            anh_tong_hop = np.hstack(ds_khung)
            file_xuat = os.path.join(THU_MUC_GOC, "ket_qua_truc_quan.png")
            if ocr_utils.luu_anh(file_xuat, anh_tong_hop):
                print(f"  Ảnh trực quan  : Đã lưu tại {file_xuat}")
    print("=" * 60)


def chay_selenium():
    if not _dam_bao_thu_vien_truoc_khi_chay():
        return
    if not _da_cai_goi("selenium"):
        print("[!] Chưa cài đặt 'selenium'. Đang tiến hành cài đặt...")
        if not cai_dat_thu_vien():
            return
    subprocess.run([sys.executable, os.path.join(THU_MUC_GOC, "captcha_solver.py")])


def chay_huan_luyen(epochs: int = 35):
    if not _dam_bao_thu_vien_truoc_khi_chay():
        return
    if not _da_cai_goi("torch"):
        print("\n[!] Chức năng huấn luyện cần PyTorch ('torch').")
        chon = input("Bạn có muốn cài đặt PyTorch CPU (~130MB) ngay bây giờ không? (Y/n): ").strip().lower()
        if chon in ("", "y", "yes", "c", "co"):
            cmd = [sys.executable, "-m", "pip", "install", "torch", "--index-url", "https://download.pytorch.org/whl/cpu"]
            if subprocess.run(cmd).returncode != 0:
                print("[!] Không thể cài đặt PyTorch.")
                return
        else:
            return
    subprocess.run([sys.executable, "-u", os.path.join(THU_MUC_GOC, "train_captchanet.py"), "--epochs", str(epochs)])


def menu_tuong_tac():
    kiem_tra_moi_truong(in_chi_tiet=True)
    while True:
        print("\n================ MENU ĐIỀU KHIỂN DỰ ÁN CAPTCHA OCR ================")
        print("  [1] Khởi động Web Server & Mở trình duyệt (http://localhost:8000)")
        print("  [2] Đánh giá độ chính xác OCR trên bộ dữ liệu mẫu (61 ảnh)")
        print("  [3] Nhận diện thử 1 ảnh CAPTCHA & xuất ảnh trực quan 5 bước")
        print("  [4] Chạy tự động hóa kiểm thử đăng nhập bằng Selenium")
        print("  [5] Cài đặt / Cập nhật thư viện Python tự động")
        print("  [6] Kiểm tra lại trạng thái môi trường & OCR Engines")
        print("  [7] Huấn luyện & tăng cường dữ liệu mô hình Deep CaptchaNet")
        print("  [0] Thoát")
        print("===================================================================")

        try:
            lua_chon = input("Nhập lựa chọn của bạn (0-7): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nĐã thoát chương trình.")
            break

        if lua_chon == "1":
            khoi_dong_web_server(cong=8000, mo_trinh_duyet=True)
        elif lua_chon == "2":
            chay_benchmark(engine="auto")
        elif lua_chon == "3":
            nhan_dien_mot_anh()
        elif lua_chon == "4":
            chay_selenium()
        elif lua_chon == "5":
            cai_dat_thu_vien()
        elif lua_chon == "6":
            kiem_tra_moi_truong(in_chi_tiet=True)
        elif lua_chon == "7":
            so_ep = input("  Nhập số epoch huấn luyện (Enter để dùng mặc định 35): ").strip()
            chay_huan_luyen(epochs=int(so_ep) if so_ep.isdigit() and int(so_ep) > 0 else 35)
        elif lua_chon == "0":
            print("Tạm biệt!")
            break
        else:
            print("[!] Lựa chọn không hợp lệ, vui lòng nhập số từ 0 đến 7.")


def main():
    parser = argparse.ArgumentParser(description="Trình khởi chạy trung tâm Hệ thống CAPTCHA OCR")
    parser.add_argument("--check", action="store_true", help="Kiểm tra trạng thái môi trường và thoát")
    parser.add_argument("--install", action="store_true", help="Cài đặt tự động toàn bộ thư viện cần thiết")
    parser.add_argument("--server", action="store_true", help="Khởi động ngay Web Server tại localhost:8000")
    parser.add_argument("--port", type=int, default=8000, help="Cổng chạy Web Server (mặc định: 8000)")
    parser.add_argument("--no-browser", action="store_true", help="Không tự mở trình duyệt khi bật server")
    parser.add_argument("--benchmark", action="store_true", help="Chạy đánh giá độ chính xác trên tập test")
    parser.add_argument("--image", type=str, default="", help="Đường dẫn ảnh cần nhận diện nhanh")
    parser.add_argument("--selenium", action="store_true", help="Chạy kiểm thử tự động hóa bằng Selenium")
    parser.add_argument("--train", action="store_true", help="Huấn luyện và tăng cường dữ liệu mô hình CaptchaNet")
    parser.add_argument("--epochs", type=int, default=35, help="Số vòng lặp huấn luyện khi dùng --train")
    parser.add_argument("--engine", default="auto", choices=["auto", "deep", "tesseract"],
                        help="Chọn OCR Engine (mặc định: auto)")
    args = parser.parse_args()

    if args.check:
        kiem_tra_moi_truong(in_chi_tiet=True)
    elif args.install:
        cai_dat_thu_vien()
    elif args.server:
        khoi_dong_web_server(cong=args.port, mo_trinh_duyet=not args.no_browser)
    elif args.benchmark:
        chay_benchmark(engine=args.engine)
    elif args.image:
        nhan_dien_mot_anh(duong_dan_anh=args.image, engine=args.engine)
    elif args.selenium:
        chay_selenium()
    elif args.train:
        chay_huan_luyen(epochs=args.epochs)
    else:
        menu_tuong_tac()


if __name__ == "__main__":
    main()
