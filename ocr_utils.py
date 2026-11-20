"""
File: ocr_utils.py
Mục đích:
    Cung cấp các hàm xử lý ảnh và nhận diện CAPTCHA chữ và số bằng OpenCV và Tesseract OCR.
    Code được viết theo phong cách đơn giản, dễ hiểu cho người mới học Python:
    - Hàm ngắn, biến rõ nghĩa tiếng Việt.
    - Có chú thích giải thích chi tiết: Đầu vào, Xử lý, Đầu ra.
    - Hạn chế cấu trúc phức tạp.
"""

import os
import sys
import cv2
import numpy as np
import pytesseract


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

    # Trường hợp 0: Đã là mảng NumPy
    if isinstance(nguon_anh, np.ndarray):
        return nguon_anh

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


# BƯỚC 3: PHÓNG TO ẢNH NẾU KÍCH THƯỚC QUÁ NHỎ
def phong_to_anh(anh_xam, chieu_cao_toi_thieu=70, he_so_phong_to=1.5):
    """
    Bước 3: Phóng to ảnh nếu CAPTCHA có kích thước quá nhỏ.
    Đầu vào:
        anh_xam: Ảnh xám.
        chieu_cao_toi_thieu: Chiều cao tối thiểu (pixel) cần đạt tới (mặc định 70px).
        he_so_phong_to: Tỉ lệ phóng to nếu ảnh nhỏ hơn ngưỡng.
    Xử lý:
        Tesseract OCR nhận diện tốt nhất khi ký tự có chiều cao từ 30 đến 60 pixel.
        Nếu ảnh CAPTCHA có chiều cao < chieu_cao_toi_thieu (ví dụ ảnh chụp 48px trên web),
        ta phóng to ảnh bằng phương pháp nội suy bậc ba (cv2.INTER_CUBIC).
    Đầu ra:
        Ảnh xám đã có kích thước tối ưu cho OCR.
    """
    if anh_xam is None:
        return None

    chieu_cao, chieu_rong = anh_xam.shape[:2]
    if chieu_cao < chieu_cao_toi_thieu:
        rong_moi = int(chieu_rong * he_so_phong_to)
        cao_moi = int(chieu_cao * he_so_phong_to)
        anh_phong_to = cv2.resize(anh_xam, (rong_moi, cao_moi), interpolation=cv2.INTER_CUBIC)
        return anh_phong_to
    return anh_xam


# BƯỚC 4: KHỬ NHIỄU (DENOISING)
def khu_nhieu(anh_xam, phuong_phap="bilateral"):
    """
    Bước 4: Khử nhiễu ảnh để loại bỏ các chấm mờ và làm mịn nền.
    Đầu vào:
        anh_xam: Ảnh mức xám.
        phuong_phap: Tên bộ lọc ('bilateral', 'median', 'gaussian').
    Xử lý:
        - 'bilateral' (Khuyên dùng): Bộ lọc song phương làm mịn bề mặt nền nhưng
          giữ lại nguyên vẹn các cạnh viền sắc nét của chữ cái (không làm mòn nét ngang của chữ 't').
        - 'median': Bộ lọc trung vị, tốt với nhiễu hạt muối tiêu.
        - 'gaussian': Bộ lọc Gauss, làm mờ đều toàn bộ ảnh.
    Đầu ra:
        Ảnh xám sau khi được lọc nhiễu.
    """
    if anh_xam is None:
        return None

    if phuong_phap == "bilateral":
        # d=5: đường kính vùng lân cận, sigmaColor=50, sigmaSpace=50
        anh_loc = cv2.bilateralFilter(anh_xam, 5, 50, 50)
    elif phuong_phap == "median":
        anh_loc = cv2.medianBlur(anh_xam, 3)
    elif phuong_phap == "gaussian":
        anh_loc = cv2.GaussianBlur(anh_xam, (3, 3), 0)
    else:
        anh_loc = anh_xam
    return anh_loc


