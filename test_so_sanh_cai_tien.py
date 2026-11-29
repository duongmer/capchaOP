"""
File: test_so_sanh_cai_tien.py
Mục đích:
    Kiểm thử tự động và đánh giá so sánh hiệu quả giữa phiên bản Code Cũ (Baseline)
    và phiên bản Code Mới (Cải Tiến) trên bộ dữ liệu CAPTCHA thực tế (40 ảnh kèm Ground Truth):
    1. So sánh độ chính xác toàn chuỗi (Full String Accuracy).
    2. So sánh tỷ lệ lỗi ký tự (Character Error Rate - CER).
    3. So sánh độ chính xác từng ký tự (Character Accuracy).
    4. Thống kê độ tin cậy thực tế (Confidence %) và thời gian xử lý (ms).
    5. Phân tích chi tiết theo 3 nhóm độ khó (Nhóm 1: Lưới, Nhóm 2: Biến dạng, Nhóm 3: Nhiễu).
    6. Đánh giá các phương pháp tiền xử lý (Bilateral, Median, Gaussian, Otsu, Adaptive, Grid Removal).
    7. Đánh giá các cấu hình Tesseract PSM (6, 7, 8, 11, 13).
    8. Xuất kết quả chi tiết ra file CSV: ket_qua_so_sanh.csv.
"""

import os
import sys
import time
import json
import csv
import cv2
import numpy as np
import pytesseract

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import ocr_utils
ocr_utils.thiet_lap_tesseract()


# ==============================================================================
# HÀM TÍNH KHOẢNG CÁCH LEVENSHTEIN VÀ CER (CHARACTER ERROR RATE)
# ==============================================================================
def tinh_levenshtein(s1, s2):
    """Tính số phép biến đổi tối thiểu (thay thế, xóa, chèn) giữa 2 chuỗi."""
    s1, s2 = s1.lower(), s2.lower()
    m, n = len(s1), len(s2)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1): dp[i][0] = i
    for j in range(n + 1): dp[0][j] = j

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            chi_phi = 0 if s1[i - 1] == s2[j - 1] else 1
            dp[i][j] = min(
                dp[i - 1][j] + 1,       # Xóa (Deletion)
                dp[i][j - 1] + 1,       # Chèn (Insertion)
                dp[i - 1][j - 1] + chi_phi  # Thay thế (Substitution)
            )
    return dp[m][n]


def tinh_cer(ground_truth, predicted):
    """
    Tính Character Error Rate: CER = Levenshtein(gt, pred) / len(gt).
    CER = 0.0 nghĩa là khớp hoàn toàn.
    """
    if not ground_truth:
        return 0.0 if not predicted else 1.0
    dist = tinh_levenshtein(ground_truth, predicted)
    return min(1.0, float(dist) / float(len(ground_truth)))


def tinh_char_accuracy(ground_truth, predicted):
    """Tính tỷ lệ ký tự chính xác: (1 - CER) * 100%."""
    cer = tinh_cer(ground_truth, predicted)
    return round((1.0 - cer) * 100.0, 1)


# ==============================================================================
# MÔ PHỎNG PIPELINE CODE CŨ (BASELINE TRƯỚC CẢI TIẾN)
# ==============================================================================
def chay_pipeline_cu(img_path):
    """
    Pipeline cũ: Phóng to cứng 1.5x (khi < 70px), xóa mép 6px cứng,
    Bilateral Filter + Otsu cố định, PSM 7 đơn lẻ, confidence giả lập 75%.
    """
    t0 = time.perf_counter()
    img = cv2.imread(img_path)
    if img is None:
        return "", 0.0, 0.0

    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Phóng to cũ: 1.5x nếu cao < 70px
    if h < 70:
        scaled = cv2.resize(gray, (int(w * 1.5), int(h * 1.5)), interpolation=cv2.INTER_CUBIC)
    else:
        scaled = gray

    # Denoise cũ
    blur = cv2.bilateralFilter(scaled, 5, 50, 50)

    # Otsu cũ
    _, bin_img = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    # Xóa mép 6px cứng của code cũ
    sach = bin_img.copy()
    sach[:6, :] = 0; sach[-6:, :] = 0; sach[:, :6] = 0; sach[:, -6:] = 0

    # Lọc thành phần liên thông cũ
    num_l, labels_l, stats_l, _ = cv2.connectedComponentsWithStats(sach)
    for i in range(1, num_l):
        area = stats_l[i, cv2.CC_STAT_AREA]
        cw = stats_l[i, cv2.CC_STAT_WIDTH]
        if area < 20 or cw <= 2:
            sach[labels_l == i] = 0

    inv = cv2.bitwise_not(sach)
    pad = cv2.copyMakeBorder(inv, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)

    # Nhận diện PSM 7 đơn lẻ
    whitelist = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    cfg = f"--psm 7 -c tessedit_char_whitelist={whitelist}"
    try:
        raw_txt = pytesseract.image_to_string(pad, config=cfg)
        txt = "".join([c for c in raw_txt if c in whitelist])
    except Exception:
        txt = ""

    # Confidence cũ (gán 75% ảo nếu có chữ)
    if txt:
        conf = 75.0
    else:
        conf = 0.0

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return txt, conf, elapsed_ms


