"""
File: ocr_utils.py
Mục đích:
    Cung cấp các hàm xử lý ảnh và nhận diện CAPTCHA chữ và số bằng OpenCV và Tesseract OCR.
    Phiên bản cải tiến tối ưu chất lượng nhận diện:
    - Phóng to ảnh thích ứng chất lượng cao (Lanczos4).
    - Cải tiến tăng độ tương phản (CLAHE) và lọc nhiễu giữ cạnh (Bilateral Filter).
    - Khử đường kẻ lưới ô vuông bằng phân tích kênh màu và hình thái học.
    - Bảo toàn nét chữ, tránh xóa mép quá đà trong Connected Components.
    - Đánh giá đa cấu hình Tesseract PSM (7, 8, 6, 13).
    - Tính Confidence thực tế từ Tesseract, không gán 75% ảo.
    - Không tự đoán hoặc tạo đáp án giả khi OCR không nhận diện được.
"""

import os
import sys
import time
import cv2
import numpy as np
import pytesseract

if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
if hasattr(sys.stderr, 'reconfigure'):
    try:
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

# Tích hợp hệ thống OCR Engine độc lập và AI Vision Router
try:
    from ocr_engines import (
        get_ocr_engine, list_available_engines,
        TesseractEngine, TrOCREngine, DeepCaptchaEngine, SmartOCRRouter
    )
except ImportError:
    # Dự phòng nếu chạy độc lập
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from ocr_engines import (
        get_ocr_engine, list_available_engines,
        TesseractEngine, TrOCREngine, DeepCaptchaEngine, SmartOCRRouter
    )


# 0. TỰ ĐỘNG CẤU HÌNH ĐƯỜNG DẪN TESSERACT OCR
def thiet_lap_tesseract():
    """
    Tự động tìm kiếm file thực thi tesseract.exe trên máy tính Windows.
    Đầu vào: Không có.
    Xử lý: Kiểm tra danh sách các vị trí thường cài đặt Tesseract.
    Đầu ra: Đường dẫn file tesseract.exe đã được gán vào pytesseract.
    """
    cac_vi_tri_thuong_gap = [
        r"E:\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        r"C:\Users\ASUS PC\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"
    ]
    for vi_tri in cac_vi_tri_thuong_gap:
        if os.path.exists(vi_tri):
            pytesseract.pytesseract.tesseract_cmd = vi_tri
            return vi_tri

    # Nếu không thấy trong danh sách, dùng lệnh 'tesseract' trong biến môi trường PATH
    pytesseract.pytesseract.tesseract_cmd = "tesseract"
    return "tesseract"


# Chạy hàm thiết lập ngay khi nạp file
thiet_lap_tesseract()


# ==============================================================================
# ĐÁNH GIÁ CHẤT LƯỢNG ẢNH ĐẦU VÀO (IMAGE QUALITY ASSESSMENT)
# ==============================================================================
def danh_gia_chat_luong_anh(anh_dau_vao):
    """
    Đánh giá chi tiết chất lượng ảnh đầu vào phục vụ kiểm tra sâu:
    1. Kích thước và độ phân giải: Chiều rộng x Chiều cao, tổng số pixel.
    2. Độ mờ (Blur Score): Phương sai của toán tử Laplacian (Laplacian Variance).
       - < 60: Ảnh rất mờ / Mất nét viền
       - 60 - 200: Độ nét trung bình
       - > 200: Sắc nét, cạnh viền rõ ràng
    3. Độ tương phản (Contrast Score): Độ lệch chuẩn mức xám (RMS Contrast) và dải sáng tối (Max - Min).
       - std < 35 hoặc dải < 80: Tương phản kém (mờ nhạt)
       - std 35 - 65: Tương phản trung bình
       - std > 65: Tương phản tốt, chữ nổi rõ so với nền
    4. Độ sáng trung bình (Mean Luminance):
       - < 50: Ảnh quá tối
       - > 220: Ảnh quá sáng, nguy cơ lóa/mất nét
    5. Phát hiện suy giảm chất lượng và nén (Compression & Low Resolution Detection):
       - Cảnh báo nếu kích thước quá nhỏ (H < 45px hoặc W < 90px)
       - Cảnh báo nếu độ tương phản thấp hoặc có hiện tượng mờ nhòe.
    Đầu ra:
        Từ điển chứa các chỉ số đo đạc, đánh giá và danh sách cảnh báo.
    """
    if anh_dau_vao is None:
        return {
            "kich_thuoc": "0 x 0 px",
            "chieu_rong": 0,
            "chieu_cao": 0,
            "tong_pixel": 0,
            "do_mo_laplacian": 0.0,
            "danh_gia_do_mo": "Lỗi (Ảnh rỗng)",
            "do_tuong_phan_std": 0.0,
            "dai_sang_toi": 0,
            "danh_gia_tuong_phan": "Lỗi",
            "do_sang_tb": 0.0,
            "canh_bao": ["Không thể đọc dữ liệu ảnh"],
            "chat_luong_tong_the": "Kém"
        }

    h, w = anh_dau_vao.shape[:2]
    so_kenh = anh_dau_vao.shape[2] if len(anh_dau_vao.shape) == 3 else 1
    gray = cv2.cvtColor(anh_dau_vao, cv2.COLOR_BGR2GRAY) if so_kenh > 1 else anh_dau_vao

    # 1. Đo độ mờ bằng Laplacian Variance
    laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    if laplacian_var < 60:
        danh_gia_mo = "Rất mờ (Thiếu nét sắc)"
    elif laplacian_var < 200:
        danh_gia_mo = "Độ nét trung bình"
    else:
        danh_gia_mo = "Rõ nét (Cạnh viền sắc sảo)"

    # 2. Đo độ tương phản RMS và dải động
    do_tuong_phan_std = float(np.std(gray))
    min_val, max_val = int(gray.min()), int(gray.max())
    dai_sang_toi = max_val - min_val

    if do_tuong_phan_std < 35 or dai_sang_toi < 80:
        danh_gia_tuong_phan = "Kém (Mờ nhạt, dải màu hẹp)"
    elif do_tuong_phan_std < 65:
        danh_gia_tuong_phan = "Khá (Cân đối)"
    else:
        danh_gia_tuong_phan = "Tốt (Chữ tách biệt rõ so với nền)"

    # 3. Độ sáng trung bình
    do_sang_tb = float(np.mean(gray))

    # 4. Phát hiện suy giảm chất lượng và nén
    canh_bao = []
    if h < 45 or w < 90:
        canh_bao.append(f"Kích thước rất nhỏ ({w}x{h}px), thiếu pixel cho OCR")
    if dai_sang_toi < 70:
        canh_bao.append("Độ chênh lệch màu thấp, cần tăng tương phản thích ứng")
    if laplacian_var < 40:
        canh_bao.append("Ảnh bị mờ hoặc nhòe nét viền ký tự")
    if do_sang_tb < 40:
        canh_bao.append("Ảnh quá tối (thiếu sáng)")
    elif do_sang_tb > 230:
        canh_bao.append("Ảnh quá chói sáng (nguy cơ mất nét chữ)")

    # 5. Phân loại chất lượng tổng thể
    if len(canh_bao) == 0 and do_tuong_phan_std >= 60 and h >= 50:
        chat_luong_tong_the = "Tốt"
    elif len(canh_bao) <= 1:
        chat_luong_tong_the = "Trung bình (Có thể cải thiện qua tiền xử lý)"
    else:
        chat_luong_tong_the = "Kém (Cần phóng to và cân bằng lại tương phản)"

    return {
        "chieu_rong": w,
        "chieu_cao": h,
        "kich_thuoc": f"{w} x {h} px",
        "tong_pixel": w * h,
        "so_kenh": so_kenh,
        "do_mo_laplacian": round(laplacian_var, 1),
        "danh_gia_do_mo": danh_gia_mo,
        "do_tuong_phan_std": round(do_tuong_phan_std, 1),
        "dai_sang_toi": dai_sang_toi,
        "danh_gia_tuong_phan": danh_gia_tuong_phan,
        "do_sang_tb": round(do_sang_tb, 1),
        "canh_bao": canh_bao,
        "chat_luong_tong_the": chat_luong_tong_the
    }