# BƯỚC 5: TĂNG ĐỘ TƯƠNG PHẢN (KHI CẦN THIẾT)
def tang_do_tuong_phan(anh_xam):
    """
    Bước 5: Tăng độ tương phản chỉ khi cần thiết.
    Đầu vào:
        anh_xam: Ảnh mức xám.
    Xử lý:
        Kiểm tra độ chênh lệch sáng tối (max - min).
        Nếu ảnh bị mờ hoặc độ tương phản thấp (chênh lệch < 80), áp dụng thuật toán
        CLAHE để kéo giãn tương phản cục bộ.
        Nếu ảnh đã có độ tương phản cao, giữ nguyên để không làm khuếch đại đường kẻ nền.
    Đầu ra:
        Ảnh xám có độ tương phản cân đối.
    """
    if anh_xam is None:
        return None

    do_lech = int(anh_xam.max()) - int(anh_xam.min())
    if do_lech < 80:
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        anh_tuong_phan = clahe.apply(anh_xam)
        return anh_tuong_phan
    return anh_xam

# BƯỚC 6: NHỊ PHÂN HÓA ẢNH (THRESHOLDING)
def nhi_phan_hoa(anh_xam, phuong_phap="otsu"):
    """
    Bước 6: Nhị phân hóa ảnh để tách chữ cái và nền thành hai mức 0 và 255.
    Đầu vào:
        anh_xam: Ảnh mức xám.
        phuong_phap: Tên thuật toán ('otsu', 'adaptive', 'threshold').
    Xử lý:
        - 'otsu' (Khuyên dùng): Tự động tìm ngưỡng cắt tối ưu để phân tách
          hai nhóm pixel (chữ đen và nền sáng).
        - 'adaptive': Tính ngưỡng cục bộ theo từng ô nhỏ (thích hợp khi ánh sáng không đều).
        - 'threshold': Ngưỡng cố định (ngưỡng 180).
        Lưu ý: Ta sử dụng THRESH_BINARY_INV để chữ cái thành màu TRẮNG (255)
        và nền thành màu ĐEN (0).
    Đầu ra:
        Ảnh nhị phân (nền đen chữ trắng).
    """
    if anh_xam is None:
        return None

    if phuong_phap == "adaptive":
        anh_nhi_phan = cv2.adaptiveThreshold(
            anh_xam, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 11, 2
        )
    elif phuong_phap == "threshold":
        _, anh_nhi_phan = cv2.threshold(anh_xam, 180, 255, cv2.THRESH_BINARY_INV)
    else:  # Mặc định sử dụng Otsu
        _, anh_nhi_phan = cv2.threshold(
            anh_xam, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
        )
    return anh_nhi_phan


