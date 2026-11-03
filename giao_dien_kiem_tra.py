"""
File: giao_dien_kiem_tra.py
Mục đích:
    Giao diện kiểm tra trực quan từng bước xử lý CAPTCHA:
    1. Ảnh CAPTCHA ban đầu.
    2. Ảnh Grayscale.
    3. Ảnh sau khi khử nhiễu.
    4. Ảnh sau Threshold.
    5. Kết quả OCR cuối cùng.
    Cho phép thay đổi ảnh đầu vào để kiểm tra nhiều CAPTCHA khác nhau.
    Có thông báo rõ ràng khi không đọc được ảnh.
"""

import os
import sys
import cv2
import numpy as np

# Đảm bảo in tiếng Việt trên console Windows không bị lỗi font
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import ocr_utils


def tao_anh_chu_thich(anh, tieu_de, chieu_rong=260, chieu_cao=110):
    """
    Chuẩn hóa kích thước ảnh và chèn tiêu đề tiếng Việt lên trên khung ảnh.
    Đầu vào:
        anh: Mảng ảnh OpenCV (màu hoặc xám).
        tieu_de: Chuỗi tiêu đề hiển thị bên trên.
        chieu_rong, chieu_cao: Kích thước khung chuẩn.
    Xử lý:
        - Chuyển ảnh xám sang 3 kênh BGR nếu cần để vẽ màu.
        - Resize ảnh vừa với khung.
        - Tạo dải banner màu xanh xám phía trên và viết chữ tiêu đề.
    Đầu ra:
        Ảnh khung hình chuẩn có tiêu đề.
    """
    # Nếu là ảnh xám thì chuyển sang BGR để hiển thị đồng bộ
    if len(anh.shape) == 2:
        anh_mau = cv2.cvtColor(anh, cv2.COLOR_GRAY2BGR)
    else:
        anh_mau = anh.copy()

    # Resize về kích thước chuẩn
    anh_resized = cv2.resize(anh_mau, (chieu_rong, chieu_cao), interpolation=cv2.INTER_NEAREST)

    # Tạo khung bao gồm dải tiêu đề 30px phía trên
    khung = np.ones((chieu_cao + 35, chieu_rong, 3), dtype=np.uint8) * 245

    # Dải màu tiêu đề phía trên
    cv2.rectangle(khung, (0, 0), (chieu_rong, 30), (50, 50, 50), -1)

    # Chữ tiêu đề (dùng font Hershey cơ bản của OpenCV)
    cv2.putText(
        khung,
        tieu_de,
        (8, 20),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (255, 255, 255),
        1,
        cv2.LINE_AA
    )

    # Đặt ảnh vào phần dưới
    khung[35:chieu_cao + 35, 0:chieu_rong] = anh_resized

    # Vẽ viền ngoài
    cv2.rectangle(khung, (0, 0), (chieu_rong - 1, chieu_cao + 34), (180, 180, 180), 1)

    return khung