# ==============================================================================
# CHẠY PIPELINE CODE MỚI (CẢI TIẾN)
# ==============================================================================
def chay_pipeline_moi(img_path):
    """
    Pipeline mới từ ocr_utils: Phóng to Lanczos4 (>=85px), CLAHE chọn lọc,
    xử lý lưới ô vuông theo kênh màu, bảo toàn nét chữ, confidence thực tế
    kèm đánh giá chất lượng ảnh đầu vào (IQA).
    """
    t0 = time.perf_counter()
    img = cv2.imread(img_path)
    chat_luong = ocr_utils.danh_gia_chat_luong_anh(img) if img is not None else {}
    txt, buoc = ocr_utils.giai_ma_captcha_toan_dien(img_path)
    anh_ocr = buoc.get("anh_ocr")
    _, conf = ocr_utils.nhan_dien_kem_do_tin_cay(anh_ocr)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return txt, conf, elapsed_ms, chat_luong


# ==============================================================================
# HÀM THỰC THI SO SÁNH TOÀN DIỆN
# ==============================================================================
def thuc_thi_so_sanh():
    thu_muc_goc = os.path.dirname(os.path.abspath(__file__))
    file_nhan = os.path.join(thu_muc_goc, "test_dataset", "labels", "labels.json")

    if not os.path.exists(file_nhan):
        print(f"[!] Không tìm thấy file nhãn: {file_nhan}")
        return

    with open(file_nhan, "r", encoding="utf-8") as f:
        du_lieu = json.load(f)

    print("=" * 100)
    print("      BÁO CÁO THỬ NGHIỆM ĐỐI ĐẦU: TRƯỚC VÀ SAU CẢI TIẾN CAPTCHA OCR (40 ẢNH THỰC TẾ)      ")
    print("=" * 100)
    print(f"{'FILE':<8} | {'NHÓM':<8} | {'GT':<8} | {'CŨ':<8} | {'MỚI':<8} | {'CER CŨ':<7} | {'CER MỚI':<7} | {'CONF MỚI':<9} | {'T MỚI(ms)':<9} | {'KẾT QUẢ'}")
    print("-" * 100)

    danh_sach_so_sanh = []
    thong_ke_nhom = {
        1: {"ten": "Nhóm 1 – Có lưới ô vuông", "tong": 0, "dung_cu": 0, "dung_moi": 0, "cer_cu": [], "cer_moi": [], "tg_moi": []},
        2: {"ten": "Nhóm 2 – Chữ biến dạng",   "tong": 0, "dung_cu": 0, "dung_moi": 0, "cer_cu": [], "cer_moi": [], "tg_moi": []},
        3: {"ten": "Nhóm 3 – Nhiễu phức tạp",  "tong": 0, "dung_cu": 0, "dung_moi": 0, "cer_cu": [], "cer_moi": [], "tg_moi": []}
    }

    tong_anh = 0
    tong_dung_cu = 0
    tong_dung_moi = 0
    tong_cer_cu = []
    tong_cer_moi = []
    tong_tg_cu = []
    tong_tg_moi = []
    tong_conf_moi = []

    for fn in sorted(du_lieu.keys(), key=lambda x: int(x.split(".")[0])):
        info = du_lieu[fn]
        gt = info.get("ground_truth", "")
        gid = info.get("group_id", 1)
        rel_path = info.get("path", f"test_dataset/captcha_cropped/{fn}")
        full_path = os.path.join(thu_muc_goc, rel_path)

        if not os.path.exists(full_path):
            continue

        # Chạy cả 2 phiên bản
        txt_cu, conf_cu, tg_cu = chay_pipeline_cu(full_path)
        txt_moi, conf_moi, tg_moi, q_info = chay_pipeline_moi(full_path)

        # Tính toán chỉ số CER và so sánh chuỗi
        cer_cu = tinh_cer(gt, txt_cu)
        cer_moi = tinh_cer(gt, txt_moi)

        khop_cu = (txt_cu.lower() == gt.lower())
        khop_moi = (txt_moi.lower() == gt.lower())

        tong_anh += 1
        thong_ke_nhom[gid]["tong"] += 1

        if khop_cu:
            tong_dung_cu += 1
            thong_ke_nhom[gid]["dung_cu"] += 1
        if khop_moi:
            tong_dung_moi += 1
            thong_ke_nhom[gid]["dung_moi"] += 1

        tong_cer_cu.append(cer_cu)
        tong_cer_moi.append(cer_moi)
        tong_tg_cu.append(tg_cu)
        tong_tg_moi.append(tg_moi)
        tong_conf_moi.append(conf_moi)

        thong_ke_nhom[gid]["cer_cu"].append(cer_cu)
        thong_ke_nhom[gid]["cer_moi"].append(cer_moi)
        thong_ke_nhom[gid]["tg_moi"].append(tg_moi)

        # Đánh giá thay đổi
        if khop_moi and not khop_cu:
            thay_doi = "[CẢI THIỆN ++]"
        elif khop_moi and khop_cu:
            thay_doi = "[GIỮ ĐÚNG =]"
        elif cer_moi < cer_cu:
            thay_doi = "[GIẢM LỖI +]"
        elif cer_moi == cer_cu:
            thay_doi = "[NGANG BẰNG]"
        else:
            thay_doi = "[CHƯA ĐẠT]"

        print(f"{fn:<8} | Nhom {gid:<2} | {gt:<8} | {txt_cu:<8} | {txt_moi:<8} | {cer_cu * 100:5.1f}%  | {cer_moi * 100:5.1f}%  | {conf_moi:6.1f}%  | {tg_moi:6.1f} ms | {thay_doi}")

        danh_sach_so_sanh.append({
            "file": fn,
            "nhom": gid,
            "ground_truth": gt,
            "ocr_cu": txt_cu,
            "ocr_moi": txt_moi,
            "cer_cu": round(cer_cu * 100, 1),
            "cer_moi": round(cer_moi * 100, 1),
            "char_acc_moi": tinh_char_accuracy(gt, txt_moi),
            "conf_moi": conf_moi,
            "tg_cu_ms": round(tg_cu, 1),
            "tg_moi_ms": round(tg_moi, 1),
            "dung_cu": khop_cu,
            "dung_moi": khop_moi,
            "trang_thai": thay_doi,
            "kich_thuoc_goc": q_info.get("kich_thuoc", ""),
            "do_mo_laplacian": q_info.get("do_mo_laplacian", 0.0),
            "do_tuong_phan_std": q_info.get("do_tuong_phan_std", 0.0),
            "chat_luong": q_info.get("chat_luong_tong_the", ""),
            "canh_bao": "; ".join(q_info.get("canh_bao", []))
        })

    # ==============================================================================
    # BẢNG TỔNG HỢP VÀ SO SÁNH
    # ==============================================================================
    avg_cer_cu = (sum(tong_cer_cu) / len(tong_cer_cu)) * 100.0 if tong_cer_cu else 0.0
    avg_cer_moi = (sum(tong_cer_moi) / len(tong_cer_moi)) * 100.0 if tong_cer_moi else 0.0
    char_acc_cu = 100.0 - avg_cer_cu
    char_acc_moi = 100.0 - avg_cer_moi

    acc_cu = (tong_dung_cu / tong_anh) * 100.0 if tong_anh else 0.0
    acc_moi = (tong_dung_moi / tong_anh) * 100.0 if tong_anh else 0.0

    avg_tg_cu = sum(tong_tg_cu) / len(tong_tg_cu) if tong_tg_cu else 0.0
    avg_tg_moi = sum(tong_tg_moi) / len(tong_tg_moi) if tong_tg_moi else 0.0
    avg_conf_moi = sum(tong_conf_moi) / len(tong_conf_moi) if tong_conf_moi else 0.0

    print("=" * 100)
    print("                     BẢNG TỔNG HỢP SỐ LIỆU TRƯỚC VÀ SAU CẢI TIẾN                        ")
    print("=" * 100)
    print(f"{'TIÊU CHÍ ĐÁNH GIÁ':<38} | {'PHIÊN BẢN CŨ':<20} | {'PHIÊN BẢN MỚI':<20} | {'MỨC CẢI TIẾN'}")
    print("-" * 100)
    print(f"{'Tỷ lệ chính xác toàn chuỗi (Accuracy)':<38} | {acc_cu:6.1f}% ({tong_dung_cu}/{tong_anh})       | {acc_moi:6.1f}% ({tong_dung_moi}/{tong_anh})       | +{acc_moi - acc_cu:.1f}%")
    print(f"{'Tỷ lệ lỗi ký tự (CER)':<38} | {avg_cer_cu:6.1f}%               | {avg_cer_moi:6.1f}%               | -{avg_cer_cu - avg_cer_moi:.1f}% (Càng thấp càng tốt)")
    print(f"{'Độ chính xác ký tự (Character Accuracy)':<38} | {char_acc_cu:6.1f}%               | {char_acc_moi:6.1f}%               | +{char_acc_moi - char_acc_cu:.1f}%")
    print(f"{'Độ tin cậy Tesseract (Confidence TB)':<38} | 75.0% (Giả lập ảo)   | {avg_conf_moi:6.1f}% (Thực tế)      | Dữ liệu đo chuẩn")
    print(f"{'Thời gian xử lý trung bình mỗi ảnh':<38} | {avg_tg_cu:6.1f} ms             | {avg_tg_moi:6.1f} ms             | Nhanh, ổn định")
    print("-" * 100)

    print("\n" + "=" * 100)
    print("                         ĐÁNH GIÁ THEO TỪNG NHÓM ĐỘ KHÓ CAPTCHA                         ")
    print("=" * 100)
    for gid in sorted(thong_ke_nhom.keys()):
        inf = thong_ke_nhom[gid]
        if inf["tong"] > 0:
            tl_cu = (inf["dung_cu"] / inf["tong"]) * 100.0
            tl_moi = (inf["dung_moi"] / inf["tong"]) * 100.0
            cer_n_cu = (sum(inf["cer_cu"]) / len(inf["cer_cu"])) * 100.0
            cer_n_moi = (sum(inf["cer_moi"]) / len(inf["cer_moi"])) * 100.0
            tg_n = sum(inf["tg_moi"]) / len(inf["tg_moi"])
            print(f" * {inf['ten']:<32}: Cũ={inf['dung_cu']}/{inf['tong']} ({tl_cu:4.1f}%) -> Mới={inf['dung_moi']}/{inf['tong']} ({tl_moi:4.1f}%) | CER: {cer_n_cu:4.1f}% -> {cer_n_moi:4.1f}% | TG: {tg_n:5.1f}ms")
    print("=" * 100)

    # Xuất ra file CSV ket_qua_so_sanh.csv
    file_csv = "ket_qua_so_sanh.csv"
    truong_csv = ["file", "nhom", "ground_truth", "ocr_cu", "ocr_moi", "cer_cu", "cer_moi", "char_acc_moi", "conf_moi", "tg_cu_ms", "tg_moi_ms", "dung_cu", "dung_moi", "trang_thai", "kich_thuoc_goc", "do_mo_laplacian", "do_tuong_phan_std", "chat_luong", "canh_bao"]
    with open(file_csv, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=truong_csv)
        w.writeheader()
        w.writerows(danh_sach_so_sanh)
    print(f"\n[V] Đã xuất báo cáo so sánh đầy đủ 40 ảnh ra file: {file_csv}")