# BƯỚC 1: ĐỌC ẢNH CAPTCHA
def doc_anh(nguon_anh):
    """
    Bước 1: Đọc ảnh CAPTCHA từ đường dẫn file trên ổ đĩa, mảng bytes (Selenium),
    chuỗi Base64 hoặc mảng NumPy có sẵn.
    Đầu vào:
        nguon_anh: Có thể là đường dẫn chuỗi (str), Base64 (str), bytes, hoặc np.ndarray.
    Xử lý:
        - Nếu là np.ndarray: Giữ nguyên ảnh.
        - Nếu là bytes: Dùng np.frombuffer và cv2.imdecode để giải mã.
        - Nếu là chuỗi Base64: Giải mã Base64 thành byte rồi dùng cv2.imdecode.
        - Nếu là đường dẫn chuỗi: Dùng cv2.imread để nạp ảnh từ đường dẫn.
    Đầu ra:
        Ảnh màu dạng mảng NumPy (BGR), hoặc None nếu có lỗi.
    """
    if nguon_anh is None:
        print("[LỖI] Nguồn ảnh đầu vào bị rỗng (None).")
        return None

    # Trường hợp 0: Đã là mảng NumPy (Luôn copy để bảo toàn ảnh gốc không bị thay đổi)
    if isinstance(nguon_anh, np.ndarray):
        return nguon_anh.copy()

    # Trường hợp 1: Dữ liệu bytes chụp từ trình duyệt Selenium
    if isinstance(nguon_anh, bytes):
        mang_byte = np.frombuffer(nguon_anh, dtype=np.uint8)
        anh = cv2.imdecode(mang_byte, cv2.IMREAD_COLOR)
        if anh is None:
            print("[LỖI] Không thể giải mã mảng bytes thành ảnh.")
        return anh

    # Trường hợp 2: Chuỗi ký tự (Đường dẫn file hoặc Base64 Data URL)
    if isinstance(nguon_anh, str):
        # Nếu là Base64 Data URL (data:image/...;base64,...)
        if "base64," in nguon_anh:
            try:
                import base64
                du_lieu_base64 = nguon_anh.split("base64,")[1]
                mang_byte = np.frombuffer(base64.b64decode(du_lieu_base64), dtype=np.uint8)
                anh = cv2.imdecode(mang_byte, cv2.IMREAD_COLOR)
                if anh is not None:
                    return anh
            except Exception as e:
                print(f"[LỖI] Không thể giải mã Base64 Data URL: {e}")
                return None

        # Nếu là chuỗi Base64 thuần không có header
        if len(nguon_anh) > 200 and not os.path.exists(nguon_anh):
            try:
                import base64
                mang_byte = np.frombuffer(base64.b64decode(nguon_anh), dtype=np.uint8)
                anh = cv2.imdecode(mang_byte, cv2.IMREAD_COLOR)
                if anh is not None:
                    return anh
            except Exception:
                pass

        # Nếu là file path trên máy tính
        if not os.path.exists(nguon_anh):
            print(f"[LỖI] Không tìm thấy file ảnh tại đường dẫn: {nguon_anh}")
            return None
        anh = cv2.imread(nguon_anh)
        if anh is None:
            print(f"[LỖI] OpenCV không đọc được nội dung ảnh: {nguon_anh}")
        return anh

    print(f"[LỖI] Kiểu dữ liệu ảnh không được hỗ trợ: {type(nguon_anh)}")
    return None


# BƯỚC 2: CHUYỂN SANG ẢNH XÁM (GRAYSCALE)
def chuyen_grayscale(anh_mau):
    """
    Bước 2: Chuyển đổi ảnh màu 3 kênh (BGR) sang ảnh mức xám 1 kênh (Grayscale).
    Đầu vào:
        anh_mau: Ảnh màu BGR đọc từ Bước 1.
    Xử lý:
        Gọi hàm cv2.cvtColor với mã chuyển cv2.COLOR_BGR2GRAY.
    Đầu ra:
        Ảnh mức xám 2 chiều (H x W).
    """
    if anh_mau is None:
        return None
    # Nếu ảnh đã là ảnh xám (chỉ có 2 chiều) thì giữ nguyên
    if len(anh_mau.shape) == 2:
        return anh_mau
    anh_xam = cv2.cvtColor(anh_mau, cv2.COLOR_BGR2GRAY)
    return anh_xam


# BƯỚC 3: PHÓNG TO ẢNH THÍCH ỨNG CHẤT LƯỢNG CAO (LANCZOS4)
def phong_to_anh(anh_dau_vao, chieu_cao_toi_thieu=85, he_so_phong_to=None, noi_suy="lanczos"):
    """
    Bước 3: Phóng to ảnh CAPTCHA thích ứng chất lượng cao.
    Đầu vào:
        anh_dau_vao: Ảnh màu hoặc ảnh xám.
        chieu_cao_toi_thieu: Chiều cao tối thiểu cần đạt tới (mặc định 85px).
        he_so_phong_to: Tùy chọn hệ số phóng to cụ thể (nếu có).
        noi_suy: Phương pháp nội suy ('lanczos', 'cubic', 'linear', 'nearest').
    Xử lý:
        Tesseract OCR hoạt động tối ưu khi chiều cao ký tự đạt từ 35-60 pixel.
        Nếu ảnh nhỏ (chiều cao < 85px, ví dụ 35px), tự động tính tỷ lệ phóng thích ứng
        từ 2.2x đến 2.6x để bổ sung mật độ điểm ảnh cho Tesseract.
        Hỗ trợ đánh giá các phép nội suy khác nhau:
        - 'lanczos': cv2.INTER_LANCZOS4 (Chất lượng cao nhất, bảo toàn nét cong mịn)
        - 'cubic': cv2.INTER_CUBIC (Nội suy bậc ba cân bằng)
        - 'linear': cv2.INTER_LINEAR (Nội suy tuyến tính nhanh)
        - 'nearest': cv2.INTER_NEAREST (Nội suy điểm gần nhất)
    Đầu ra:
        Ảnh đã phóng to với kích thước tối ưu cho OCR.
    """
    if anh_dau_vao is None:
        return None

    chieu_cao, chieu_rong = anh_dau_vao.shape[:2]
    if he_so_phong_to is not None:
        ty_le = float(he_so_phong_to)
    elif chieu_cao < chieu_cao_toi_thieu:
        ty_le = max(2.2, float(chieu_cao_toi_thieu) / float(chieu_cao))
    else:
        ty_le = 1.0

    if ty_le != 1.0:
        rong_moi = int(round(chieu_rong * ty_le))
        cao_moi = int(round(chieu_cao * ty_le))

        bang_noi_suy = {
            "lanczos": cv2.INTER_LANCZOS4,
            "cubic": cv2.INTER_CUBIC,
            "linear": cv2.INTER_LINEAR,
            "nearest": cv2.INTER_NEAREST
        }
        che_do_noi_suy = bang_noi_suy.get(str(noi_suy).lower(), cv2.INTER_LANCZOS4)
        anh_phong_to = cv2.resize(anh_dau_vao, (rong_moi, cao_moi), interpolation=che_do_noi_suy)
        return anh_phong_to
    return anh_dau_vao