def kiem_tra_anh_captcha(duong_dan_anh):
    """
    Thực hiện kiểm tra toàn diện một ảnh CAPTCHA và trực quan hóa kết quả.
    Đầu vào:
        duong_dan_anh: Đường dẫn tới file ảnh cần kiểm tra.
    Xử lý:
        1. Kiểm tra sự tồn tại của file và đọc ảnh.
        2. Chạy quy trình giải mã từ ocr_utils.
        3. Ghép ảnh 5 bước thành một bức tranh tổng hợp.
        4. In kết quả rõ ràng ra màn hình console và lưu file ket_qua_truc_quan.png.
    Đầu ra:
        Chuỗi kết quả nhận diện được, hoặc None nếu thất bại.
    """
    print("\n" + "=" * 65)
    print(f"[*] BẮT ĐẦU KIỂM TRA ẢNH: {duong_dan_anh}")
    print("=" * 65)

    # 1. Kiểm tra file tồn tại
    if not os.path.exists(duong_dan_anh):
        print(f"[!] THÔNG BÁO LỖI: Không tìm thấy file ảnh tại: '{duong_dan_anh}'")
        print("    Vui lòng kiểm tra lại đường dẫn và tên file.")
        return None

    # 2. Đọc ảnh và giải mã
    ket_qua, cac_buoc = ocr_utils.giai_ma_captcha_toan_dien(duong_dan_anh)

    if not cac_buoc or cac_buoc.get("anh_goc") is None:
        print(f"[!] THÔNG BÁO LỖI: OpenCV không thể giải mã nội dung ảnh từ: '{duong_dan_anh}'")
        return None

    anh_goc = cac_buoc["anh_goc"]
    anh_xam = cac_buoc["anh_grayscale"]
    anh_khu_nhieu = cac_buoc["anh_khu_nhieu"]
    anh_threshold = cac_buoc["anh_threshold"]
    anh_ocr = cac_buoc["anh_ocr"]

    print(f"[1] Kích thước ảnh gốc       : {anh_goc.shape[1]} x {anh_goc.shape[0]} pixel")
    print(f"[2] Ảnh Grayscale            : Hoàn thành (1 kênh màu xám)")
    print(f"[3] Ảnh sau khử nhiễu        : Hoàn thành (Bilateral Filter)")
    print(f"[4] Ảnh sau Threshold        : Hoàn thành (Otsu + Lọc viền/nhiễu)")
    print(f"[5] Ảnh đưa vào OCR (chuẩn)  : Hoàn thành (Chữ đen nền trắng + Padding)")
    print("-" * 65)
    print(f"[===>] KẾT QUẢ OCR CUỐI CÙNG : [{ket_qua}]")
    print("=" * 65)

    # 3. Tạo các khung hình trực quan có tiêu đề
    khung_1 = tao_anh_chu_thich(anh_goc, "1. Anh ban dau")
    khung_2 = tao_anh_chu_thich(anh_xam, "2. Grayscale")
    khung_3 = tao_anh_chu_thich(anh_khu_nhieu, "3. Khu nhieu")
    khung_4 = tao_anh_chu_thich(anh_threshold, "4. Threshold")
    khung_5 = tao_anh_chu_thich(anh_ocr, "5. Dua vao OCR")

    # Ghép hàng 1: Bước 1, 2, 3
    hang_1 = np.hstack([khung_1, khung_2, khung_3])

    # Ghép hàng 2: Bước 4, 5 và một ô hiển thị kết quả chữ
    o_ket_qua = np.ones_like(khung_1) * 255
    cv2.rectangle(o_ket_qua, (0, 0), (o_ket_qua.shape[1], 30), (0, 128, 0), -1)
    cv2.putText(o_ket_qua, "Ket qua OCR", (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    
    # Hiển thị chuỗi kết quả to rõ ở giữa ô
    chuoi_hien_thi = ket_qua if ket_qua else "(Khong nhan dien duoc)"
    cv2.putText(o_ket_qua, chuoi_hien_thi, (20, 85), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 180), 2, cv2.LINE_AA)
    cv2.rectangle(o_ket_qua, (0, 0), (o_ket_qua.shape[1] - 1, o_ket_qua.shape[0] - 1), (180, 180, 180), 1)

    hang_2 = np.hstack([khung_4, khung_5, o_ket_qua])

    # Ghép thành ảnh tổng thể 2 hàng
    anh_tong_hop = np.vstack([hang_1, hang_2])

    # Lưu ra file ảnh để người dùng xem lại bất cứ lúc nào
    ten_file_luu = "ket_qua_truc_quan.png"
    cv2.imwrite(ten_file_luu, anh_tong_hop)
    print(f"[V] Đã lưu bảng so sánh 5 bước xử lý vào file: {ten_file_luu}")

    # Hiển thị cửa sổ OpenCV nếu có màn hình
    try:
        cv2.imshow("Giao Dien Kiem Tra Xu Ly CAPTCHA - 5 Buoc", anh_tong_hop)
        print("[i] Nhấn phím bất kỳ trên cửa sổ ảnh để tiếp tục...")
        cv2.waitKey(1000)  # Đợi 1 giây trong chế độ tự động
        cv2.destroyAllWindows()
    except Exception:
        # Trong môi trường không có GUI display thì bỏ qua không báo lỗi
        pass

    return ket_qua


def main():
    """Hàm chính: Hiển thị menu cho người dùng chọn hoặc nhập ảnh."""
    print("*" * 65)
    print("       CHƯƠNG TRÌNH KIỂM TRA TRỰC QUAN CAPTCHA OCR PYTHON       ")
    print("*" * 65)

    danh_sach_mau = [
        "captcha_test/captcha.png",
        "captcha_test/tets1.png",
        "test_dataset/sample_02.png"
    ]

    # Nếu người dùng truyền đường dẫn trực tiếp qua dòng lệnh
    if len(sys.argv) > 1:
        duong_dan = sys.argv[1]
        kiem_tra_anh_captcha(duong_dan)
        return

    # Nếu chạy bình thường, kiểm tra lần lượt các ảnh mẫu có sẵn
    print("\nDanh sách các ảnh CAPTCHA mẫu có trong hệ thống:")
    for idx, path in enumerate(danh_sach_mau, 1):
        trang_thai = "Có sẵn" if os.path.exists(path) else "Không tìm thấy"
        print(f"  {idx}. {path} ({trang_thai})")

    print("\n--- Đang tiến hành kiểm tra tự động các ảnh mẫu ---")
    for path in danh_sach_mau:
        if os.path.exists(path):
            kiem_tra_anh_captcha(path)


if __name__ == "__main__":
    main()
