"""
File: giao_dien_kiem_tra.py
Mục đích:
    Giao diện kiểm tra trực quan và đánh giá sâu chất lượng hình ảnh CAPTCHA OCR:
    1. Kiểm tra ảnh đầu vào:
       - Kích thước ảnh gốc (W x H) và số pixel.
       - Đo độ mờ bằng toán tử Laplacian (Laplacian Variance).
       - Đo độ tương phản RMS (std) và dải sáng tối (Max - Min).
       - Phát hiện ảnh bị nén, giảm chất lượng hoặc quá nhỏ.
    2. So sánh trực quan và phóng to chi tiết (Zoom View):
       - Hiển thị ảnh gốc và ảnh đã tiền xử lý cạnh nhau.
       - Cận cảnh phóng to nét chữ (Zoom 3x) để soi từng pixel, kiểm tra nét bị đứt/răng cưa.
       - Hiển thị kích thước trước và sau xử lý (W1 x H1 -> W2 x H2).
    3. Quy trình 5 bước kinh điển:
       - 1. Ảnh ban đầu -> 2. Grayscale -> 3. Khử nhiễu -> 4. Threshold -> 5. Đưa vào OCR.
    4. Thống kê, ghi lịch sử và xuất CSV:
       - Tự động ghi nhận lịch sử kiểm thử và xuất file lich_su_kiem_tra.csv.
       - Đo thời gian xử lý chính xác và trích xuất độ tin cậy Confidence thực tế.
       - Không tự tạo đáp án hoặc đánh dấu nhận diện thành công khi chưa có căn cứ.
"""

import os
import sys
import time
import csv
import cv2
import numpy as np

# Đảm bảo in tiếng Việt trên console Windows chuẩn Unicode
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import ocr_utils

# Bảng lưu trữ lịch sử kiểm thử trong phiên chạy
LICH_SU_KIEM_TRA = []


def tao_anh_chu_thich(anh, tieu_de, chieu_rong=260, chieu_cao=110):
    """
    Chuẩn hóa kích thước ảnh và chèn tiêu đề tiếng Việt lên trên khung ảnh.
    Đầu vào:
        anh: Mảng ảnh OpenCV (màu hoặc xám).
        tieu_de: Chuỗi tiêu đề hiển thị bên trên.
        chieu_rong, chieu_cao: Kích thước khung chuẩn.
    Xử lý:
        - Nếu là ảnh xám thì chuyển sang BGR để hiển thị đồng bộ.
        - Resize ảnh vừa với khung chuẩn bằng INTER_NEAREST.
        - Tạo dải banner màu xanh xám phía trên và viết chữ tiêu đề.
    Đầu ra:
        Ảnh khung hình chuẩn có tiêu đề.
    """
    if anh is None:
        khung_rong = np.ones((chieu_cao + 35, chieu_rong, 3), dtype=np.uint8) * 240
        cv2.putText(khung_rong, "(Rong)", (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 200), 2)
        return khung_rong

    if len(anh.shape) == 2:
        anh_mau = cv2.cvtColor(anh, cv2.COLOR_GRAY2BGR)
    else:
        anh_mau = anh.copy()

    anh_resized = cv2.resize(anh_mau, (chieu_rong, chieu_cao), interpolation=cv2.INTER_NEAREST)

    # Tạo khung bao gồm dải tiêu đề 35px phía trên
    khung = np.ones((chieu_cao + 35, chieu_rong, 3), dtype=np.uint8) * 245

    # Dải màu tiêu đề phía trên
    cv2.rectangle(khung, (0, 0), (chieu_rong, 30), (50, 50, 50), -1)

    # Chữ tiêu đề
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

    khung[35:chieu_cao + 35, 0:chieu_rong] = anh_resized
    cv2.rectangle(khung, (0, 0), (chieu_rong - 1, chieu_cao + 34), (180, 180, 180), 1)

    return khung


