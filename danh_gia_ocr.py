"""
File: danh_gia_ocr.py
Mục đích:
    Đánh giá độ chính xác thực tế của hệ thống nhận diện CAPTCHA OCR trên bộ ảnh kiểm thử:
    - Số ảnh nhận diện đúng hoàn toàn.
    - Số ảnh nhận diện sai.
    - Tỷ lệ nhận diện chính xác toàn chuỗi (Accuracy = đúng / tổng * 100%).
    - Tỷ lệ nhận diện chính xác từng ký tự.
    - Phân tích những ký tự thường xuyên bị nhầm lẫn (O/0, I/1, S/5, B/8, Z/2, G/6).
    - Đo thời gian xử lý và nhận diện trung bình.
"""

import os
import sys
import time
import json

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import ocr_utils


def tinh_do_chinh_xac_ky_tu(chuoi_chuan, chuoi_du_doan):
    """
    Tính tỉ lệ phần trăm ký tự khớp nhau giữa chuỗi chuẩn và chuỗi dự đoán.
    Đầu vào:
        chuoi_chuan: Đáp án ground truth.
        chuoi_du_doan: Kết quả OCR.
    Xử lý:
        So sánh từng vị trí ký tự tương ứng.
    Đầu ra:
        (so_ky_tu_dung, tong_so_ky_tu)
    """
    so_ky_tu_dung = 0
    do_dai_so_sanh = min(len(chuoi_chuan), len(chuoi_du_doan))

    for i in range(do_dai_so_sanh):
        if chuoi_chuan[i] == chuoi_du_doan[i]:
            so_ky_tu_dung += 1

    tong_ky_tu = max(len(chuoi_chuan), len(chuoi_du_doan))
    return so_ky_tu_dung, tong_ky_tu