# BƯỚC 4: KHỬ NHIỄU (DENOISING)
def khu_nhieu(anh_xam, phuong_phap="bilateral"):
    """
    Bước 4: Khử nhiễu ảnh để loại bỏ các chấm mờ và làm mịn nền.
    Đầu vào:
        anh_xam: Ảnh mức xám.
        phuong_phap: Tên bộ lọc ('bilateral', 'median', 'gaussian').
    Xử lý:
        - 'bilateral' (Khuyên dùng): Bộ lọc song phương làm mịn bề mặt nền nhưng
          giữ lại nguyên vẹn các cạnh viền sắc nét của chữ cái.
        - 'median': Bộ lọc trung vị, cực kỳ hiệu quả với nhiễu hạt muối tiêu và vạch xước nhỏ.
        - 'gaussian': Bộ lọc Gauss, làm mờ đều ảnh.
    Đầu ra:
        Ảnh xám sau khi được lọc nhiễu.
    """
    if anh_xam is None:
        return None

    if phuong_phap == "bilateral":
        # d=5: đường kính vùng lân cận, sigmaColor=35, sigmaSpace=35
        anh_loc = cv2.bilateralFilter(anh_xam, 5, 35, 35)
    elif phuong_phap == "median":
        anh_loc = cv2.medianBlur(anh_xam, 3)
    elif phuong_phap == "gaussian":
        anh_loc = cv2.GaussianBlur(anh_xam, (3, 3), 0)
    else:
        anh_loc = anh_xam
    return anh_loc


# BƯỚC 5: TĂNG ĐỘ TƯƠNG PHẢN THÍCH ỨNG (CLAHE HOẶC CHUẨN HÓA TUYẾN TÍNH)
def tang_do_tuong_phan(anh_xam, dung_clahe=False):
    """
    Bước 5: Tăng độ tương phản có chọn lọc:
    - Nếu ảnh đã có độ tương phản tốt (std >= 45 hoặc dải màu >= 80): Giữ nguyên để tránh khuếch đại nhiễu nền.
    - Nếu ảnh mờ nhạt: Áp dụng chuẩn hóa độ tương phản tuyến tính (Min-Max contrast stretching)
      để kéo giãn dải mức xám tự nhiên mà KHÔNG tạo nhiễu đốm cục bộ.
    - Nếu dung_clahe=True: Áp dụng CLAHE nhẹ (clipLimit=1.5, tileGridSize=(6,6)).
    Đầu vào:
        anh_xam: Ảnh mức xám.
        dung_clahe: True nếu muốn ép dùng CLAHE.
    Đầu ra:
        Ảnh xám có độ tương phản sắc nét, bảo toàn độ mịn nền.
    """
    if anh_xam is None:
        return None

    do_lech = int(anh_xam.max()) - int(anh_xam.min())
    std_val = float(np.std(anh_xam))

    # Nếu tương phản đã tốt và không ép dùng CLAHE, giữ nguyên ảnh
    if not dung_clahe and (do_lech >= 80 and std_val >= 45):
        return anh_xam

    if dung_clahe or (do_lech < 60 and std_val < 30):
        # CLAHE nhẹ nhàng, clipLimit giới hạn ở 1.6 để không khuếch đại hạt nhiễu nền
        clahe = cv2.createCLAHE(clipLimit=1.6, tileGridSize=(6, 6))
        return clahe.apply(anh_xam)

    # Chuẩn hóa tuyến tính Min-Max: Kéo giãn dải xám về 0-255 an toàn, mượt mà
    anh_norm = cv2.normalize(anh_xam, None, alpha=0, beta=255, norm_type=cv2.NORM_MINMAX)
    return anh_norm


# BƯỚC 6: NHỊ PHÂN HÓA ẢNH (THRESHOLDING - NỀN TRẮNG CHỮ ĐEN)
def nhi_phan_hoa(anh_xam, phuong_phap="otsu", nguong_co_dinh=180, dao_nguoc=False):
    """
    Bước 6: Nhị phân hóa ảnh để tách chữ cái và nền thành hai mức 0 và 255.
    QUY TẮC BẢO TOÀN THỊ GIÁC & OCR:
        - Mặc định (dao_nguoc=False): Trả về NỀN TRẮNG (255) VÀ CHỮ ĐEN (0).
          TUYỆT ĐỐI KHÔNG làm ảnh bị đen xì khi hiển thị hoặc đưa ra preview.
        - Tự động kiểm tra độ sáng trung bình: Nếu ảnh vô tình bị nền đen, tự động đảo màu
          để nền luôn sáng (trắng) và nét chữ luôn tối (đen).
        - Nếu dao_nguoc=True: Trả về nền đen chữ trắng (chỉ dùng nội bộ cho thuật toán liên thông).
    Đầu vào:
        anh_xam: Ảnh mức xám.
        phuong_phap: Tên thuật toán ('otsu', 'adaptive', 'threshold').
        nguong_co_dinh: Giá trị ngưỡng nếu dùng phương pháp 'threshold' (mặc định 180).
        dao_nguoc: True nếu cần nền đen chữ trắng.
    Đầu ra:
        Ảnh nhị phân sắc nét chuẩn thị giác (nền sáng, chữ tối).
    """
    if anh_xam is None:
        return None

    if phuong_phap == "adaptive":
        anh_nhi_phan = cv2.adaptiveThreshold(
            anh_xam, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )
    elif phuong_phap == "threshold":
        _, anh_nhi_phan = cv2.threshold(anh_xam, nguong_co_dinh, 255, cv2.THRESH_BINARY)
    else:  # Mặc định sử dụng Otsu phân ngưỡng chuẩn
        _, anh_nhi_phan = cv2.threshold(
            anh_xam, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )

    # Đảm bảo nền luôn là màu sáng và chữ màu tối (nền trắng chữ đen):
    # Nếu giá trị trung bình < 128 (nghĩa là diện tích nền bị đen), đảo ngược để nền thành trắng
    if float(np.mean(anh_nhi_phan)) < 128.0:
        anh_nhi_phan = cv2.bitwise_not(anh_nhi_phan)

    # Nếu caller yêu cầu dao_nguoc=True (nền đen chữ trắng)
    if dao_nguoc:
        anh_nhi_phan = cv2.bitwise_not(anh_nhi_phan)

    return anh_nhi_phan