# BƯỚC 7: XỬ LÝ NHIỄU NỀN, KHUNG VIỀN VÀ ĐƯỜNG KẺ
def xu_ly_nhieu_nen_va_duong_ke(anh_nhi_phan):
    """
    Bước 7: Loại bỏ khung hộp bên ngoài, chấm nhiễu li ti và đường kẻ thừa.
    Đầu vào:
        anh_nhi_phan: Ảnh nhị phân nền đen (0) chữ trắng (255).
    Xử lý:
        1. Xóa 5 pixel mép biên để cắt đứt liên kết giữa khung viền HTML và chữ cái.
        2. Phân tích thành phần liên thông (Connected Components):
           - Khung viền ngoài: Là thành phần bao trùm cả 4 mép ảnh (> 75% rộng & cao) -> Xóa.
           - Chấm nhiễu li ti: Diện tích < 20 pixel -> Xóa.
           - Đường kẻ dọc đơn độc: Chiều rộng <= 2 pixel -> Xóa.
        3. Áp dụng phép mở hình thái học (Morphological Open 2x2) để cắt tỉa các mấu nhọn
           và râu thừa bám vào thân chữ.
    Đầu ra:
        Ảnh nhị phân sạch nét chữ (nền đen chữ trắng).
    """
    if anh_nhi_phan is None:
        return None

    anh_sach = anh_nhi_phan.copy()
    cao, rong = anh_sach.shape[:2]

    # 1. Cắt đứt các đường viền/khung dính sát mép ảnh (ít nhất 6 pixel)
    p = 6
    anh_sach[:p, :] = 0
    anh_sach[-p:, :] = 0
    anh_sach[:, :p] = 0
    anh_sach[:, -p:] = 0

    # 2. Phân tích thành phần liên thông
    so_nhan, cac_nhan, thong_so, _ = cv2.connectedComponentsWithStats(anh_sach)

    for i in range(1, so_nhan):
        x = thong_so[i, cv2.CC_STAT_LEFT]
        cw = thong_so[i, cv2.CC_STAT_WIDTH]
        ch = thong_so[i, cv2.CC_STAT_HEIGHT]
        dien_tich = thong_so[i, cv2.CC_STAT_AREA]

        # 1. Xóa khung viền lớn bao quanh ảnh
        if cw > rong * 0.75 and ch > cao * 0.75:
            anh_sach[cac_nhan == i] = 0

        # 2. Xóa các vệt viền/đường kẻ sót lại sát 2 mép biên trái/phải (tránh bị nhầm thành chữ 'I')
        elif (x <= 10 and cw <= 4) or ((x + cw) >= rong - 10 and cw <= 4):
            anh_sach[cac_nhan == i] = 0

        # 3. Xóa các chấm nhiễu li ti hoặc đường kẻ dọc quá mảnh
        elif dien_tich < 20 or cw <= 2:
            anh_sach[cac_nhan == i] = 0

    # 3. Phép mở 2x2 để làm sạch các nét thừa bám vào chữ cái
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
    anh_sach = cv2.morphologyEx(anh_sach, cv2.MORPH_OPEN, kernel)

    return anh_sach


# ==============================================================================
# BƯỚC 8: CHUẨN BỊ ẢNH TRƯỚC KHI ĐƯA VÀO OCR
# ==============================================================================
def chuan_bi_anh_cho_ocr(anh_nhi_phan, padding=20):
    """
    Bước 8: Chuẩn bị định dạng ảnh tối ưu nhất trước khi đưa vào Tesseract OCR.
    Đầu vào:
        anh_nhi_phan: Ảnh nhị phân nền đen chữ trắng từ Bước 7.
        padding: Độ rộng lề trắng (pixel) bao quanh ảnh (mặc định 20px).
    Xử lý:
        1. Đảo ngược màu: Chuyển về CHỮ ĐEN TRÊN NỀN TRẮNG (bitwise_not).
        2. Thêm lề trắng xung quanh (cv2.copyMakeBorder) để tạo vùng an toàn (quiet zone)
           giúp Tesseract định vị dòng văn bản chính xác.
    Đầu ra:
        Ảnh hoàn chỉnh chuẩn OCR (chữ đen, nền trắng, có lề an toàn).
    """
    if anh_nhi_phan is None:
        return None

    anh_chu_den = cv2.bitwise_not(anh_nhi_phan)
    anh_chuan_ocr = cv2.copyMakeBorder(
        anh_chu_den,
        top=padding,
        bottom=padding,
        left=padding,
        right=padding,
        borderType=cv2.BORDER_CONSTANT,
        value=255
    )
    return anh_chuan_ocr