def tao_bang_so_sanh_va_zoom(anh_goc, anh_da_xu_ly, chat_luong, ket_qua_ocr, conf, tg_ms, chieu_rong=1050, chieu_cao=390, he_so_zoom=3):
    """
    Tạo bảng so sánh ảnh gốc vs ảnh sau tiền xử lý kèm chế độ phóng to chi tiết (Zoom View):
    - Đặt ảnh gốc và ảnh đã xử lý cạnh nhau.
    - Cận cảnh phóng to chi tiết (Zoom View he_so_zoom) soi nét từng pixel.
    - Hiển thị kích thước trước và sau xử lý (W1 x H1 -> W2 x H2).
    - Bảng thông số đo đạc chất lượng: Độ mờ, tương phản, cảnh báo nén/giảm chất lượng.
    """
    canvas = np.ones((chieu_cao, chieu_rong, 3), dtype=np.uint8) * 248

    # Banner tiêu đề chính
    cv2.rectangle(canvas, (0, 0), (chieu_rong, 36), (45, 52, 54), -1)
    cv2.putText(canvas, "SO SANH CHAT LUONG: ANH GOC vs ANH DA XU LY OCR (CAN CANH ZOOM 3X)",
                (15, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)

    w_box, h_box = 320, 105
    y1 = 54

    # 1. Khung Ảnh Gốc (Bên trái)
    x1 = 20
    cv2.rectangle(canvas, (x1, y1), (x1 + w_box, y1 + h_box), (235, 235, 235), -1)
    cv2.rectangle(canvas, (x1, y1), (x1 + w_box, y1 + h_box), (180, 180, 180), 1)

    h_g, w_g = anh_goc.shape[:2]
    ty_le_g = min(float(w_box - 12) / w_g, float(h_box - 12) / h_g)
    rw_g, rh_g = max(1, int(w_g * ty_le_g)), max(1, int(h_g * ty_le_g))
    anh_g_resize = cv2.resize(anh_goc, (rw_g, rh_g), interpolation=cv2.INTER_NEAREST)
    if len(anh_g_resize.shape) == 2:
        anh_g_resize = cv2.cvtColor(anh_g_resize, cv2.COLOR_GRAY2BGR)

    ox1 = x1 + (w_box - rw_g) // 2
    oy1 = y1 + (h_box - rh_g) // 2
    canvas[oy1:oy1 + rh_g, ox1:ox1 + rw_g] = anh_g_resize
    cv2.putText(canvas, f"1. ANH GOC ({w_g}x{h_g} px - Mau BGR)", (x1, y1 - 6),
                cv2.FONT_HERSHEY_SIMPLEX, 0.42, (30, 30, 30), 1, cv2.LINE_AA)

    # 2. Khung Ảnh Sau Tiền Xử Lý (Ở giữa)
    x2 = 365
    cv2.rectangle(canvas, (x2, y1), (x2 + w_box, y1 + h_box), (255, 255, 255), -1)
    cv2.rectangle(canvas, (x2, y1), (x2 + w_box, y1 + h_box), (180, 180, 180), 1)

    h_x, w_x = anh_da_xu_ly.shape[:2]
    ty_le_x = min(float(w_box - 12) / w_x, float(h_box - 12) / h_x)
    rw_x, rh_x = max(1, int(w_x * ty_le_x)), max(1, int(h_x * ty_le_x))
    anh_x_resize = cv2.resize(anh_da_xu_ly, (rw_x, rh_x), interpolation=cv2.INTER_NEAREST)
    if len(anh_x_resize.shape) == 2:
        anh_x_resize = cv2.cvtColor(anh_x_resize, cv2.COLOR_GRAY2BGR)

    ox2 = x2 + (w_box - rw_x) // 2
    oy2 = y1 + (h_box - rh_x) // 2
    canvas[oy2:oy2 + rh_x, ox2:ox2 + rw_x] = anh_x_resize
    cv2.putText(canvas, f"2. ANH SAU XU LY ({w_x}x{h_x} px - Nen sang chu den)", (x2, y1 - 6),
                cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 120, 0), 1, cv2.LINE_AA)

    # 3. Khung Kết Quả OCR (Bên phải)
    x3 = 710
    cv2.rectangle(canvas, (x3, y1), (x3 + w_box, y1 + h_box), (255, 255, 255), -1)
    cv2.rectangle(canvas, (x3, y1), (x3 + w_box, y1 + 26), (46, 204, 113), -1)
    cv2.putText(canvas, "KET QUA OCR THUC TE (TESSERACT / TROCR)", (x3 + 8, y1 + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (255, 255, 255), 1, cv2.LINE_AA)

    txt_show = ket_qua_ocr if ket_qua_ocr else "(Khong nhan dien duoc)"
    c_color = (0, 0, 180) if ket_qua_ocr else (0, 0, 255)
    cv2.putText(canvas, txt_show, (x3 + 12, y1 + 64), cv2.FONT_HERSHEY_SIMPLEX, 0.95, c_color, 2, cv2.LINE_AA)

    cv2.putText(canvas, f"Do tin cay (Conf): {conf:.1f}%", (x3 + 12, y1 + 92), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (60, 60, 60), 1, cv2.LINE_AA)
    cv2.putText(canvas, f"Thoi gian: {tg_ms:.1f}ms", (x3 + 180, y1 + 92), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (60, 60, 60), 1, cv2.LINE_AA)
    cv2.rectangle(canvas, (x3, y1), (x3 + w_box, y1 + h_box), (180, 180, 180), 1)

    # 4. Hàng dưới: Cận cảnh Zoom soi nét ký tự
    y_zoom = 185
    cv2.putText(canvas, f"3. CAN CANH PHONG TO (ZOOM {he_so_zoom}X) SOI NET TUNG PIXEL:", (20, y_zoom),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (40, 40, 40), 1, cv2.LINE_AA)

    yz1 = y_zoom + 10
    h_z = 95

    # Zoom Ảnh Gốc
    xz1 = 20
    cv2.rectangle(canvas, (xz1, yz1), (xz1 + w_box, yz1 + h_z), (235, 235, 235), -1)
    cy, cx = h_g // 2, w_g // 2
    crop_h = max(1, min(h_g, h_z // he_so_zoom))
    crop_w = max(1, min(w_g, w_box // he_so_zoom))
    y_start = max(0, cy - crop_h // 2)
    x_start = max(0, cx - crop_w // 2)
    patch_g = anh_goc[y_start:y_start + crop_h, x_start:x_start + crop_w]
    if patch_g.size > 0:
        patch_g_zoom = cv2.resize(patch_g, (w_box - 4, h_z - 4), interpolation=cv2.INTER_NEAREST)
        if len(patch_g_zoom.shape) == 2:
            patch_g_zoom = cv2.cvtColor(patch_g_zoom, cv2.COLOR_GRAY2BGR)
        canvas[yz1 + 2:yz1 + 2 + patch_g_zoom.shape[0], xz1 + 2:xz1 + 2 + patch_g_zoom.shape[1]] = patch_g_zoom
    cv2.rectangle(canvas, (xz1, yz1), (xz1 + w_box, yz1 + h_z), (180, 180, 180), 1)
    cv2.putText(canvas, "Zoom Goc (Pixel goc)", (xz1 + 8, yz1 + h_z - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 0, 200), 1, cv2.LINE_AA)

    # Zoom Ảnh Xử Lý
    xz2 = 365
    cv2.rectangle(canvas, (xz2, yz1), (xz2 + w_box, yz1 + h_z), (255, 255, 255), -1)
    cy_x, cx_x = h_x // 2, w_x // 2
    crop_hx = max(1, min(h_x, h_z // 2))
    crop_wx = max(1, min(w_x, w_box // 2))
    yx_start = max(0, cy_x - crop_hx // 2)
    xx_start = max(0, cx_x - crop_wx // 2)
    patch_x = anh_da_xu_ly[yx_start:yx_start + crop_hx, xx_start:xx_start + crop_wx]
    if patch_x.size > 0:
        patch_x_zoom = cv2.resize(patch_x, (w_box - 4, h_z - 4), interpolation=cv2.INTER_NEAREST)
        if len(patch_x_zoom.shape) == 2:
            patch_x_zoom = cv2.cvtColor(patch_x_zoom, cv2.COLOR_GRAY2BGR)
        canvas[yz1 + 2:yz1 + 2 + patch_x_zoom.shape[0], xz2 + 2:xz2 + 2 + patch_x_zoom.shape[1]] = patch_x_zoom
    cv2.rectangle(canvas, (xz2, yz1), (xz2 + w_box, yz1 + h_z), (180, 180, 180), 1)
    cv2.putText(canvas, "Zoom Xu Ly (Min mang, khong lem den)", (xz2 + 8, yz1 + h_z - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 120, 0), 1, cv2.LINE_AA)

    # 5. Khung Thông số Chất lượng ảnh (Bên phải dưới)
    xz3 = 710
    cv2.rectangle(canvas, (xz3, yz1), (xz3 + w_box, yz1 + h_z), (255, 255, 255), -1)
    cv2.rectangle(canvas, (xz3, yz1), (xz3 + w_box, yz1 + 22), (52, 152, 219), -1)
    cv2.putText(canvas, "THONG SO DANH GIA CHAT LUONG ANH", (xz3 + 8, yz1 + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (255, 255, 255), 1, cv2.LINE_AA)

    q_blur = chat_luong.get('do_mo_laplacian', 0.0)
    q_contrast = chat_luong.get('do_tuong_phan_std', 0.0)
    q_qual = chat_luong.get('chat_luong_tong_the', 'Trung bình')

    cv2.putText(canvas, f"- Do mo (Laplacian): {q_blur}", (xz3 + 8, yz1 + 38), cv2.FONT_HERSHEY_SIMPLEX, 0.37, (50, 50, 50), 1, cv2.LINE_AA)
    cv2.putText(canvas, f"- Tuong phan (RMS) : {q_contrast}", (xz3 + 8, yz1 + 56), cv2.FONT_HERSHEY_SIMPLEX, 0.37, (50, 50, 50), 1, cv2.LINE_AA)
    cv2.putText(canvas, f"- Kich thuoc: {w_g}x{h_g} -> {w_x}x{h_x} px", (xz3 + 8, yz1 + 74), cv2.FONT_HERSHEY_SIMPLEX, 0.37, (0, 100, 150), 1, cv2.LINE_AA)
    cv2.putText(canvas, f"- Danh gia: {q_qual}", (xz3 + 8, yz1 + 90), cv2.FONT_HERSHEY_SIMPLEX, 0.37, (0, 128, 0), 1, cv2.LINE_AA)
    cv2.rectangle(canvas, (xz3, yz1), (xz3 + w_box, yz1 + h_z), (180, 180, 180), 1)

    # 6. Banner Cảnh báo chất lượng phía dưới cùng
    canh_bao = chat_luong.get('canh_bao', [])
    cb_txt = "Canh bao: " + ("; ".join(canh_bao) if canh_bao else "Khong phat hien bat thuong. Chat luong anh dat tieu chuan.")
    cv2.rectangle(canvas, (20, chieu_cao - 45), (chieu_rong - 20, chieu_cao - 10), (242, 242, 242), -1)
    cv2.rectangle(canvas, (20, chieu_cao - 45), (chieu_rong - 20, chieu_cao - 10), (200, 200, 200), 1)
    cv2.putText(canvas, cb_txt[:120], (28, chieu_cao - 23), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (180, 0, 0) if canh_bao else (0, 120, 0), 1, cv2.LINE_AA)

    return canvas


def kiem_tra_anh_captcha(duong_dan_anh, ground_truth=None, he_so_zoom=3):
    """
    Thực hiện kiểm tra toàn diện một ảnh CAPTCHA và trực quan hóa kết quả:
    - Đánh giá chất lượng ảnh đầu vào: độ mờ, tương phản, độ sáng, cảnh báo nén/giảm chất lượng.
    - Hiển thị ảnh gốc và ảnh đã xử lý cạnh nhau.
    - Cho phép phóng to cận cảnh (Zoom View) quan sát chi tiết nét chữ.
    - Hiển thị kích thước ảnh trước và sau tiền xử lý.
    - Đo thời gian xử lý chính xác và trích xuất độ tin cậy thực tế.
    - Lưu file trực quan tổng hợp ket_qua_truc_quan.png và ghi vào lịch sử.
    """
    print("\n" + "=" * 70)
    print(f"[*] BẮT ĐẦU KIỂM TRA CHẤT LƯỢNG ẢNH: {duong_dan_anh}")
    print("=" * 70)

    # 1. Kiểm tra file tồn tại
    if not os.path.exists(duong_dan_anh):
        print(f"[!] THÔNG BÁO LỖI: Không tìm thấy file ảnh tại: '{duong_dan_anh}'")
        print("    Vui lòng kiểm tra lại đường dẫn và tên file.")
        return None

    # 2. Đọc ảnh gốc
    anh_goc = cv2.imread(duong_dan_anh)
    if anh_goc is None:
        print(f"[!] THÔNG BÁO LỖI: OpenCV không thể giải mã nội dung ảnh từ: '{duong_dan_anh}'")
        return None

    # 3. Đánh giá chất lượng ảnh đầu vào (Image Quality Assessment)
    thong_tin_chat_luong = ocr_utils.danh_gia_chat_luong_anh(anh_goc)

    print(f"[1] THÔNG TIN ẢNH ĐẦU VÀO:")
    print(f"    - Kích thước ảnh gốc       : {thong_tin_chat_luong['kich_thuoc']} ({thong_tin_chat_luong['tong_pixel']} pixels)")
    print(f"    - Số kênh màu              : {thong_tin_chat_luong['so_kenh']} kênh")
    print(f"    - Độ mờ (Laplacian Var)    : {thong_tin_chat_luong['do_mo_laplacian']} -> {thong_tin_chat_luong['danh_gia_do_mo']}")
    print(f"    - Độ tương phản (RMS std)  : {thong_tin_chat_luong['do_tuong_phan_std']} (Dải màu: {thong_tin_chat_luong['dai_sang_toi']}) -> {thong_tin_chat_luong['danh_gia_tuong_phan']}")
    print(f"    - Độ sáng trung bình       : {thong_tin_chat_luong['do_sang_tb']:.1f}")
    print(f"    - Đánh giá chất lượng      : {thong_tin_chat_luong['chat_luong_tong_the']}")
    if thong_tin_chat_luong['canh_bao']:
        print(f"    - Cảnh báo suy giảm        : {'; '.join(thong_tin_chat_luong['canh_bao'])}")

    # 4. Chạy quy trình giải mã OCR đã tối ưu
    t0 = time.perf_counter()
    ket_qua, cac_buoc = ocr_utils.giai_ma_captcha_toan_dien(duong_dan_anh)
    thoi_gian_xu_ly_ms = round((time.perf_counter() - t0) * 1000, 1)

    anh_xam = cac_buoc.get("anh_grayscale", anh_goc)
    anh_khu_nhieu = cac_buoc.get("anh_khu_nhieu", anh_goc)
    anh_threshold = cac_buoc.get("anh_threshold", anh_goc)
    anh_ocr = cac_buoc.get("anh_ocr", anh_goc)

    h_ocr, w_ocr = anh_ocr.shape[:2]

    # 5. Lấy độ tin cậy thực tế từ Tesseract (không gán 75% ảo)
    _, do_tin_cay = ocr_utils.nhan_dien_kem_do_tin_cay(anh_ocr)

    chinh_xac = None
    if ground_truth:
        chinh_xac = (ket_qua.strip().lower() == ground_truth.strip().lower())

    print("-" * 70)
    print(f"[2] KẾT QUẢ TIỀN XỬ LÝ & NHẬN DẠNG OCR:")
    print(f"    - Kích thước trước -> sau  : {thong_tin_chat_luong['kich_thuoc']} -> {w_ocr} x {h_ocr} px")
    print(f"    - Kết quả nhận diện OCR    : [{ket_qua if ket_qua else '(Không nhận diện được)'}]")
    print(f"    - Độ tin cậy thực tế (Conf): {do_tin_cay:.1f}%")
    print(f"    - Thời gian xử lý          : {thoi_gian_xu_ly_ms:.1f} ms (~{thoi_gian_xu_ly_ms / 1000:.3f} s)")
    if ground_truth:
        status_str = "[ĐÚNG]" if chinh_xac else "[SAI]"
        print(f"    - Đáp án chuẩn (Ground Truth): '{ground_truth}' -> {status_str}")
    print("=" * 70)

    # 6. Ghi vào lịch sử kiểm thử
    ban_ghi = {
        "thoi_gian": time.strftime("%Y-%m-%d %H:%M:%S"),
        "duong_dan": duong_dan_anh,
        "ten_file": os.path.basename(duong_dan_anh),
        "kich_thuoc_goc": thong_tin_chat_luong["kich_thuoc"],
        "kich_thuoc_ocr": f"{w_ocr}x{h_ocr}",
        "do_mo_laplacian": thong_tin_chat_luong["do_mo_laplacian"],
        "do_tuong_phan": thong_tin_chat_luong["do_tuong_phan_std"],
        "ket_qua_ocr": ket_qua,
        "do_tin_cay": do_tin_cay,
        "thoi_gian_ms": thoi_gian_xu_ly_ms,
        "dap_an_chuan": ground_truth or "",
        "chinh_xac": chinh_xac if chinh_xac is not None else "",
        "canh_bao": "; ".join(thong_tin_chat_luong["canh_bao"])
    }
    LICH_SU_KIEM_TRA.append(ban_ghi)

    # 7. Ghép thành bức tranh trực quan chuyên nghiệp
    # Hàng 1: Quy trình 5 bước kinh điển (Hiển thị đầy đủ 5 bước, nền sáng chữ tối, không bị đen)
    w_step, h_step = 210, 95
    khung_1 = tao_anh_chu_thich(anh_goc, f"1. Goc ({thong_tin_chat_luong['kich_thuoc']})", chieu_rong=w_step, chieu_cao=h_step)
    khung_2 = tao_anh_chu_thich(anh_xam, "2. Grayscale (Lanczos)", chieu_rong=w_step, chieu_cao=h_step)
    khung_3 = tao_anh_chu_thich(anh_khu_nhieu, "3. Bilateral (Loc min)", chieu_rong=w_step, chieu_cao=h_step)
    khung_4 = tao_anh_chu_thich(anh_threshold, "4. Tach chu (Nen sang)", chieu_rong=w_step, chieu_cao=h_step)
    khung_5 = tao_anh_chu_thich(anh_ocr, f"5. Chuan OCR ({w_ocr}x{h_ocr})", chieu_rong=w_step, chieu_cao=h_step)

    # Ghép đầy đủ 5 bước thành dải trên
    hang_5_buoc = np.hstack([khung_1, khung_2, khung_3, khung_4, khung_5])

    # Hàng 2: Bảng so sánh cạnh nhau & Zoom cận cảnh
    bang_so_sanh = tao_bang_so_sanh_va_zoom(
        anh_goc, anh_threshold, thong_tin_chat_luong,
        ket_qua, do_tin_cay, thoi_gian_xu_ly_ms,
        chieu_rong=hang_5_buoc.shape[1],
        chieu_cao=390,
        he_so_zoom=he_so_zoom
    )

    # Ghép hàng 5 bước + Bảng so sánh
    anh_tong_hop = np.vstack([hang_5_buoc, bang_so_sanh])

    # Lưu ra file ảnh
    ten_file_luu = "ket_qua_truc_quan.png"
    cv2.imwrite(ten_file_luu, anh_tong_hop)
    print(f"[V] Đã lưu bảng so sánh chất lượng ảnh và zoom chi tiết vào file: {ten_file_luu}")

    # Hiển thị OpenCV GUI nếu có màn hình
    try:
        cv2.imshow("Kiem Tra Chat Luong Anh CAPTCHA - Side-by-Side & Zoom", anh_tong_hop)
        print("[i] Đang mở cửa sổ trực quan (tự đóng sau 1 giây hoặc nhấn phím bất kỳ)...")
        cv2.waitKey(1000)
        cv2.destroyAllWindows()
    except Exception:
        pass

    return ket_qua


def xuat_lich_su_csv(ten_file="lich_su_kiem_tra.csv"):
    """
    Xuất toàn bộ lịch sử kiểm thử trong phiên ra file CSV.
    """
    if not LICH_SU_KIEM_TRA:
        print("[i] Lịch sử kiểm thử hiện đang rỗng, không có dữ liệu để xuất.")
        return

    truong_du_lieu = [
        "thoi_gian", "ten_file", "duong_dan", "kich_thuoc_goc", "kich_thuoc_ocr",
        "do_mo_laplacian", "do_tuong_phan", "ket_qua_ocr", "do_tin_cay",
        "thoi_gian_ms", "dap_an_chuan", "chinh_xac", "canh_bao"
    ]
    try:
        with open(ten_file, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=truong_du_lieu)
            writer.writeheader()
            for row in LICH_SU_KIEM_TRA:
                writer.writerow(row)
        print(f"[V] Đã xuất {len(LICH_SU_KIEM_TRA)} bản ghi kiểm thử ra file: {ten_file}")
    except Exception as e:
        print(f"[!] Lỗi khi xuất file CSV: {e}")


def in_thong_ke_ket_qua():
    """
    In bảng thống kê tổng hợp kết quả kiểm thử và chất lượng ảnh.
    """
    if not LICH_SU_KIEM_TRA:
        return

    tong = len(LICH_SU_KIEM_TRA)
    tong_tg = sum(r["thoi_gian_ms"] for r in LICH_SU_KIEM_TRA)
    tong_conf = sum(r["do_tin_cay"] for r in LICH_SU_KIEM_TRA)
    tong_mo = sum(r.get("do_mo_laplacian", 0.0) for r in LICH_SU_KIEM_TRA)
    tong_tp = sum(r.get("do_tuong_phan", 0.0) for r in LICH_SU_KIEM_TRA)

    co_nhan = [r for r in LICH_SU_KIEM_TRA if r["dap_an_chuan"]]
    so_dung = sum(1 for r in co_nhan if r["chinh_xac"] is True)

    print("\n" + "=" * 70)
    print("                    BẢNG THỐNG KÊ TỔNG HỢP KIỂM THỬ                     ")
    print("=" * 70)
    print(f" * Tổng số ảnh đã kiểm tra     : {tong} ảnh")
    print(f" * Thời gian xử lý trung bình  : {tong_tg / tong:.1f} ms/ảnh")
    print(f" * Độ tin cậy trung bình (Conf): {tong_conf / tong:.1f} %")
    print(f" * Độ mờ trung bình (Laplacian): {tong_mo / tong:.1f}")
    print(f" * Tương phản trung bình (std) : {tong_tp / tong:.1f}")
    if co_nhan:
        tl_dung = (so_dung / len(co_nhan)) * 100.0
        print(f" * Số ảnh có nhãn kiểm thử     : {len(co_nhan)} ảnh")
        print(f" * Số ảnh nhận diện đúng       : {so_dung}/{len(co_nhan)} ({tl_dung:.1f}%)")
    print("=" * 70)


def main():
    """Hàm chính: Kiểm tra ảnh mẫu và xuất báo cáo chất lượng."""
    print("*" * 70)
    print("   CHƯƠNG TRÌNH KIỂM TRA SÂU CHẤT LƯỢNG HÌNH ẢNH CAPTCHA OCR   ")
    print("*" * 70)

    danh_sach_mau = [
        "captcha_test/captcha.png",
        "test_dataset/captcha_cropped/11.png",
        "test_dataset/captcha_cropped/0.png"
    ]

    # Xử lý cờ dòng lệnh
    if len(sys.argv) > 1:
        arg = sys.argv[1]
        if arg in ["--csv", "-csv", "csv"]:
            xuat_lich_su_csv()
            return
        elif os.path.exists(arg):
            zoom_val = 3
            if len(sys.argv) > 3 and sys.argv[2] in ["--zoom", "-z"]:
                zoom_val = int(sys.argv[3])
            kiem_tra_anh_captcha(arg, he_so_zoom=zoom_val)
            xuat_lich_su_csv()
            in_thong_ke_ket_qua()
            return

    # Nếu chạy mặc định, kiểm tra lần lượt các ảnh mẫu
    print("\nDanh sách các ảnh CAPTCHA mẫu kiểm tra:")
    for idx, path in enumerate(danh_sach_mau, 1):
        trang_thai = "Có sẵn" if os.path.exists(path) else "Không tìm thấy"
        print(f"  {idx}. {path} ({trang_thai})")

    print("\n--- Đang tiến hành kiểm tra sâu các ảnh mẫu ---")
    for path in danh_sach_mau:
        if os.path.exists(path):
            kiem_tra_anh_captcha(path)

    # Tự động xuất CSV và in thống kê
    xuat_lich_su_csv("lich_su_kiem_tra.csv")
    in_thong_ke_ket_qua()


if __name__ == "__main__":
    main()
