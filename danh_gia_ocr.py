import argparse
import json
import os
import sys
import time
from collections import Counter

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

THU_MUC_GOC = os.path.dirname(os.path.abspath(__file__))
if THU_MUC_GOC not in sys.path:
    sys.path.insert(0, THU_MUC_GOC)

import env_bootstrap
env_bootstrap.tu_dong_dung_venv(__file__)

try:
    import ocr_utils
except ImportError as exc:
    print(f"[!] Thiếu thư viện Python cần thiết ({exc}). Hãy chạy: python main.py --install")
    sys.exit(1)


def tinh_ky_tu_dung(du_doan: str, dap_an: str):
    p = du_doan.lower()
    g = dap_an.lower()
    if not g:
        return 0, 0, []

    m, n = len(p), len(g)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m - 1, -1, -1):
        for j in range(n - 1, -1, -1):
            if p[i] == g[j]:
                dp[i][j] = 1 + dp[i + 1][j + 1]
            else:
                dp[i][j] = max(dp[i + 1][j], dp[i][j + 1])

    so_khop = dp[0][0]
    nham_lan = []
    if len(p) == len(g):
        for ch_p, ch_g in zip(p, g):
            if ch_p != ch_g:
                nham_lan.append((ch_g.upper(), ch_p.upper()))
    return so_khop, max(len(g), len(p)), nham_lan