# ==============================================================================
# BƯỚC 9: TỐI ƯU TESSERACT OCR VÀ NHẬN DIỆN KÝ TỰ
# ==============================================================================
def nhan_dien_ky_tu_ocr(anh_ocr, psm=7, chi_chu_hoa_va_so=False):
    """
    Bước 9: Gọi Tesseract OCR để giải mã ký tự với cấu hình tối ưu.
    Đầu vào:
        anh_ocr: Ảnh hoàn chỉnh chuẩn OCR từ Bước 8.
        psm: Chế độ phân đoạn trang (Page Segmentation Mode):
            - 7: Single Text Line (một dòng text) - Tối ưu nhất cho chuỗi CAPTCHA nằm trên một dòng.
            - 8: Single Word (một từ đơn).
            - 13: Raw Line (xử lý dòng thô).
        chi_chu_hoa_va_so: Giới hạn chỉ nhận diện chữ in hoa và chữ số (True/False).
    Xử lý:
        1. Thiết lập whitelist ký tự (không nhận diện ký tự đặc biệt lạ).
        2. Chạy pytesseract.image_to_string.
        3. Làm sạch chuỗi: bỏ khoảng trắng thừa, xuống dòng, ký tự ngoài whitelist.
    Đầu ra:
        Chuỗi ký tự nhận diện được.
    """
    if anh_ocr is None:
        return ""

    if chi_chu_hoa_va_so:
        whitelist = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    else:
        whitelist = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"

    cau_hinh = f"--psm {psm} -c tessedit_char_whitelist={whitelist}"

    try:
        chuoi_raw = pytesseract.image_to_string(anh_ocr, config=cau_hinh)
        chuoi_sach = chuoi_raw.strip().replace(" ", "").replace("\n", "").replace("\r", "")
        chuoi_sach = "".join([k for k in chuoi_sach if k in whitelist])
        return chuoi_sach
    except Exception as e:
        print(f"[LỖI TESSERACT OCR] {e}")
        return ""


# ==============================================================================
# BƯỚC 10: XỬ LÝ LỖI NHẬN DIỆN VÀ SO KHỚP HỢP LỆ
# ==============================================================================
def xu_ly_loi_nhan_dien(ket_qua_ocr, danh_sach_hop_le=None):
    """
    Bước 10: Xử lý và kiểm tra kết quả theo nguyên tắc nghiệp vụ.
    Quy tắc quan trọng:
    - Không được tự động thay thế máy móc các ký tự dễ nhầm (O/0, I/1, S/5, B/8, Z/2, G/6).
    - Không tự tạo đáp án khi OCR không nhận diện được.
    - Nếu có danh sách mã hợp lệ (ví dụ validCodes trong web):
      So sánh kết quả OCR với danh sách hợp lệ và trả về mã chính xác nếu khớp.
    Đầu vào:
        ket_qua_ocr: Chuỗi ký tự từ Tesseract OCR.
        danh_sach_hop_le: Danh sách các mã hợp lệ được cấu hình (nếu có).
    Đầu ra:
        Chuỗi kết quả đã được xác thực / làm sạch.
    """
    if not ket_qua_ocr:
        return ""

    chuoi_ket_qua = ket_qua_ocr.strip()

    # Nếu có danh sách mã hợp lệ được cung cấp
    if danh_sach_hop_le and isinstance(danh_sach_hop_le, list):
        chuoi_lower = chuoi_ket_qua.lower()
        for hop_le in danh_sach_hop_le:
            if chuoi_lower == hop_le.lower():
                return hop_le

    return chuoi_ket_qua