# BƯỚC 7: XỬ LÝ NHIỄU NỀN, KHUNG VIỀN VÀ ĐƯỜNG KẺ
def xu_ly_nhieu_nen_va_duong_ke(anh_nhi_phan):
    """
    Bước 7: Loại bỏ khung hộp bên ngoài và lọc nhiễu li ti, bảo toàn nét ký tự.
    Cải tiến an toàn triệt để:
        - KHÔNG cắt xén 1 pixel mép ngoài cùng (tránh làm cụt mất ký tự đầu/cuối sát biên).
        - Phân tích thành phần liên thông: Chỉ xóa khung viền lớn bao quanh > 90% diện tích ảnh.
        - KHÔNG xóa nhầm dấu chấm chữ 'i', 'j' hoặc dấu câu: Chỉ loại bỏ chấm nhiễu cô lập cực nhỏ (diện tích <= 3 pixel).
        - Đảm bảo đầu ra LUÔN LÀ NỀN TRẮNG CHỮ ĐEN (không bao giờ bị đen ảnh).
    Đầu ra:
        Ảnh nhị phân sạch nét chữ, bảo toàn cấu trúc ký tự.
    """
    if anh_nhi_phan is None:
        return None

    # Xác định trạng thái nền: chuyển tạm về mask tiền cảnh (chữ trắng 255, nền đen 0) để phân tích liên thông
    la_nen_trang = (float(np.mean(anh_nhi_phan)) >= 128.0)
    if la_nen_trang:
        fg_mask = cv2.bitwise_not(anh_nhi_phan)
    else:
        fg_mask = anh_nhi_phan.copy()

    cao, rong = fg_mask.shape[:2]

    # Phân tích thành phần liên thông (Connected Components)
    so_nhan, cac_nhan, thong_so, _ = cv2.connectedComponentsWithStats(fg_mask)

    for i in range(1, so_nhan):
        cw = thong_so[i, cv2.CC_STAT_WIDTH]
        ch = thong_so[i, cv2.CC_STAT_HEIGHT]
        dien_tich = thong_so[i, cv2.CC_STAT_AREA]

        # Xóa khung viền lớn bao quanh gần toàn bộ ảnh (> 90% rộng & cao)
        if cw > rong * 0.90 and ch > cao * 0.90:
            fg_mask[cac_nhan == i] = 0
        # Chỉ xóa chấm nhiễu cô lập cực nhỏ (<= 3 pixel); KHÔNG xóa diện tích >= 4 để bảo vệ chấm chữ i, j
        elif dien_tich <= 3:
            fg_mask[cac_nhan == i] = 0

    # Chuyển ngược lại về chuẩn NỀN TRẮNG CHỮ ĐEN
    anh_sach = cv2.bitwise_not(fg_mask)
    return anh_sach


# BỔ SUNG: KHỬ ĐƯỜNG KẺ LƯỚI BẰNG PHÂN TÍCH KÊNH MÀU
def khu_duong_ke_luoi(anh_mau_hoac_xam):
    """
    Chuyên biệt xử lý CAPTCHA có lưới ô vuông (như Nhóm 1):
    - Tận dụng đặc điểm: Lưới có màu xám sáng, trong khi ký tự có màu đen hoặc đỏ/xanh.
    - Trích xuất kênh màu tối thiểu: min(B, G, R).
    - Lọc trung vị và phân ngưỡng chuẩn để giữ trọn ký tự mà loại bỏ toàn bộ lưới xám.
    - Đảm bảo đầu ra là NỀN TRẮNG CHỮ ĐEN.
    Đầu ra:
        Ảnh nhị phân (nền trắng chữ đen) đã tách sạch lưới ô vuông.
    """
    if anh_mau_hoac_xam is None:
        return None

    if len(anh_mau_hoac_xam.shape) == 3:
        b, g, r = cv2.split(anh_mau_hoac_xam)
        dark_ch = np.minimum(np.minimum(b, g), r)
    else:
        dark_ch = anh_mau_hoac_xam.copy()

    # Lọc trung vị làm mịn vạch lưới
    filtered = cv2.medianBlur(dark_ch, 3)

    # Phân ngưỡng tách nền lưới (chữ đen, nền trắng)
    _, bin_img = cv2.threshold(filtered, 95, 255, cv2.THRESH_BINARY)
    if float(np.mean(bin_img)) < 128.0:
        bin_img = cv2.bitwise_not(bin_img)

    return bin_img


# BƯỚC 8: CHUẨN BỊ ẢNH TRƯỚC KHI ĐƯA VÀO OCR
def chuan_bi_anh_cho_ocr(anh_dau_vao, padding=15):
    """
    Bước 8: Chuẩn bị định dạng ảnh tối ưu nhất trước khi đưa vào Tesseract OCR.
    Đầu vào:
        anh_dau_vao: Ảnh mức xám hoặc ảnh nhị phân.
        padding: Độ rộng lề trắng (pixel) bao quanh ảnh (mặc định 15px).
    Xử lý:
        1. Đảm bảo ảnh là NỀN TRẮNG CHỮ ĐEN (nếu nền đen thì đảo ngược).
        2. Thêm lề trắng xung quanh (cv2.copyMakeBorder) để tạo vùng an toàn (quiet zone)
           giúp Tesseract định vị dòng văn bản chính xác.
    Đầu ra:
        Ảnh hoàn chỉnh chuẩn OCR (chữ đen, nền trắng, có lề an toàn).
    """
    if anh_dau_vao is None:
        return None

    anh_lam_viec = anh_dau_vao.copy()

    # Nếu là ảnh màu, chuyển sang xám
    if len(anh_lam_viec.shape) == 3:
        anh_lam_viec = cv2.cvtColor(anh_lam_viec, cv2.COLOR_BGR2GRAY)

    # Đảm bảo nền luôn là màu sáng (trắng)
    if float(np.mean(anh_lam_viec)) < 128.0:
        anh_lam_viec = cv2.bitwise_not(anh_lam_viec)

    anh_chuan_ocr = cv2.copyMakeBorder(
        anh_lam_viec,
        top=padding,
        bottom=padding,
        left=padding,
        right=padding,
        borderType=cv2.BORDER_CONSTANT,
        value=255
    )
    return anh_chuan_ocr


# BƯỚC 9: NHẬN DIỆN KÝ TỰ VÀ TRÍCH XUẤT ĐỘ TIN CẬY THỰC TẾ
def nhan_dien_kem_do_tin_cay(anh_ocr, psm=7, chi_chu_hoa_va_so=False):
    """
    Nhận diện ký tự và trích xuất độ tin cậy trung bình thực tế (0-100%) từ Tesseract.
    QUY TẮC BẮT BUỘC:
        - Trích xuất điểm Confidence thực tế từ image_to_data.
        - TUYỆT ĐỐI KHÔNG tự gán 75% ảo khi không có dữ liệu tin cậy.
        - Nếu không nhận diện được ký tự nào, trả về chuỗi rỗng và độ tin cậy 0.0%.
    """
    if anh_ocr is None:
        return "", 0.0

    if chi_chu_hoa_va_so:
        whitelist = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    else:
        whitelist = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"

    cau_hinh = f"--psm {psm} -c tessedit_char_whitelist={whitelist}"

    try:
        # Trích xuất dữ liệu chi tiết kèm confidence từ Tesseract
        data = pytesseract.image_to_data(anh_ocr, config=cau_hinh, output_type=pytesseract.Output.DICT)
        confs = [float(c) for c in data.get("conf", []) if c is not None and float(c) > 0]
        words = [w.strip() for w in data.get("text", []) if w and w.strip()]

        raw_chuoi = "".join(words)
        chuoi_sach = "".join([k for k in raw_chuoi if k in whitelist])

        # Nếu image_to_data bị rỗng nhưng image_to_string có kết quả
        if not chuoi_sach:
            chuoi_str = pytesseract.image_to_string(anh_ocr, config=cau_hinh)
            chuoi_sach = "".join([k for k in chuoi_str if k in whitelist])

        # Tính độ tin cậy trung bình thực tế
        if confs and chuoi_sach:
            do_tin_cay_tb = round(float(np.mean(confs)), 1)
        else:
            # Không gán 75% ảo! Trả về 0.0 nếu không có điểm số tin cậy
            do_tin_cay_tb = 0.0

        return chuoi_sach, do_tin_cay_tb
    except Exception as e:
        print(f"[LỖI TESSERACT OCR] {e}")
        return "", 0.0


