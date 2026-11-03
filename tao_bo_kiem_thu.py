"""
File: tao_bo_kiem_thu.py
Mục đích:
    Tạo bộ dữ liệu kiểm thử CAPTCHA mẫu đa dạng có nhãn chuẩn (Ground Truth)
    để phục vụ việc đánh giá độ chính xác thực tế của hệ thống OCR.
"""

import os
import sys
import json
import random
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def tao_captcha_mau(van_ban, ten_file, co_chu=36, do_meo=True, co_duong_ke=True, co_cham_nhieu=True, co_khung=False):
    """
    Tạo một ảnh CAPTCHA có chữ, số, nhiễu nền, đường kẻ và độ méo.
    """
    rong = 260
    cao = 90
    anh = Image.new("RGB", (rong, cao), color=(255, 255, 255))
    draw = ImageDraw.Draw(anh)

    # Thử nạp font hệ thống Windows, nếu không có thì dùng default
    font = None
    cac_font = ["arial.ttf", "tahoma.ttf", "calibri.ttf", "consola.ttf"]
    for f in cac_font:
        try:
            font = ImageFont.truetype(f, co_chu)
            break
        except Exception:
            continue
    if font is None:
        font = ImageFont.load_default()

    # 1. Vẽ các đường kẻ nhiễu nền nếu bật
    if co_duong_ke:
        for _ in range(random.randint(4, 7)):
            x1 = random.randint(0, rong)
            y1 = random.randint(0, cao)
            x2 = random.randint(0, rong)
            y2 = random.randint(0, cao)
            mau_duong = (random.randint(150, 210), random.randint(150, 210), random.randint(150, 210))
            draw.line([(x1, y1), (x2, y2)], fill=mau_duong, width=random.randint(1, 2))

    # 2. Vẽ từng ký tự với vị trí hơi lệch ngẫu nhiên
    khoang_cach = rong // (len(van_ban) + 1)
    for i, ky_tu in enumerate(van_ban):
        x = 25 + i * khoang_cach + random.randint(-4, 4)
        y = 20 + random.randint(-6, 6)
        mau_chu = (random.randint(0, 30), random.randint(0, 30), random.randint(0, 30))
        draw.text((x, y), ky_tu, font=font, fill=mau_chu)

    # 3. Vẽ các chấm nhiễu muối tiêu li ti
    if co_cham_nhieu:
        for _ in range(random.randint(150, 300)):
            x = random.randint(0, rong - 1)
            y = random.randint(0, cao - 1)
            mau_cham = (random.randint(80, 200), random.randint(80, 200), random.randint(80, 200))
            draw.point((x, y), fill=mau_cham)

    # 4. Vẽ khung viền hộp bên ngoài nếu có
    if co_khung:
        draw.rectangle([(3, 3), (rong - 4, cao - 4)], outline=(30, 30, 30), width=2)

    # Chuyển sang mảng OpenCV để tạo biến dạng/làm mờ nhẹ
    np_img = np.array(anh)

    # Biến dạng méo nhẹ nếu bật
    if do_meo:
        # Làm mờ nhẹ ngẫu nhiên mô phỏng nén JPEG
        np_img = cv2.GaussianBlur(np_img, (3, 3), 0.5)

    cv2.imwrite(ten_file, cv2.cvtColor(np_img, cv2.COLOR_RGB2BGR))


def tao_toan_bo_bo_kiem_thu():
    thu_muc = "test_dataset"
    os.makedirs(thu_muc, exist_ok=True)

    # Danh sách các mã kiểm thử đa dạng, bao gồm:
    # - Chữ hoa, chữ thường, số
    # - Các ký tự dễ nhầm: O/0, I/1, S/5, B/8, Z/2, G/6
    danh_sach_test = [
        # (ID, Text, Mô tả kiểm thử)
        ("sample_01", "7ubtBG", "Captcha gốc của bài toán (chữ, số, lưới nền, khung)"),
        ("sample_02", "K9P4M", "Chữ in hoa và số phổ biến"),
        ("sample_03", "8B6G2Z", "Bộ kiểm thử cặp dễ nhầm: B/8, G/6, Z/2"),
        ("sample_04", "S5O0I1", "Bộ kiểm thử cặp dễ nhầm: S/5, O/0, I/1"),
        ("sample_05", "X7R3N", "Chữ và số nét thẳng góc cạnh"),
        ("sample_06", "H4T9Q", "Chữ hoa và số tiêu chuẩn"),
        ("sample_07", "m2k8w", "Chữ thường và số"),
        ("sample_08", "A7K29", "Mã test tets1 chuẩn từ hệ thống test"),
        ("sample_09", "C8D3E", "Chữ bo cong và số 3, 8"),
        ("sample_10", "F5P9Y", "Chữ có nhánh và số 5, 9"),
        ("sample_11", "9V2W4", "Số và chữ góc chéo"),
        ("sample_12", "E3R8T", "Chữ hoa xen kẽ số 3, 8"),
        ("sample_13", "N6M1L", "Chữ hoa và số 6, 1"),
        ("sample_14", "4P8K2", "Tập hợp số chẵn và chữ"),
        ("sample_15", "T9B5X", "Tập hợp đa dạng có B và 5")
    ]

    labels = {}

    print(f"[*] Bắt đầu khởi tạo {len(danh_sach_test)} ảnh kiểm thử trong thư mục '{thu_muc}'...")

    for ma_id, text, mo_ta in danh_sach_test:
        duong_dan = os.path.join(thu_muc, f"{ma_id}.png")

        # Riêng sample_01 là file captcha.png gốc đã có sẵn trong captcha_test
        if ma_id == "sample_01" and os.path.exists("captcha_test/captcha.png"):
            img_goc = cv2.imread("captcha_test/captcha.png")
            cv2.imwrite(duong_dan, img_goc)
        else:
            co_khung = (random.random() > 0.5)
            tao_captcha_mau(
                van_ban=text,
                ten_file=duong_dan,
                co_chu=36,
                do_meo=True,
                co_duong_ke=True,
                co_cham_nhieu=True,
                co_khung=co_khung
            )

        labels[f"{ma_id}.png"] = {
            "ground_truth": text,
            "mo_ta": mo_ta
        }
        print(f"  [+] Đã tạo: {ma_id}.png -> '{text}' ({mo_ta})")

    # Lưu file nhãn chuẩn ground_truth.json
    file_nhan = os.path.join(thu_muc, "ground_truth.json")
    with open(file_nhan, "w", encoding="utf-8") as f:
        json.dump(labels, f, ensure_ascii=False, indent=4)

    print(f"[V] Đã hoàn thành tạo bộ kiểm thử! Nhãn chuẩn lưu tại: {file_nhan}")


if __name__ == "__main__":
    tao_toan_bo_bo_kiem_thu()