# ==============================================================================
# HÀM TỔNG HỢP TOÀN BỘ QUY TRÌNH (PIPELINE HOÀN CHỈNH)
# ==============================================================================
def giai_ma_captcha_toan_dien(nguon_anh, psm_chinh=7, chi_chu_hoa_va_so=False, danh_sach_hop_le=None):
    """
    Hàm thực thi toàn bộ quy trình từ ảnh đầu vào đến kết quả cuối cùng.
    Đầu vào:
        nguon_anh: Đường dẫn file ảnh hoặc dữ liệu bytes từ Selenium.
        psm_chinh: Chế độ PSM ưu tiên (mặc định 7).
        chi_chu_hoa_va_so: Chỉ giới hạn chữ hoa và số.
        danh_sach_hop_le: Danh sách mã hợp lệ (nếu hệ thống có cấu hình).
    Đầu ra:
        (ket_qua_chuoi, tu_dien_anh_cac_buoc)
        - ket_qua_chuoi: Kết quả giải mã CAPTCHA dạng văn bản.
        - tu_dien_anh_cac_buoc: Lưu trữ ảnh của 5 bước chính phục vụ giao diện kiểm tra:
            1. 'anh_goc': Ảnh CAPTCHA ban đầu.
            2. 'anh_grayscale': Ảnh mức xám.
            3. 'anh_khu_nhieu': Ảnh sau khi khử nhiễu.
            4. 'anh_threshold': Ảnh sau khi nhị phân hóa.
            5. 'anh_ocr': Ảnh hoàn chỉnh đưa vào Tesseract.
    """
    # Bước 1: Đọc ảnh
    anh_goc = doc_anh(nguon_anh)
    if anh_goc is None:
        return "", {}

    # Bước 2: Chuyển sang ảnh mức xám
    anh_xam = chuyen_grayscale(anh_goc)

    # Bước 3: Phóng to nếu ảnh quá nhỏ (chiều cao < 70px)
    anh_phong_to = phong_to_anh(anh_xam, chieu_cao_toi_thieu=70, he_so_phong_to=1.5)

    # Bước 4: Khử nhiễu bằng Bilateral Filter
    anh_khu_nhieu = khu_nhieu(anh_phong_to, phuong_phap="bilateral")

    # Bước 5: Tăng tương phản (nếu ảnh quá mờ)
    anh_tuong_phan = tang_do_tuong_phan(anh_khu_nhieu)

    # Bước 6: Nhị phân hóa Otsu
    anh_nhi_phan = nhi_phan_hoa(anh_tuong_phan, phuong_phap="otsu")

    # Bước 7: Xử lý khung viền và đường kẻ
    anh_sach = xu_ly_nhieu_nen_va_duong_ke(anh_nhi_phan)

    # Bước 8: Chuẩn bị ảnh chuẩn cho OCR (chữ đen nền trắng có lề an toàn)
    anh_ocr = chuan_bi_anh_cho_ocr(anh_sach, padding=20)

    # Bước 9: Nhận diện OCR với PSM chính (mặc định PSM 7: Single line)
    ket_qua = nhan_dien_ky_tu_ocr(anh_ocr, psm=psm_chinh, chi_chu_hoa_va_so=chi_chu_hoa_va_so)

    # Nếu PSM chính chưa nhận diện được hoặc chuỗi quá ngắn (< 3 ký tự), thử sang PSM 8 hoặc 13
    if len(ket_qua) < 3:
        ket_qua_psm8 = nhan_dien_ky_tu_ocr(anh_ocr, psm=8, chi_chu_hoa_va_so=chi_chu_hoa_va_so)
        if len(ket_qua_psm8) > len(ket_qua):
            ket_qua = ket_qua_psm8

    if len(ket_qua) < 3:
        ket_qua_psm13 = nhan_dien_ky_tu_ocr(anh_ocr, psm=13, chi_chu_hoa_va_so=chi_chu_hoa_va_so)
        if len(ket_qua_psm13) > len(ket_qua):
            ket_qua = ket_qua_psm13

    # Bước 10: Xử lý và kiểm tra kết quả
    ket_qua_cuoi = xu_ly_loi_nhan_dien(ket_qua, danh_sach_hop_le=danh_sach_hop_le)

    # Lưu lại ảnh các bước để hiển thị trên giao diện
    tu_dien_anh_cac_buoc = {
        "anh_goc": anh_goc,
        "anh_grayscale": anh_xam,
        "anh_khu_nhieu": anh_khu_nhieu,
        "anh_threshold": anh_nhi_phan,
        "anh_ocr": anh_ocr
    }

    return ket_qua_cuoi, tu_dien_anh_cac_buoc