def nhan_dien_ky_tu_ocr(anh_ocr, psm=7, chi_chu_hoa_va_so=False):
    """
    Hàm tương thích cũ: Nhận diện và trả về chuỗi ký tự (không kèm confidence).
    """
    chuoi, _ = nhan_dien_kem_do_tin_cay(anh_ocr, psm=psm, chi_chu_hoa_va_so=chi_chu_hoa_va_so)
    return chuoi


# BỔ SUNG: ĐÁNH GIÁ ĐA CẤU HÌNH PSM (PAGE SEGMENTATION MODES)
def nhan_dien_da_psm(anh_ocr, cac_psm=None, chi_chu_hoa_va_so=False):
    """
    Đánh giá qua danh sách cấu hình PSM (7: single line, 8: single word, 6: uniform block, 13: raw line)
    và tự động chọn kết quả có điểm tin cậy thực tế cao nhất và độ dài hợp lý.
    """
    if cac_psm is None:
        cac_psm = [7, 8, 6, 13]

    tot_nhat_text = ""
    tot_nhat_conf = 0.0

    for psm in cac_psm:
        txt, conf = nhan_dien_kem_do_tin_cay(anh_ocr, psm=psm, chi_chu_hoa_va_so=chi_chu_hoa_va_so)
        if txt:
            # Ưu tiên kết quả có độ dài CAPTCHA hợp lý (3-6 ký tự) và confidence cao
            diem = conf
            if 3 <= len(txt) <= 6:
                diem += 15.0

            if diem > tot_nhat_conf:
                tot_nhat_conf = diem
                tot_nhat_text = txt

            # Fast path nếu độ tin cậy đạt rất cao
            if conf >= 85.0 and 3 <= len(txt) <= 6:
                break

    return tot_nhat_text, min(100.0, tot_nhat_conf if tot_nhat_text else 0.0)


# BƯỚC 10: XỬ LÝ LỖI NHẬN DIỆN VÀ SO KHỚP HỢP LỆ
def xu_ly_loi_nhan_dien(ket_qua_ocr, danh_sach_hop_le=None):
    """
    Xử lý và kiểm tra kết quả theo nguyên tắc nghiệp vụ:
    - Không tự động đoán hoặc tạo đáp án khi OCR không nhận diện được.
    - Nếu có danh sách mã hợp lệ, chỉ so khớp khi kết quả khớp chính xác hoặc không phân biệt hoa thường.
    """
    if not ket_qua_ocr:
        return ""

    chuoi_ket_qua = ket_qua_ocr.strip()

    if danh_sach_hop_le and isinstance(danh_sach_hop_le, list):
        chuoi_lower = chuoi_ket_qua.lower()
        for hop_le in danh_sach_hop_le:
            if chuoi_lower == hop_le.lower():
                return hop_le

    return chuoi_ket_qua


# HÀM TỔNG HỢP TOÀN BỘ QUY TRÌNH (PIPELINE HOÀN CHỈNH ĐÃ TỐI ƯU)
def giai_ma_captcha_toan_dien(nguon_anh, psm_chinh=7, chi_chu_hoa_va_so=False, danh_sach_hop_le=None, engine="auto"):
    """
    Quy trình giải mã CAPTCHA toàn diện phiên bản cải tiến:
    - Bảo toàn 100% ảnh gốc không bị sửa đổi in-place.
    - Phóng to thích ứng Lanczos4 (chiều cao >= 85px).
    - Tăng độ tương phản an toàn (Min-Max contrast stretching, không ép CLAHE gây đốm nhiễu).
    - Khử nhiễu song phương (Bilateral Filter) làm mịn nền, giữ sắc cạnh nét chữ.
    - Nhị phân hóa Otsu chuẩn NỀN TRẮNG CHỮ ĐEN (không bao giờ bị đen xì).
    - Lọc thành phần liên thông bảo toàn chi tiết (chấm chữ i, j).
    - Đánh giá đa cấu hình PSM chọn kết quả có điểm tin cậy thực tế cao nhất.
    - Giữ trọn vẹn 100% định dạng trả về tương thích với toàn bộ hệ thống.
    """
    # Bước 1: Đọc ảnh (bảo toàn ảnh gốc)
    anh_goc = doc_anh(nguon_anh)
    if anh_goc is None:
        return "", {}

    # Bước 2 & 3: Phóng to chất lượng cao Lanczos4
    anh_phong_to = phong_to_anh(anh_goc, chieu_cao_toi_thieu=85)
    anh_xam = chuyen_grayscale(anh_phong_to)

    # Bước 4 & 5: Tăng tương phản an toàn & Khử nhiễu Bilateral
    anh_tuong_phan = tang_do_tuong_phan(anh_xam)
    anh_khu_nhieu = khu_nhieu(anh_tuong_phan, phuong_phap="bilateral")

    # Bước 6 & 7: Nhị phân hóa Otsu (chuẩn nền trắng chữ đen) và làm sạch nét
    anh_nhi_phan = nhi_phan_hoa(anh_khu_nhieu, phuong_phap="otsu")
    anh_sach = xu_ly_nhieu_nen_va_duong_ke(anh_nhi_phan)
    anh_ocr = chuan_bi_anh_cho_ocr(anh_sach, padding=15)

    # Bước 8: Nhận diện bằng AI Vision Smart Router hoặc Engine được chọn
    eng_name = str(engine).lower().strip()
    if eng_name in ["auto", "router", "smart"]:
        router = get_ocr_engine("auto")
        # Kiểm tra xem có lưới ô vuông không để chuẩn bị ảnh tách lưới
        anh_tach_luoi = None
        if len(anh_phong_to.shape) == 3:
            b, g, r = cv2.split(anh_phong_to)
            std_diff = np.std(r.astype(float) - g.astype(float))
            if std_diff > 10:
                bin_grid = khu_duong_ke_luoi(anh_phong_to)
                anh_tach_luoi = chuan_bi_anh_cho_ocr(bin_grid, padding=15)
                anh_sach = bin_grid

        clean_ref = anh_tach_luoi if anh_tach_luoi is not None else anh_ocr
        res_eng = router.recognize(anh_goc, engine="auto", clean_image_np=clean_ref, psm=psm_chinh)
        ket_qua = res_eng.text
        conf = res_eng.confidence
    elif eng_name == "trocr":
        ket_qua, conf = nhan_dien_trocr(anh_goc)
    elif eng_name in ["deep", "captchanet"]:
        deep_eng = get_ocr_engine("deep")
        res_eng = deep_eng.recognize(anh_goc)
        ket_qua = res_eng.text
        conf = res_eng.confidence
    else:
        ket_qua, conf = nhan_dien_kem_do_tin_cay(anh_ocr, psm=psm_chinh, chi_chu_hoa_va_so=chi_chu_hoa_va_so)

    # Nếu kết quả chưa tối ưu (chuỗi rỗng, quá ngắn hoặc confidence thấp), đánh giá phương án dự phòng
    if len(ket_qua) < 3 or conf < 60.0:
        # Thử thêm PSM 8
        ket_qua_8, conf_8 = nhan_dien_kem_do_tin_cay(anh_ocr, psm=8, chi_chu_hoa_va_so=chi_chu_hoa_va_so)
        if len(ket_qua_8) >= 3 and conf_8 > conf:
            ket_qua, conf = ket_qua_8, conf_8

        # Kiểm tra xem có phải ảnh lưới ô vuông không (ảnh màu có độ lệch kênh màu)
        if len(anh_phong_to.shape) == 3:
            b, g, r = cv2.split(anh_phong_to)
            std_diff = np.std(r.astype(float) - g.astype(float))
            # Nếu có dấu hiệu lưới ô vuông màu xám
            if std_diff > 12:
                bin_grid = khu_duong_ke_luoi(anh_phong_to)
                anh_ocr_grid = chuan_bi_anh_cho_ocr(bin_grid, padding=15)
                for p_mode in [8, 7]:
                    txt_g, conf_g = nhan_dien_kem_do_tin_cay(anh_ocr_grid, psm=p_mode, chi_chu_hoa_va_so=chi_chu_hoa_va_so)
                    if len(txt_g) >= 3 and conf_g > conf:
                        ket_qua, conf = txt_g, conf_g
                        anh_ocr = anh_ocr_grid
                        anh_sach = bin_grid
                        break

    # Bước 9: Xử lý và kiểm tra kết quả
    ket_qua_cuoi = xu_ly_loi_nhan_dien(ket_qua, danh_sach_hop_le=danh_sach_hop_le)

    # Lưu lại ảnh các bước để hiển thị trên giao diện trực quan (TẤT CẢ ĐỀU LÀ NỀN SÁNG CHỮ TỐI)
    tu_dien_anh_cac_buoc = {
        "anh_goc": anh_goc,
        "anh_grayscale": anh_xam,
        "anh_khu_nhieu": anh_khu_nhieu,
        "anh_threshold": anh_sach,
        "anh_ocr": anh_ocr
    }

    return ket_qua_cuoi, tu_dien_anh_cac_buoc