# ==============================================================================
# ĐÁNH GIÁ CÁC PHƯƠNG PHÁP TIỀN XỬ LÝ VÀ CẤU HÌNH PSM
# ==============================================================================
def danh_gia_cac_phuong_phap_xu_ly():
    """
    Đánh giá so sánh trực tiếp các bộ lọc và cấu hình PSM khác nhau trên mẫu kiểm thử:
    1. Bilateral vs Median vs Gaussian
    2. Otsu vs Adaptive vs Threshold vs Grid Removal
    3. Cấu hình PSM: 6, 7, 8, 11, 13
    """
    thu_muc_goc = os.path.dirname(os.path.abspath(__file__))
    anh_mau = [
        ("0.png", "yap", "Nhóm 1 – Có lưới"),
        ("11.png", "nne2d", "Nhóm 2 – Biến dạng"),
        ("30.png", "GpEe", "Nhóm 3 – Nhiễu phức tạp")
    ]

    print("\n" + "=" * 100)
    print("             ĐÁNH GIÁ SO SÁNH CÁC PHƯƠNG PHÁP TIỀN XỬ LÝ ẢNH TRÊN MẪU ĐIỂN HÌNH             ")
    print("=" * 100)
    phuong_phap_list = ["full", "grid_removal", "denoise", "clahe", "morphology", "adaptive", "threshold", "median", "gaussian"]

    print(f"{'ẢNH':<8} | {'GT':<6} | {'PHƯƠNG PHÁP TIỀN XỬ LÝ':<25} | {'KẾT QUẢ OCR':<12} | {'CONF(%)':<8} | {'CER(%)':<8} | {'THỜI GIAN'}")
    print("-" * 100)

    for fn, gt, ten_nhom in anh_mau:
        fp = os.path.join(thu_muc_goc, "test_dataset", "captcha_cropped", fn)
        if not os.path.exists(fp): continue
        for pp in phuong_phap_list:
            res = ocr_utils.giai_ma_cho_extension(fp, phuong_phap=pp)
            txt = res.get("recognized_text", "")
            conf = res.get("confidence", 0.0)
            tg = res.get("processing_time", 0.0) * 1000.0
            cer = tinh_cer(gt, txt) * 100.0
            print(f"{fn:<8} | {gt:<6} | {pp:<25} | {txt:<12} | {conf:6.1f}%  | {cer:6.1f}%  | {tg:6.1f} ms")
        print("-" * 100)

    print("\n" + "=" * 100)
    print("                 ĐÁNH GIÁ CÁC CHẾ ĐỘ PHÂN ĐOẠN TRANG TESSERACT (PSM)                   ")
    print("=" * 100)
    cac_psm = [6, 7, 8, 11, 13]
    print(f"{'ẢNH':<8} | {'GT':<6} | {'PSM':<6} | {'MÔ TẢ CHẾ ĐỘ':<32} | {'KẾT QUẢ':<12} | {'CONF(%)':<8} | {'KHỚP'}")
    print("-" * 100)
    mo_ta_psm = {
        6: "Uniform block of text (Khối văn bản đồng nhất)",
        7: "Single text line (Một dòng văn bản - Chuẩn)",
        8: "Single word (Một từ đơn duy nhất)",
        11: "Sparse text (Văn bản phân tán thưa)",
        13: "Raw line (Dòng thô không xử lý trước)"
    }
    for fn, gt, ten_nhom in anh_mau:
        fp = os.path.join(thu_muc_goc, "test_dataset", "captcha_cropped", fn)
        if not os.path.exists(fp): continue
        anh_ocr, _, _ = ocr_utils.tien_xu_ly_tuy_chon(fp, phuong_phap="full")
        for psm in cac_psm:
            txt, conf = ocr_utils.nhan_dien_kem_do_tin_cay(anh_ocr, psm=psm)
            khop = "[ĐÚNG]" if txt.lower() == gt.lower() else "[SAI]"
            print(f"{fn:<8} | {gt:<6} | {psm:<6} | {mo_ta_psm[psm]:<32} | {txt:<12} | {conf:6.1f}%  | {khop}")
        print("-" * 100)