# ==============================================================================
# HỖ TRỢ CHROME EXTENSION: TÙY CHỌN TIỀN XỬ LÝ & ĐỘ TIN CẬY OCR
# ==============================================================================
def nhan_dien_kem_do_tin_cay(anh_ocr, psm=7, chi_chu_hoa_va_so=False):
    """
    Nhận diện ký tự và trích xuất độ tin cậy trung bình (Confidence Score 0-100%) từ Tesseract.
    """
    if anh_ocr is None:
        return "", 0.0

    if chi_chu_hoa_va_so:
        whitelist = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    else:
        whitelist = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"

    cau_hinh = f"--psm {psm} -c tessedit_char_whitelist={whitelist}"

    try:
        # 1. Nhận diện chuỗi ký tự theo whitelist và PSM yêu cầu
        chuoi_raw = pytesseract.image_to_string(anh_ocr, config=cau_hinh)
        chuoi_sach = chuoi_raw.strip().replace(" ", "").replace("\n", "").replace("\r", "")
        chuoi_sach = "".join([k for k in chuoi_sach if k in whitelist])

        # 2. Trích xuất độ tin cậy từ Tesseract data
        data = pytesseract.image_to_data(anh_ocr, config=f"--psm {psm}", output_type=pytesseract.Output.DICT)
        cac_diem = [float(c) for c in data.get("conf", []) if c is not None and float(c) > 0]

        # Nếu không có điểm hợp lệ, thử lấy từ chế độ mặc định không ép PSM
        if not cac_diem:
            data_def = pytesseract.image_to_data(anh_ocr, output_type=pytesseract.Output.DICT)
            cac_diem = [float(c) for c in data_def.get("conf", []) if c is not None and float(c) > 0]

        if cac_diem:
            do_tin_cay_tb = round(float(np.mean(cac_diem)), 1)
        elif chuoi_sach:
            do_tin_cay_tb = 75.0
        else:
            do_tin_cay_tb = 0.0

        return chuoi_sach, do_tin_cay_tb
    except Exception as e:
        print(f"[LỖI TESSERACT OCR VỚI CONFIDENCE] {e}")
        return "", 0.0


def chuyen_anh_sang_base64(anh_np):
    """Chuyển mảng OpenCV NumPy thành chuỗi Data URL Base64 để hiển thị trên Extension."""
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


def tien_xu_ly_tuy_chon(nguon_anh, phuong_phap="full"):
    """
    Tiền xử lý ảnh theo phương pháp người dùng lựa chọn:
    - 'full': Toàn diện 8 bước (Resize, Bilateral Filter, CLAHE, Otsu, Lọc viền, Morph Open, Padding)
    - 'grayscale': Ảnh mức xám chuẩn
    - 'threshold': Nhị phân hóa cố định (Fixed Threshold 180)
    - 'adaptive': Ngưỡng thích ứng (Adaptive Gaussian Threshold)
    - 'denoise': Khử nhiễu Bilateral + Otsu
    - 'morphology': Otsu + Phép mở hình thái học (Morphological Open)
    - 'clahe': Tăng tương phản cục bộ CLAHE + Otsu
    Đầu ra:
        (anh_ocr, anh_goc, ten_phuong_phap)
    """
    anh_goc = doc_anh(nguon_anh)
    if anh_goc is None:
        return None, None, "Không hợp lệ"

    anh_xam = chuyen_grayscale(anh_goc)
    anh_phong_to = phong_to_anh(anh_xam, chieu_cao_toi_thieu=70, he_so_phong_to=1.5)

    if phuong_phap == "grayscale":
        # Grayscale đơn thuần + lề an toàn
        anh_ocr = cv2.copyMakeBorder(anh_phong_to, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)
        return anh_ocr, anh_goc, "Grayscale (Mức xám)"

    elif phuong_phap == "threshold":
        # Ngưỡng cố định 180
        _, anh_bin = cv2.threshold(anh_phong_to, 180, 255, cv2.THRESH_BINARY_INV)
        anh_ocr = chuan_bi_anh_cho_ocr(anh_bin, padding=20)
        return anh_ocr, anh_goc, "Threshold (Ngưỡng cố định 180)"

    elif phuong_phap == "adaptive":
        # Ngưỡng thích ứng
        anh_bin = cv2.adaptiveThreshold(
            anh_phong_to, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 11, 2
        )
        anh_ocr = chuan_bi_anh_cho_ocr(anh_bin, padding=20)
        return anh_ocr, anh_goc, "Adaptive Threshold (Ngưỡng thích ứng)"

    elif phuong_phap == "denoise":
        # Khử nhiễu Bilateral + Otsu
        anh_loc = khu_nhieu(anh_phong_to, phuong_phap="bilateral")
        anh_bin = nhi_phan_hoa(anh_loc, phuong_phap="otsu")
        anh_ocr = chuan_bi_anh_cho_ocr(anh_bin, padding=20)
        return anh_ocr, anh_goc, "Denoising (Bilateral Filter + Otsu)"

    elif phuong_phap == "morphology":
        # Otsu + Xử lý hình thái học cắt râu và chấm nhỏ
        anh_bin = nhi_phan_hoa(anh_phong_to, phuong_phap="otsu")
        anh_sach = xu_ly_nhieu_nen_va_duong_ke(anh_bin)
        anh_ocr = chuan_bi_anh_cho_ocr(anh_sach, padding=20)
        return anh_ocr, anh_goc, "Morphological Processing (Phép mở + Lọc liên thông)"

    elif phuong_phap == "clahe":
        # Tăng tương phản CLAHE + Otsu
        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
        anh_tuong_phan = clahe.apply(anh_phong_to)
        anh_bin = nhi_phan_hoa(anh_tuong_phan, phuong_phap="otsu")
        anh_ocr = chuan_bi_anh_cho_ocr(anh_bin, padding=20)
        return anh_ocr, anh_goc, "Image Enhancement (CLAHE + Otsu)"

    else:
        # Mặc định: Pipeline toàn diện 8 bước
        anh_loc = khu_nhieu(anh_phong_to, phuong_phap="bilateral")
        anh_tuong_phan = tang_do_tuong_phan(anh_loc)
        anh_bin = nhi_phan_hoa(anh_tuong_phan, phuong_phap="otsu")
        anh_sach = xu_ly_nhieu_nen_va_duong_ke(anh_bin)
        anh_ocr = chuan_bi_anh_cho_ocr(anh_sach, padding=20)
        return anh_ocr, anh_goc, "Full Pipeline (Toàn diện: Bilateral + Otsu + Morphology)"