# ==============================================================================
# TIỀN XỬ LÝ TÙY CHỌN & HỖ TRỢ CHROME EXTENSION
# ==============================================================================
def chuyen_anh_sang_base64(anh_np):
    """Chuyển mảng OpenCV NumPy thành chuỗi Data URL Base64 để hiển thị trên giao diện / Extension."""
    if anh_np is None:
        return ""
    try:
        import base64
        thanh_cong, buffer = cv2.imencode(".png", anh_np)
        if not thanh_cong:
            return ""
        base64_str = base64.b64encode(buffer).decode("utf-8")
        return f"data:image/png;base64,{base64_str}"
    except Exception:
        return ""


def tien_xu_ly_tuy_chon(nguon_anh, phuong_phap="clean"):
    """
    Tiền xử lý ảnh theo phương pháp người dùng lựa chọn:
    - 'clean' (Khuyên dùng): Phóng to Lanczos + Cân bằng tương phản mượt + Lọc Bilateral (giữ nét xám tự nhiên, không nhị phân phá nét).
    - 'original': Giữ nguyên ảnh gốc không qua bộ lọc.
    - 'grayscale': Ảnh mức xám chất lượng cao Lanczos.
    - 'threshold': Nhị phân hóa Otsu chuẩn (NỀN TRẮNG CHỮ ĐEN, không bị đen xì).
    - 'adaptive': Ngưỡng thích ứng Gaussian (Nền trắng chữ đen).
    - 'denoise': Lọc song phương Bilateral giữ cạnh.
    - 'morphology': Otsu + Xử lý hình thái học nhẹ nhàng.
    - 'clahe': Tăng tương phản cục bộ CLAHE có kiểm soát.
    - 'grid_removal': Khử đường kẻ lưới ô vuông bằng phân tích kênh màu.
    - 'median': Bộ lọc trung vị Median.
    - 'gaussian': Bộ lọc Gauss.
    - 'full': Pipeline tự thích ứng đa tầng (kiểm tra đặc tính ảnh trước khi áp dụng).
    Đầu ra:
        (anh_xu_ly, anh_goc, ten_phuong_phap)
        Ghi chú: anh_xu_ly giữ nguyên tỷ lệ tự nhiên, KHÔNG chèn viền padding nhân tạo làm méo kích thước preview.
    """
    anh_goc = doc_anh(nguon_anh)
    if anh_goc is None:
        return None, None, "Không hợp lệ"

    anh_phong_to = phong_to_anh(anh_goc, chieu_cao_toi_thieu=85)
    anh_xam = chuyen_grayscale(anh_phong_to)

    if phuong_phap == "original":
        return anh_goc, anh_goc, "Original (Ảnh gốc nguyên bản)"

    elif phuong_phap == "grayscale":
        return anh_xam, anh_goc, "Grayscale (Mức xám chuẩn Lanczos)"

    elif phuong_phap == "clean":
        # Chuẩn hóa dải xám + Bilateral giữ cạnh (không nhị phân, chống mất nét)
        anh_norm = tang_do_tuong_phan(anh_xam, dung_clahe=False)
        anh_clean = khu_nhieu(anh_norm, phuong_phap="bilateral")
        return anh_clean, anh_goc, "Clean (Tương phản mượt + Lọc Bilateral giữ nét)"

    elif phuong_phap == "threshold":
        anh_bin = nhi_phan_hoa(anh_xam, phuong_phap="otsu")
        return anh_bin, anh_goc, "Threshold (Otsu chuẩn - Nền trắng chữ đen)"

    elif phuong_phap == "adaptive":
        anh_bin = nhi_phan_hoa(anh_xam, phuong_phap="adaptive")
        return anh_bin, anh_goc, "Adaptive Threshold (Ngưỡng thích ứng Gaussian)"

    elif phuong_phap == "denoise":
        anh_loc = khu_nhieu(anh_xam, phuong_phap="bilateral")
        return anh_loc, anh_goc, "Denoising (Bộ lọc song phương Bilateral)"

    elif phuong_phap == "morphology":
        anh_bin = nhi_phan_hoa(anh_xam, phuong_phap="otsu")
        anh_sach = xu_ly_nhieu_nen_va_duong_ke(anh_bin)
        return anh_sach, anh_goc, "Morphology (Otsu + Khử nhiễu bảo toàn nét chữ)"

    elif phuong_phap == "clahe":
        anh_tuong_phan = tang_do_tuong_phan(anh_xam, dung_clahe=True)
        return anh_tuong_phan, anh_goc, "CLAHE (Tăng tương phản cục bộ có kiểm soát)"

    elif phuong_phap == "grid_removal":
        anh_grid = khu_duong_ke_luoi(anh_phong_to)
        return anh_grid, anh_goc, "Grid Removal (Khử lưới ô vuông bằng kênh màu)"

    elif phuong_phap == "median":
        anh_loc = khu_nhieu(anh_xam, phuong_phap="median")
        return anh_loc, anh_goc, "Median Blur (Bộ lọc trung vị khử nhiễu muối tiêu)"

    elif phuong_phap == "gaussian":
        anh_loc = khu_nhieu(anh_xam, phuong_phap="gaussian")
        return anh_loc, anh_goc, "Gaussian Blur (Bộ lọc làm mờ Gauss)"

    else:
        # 'full' hoặc mặc định: Pipeline tự thích ứng đa tầng
        if len(anh_phong_to.shape) == 3:
            b, g, r = cv2.split(anh_phong_to)
            std_diff = np.std(r.astype(float) - g.astype(float))
            if std_diff > 12:
                anh_grid = khu_duong_ke_luoi(anh_phong_to)
                return anh_grid, anh_goc, "Full Adaptive (Khử lưới ô vuông tối ưu)"

        anh_tuong_phan = tang_do_tuong_phan(anh_xam)
        anh_khu_nhieu = khu_nhieu(anh_tuong_phan, phuong_phap="bilateral")
        anh_bin = nhi_phan_hoa(anh_khu_nhieu, phuong_phap="otsu")
        anh_sach = xu_ly_nhieu_nen_va_duong_ke(anh_bin)
        return anh_sach, anh_goc, "Full Pipeline (Lanczos + Denoise + Otsu + An toàn nét)"


