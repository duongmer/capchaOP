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


def tao_captcha_theo_cap_do(van_ban, ten_file, cap_do=1):
    """
    Tạo ảnh CAPTCHA theo 5 mức độ khó chuẩn cho việc nghiên cứu & kiểm thử OCR:
    - Level 1: Chữ rõ, ít nhiễu (Chữ thẳng, nền sạch, độ tương phản cao).
    - Level 2: Chữ bị nghiêng, nhiễu nhẹ (Ký tự xoay góc -12° đến +12°, 2-3 đường kẻ mờ).
    - Level 3: Chữ chồng lấn, đường nhiễu (Khoảng cách chữ hẹp chồng mép, 5-8 đường kẻ, chấm nhiễu).
    - Level 4: Nhiều màu, nền phức tạp (Nền gradient đa sắc, chữ nhiều màu, đường kẻ màu).
    - Level 5: Chữ biến dạng, độ tương phản thấp (Méo dạng sóng, chữ xám trên nền xám nhạt, độ tương phản thấp).
    """
    rong = 260
    cao = 90

    # Lựa chọn font hệ thống
    co_chu = 36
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

    # Khởi tạo nền ảnh theo cấp độ
    if cap_do == 4:
        # Level 4: Nền nhiều màu / gradient
        anh = Image.new("RGB", (rong, cao), color=(random.randint(230, 250), random.randint(235, 255), random.randint(230, 250)))
        draw = ImageDraw.Draw(anh)
        # Vẽ các dải màu nền
        for _ in range(6):
            x0 = random.randint(0, rong - 20)
            x1 = random.randint(x0 + 10, rong)
            y0 = random.randint(0, cao - 20)
            y1 = random.randint(y0 + 10, cao)
            c_fill = (random.randint(200, 245), random.randint(200, 245), random.randint(200, 245))
            draw.rectangle([x0, y0, x1, y1], fill=c_fill)
    elif cap_do == 5:
        # Level 5: Nền xám nhạt (độ tương phản thấp)
        anh = Image.new("RGB", (rong, cao), color=(215, 215, 220))
        draw = ImageDraw.Draw(anh)
    else:
        # Level 1, 2, 3: Nền trắng sạch
        anh = Image.new("RGB", (rong, cao), color=(255, 255, 255))
        draw = ImageDraw.Draw(anh)

    # 1. Đường kẻ nhiễu nền
    if cap_do == 1:
        # Level 1: Tối đa 1 đường kẻ mảnh mờ
        if random.random() > 0.5:
            draw.line([(0, random.randint(20, cao - 20)), (rong, random.randint(20, cao - 20))],
                      fill=(220, 220, 220), width=1)
    elif cap_do == 2:
        # Level 2: 2-3 đường kẻ mảnh
        for _ in range(random.randint(2, 3)):
            draw.line([(random.randint(0, rong), random.randint(0, cao)), (random.randint(0, rong), random.randint(0, cao))],
                      fill=(180, 180, 190), width=1)
    elif cap_do in [3, 4]:
        # Level 3 & 4: 5-8 đường kẻ cắt ngang
        for _ in range(random.randint(5, 8)):
            mau_line = (random.randint(80, 180), random.randint(80, 180), random.randint(80, 180)) if cap_do == 4 else (150, 150, 160)
            draw.line([(random.randint(0, rong), random.randint(0, cao)), (random.randint(0, rong), random.randint(0, cao))],
                      fill=mau_line, width=random.randint(1, 2))
    elif cap_do == 5:
        # Level 5: 3-5 đường kẻ mờ cùng tông xám
        for _ in range(4):
            draw.line([(random.randint(0, rong), random.randint(0, cao)), (random.randint(0, rong), random.randint(0, cao))],
                      fill=(180, 180, 185), width=2)

    # 2. Vẽ ký tự
    khoang_cach = rong // (len(van_ban) + 1)
    cac_mau_level4 = [
        (180, 30, 30),   # Đỏ đậm
        (30, 80, 180),   # Xanh dương
        (20, 130, 40),   # Xanh lục
        (140, 30, 150),  # Tím
        (180, 100, 20)   # Cam
    ]

    for i, ky_tu in enumerate(van_ban):
        # Xác định tọa độ X, Y
        if cap_do == 3:
            # Level 3: Khoảng cách sát nhau tạo độ chồng lấn
            x_pos = 28 + i * int(khoang_cach * 0.85)
            y_pos = 22 + random.randint(-4, 4)
        else:
            x_pos = 25 + i * khoang_cach + (0 if cap_do == 1 else random.randint(-3, 3))
            y_pos = 22 + (0 if cap_do == 1 else random.randint(-4, 4))

        # Xác định màu ký tự
        if cap_do == 1:
            mau_chu = (10, 10, 10)  # Đen tuyền sắc nét
        elif cap_do == 4:
            mau_chu = cac_mau_level4[i % len(cac_mau_level4)]
        elif cap_do == 5:
            mau_chu = (110, 110, 115)  # Xám vừa trên nền xám nhạt (tương phản thấp)
        else:
            mau_chu = (random.randint(20, 50), random.randint(20, 50), random.randint(20, 50))

        if cap_do >= 2:
            # Vẽ ký tự xoay nghiêng từng chữ cái
            goc_nghieng = random.randint(-12, 12) if cap_do in [2, 3] else random.randint(-15, 15)
            char_img = Image.new("RGBA", (50, 60), (0, 0, 0, 0))
            char_draw = ImageDraw.Draw(char_img)
            char_draw.text((10, 5), ky_tu, font=font, fill=mau_chu)
            rotated_char = char_img.rotate(goc_nghieng, expand=True, resample=Image.BILINEAR)
            anh.paste(rotated_char, (x_pos, y_pos), rotated_char)
        else:
            # Level 1: Vẽ thẳng không nghiêng
            draw.text((x_pos, y_pos), ky_tu, font=font, fill=mau_chu)

    # 3. Chấm nhiễu
    if cap_do in [2, 3, 4]:
        so_cham = 60 if cap_do == 2 else 220
        for _ in range(so_cham):
            x = random.randint(0, rong - 1)
            y = random.randint(0, cao - 1)
            mau_cham = (random.randint(90, 170), random.randint(90, 170), random.randint(90, 170))
            draw.point((x, y), fill=mau_cham)

    np_img = np.array(anh)

    # 4. Biến dạng hình học hoặc làm mờ
    if cap_do == 5:
        # Biến dạng sóng hình sin mô phỏng CAPTCHA méo
        rows, cols = np_img.shape[:2]
        img_output = np.zeros(np_img.shape, dtype=np_img.dtype)
        for i in range(rows):
            for j in range(cols):
                offset_x = int(3.0 * np.sin(2 * 3.14159 * i / 40))
                offset_y = int(2.0 * np.cos(2 * 3.14159 * j / 50))
                if 0 <= i + offset_y < rows and 0 <= j + offset_x < cols:
                    img_output[i, j] = np_img[i + offset_y, j + offset_x]
                else:
                    img_output[i, j] = 215
        np_img = cv2.GaussianBlur(img_output, (3, 3), 0.8)
    elif cap_do in [2, 3, 4]:
        np_img = cv2.GaussianBlur(np_img, (3, 3), 0.4)

    cv2.imwrite(ten_file, cv2.cvtColor(np_img, cv2.COLOR_RGB2BGR))