def giai_ma_cho_extension(nguon_anh, phuong_phap="full", psm=7, ground_truth=None):
    """
    Hàm chuẩn hóa phục vụ Extension API:
    - Đo thời gian xử lý chính xác (seconds).
    - Tiền xử lý theo lựa chọn.
    - OCR và đo độ tin cậy.
    - So sánh với Ground Truth nếu có.
    - Tạo ảnh xem trước Base64.
    """
    import time
    t_start = time.perf_counter()

    anh_ocr, anh_goc, ten_phuong_phap = tien_xu_ly_tuy_chon(nguon_anh, phuong_phap=phuong_phap)
    if anh_ocr is None:
        return {
            "success": False,
            "error": "Không thể xử lý hoặc đọc nội dung ảnh.",
            "processing_time": 0.0
        }

    # Chạy OCR kèm độ tin cậy
    ket_qua, do_tin_cay = nhan_dien_kem_do_tin_cay(anh_ocr, psm=psm)
    if len(ket_qua) < 3 and psm == 7:
        ket_qua_8, do_tin_cay_8 = nhan_dien_kem_do_tin_cay(anh_ocr, psm=8)
        if len(ket_qua_8) > len(ket_qua):
            ket_qua = ket_qua_8
            do_tin_cay = do_tin_cay_8

    processing_time = round(time.perf_counter() - t_start, 3)

    # So sánh với Ground Truth
    is_correct = None
    if ground_truth is not None and str(ground_truth).strip() != "":
        gt_clean = str(ground_truth).strip()
        is_correct = (ket_qua.lower() == gt_clean.lower())

    return {
        "success": True,
        "recognized_text": ket_qua,
        "confidence": do_tin_cay,
        "processing_time": processing_time,
        "preprocessing_method": ten_phuong_phap,
        "preprocessing_key": phuong_phap,
        "ground_truth": ground_truth or "",
        "is_correct": is_correct,
        "preview_processed": chuyen_anh_sang_base64(anh_ocr)
    }