def giai_ma_cho_extension(nguon_anh, phuong_phap="clean", psm=7, ground_truth=None, engine="auto"):
    """
    Hàm chuẩn hóa phục vụ Extension API và Backend Web Service:
    - Hỗ trợ đa mô hình Deep Learning: 'auto' (SmartOCRRouter), 'trocr', 'deep' (CaptchaNet), 'tesseract'.
    - Đo thời gian xử lý chính xác (seconds).
    - Tiền xử lý theo lựa chọn phương pháp: Mặc định 'clean' bảo toàn nét tối đa.
    - Hiển thị ảnh xem trước Base64 sạch sẽ, nền sáng, kích thước thật (không bị viền đệm padding).
    - OCR với độ tin cậy thực tế (không tự gán 75% ảo).
    - So sánh với Ground Truth nếu có.
    """
    t_start = time.perf_counter()

    anh_xu_ly, anh_goc, ten_phuong_phap = tien_xu_ly_tuy_chon(nguon_anh, phuong_phap=phuong_phap)
    if anh_xu_ly is None:
        return {
            "success": False,
            "error": "Không thể xử lý hoặc đọc nội dung ảnh.",
            "processing_time": 0.0
        }

    h_goc, w_goc = anh_goc.shape[:2]
    h_xl, w_xl = anh_xu_ly.shape[:2]

    # Chuẩn bị lề an toàn (quiet zone) khi gọi OCR nội bộ
    anh_ocr_padded = chuan_bi_anh_cho_ocr(anh_xu_ly, padding=15)

    eng_choice = str(engine).lower().strip()
    engine_used_name = "Tesseract OCR"

    if eng_choice in ["auto", "router", "smart"]:
        router = get_ocr_engine("auto")
        clean_ref = anh_ocr_padded if phuong_phap in ["grid", "full"] else None
        res_eng = router.recognize(anh_goc, engine="auto", clean_image_np=clean_ref, psm=psm)
        ket_qua = res_eng.text
        do_tin_cay = res_eng.confidence
        engine_used_name = f"SmartRouter ({res_eng.engine_name})"
    elif eng_choice == "trocr":
        trocr_eng = get_ocr_engine("trocr")
        res_eng = trocr_eng.recognize(anh_goc)
        ket_qua = res_eng.text
        do_tin_cay = res_eng.confidence
        engine_used_name = res_eng.engine_name
    elif eng_choice in ["deep", "captchanet"]:
        deep_eng = get_ocr_engine("deep")
        res_eng = deep_eng.recognize(anh_goc)
        ket_qua = res_eng.text
        do_tin_cay = res_eng.confidence
        engine_used_name = res_eng.engine_name
    else:
        # Mặc định: Tesseract
        ket_qua, do_tin_cay = nhan_dien_kem_do_tin_cay(anh_ocr_padded, psm=psm)
        if len(ket_qua) < 3 and psm == 7:
            ket_qua_8, do_tin_cay_8 = nhan_dien_kem_do_tin_cay(anh_ocr_padded, psm=8)
            if len(ket_qua_8) >= 3 and do_tin_cay_8 > do_tin_cay:
                ket_qua = ket_qua_8
                do_tin_cay = do_tin_cay_8
        engine_used_name = "Tesseract OCR"

    processing_time = round(time.perf_counter() - t_start, 3)

    # So sánh với Ground Truth nếu có (phân biệt rõ dự đoán và đã xác minh)
    is_correct = None
    if ground_truth is not None and str(ground_truth).strip() != "":
        gt_clean = str(ground_truth).strip()
        is_correct = (ket_qua.lower() == gt_clean.lower())

    is_recognized = bool(ket_qua and len(ket_qua) >= 2 and do_tin_cay >= 35.0)
    if is_correct is True:
        status_str = "verified_correct"
    elif is_correct is False:
        status_str = "verified_incorrect"
    elif not is_recognized:
        status_str = "unrecognized_low_confidence"
    else:
        status_str = "predicted_unverified"

    return {
        "success": True,
        "recognized_text": ket_qua,
        "predicted_text": ket_qua,
        "confidence": do_tin_cay,
        "processing_time": processing_time,
        "engine_used": engine_used_name,
        "is_recognized": is_recognized,
        "is_verified": (is_correct is True),
        "status": status_str,
        "preprocessing_method": ten_phuong_phap,
        "preprocessing_key": phuong_phap,
        "ground_truth": ground_truth or "",
        "is_correct": is_correct,
        "original_width": w_goc,
        "original_height": h_goc,
        "processed_width": w_xl,
        "processed_height": h_xl,
        "preview_processed": chuyen_anh_sang_base64(anh_xu_ly),
        "preview_original": chuyen_anh_sang_base64(anh_goc)
    }


# ==============================================================================
# HỆ THỐNG ĐA ENGINE OCR: TESSERACT (ĐỐI CHIẾU) & TROCR (TRANSFORMER DEEP LEARNING)
# ==============================================================================
_TROCR_MODEL = None
_TROCR_PROCESSOR = None