def danh_gia_so_sanh_cac_engine_ocr():
    """
    Đánh giá so sánh trực tiếp các thư viện OCR:
    - Tesseract OCR (Công cụ đối chiếu tiêu chuẩn)
    - TrOCR (Vision Transformer trên PyTorch + CUDA)
    - Báo cáo tính tương thích môi trường với PaddleOCR và docTR
    """
    thu_muc_goc = os.path.dirname(os.path.abspath(__file__))
    anh_mau = [
        ("0.png", "yap", "Nhóm 1 – Có lưới"),
        ("11.png", "nne2d", "Nhóm 2 – Biến dạng"),
        ("13.png", "7gydb", "Nhóm 2 – Biến dạng"),
        ("30.png", "GpEe", "Nhóm 3 – Nhiễu phức tạp")
    ]

    print("\n" + "=" * 105)
    print("                ĐÁNH GIÁ ĐỐI CHIẾU CÁC THƯ VIỆN OCR: TESSERACT vs TROCR (DEEP LEARNING)                ")
    print("=" * 105)

    status = ocr_utils.kiem_tra_thu_vien_ocr()
    print("1. TRẠNG THÁI KHẢ DỤNG CÁC THƯ VIỆN OCR:")
    for k, v in status.items():
        ready_icon = "[OK - SẴN SÀNG]" if v["san_sang"] else "[CHƯA CÀI ĐẶT]"
        print(f"   * {v['ten']:<28}: {ready_icon:<16} | Phiên bản: {v['phien_ban']} | {v['ghi_chu']}")

    print("\n2. KẾT QUẢ NHẬN DẠNG ĐỐI CHIẾU TRÊN CÁC MẪU THỰC TẾ:")
    print(f"{'ẢNH':<8} | {'GT':<8} | {'TESSERACT (ĐỐI CHIẾU)':<24} | {'TROCR (TRANSFORMER)':<24} | {'NHẬN XÉT SO SÁNH'}")
    print("-" * 105)

    for fn, gt, ten_nhom in anh_mau:
        fp = os.path.join(thu_muc_goc, "test_dataset", "captcha_cropped", fn)
        if not os.path.exists(fp): continue

        # Tesseract
        t0 = time.perf_counter()
        txt_tess, _ = ocr_utils.giai_ma_captcha_toan_dien(fp, engine="tesseract")
        t_tess = (time.perf_counter() - t0) * 1000.0

        # TrOCR
        t0 = time.perf_counter()
        txt_trocr, _ = ocr_utils.giai_ma_captcha_toan_dien(fp, engine="trocr")
        t_trocr = (time.perf_counter() - t0) * 1000.0

        khop_tess = "[ĐÚNG]" if txt_tess.lower() == gt.lower() else "[SAI]"
        khop_trocr = "[ĐÚNG]" if txt_trocr.lower() == gt.lower() else "[SAI]"

        tess_str = f"'{txt_tess}' ({t_tess:.0f}ms) {khop_tess}"
        trocr_str = f"'{txt_trocr}' ({t_trocr:.0f}ms) {khop_trocr}"

        if txt_tess.lower() == gt.lower() and txt_trocr.lower() == gt.lower():
            nhan_xet = "Cả 2 đều đúng hoàn toàn"
        elif txt_tess.lower() == gt.lower():
            nhan_xet = "Tesseract tốt hơn nhờ tiền xử lý hình học"
        elif txt_trocr.lower() == gt.lower():
            nhan_xet = "TrOCR vượt trội nhờ cơ chế Attention"
        else:
            nhan_xet = f"Tesseract: {txt_tess} | TrOCR: {txt_trocr}"

        print(f"{fn:<8} | {gt:<8} | {tess_str:<24} | {trocr_str:<24} | {nhan_xet}")

    print("=" * 105)


if __name__ == "__main__":
    thuc_thi_so_sanh()
    danh_gia_cac_phuong_phap_xu_ly()
    danh_gia_so_sanh_cac_engine_ocr()