def tao_captcha_mau(van_ban, ten_file, co_chu=36, do_meo=True, co_duong_ke=True, co_cham_nhieu=True, co_khung=False):
    """
    Tạo một ảnh CAPTCHA có chữ, số, nhiễu nền, đường kẻ và độ méo (Tương thích hàm cũ).
    """
    tao_captcha_theo_cap_do(van_ban, ten_file, cap_do=2)


def tao_toan_bo_bo_kiem_thu():
    thu_muc = "test_dataset"
    os.makedirs(thu_muc, exist_ok=True)

    # 1. Danh sách 15 mẫu kiểm thử nguyên bản
    danh_sach_test = [
        # (ID, Text, Mô tả kiểm thử, Cấp độ)
        ("sample_01", "7ubtBG", "Captcha gốc của bài toán (chữ, số, lưới nền, khung)", 3),
        ("sample_02", "K9P4M", "Chữ in hoa và số phổ biến", 2),
        ("sample_03", "8B6G2Z", "Bộ kiểm thử cặp dễ nhầm: B/8, G/6, Z/2", 3),
        ("sample_04", "S5O0I1", "Bộ kiểm thử cặp dễ nhầm: S/5, O/0, I/1", 3),
        ("sample_05", "X7R3N", "Chữ và số nét thẳng góc cạnh", 2),
        ("sample_06", "H4T9Q", "Chữ hoa và số tiêu chuẩn", 2),
        ("sample_07", "m2k8w", "Chữ thường và số", 4),
        ("sample_08", "A7K29", "Mã test tets1 chuẩn từ hệ thống test", 1),
        ("sample_09", "C8D3E", "Chữ bo cong và số 3, 8", 2),
        ("sample_10", "F5P9Y", "Chữ có nhánh và số 5, 9", 2),
        ("sample_11", "9V2W4", "Số và chữ góc chéo", 3),
        ("sample_12", "E3R8T", "Chữ hoa xen kẽ số 3, 8", 2),
        ("sample_13", "N6M1L", "Chữ hoa và số 6, 1", 3),
        ("sample_14", "4P8K2", "Tập hợp số chẵn và chữ", 2),
        ("sample_15", "T9B5X", "Tập hợp đa dạng có B và 5", 3)
    ]

    # 2. Bộ dữ liệu phân cấp 5 Level chuyên sâu theo yêu cầu Chrome Extension
    danh_sach_cap_do = [
        # Level 1: Chữ rõ, ít nhiễu
        ("level1_01", "A7K29", "Level 1: Chữ rõ, nền sạch, độ tương phản cao", 1),
        ("level1_02", "9B4M8", "Level 1: Ký tự chuẩn không xoay, ít nhiễu", 1),

        # Level 2: Chữ bị nghiêng, nhiễu nhẹ
        ("level2_01", "X7R3N", "Level 2: Chữ bị nghiêng nhẹ, nhiễu đường mảnh", 2),
        ("level2_02", "H4T9Q", "Level 2: Góc xoay chữ ngẫu nhiên, chấm nhỏ", 2),

        # Level 3: Chữ chồng lấn, đường nhiễu
        ("level3_01", "8B6G2Z", "Level 3: Chữ chồng lấn, đường nhiễu cắt ngang", 3),
        ("level3_02", "S5O0I1", "Level 3: Khoảng cách sát mép, chấm muối tiêu", 3),

        # Level 4: Nhiều màu, nền phức tạp
        ("level4_01", "m2k8w", "Level 4: Nhiều màu sắc, nền gradient phức tạp", 4),
        ("level4_02", "C8D3E", "Level 4: Chữ đa sắc kề nhau, lưới màu nền", 4),

        # Level 5: Chữ biến dạng, độ tương phản thấp
        ("level5_01", "F5P9Y", "Level 5: Biến dạng méo sóng, tương phản thấp", 5),
        ("level5_02", "9V2W4", "Level 5: Chữ xám trên nền xám nhạt làm mờ", 5)
    ]

    ten_cap_do = {
        1: "Level 1: Chữ rõ, ít nhiễu",
        2: "Level 2: Chữ bị nghiêng, nhiễu nhẹ",
        3: "Level 3: Chữ chồng lấn, đường nhiễu",
        4: "Level 4: Nhiều màu, nền phức tạp",
        5: "Level 5: Chữ biến dạng, độ tương phản thấp"
    }

    labels = {}

    print(f"[*] Bắt đầu khởi tạo bộ ảnh kiểm thử trong thư mục '{thu_muc}'...")

    # Tạo 15 sample cơ bản
    for ma_id, text, mo_ta, level in danh_sach_test:
        duong_dan = os.path.join(thu_muc, f"{ma_id}.png")
        if ma_id == "sample_01" and os.path.exists("captcha_test/captcha.png"):
            img_goc = cv2.imread("captcha_test/captcha.png")
            cv2.imwrite(duong_dan, img_goc)
        else:
            tao_captcha_theo_cap_do(text, duong_dan, cap_do=level)

        labels[f"{ma_id}.png"] = {
            "ground_truth": text,
            "level": level,
            "difficulty": ten_cap_do.get(level, f"Level {level}"),
            "mo_ta": mo_ta
        }

    # Tạo 10 sample chuyên biệt theo 5 Level
    for ma_id, text, mo_ta, level in danh_sach_cap_do:
        duong_dan = os.path.join(thu_muc, f"{ma_id}.png")
        tao_captcha_theo_cap_do(text, duong_dan, cap_do=level)
        labels[f"{ma_id}.png"] = {
            "ground_truth": text,
            "level": level,
            "difficulty": ten_cap_do.get(level, f"Level {level}"),
            "mo_ta": mo_ta
        }
        print(f"  [+] Đã tạo mẫu {ma_id}.png -> '{text}' [{ten_cap_do.get(level)}]")

    # Lưu file nhãn chuẩn ground_truth.json
    file_nhan = os.path.join(thu_muc, "ground_truth.json")
    with open(file_nhan, "w", encoding="utf-8") as f:
        json.dump(labels, f, ensure_ascii=False, indent=4)

    print(f"[V] Đã hoàn thành tạo bộ kiểm thử! Nhãn chuẩn lưu tại: {file_nhan}")


if __name__ == "__main__":
    tao_toan_bo_bo_kiem_thu()