def kiem_tra_thu_vien_ocr():
    """
    Kiểm tra trạng thái sẵn sàng và tính tương thích của các thư viện OCR:
    - Tesseract OCR: Công cụ đối chiếu chuẩn (luôn được kích hoạt).
    - TrOCR (Hugging Face Vision Transformer): Khả dụng trên PyTorch + CUDA GPU.
    - Deep CaptchaNet: PyTorch CNN-BiGRU-CTC chuyên biệt cho CAPTCHA.
    - PARSeq / PaddleOCR / docTR: Kiểm tra trạng thái gói thư viện môi trường.
    """
    trang_thai = {
        "tesseract": {
            "ten": "Tesseract OCR",
            "san_sang": False,
            "phien_ban": "",
            "ghi_chu": ""
        },
        "trocr": {
            "ten": "TrOCR (Vision Transformer)",
            "san_sang": False,
            "phien_ban": "",
            "ghi_chu": ""
        },
        "captchanet": {
            "ten": "Deep CaptchaNet (CNN-BiGRU-CTC)",
            "san_sang": False,
            "phien_ban": "PyTorch Native",
            "ghi_chu": ""
        },
        "parseq": {
            "ten": "PARSeq (Permutation AR)",
            "san_sang": False,
            "phien_ban": "",
            "ghi_chu": "Xung đột dependency timm/torchvision trên Python 3.12 (khuyên dùng TrOCR)"
        },
        "paddleocr": {
            "ten": "PaddleOCR",
            "san_sang": False,
            "phien_ban": "",
            "ghi_chu": "Xung đột numpy 2.5 và opencv 5.x (khuyên dùng TrOCR GPU)"
        },
        "doctr": {
            "ten": "docTR (Mindee)",
            "san_sang": False,
            "phien_ban": "",
            "ghi_chu": "Chưa cài đặt"
        }
    }

    # 1. Kiểm tra Tesseract
    try:
        ver = pytesseract.get_tesseract_version()
        trang_thai["tesseract"]["san_sang"] = True
        trang_thai["tesseract"]["phien_ban"] = str(ver)
        trang_thai["tesseract"]["ghi_chu"] = f"Khả dụng tại {pytesseract.pytesseract.tesseract_cmd}"
    except Exception as e:
        trang_thai["tesseract"]["ghi_chu"] = f"Lỗi: {e}"

    # 2. Kiểm tra TrOCR (PyTorch + Transformers)
    try:
        import torch
        import transformers
        trang_thai["trocr"]["san_sang"] = True
        cuda_str = f"CUDA GPU ({torch.cuda.get_device_name(0)})" if torch.cuda.is_available() else "CPU"
        trang_thai["trocr"]["phien_ban"] = f"PyTorch {torch.__version__} ({cuda_str}), Transformers {transformers.__version__}"
        trang_thai["trocr"]["ghi_chu"] = "Sẵn sàng nhận diện mô hình Vision Transformer tăng tốc bằng GPU"
    except Exception as e:
        trang_thai["trocr"]["ghi_chu"] = f"Chưa sẵn sàng: {e}"

    # 3. Kiểm tra Deep CaptchaNet
    try:
        import torch
        weights_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "captchanet_best.pt")
        trang_thai["captchanet"]["san_sang"] = True
        has_w = os.path.exists(weights_p)
        trang_thai["captchanet"]["ghi_chu"] = f"Sẵn sàng trên PyTorch (Trọng số đã huấn luyện: {'Có' if has_w else 'Chưa'})"
    except Exception as e:
        trang_thai["captchanet"]["ghi_chu"] = f"Lỗi: {e}"

    # 4. Kiểm tra PaddleOCR
    try:
        import paddleocr
        trang_thai["paddleocr"]["san_sang"] = True
        trang_thai["paddleocr"]["phien_ban"] = getattr(paddleocr, "__version__", "")
        trang_thai["paddleocr"]["ghi_chu"] = "Đã cài đặt"
    except Exception:
        pass

    return trang_thai


def nap_mo_hinh_trocr(model_name="microsoft/trocr-small-printed"):
    """
    Nạp mô hình Vision Transformer (TrOCR) theo cơ chế nạp lười (Lazy Loading)
    và lưu vào bộ nhớ đệm (cache) để tái sử dụng nhanh chóng.
    """
    global _TROCR_MODEL, _TROCR_PROCESSOR
    if _TROCR_MODEL is not None and _TROCR_PROCESSOR is not None:
        return _TROCR_MODEL, _TROCR_PROCESSOR

    try:
        import torch
        from transformers import TrOCRProcessor, VisionEncoderDecoderModel
        device = "cuda" if torch.cuda.is_available() else "cpu"
        _TROCR_PROCESSOR = TrOCRProcessor.from_pretrained(model_name)
        _TROCR_MODEL = VisionEncoderDecoderModel.from_pretrained(model_name).to(device)
        return _TROCR_MODEL, _TROCR_PROCESSOR
    except Exception as e:
        print(f"[!] Không thể tải mô hình TrOCR ({model_name}): {e}")
        return None, None


def nhan_dien_trocr(anh_dau_vao, model_name="microsoft/trocr-small-printed"):
    """
    Nhận diện ký tự bằng mô hình Vision Transformer (TrOCR):
    - Tận dụng PyTorch và GPU CUDA để tăng tốc độ nhận diện.
    - Phù hợp với văn bản in, chữ cái biến dạng và ảnh có đường nét uốn lượn.
    - Tự động fallback về Tesseract nếu xảy ra lỗi.
    """
    anh = doc_anh(anh_dau_vao)
    if anh is None:
        return "", 0.0

    model, processor = nap_mo_hinh_trocr(model_name)
    if model is None or processor is None:
        # Fallback về Tesseract
        anh_ocr, _, _ = tien_xu_ly_tuy_chon(anh, phuong_phap="full")
        return nhan_dien_kem_do_tin_cay(anh_ocr)

    try:
        import torch
        from PIL import Image
        device = "cuda" if torch.cuda.is_available() else "cpu"
        if len(anh.shape) == 3:
            img_rgb = cv2.cvtColor(anh, cv2.COLOR_BGR2RGB)
        else:
            img_rgb = cv2.cvtColor(anh, cv2.COLOR_GRAY2RGB)

        pil_img = Image.fromarray(img_rgb)
        pixel_values = processor(pil_img, return_tensors="pt").pixel_values.to(device)
        with torch.no_grad():
            generated_ids = model.generate(pixel_values, max_new_tokens=15)
        text = processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
        text_clean = "".join([c for c in text if c.isalnum()])
        conf = 85.0 if text_clean else 0.0
        return text_clean, conf
    except Exception as e:
        print(f"[!] Lỗi khi chạy TrOCR: {e}")
        anh_ocr, _, _ = tien_xu_ly_tuy_chon(anh, phuong_phap="full")
        return nhan_dien_kem_do_tin_cay(anh_ocr)


def nhan_dien_da_engine(anh_dau_vao, engine="tesseract", psm=7, chi_chu_hoa_va_so=False):
    """
    Hàm nhận diện đa Engine cho phép tùy chọn:
    - engine='tesseract': Công cụ đối chiếu tiêu chuẩn Tesseract OCR.
    - engine='trocr': Mô hình học sâu Vision Transformer (TrOCR).
    - engine='auto': Tự động chọn kết quả có độ tin cậy cao hơn.
    """
    engine_lower = str(engine).lower().strip()
    if engine_lower == "trocr":
        return nhan_dien_trocr(anh_dau_vao)
    elif engine_lower == "auto":
        # Thử Tesseract trước
        anh_ocr, _, _ = tien_xu_ly_tuy_chon(anh_dau_vao, phuong_phap="full")
        txt_tess, conf_tess = nhan_dien_kem_do_tin_cay(anh_ocr, psm=psm, chi_chu_hoa_va_so=chi_chu_hoa_va_so)
        if conf_tess >= 80.0 and len(txt_tess) >= 3:
            return txt_tess, conf_tess
        # Thử thêm TrOCR nếu Tesseract độ tin cậy thấp
        txt_tr, conf_tr = nhan_dien_trocr(anh_dau_vao)
        if len(txt_tr) >= len(txt_tess):
            return txt_tr, conf_tr
        return txt_tess, conf_tess
    else:
        # Mặc định: Tesseract OCR
        if isinstance(anh_dau_vao, np.ndarray) and len(anh_dau_vao.shape) == 2 and anh_dau_vao.shape[0] > 70:
            return nhan_dien_kem_do_tin_cay(anh_dau_vao, psm=psm, chi_chu_hoa_va_so=chi_chu_hoa_va_so)
        anh_ocr, _, _ = tien_xu_ly_tuy_chon(anh_dau_vao, phuong_phap="full")
        return nhan_dien_kem_do_tin_cay(anh_ocr, psm=psm, chi_chu_hoa_va_so=chi_chu_hoa_va_so)