def danh_gia_toan_bo_he_thong():
    thu_muc_test = "test_dataset"
    file_nhan = os.path.join(thu_muc_test, "ground_truth.json")

    if not os.path.exists(file_nhan):
        print(f"[!] Lỗi: Chưa tìm thấy file nhãn chuẩn '{file_nhan}'. Vui lòng chạy 'tao_bo_kiem_thu.py' trước.")
        return

    with open(file_nhan, "r", encoding="utf-8") as f:
        du_lieu_test = json.load(f)

    tong_so_anh = len(du_lieu_test)
    so_anh_dung_hoan_toan = 0
    so_anh_sai = 0

    tong_ky_tu_dung = 0
    tong_ky_tu_toan_bo = 0

    tong_thoi_gian = 0.0

    # Bảng theo dõi các cặp ký tự dễ nhầm lẫn
    cac_cap_de_nham = [
        ("O", "0"), ("I", "1"), ("S", "5"),
        ("B", "8"), ("Z", "2"), ("G", "6")
    ]
    thong_ke_nham_lan = {f"{c1}/{c2}": 0 for c1, c2 in cac_cap_de_nham}

    print("\n" + "=" * 80)
    print("                BÁO CÁO ĐÁNH GIÁ ĐỘ CHÍNH XÁC CAPTCHA OCR PYTHON                ")
    print("=" * 80)
    print(f"{'TÊN FILE':<16} | {'ĐÁP ÁN CHUẨN':<14} | {'DỰ ĐOÁN OCR':<14} | {'THỜI GIAN':<10} | {'TRẠNG THÁI':<12}")
    print("-" * 80)

    for ten_file, thong_tin in du_lieu_test.items():
        duong_dan_anh = os.path.join(thu_muc_test, ten_file)
        dap_an_chuan = thong_tin["ground_truth"]

        if not os.path.exists(duong_dan_anh):
            print(f"{ten_file:<16} | {dap_an_chuan:<14} | {'(Khong tim thay)':<14} | {'-':<10} | {'BỎ QUA':<12}")
            continue

        # Đo thời gian xử lý thực tế
        thoi_gian_bat_dau = time.time()
        du_doan, _ = ocr_utils.giai_ma_captcha_toan_dien(duong_dan_anh)
        thoi_gian_chay = time.time() - thoi_gian_bat_dau
        tong_thoi_gian += thoi_gian_chay

        # So sánh toàn chuỗi
        la_dung = (du_doan == dap_an_chuan)
        if la_dung:
            so_anh_dung_hoan_toan += 1
            trang_thai = "[CHÍNH XÁC]"
        else:
            so_anh_sai += 1
            trang_thai = "[SAI LỆCH]"

        # Tính độ chính xác từng ký tự
        ky_tu_dung, tong_kt = tinh_do_chinh_xac_ky_tu(dap_an_chuan, du_doan)
        tong_ky_tu_dung += ky_tu_dung
        tong_ky_tu_toan_bo += tong_kt

        # Kiểm tra xem có nhầm lẫn giữa các cặp O/0, I/1, S/5, B/8, Z/2, G/6 không
        for c1, c2 in cac_cap_de_nham:
            cap_key = f"{c1}/{c2}"
            if (c1 in dap_an_chuan and c2 in du_doan) or (c2 in dap_an_chuan and c1 in du_doan):
                thong_ke_nham_lan[cap_key] += 1

        print(f"{ten_file:<16} | {dap_an_chuan:<14} | {du_doan:<14} | {thoi_gian_chay * 1000:6.1f} ms  | {trang_thai:<12}")

    # ==============================================================================
    # TỔNG KẾT VÀ TÍNH CHỈ SỐ THEO CÔNG THỨC YÊU CẦU
    # ==============================================================================
    ti_le_chinh_xac_chuoi = (so_anh_dung_hoan_toan / float(tong_so_anh)) * 100.0 if tong_so_anh > 0 else 0.0
    ti_le_chinh_xac_ky_tu = (tong_ky_tu_dung / float(tong_ky_tu_toan_bo)) * 100.0 if tong_ky_tu_toan_bo > 0 else 0.0
    thoi_gian_trung_binh_ms = (tong_thoi_gian / float(tong_so_anh)) * 1000.0 if tong_so_anh > 0 else 0.0

    print("=" * 80)
    print("                             KẾT QUẢ TỔNG QUAN                                  ")
    print("=" * 80)
    print(f" 1. Tổng số ảnh kiểm thử                : {tong_so_anh} ảnh")
    print(f" 2. Số ảnh nhận diện đúng hoàn toàn     : {so_anh_dung_hoan_toan} ảnh")
    print(f" 3. Số ảnh nhận diện sai                : {so_anh_sai} ảnh")
    print(f" 4. TỶ LỆ CHÍNH XÁC TOÀN CHUỖI (Accuracy): {ti_le_chinh_xac_chuoi:.2f} %")
    print(f"    (Công thức: Đúng hoàn toàn / Tổng ảnh * 100%)")
    print(f" 5. TỶ LỆ CHÍNH XÁC TỪNG KÝ TỰ          : {ti_le_chinh_xac_ky_tu:.2f} %")
    print(f" 6. Thời gian xử lý trung bình mỗi ảnh  : {thoi_gian_trung_binh_ms:.1f} ms (~{thoi_gian_trung_binh_ms / 1000:.2f} s)")
    print("-" * 80)
    print(" 7. Thống kê số lần nhầm lẫn các cặp ký tự dễ nhầm:")
    co_nham_lan = False
    for cap, so_lan in thong_ke_nham_lan.items():
        if so_lan > 0:
            print(f"    - Cặp {cap}: nhầm {so_lan} lần")
            co_nham_lan = True
    if not co_nham_lan:
        print("    (Không phát hiện nhầm lẫn đáng kể giữa các cặp ký tự này)")
    print("=" * 80)


if __name__ == "__main__":
    danh_gia_toan_bo_he_thong()