def tai_bo_du_lieu(nhom_loc: str = "all", gioi_han: int = 0):
    mau_kiem_thu = []

    anh_mac_dinh = os.path.join(THU_MUC_GOC, "captcha_test", "captcha.png")
    if os.path.exists(anh_mac_dinh) and nhom_loc in ("all", "1"):
        mau_kiem_thu.append({
            "filename": "captcha.png",
            "path": anh_mac_dinh,
            "ground_truth": "7ubtBG",
            "group_id": 1,
            "group_name": "Nhóm 1 – CAPTCHA có lưới"
        })

    labels_path = os.path.join(THU_MUC_GOC, "test_dataset", "labels", "labels.json")
    if os.path.exists(labels_path):
        with open(labels_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for fn in sorted(data.keys(), key=lambda x: int(x.split(".")[0]) if x.split(".")[0].isdigit() else 9999):
            item = data[fn]
            gid = int(item.get("group_id", 1))
            if nhom_loc != "all" and str(gid) != str(nhom_loc):
                continue
            img_path = os.path.join(THU_MUC_GOC, "test_dataset", "captcha_cropped", fn)
            if os.path.exists(img_path):
                mau_kiem_thu.append({
                    "filename": fn,
                    "path": img_path,
                    "ground_truth": item.get("ground_truth", ""),
                    "group_id": gid,
                    "group_name": item.get("group_name", f"Nhóm {gid}")
                })

    if gioi_han and gioi_han > 0:
        mau_kiem_thu = mau_kiem_thu[:gioi_han]
    return mau_kiem_thu


def chay_danh_gia(engine: str = "auto", nhom: str = "all", gioi_han: int = 0):
    ds_mau = tai_bo_du_lieu(nhom_loc=nhom, gioi_han=gioi_han)
    if not ds_mau:
        print("[!] Không tìm thấy mẫu kiểm thử nào trong test_dataset/.")
        return

    print("=" * 78)
    print(f"  ĐÁNH GIÁ ĐỘ CHÍNH XÁC HỆ THỐNG OCR | Engine: {engine.upper()} | Số mẫu: {len(ds_mau)}")
    print("=" * 78)
    print(f"{'STT':<4} {'Tệp ảnh':<14} {'Nhóm':<7} {'Đáp án':<10} {'Dự đoán':<12} {'Tin cậy':<9} {'Thời gian':<10} {'Kết quả'}")
    print("-" * 78)

    tong_dung_chuoi = 0
    tong_ky_tu_dung = 0
    tong_ky_tu = 0
    tong_thoi_gian = 0.0
    thong_ke_nhom = {}
    cap_nham_lan = Counter()

    for idx, mau in enumerate(ds_mau, start=1):
        t0 = time.perf_counter()
        res = ocr_utils.giai_ma_cho_extension(
            mau["path"],
            phuong_phap="clean",
            psm=7,
            ground_truth=mau["ground_truth"],
            engine=engine
        )
        dt_ms = (time.perf_counter() - t0) * 1000.0
        tong_thoi_gian += dt_ms

        du_doan = res.get("recognized_text", "")
        tin_cay = res.get("confidence", 0.0)
        dung_chuoi = bool(res.get("is_correct"))

        if dung_chuoi:
            tong_dung_chuoi += 1

        khop_kt, mau_so_kt, ds_nham = tinh_ky_tu_dung(du_doan, mau["ground_truth"])
        tong_ky_tu_dung += khop_kt
        tong_ky_tu += mau_so_kt
        for cap in ds_nham:
            cap_nham_lan[cap] += 1

        gid = mau["group_id"]
        if gid not in thong_ke_nhom:
            thong_ke_nhom[gid] = {"ten": mau["group_name"], "tong": 0, "dung": 0}
        thong_ke_nhom[gid]["tong"] += 1
        if dung_chuoi:
            thong_ke_nhom[gid]["dung"] += 1

        trang_thai = "ĐÚNG" if dung_chuoi else "SAI"
        print(
            f"{idx:<4} {mau['filename']:<14} {'N' + str(gid):<7} "
            f"{mau['ground_truth']:<10} {(du_doan or '(trống)'):<12} "
            f"{tin_cay:>6.1f}%   {dt_ms:>6.1f} ms  {trang_thai}"
        )

    n_mau = len(ds_mau)
    acc_chuoi = (tong_dung_chuoi / n_mau) * 100.0 if n_mau else 0.0
    acc_ky_tu = (tong_ky_tu_dung / tong_ky_tu) * 100.0 if tong_ky_tu else 0.0
    tb_ms = tong_thoi_gian / n_mau if n_mau else 0.0

    print("=" * 78)
    print("  TỔNG KẾT KẾT QUẢ BENCHMARK:")
    print(f"  - Whole-String Accuracy (Đúng toàn chuỗi): {tong_dung_chuoi}/{n_mau} ({acc_chuoi:.2f}%)")
    print(f"  - Character Accuracy    (Đúng từng ký tự): {tong_ky_tu_dung}/{tong_ky_tu} ({acc_ky_tu:.2f}%)")
    print(f"  - Thời gian xử lý trung bình             : {tb_ms:.1f} ms/ảnh")
    print("-" * 78)
    for gid in sorted(thong_ke_nhom.keys()):
        tk = thong_ke_nhom[gid]
        ty_le = (tk["dung"] / tk["tong"] * 100.0) if tk["tong"] else 0.0
        print(f"  - {tk['ten']}: {tk['dung']}/{tk['tong']} ({ty_le:.1f}%)")

    if cap_nham_lan:
        top_nham = ", ".join(f"{g}->{p} ({cnt})" for (g, p), cnt in cap_nham_lan.most_common(6))
        print(f"  - Các cặp ký tự nhầm nhiều nhất          : {top_nham}")
    print("=" * 78)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Đánh giá độ chính xác OCR trên bộ dữ liệu mẫu")
    parser.add_argument("--engine", default="auto", choices=["auto", "deep", "tesseract"],
                        help="Chọn OCR Engine (mặc định: auto)")
    parser.add_argument("--group", default="all", choices=["all", "1", "2", "3", "4"],
                        help="Lọc theo nhóm độ khó (1, 2, 3, 4 hoặc all)")
    parser.add_argument("--limit", type=int, default=0, help="Giới hạn số ảnh chạy thử nhanh (0 = tất cả)")
    args = parser.parse_args()
    chay_danh_gia(engine=args.engine, nhom=args.group, gioi_han=args.limit)
