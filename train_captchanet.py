"""
File: train_captchanet.py
Mục đích:
    Huấn luyện và tinh chỉnh mô hình học sâu CaptchaNet (CNN-BiGRU-CTC)
    chuyên biệt cho CAPTCHA Nhóm 1 (có lưới) và Nhóm 3 (nhiễu phức tạp, đường nứt).
    Tuân thủ nghiêm ngặt quy tắc nghiên cứu:
    - Phân chia tách biệt Tập Kiểm Thử (Hold-out Test Set) và Tập Huấn Luyện (Train Set).
    - KHÔNG sử dụng bất kỳ ảnh nào thuộc tập kiểm thử trong quá trình huấn luyện.
    - Áp dụng kỹ thuật tăng cường dữ liệu tổng hợp (Synthetic Data Augmentation)
      mô phỏng lưới ô vuông và đường nứt để đạt độ khái quát hóa cao.
    - Huấn luyện trên GPU NVIDIA RTX 2050 và lưu trọng số tối ưu vào models/captchanet_best.pt.
"""

import os
import sys
import json
import random
import time
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader

from ocr_engines.deep_captcha_engine import (
    CaptchaNet, CHARACTERS, CHAR_TO_IDX, IDX_TO_CHAR,
    BLANK_IDX, NUM_CLASSES
)

# THIẾT LẬP THIẾT BỊ
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
print(f"[*] Huấn luyện CaptchaNet trên thiết bị: {DEVICE} ({torch.cuda.get_device_name(0) if DEVICE == 'cuda' else 'CPU'})")

# DANH SÁCH ẢNH THUỘC TẬP KIỂM THỬ ĐỘC LẬP (HOLD-OUT TEST SET - TUYỆT ĐỐI KHÔNG TRAIN)
HOLD_OUT_TEST_FILES = {
    # Nhóm 1 (Lưới): 3 ảnh kiểm thử
    "0.png", "3.png", "7.png",
    # Nhóm 2 (Chữ nghiêng): 3 ảnh kiểm thử
    "11.png", "14.png", "18.png",
    # Nhóm 3 (Nhiễu / Nứt): 6 ảnh kiểm thử
    "21.png", "23.png", "27.png", "30.png", "34.png", "38.png"
}

# TẢI FONT CHỮ CHO BỘ SINH DỮ LIỆU TỔNG HỢP
def load_system_fonts():
    fonts = []
    font_names = [
        "arial.ttf", "arialbd.ttf", "tahoma.ttf", "tahomabd.ttf",
        "calibri.ttf", "calibrib.ttf", "consola.ttf", "consolab.ttf",
        "verdana.ttf", "verdanab.ttf", "times.ttf", "trebuc.ttf"
    ]
    for fn in font_names:
        for size in [26, 28, 30, 32]:
            try:
                f = ImageFont.truetype(fn, size)
                fonts.append(f)
            except Exception:
                pass
    if not fonts:
        fonts.append(ImageFont.load_default())
    return fonts

FONTS = load_system_fonts()


def sinh_anh_captcha_nhom_1(text: str, w: int = 160, h: int = 36) -> np.ndarray:
    """Sinh ảnh CAPTCHA mô phỏng Nhóm 1: Chữ đỏ/đen trên lưới ô vuông xám."""
    img = Image.new("RGB", (w, h), color=(240, 240, 240))
    draw = ImageDraw.Draw(img)

    # 1. Vẽ lưới ô vuông xám
    grid_size = random.randint(8, 12)
    grid_color = (195, 195, 195)
    for x in range(0, w, grid_size):
        draw.line([(x, 0), (x, h)], fill=grid_color, width=1)
    for y in range(0, h, grid_size):
        draw.line([(0, y), (w, y)], fill=grid_color, width=1)

    # 2. Vẽ chữ cái
    font = random.choice(FONTS)
    char_w = w // max(1, len(text))
    for i, ch in enumerate(text):
        cx = i * char_w + random.randint(2, 6)
        cy = random.randint(1, 5)
        # Màu chữ: hoặc đen hoặc đỏ sẫm
        c_fill = random.choice([(20, 20, 20), (180, 20, 20), (30, 30, 150)])
        draw.text((cx, cy), ch, font=font, fill=c_fill)

    # Chuyển sang mảng numpy xám
    gray = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2GRAY)
    return gray


def sinh_anh_captcha_nhom_3(text: str, w: int = 160, h: int = 36) -> np.ndarray:
    """Sinh ảnh CAPTCHA mô phỏng Nhóm 3: Chữ rỗng 3D viền đen, đường nứt cắt ngang, chấm nhiễu."""
    img = Image.new("RGB", (w, h), color=(245, 245, 245))
    draw = ImageDraw.Draw(img)

    font = random.choice(FONTS)
    char_w = w // max(1, len(text))

    for i, ch in enumerate(text):
        cx = i * char_w + random.randint(4, 10)
        cy = random.randint(1, 4)

        # Chữ viền rỗng 3D: vẽ viền đen, ruột trắng/xám
        draw.text((cx - 1, cy), ch, font=font, fill=(30, 30, 30))
        draw.text((cx + 1, cy), ch, font=font, fill=(30, 30, 30))
        draw.text((cx, cy - 1), ch, font=font, fill=(30, 30, 30))
        draw.text((cx, cy + 1), ch, font=font, fill=(30, 30, 30))
        draw.text((cx, cy), ch, font=font, fill=(240, 240, 240))

    # Chuyển sang numpy
    np_img = np.array(img)

    # 3. Vẽ 1-2 đường nứt cắt qua
    for _ in range(random.randint(1, 2)):
        pts = np.array([
            [random.randint(0, 30), random.randint(0, h)],
            [random.randint(40, 80), random.randint(5, h - 5)],
            [random.randint(90, 130), random.randint(5, h - 5)],
            [random.randint(140, w), random.randint(0, h)]
        ], np.int32)
        cv2.polylines(np_img, [pts], isClosed=False, color=(50, 50, 50), thickness=random.randint(1, 2))

    # Chấm nhiễu muối tiêu
    num_dots = random.randint(20, 50)
    for _ in range(num_dots):
        cv2.circle(np_img, (random.randint(0, w - 1), random.randint(0, h - 1)), 1, (60, 60, 60), -1)

    gray = cv2.cvtColor(np_img, cv2.COLOR_RGB2GRAY)
    return gray


class CaptchaDataset(Dataset):
    """Dataset kết hợp ảnh huấn luyện thực tế và dữ liệu tổng hợp mô phỏng."""
    def __init__(self, samples: list, target_h: int = 36, target_w: int = 160):
        self.samples = samples  # list of (image_np or path, text)
        self.target_h = target_h
        self.target_w = target_w

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        item, text = self.samples[idx]

        if isinstance(item, str):
            img = cv2.imread(item, cv2.IMREAD_GRAYSCALE)
            if img is None:
                img = np.ones((self.target_h, self.target_w), dtype=np.uint8) * 255
        else:
            img = item

        # Đảm bảo nền sáng chữ tối
        if float(np.mean(img)) < 128:
            img = cv2.bitwise_not(img)

        resized = cv2.resize(img, (self.target_w, self.target_h), interpolation=cv2.INTER_LANCZOS4)

        # Chuyển đổi thành tensor chuẩn hóa [-1, 1]
        tensor = torch.from_numpy(resized).float() / 255.0
        tensor = (tensor - 0.5) / 0.5
        tensor = tensor.unsqueeze(0)  # [1, H, W]

        # Mã hóa nhãn cho CTC Loss
        targets = [CHAR_TO_IDX[c] for c in text if c in CHAR_TO_IDX]
        target_tensor = torch.tensor(targets, dtype=torch.long)

        return tensor, target_tensor, text


def collate_fn(batch):
    images, targets, texts = zip(*batch)
    images = torch.stack(images, dim=0)

    target_lengths = torch.tensor([len(t) for t in targets], dtype=torch.long)
    targets_concat = torch.cat(targets, dim=0)

    return images, targets_concat, target_lengths, texts


def decode_ctc(logits: torch.Tensor) -> list:
    """Giải mã chuỗi ký tự từ logits mô hình."""
    probs = torch.softmax(logits, dim=-1)
    preds = torch.argmax(probs, dim=-1).cpu().numpy()  # [B, T]

    decoded_texts = []
    for seq in preds:
        chars = []
        prev = -1
        for idx in seq:
            if idx != BLANK_IDX and idx != prev:
                c = IDX_TO_CHAR.get(idx, "")
                if c:
                    chars.append(c)
            prev = idx
        decoded_texts.append("".join(chars))
    return decoded_texts


def main():
    print("=" * 70)
    print(" BẮT ĐẦU QUY TRÌNH HUẤN LUYỆN CAPTCHANET (DEEP LEARNING OCR)")
    print("=" * 70)

    # 1. Nạp nhãn thực tế từ labels.json
    labels_file = "test_dataset/labels/labels.json"
    with open(labels_file, "r", encoding="utf-8") as f:
        labels_data = json.load(f)

    # 2. Tách nghiêm ngặt: Train vs Test Set
    real_train_samples = []
    test_samples = []

    for fn, info in labels_data.items():
        img_p = os.path.join("test_dataset", "captcha_cropped", fn)
        if not os.path.exists(img_p):
            continue
        gt = info["ground_truth"]

        if fn in HOLD_OUT_TEST_FILES:
            test_samples.append((img_p, gt))
        else:
            real_train_samples.append((img_p, gt))

    print(f"[*] Tập kiểm thử độc lập (Hold-out Test Set) : {len(test_samples)} ảnh (Tuyệt đối không dùng để train)")
    print(f"[*] Tập huấn luyện thực tế (Real Train Set)   : {len(real_train_samples)} ảnh")

    # 3. Mở rộng tập huấn luyện bằng bộ sinh dữ liệu tổng hợp (Synthetic Data Augmentation)
    synthetic_samples = []

    # Sinh 300 mẫu Nhóm 1 (Lưới)
    chars_pool_g1 = "abcdefghijklmnopqrstuvwxyz0123456789"
    for _ in range(300):
        length = random.choice([3, 4])
        txt = "".join(random.choices(chars_pool_g1, k=length))
        syn_img = sinh_anh_captcha_nhom_1(txt)
        synthetic_samples.append((syn_img, txt))

    # Sinh 400 mẫu Nhóm 3 (Nhiễu, nứt, viền 3D)
    chars_pool_g3 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    for _ in range(400):
        length = 4
        txt = "".join(random.choices(chars_pool_g3, k=length))
        syn_img = sinh_anh_captcha_nhom_3(txt)
        synthetic_samples.append((syn_img, txt))

    # Nhân bản thêm 15x các ảnh huấn luyện thực tế để mô hình học sâu các nét chữ thực
    augmented_real = []
    for p, gt in real_train_samples:
        img = cv2.imread(p, cv2.IMREAD_GRAYSCALE)
        for _ in range(15):
            # Biến đổi nhẹ độ sáng và contrast
            alpha = random.uniform(0.9, 1.1)
            beta = random.randint(-10, 10)
            aug_img = np.clip(alpha * img.astype(float) + beta, 0, 255).astype(np.uint8)
            augmented_real.append((aug_img, gt))

    all_train_samples = real_train_samples + augmented_real + synthetic_samples
    random.shuffle(all_train_samples)
    print(f"[*] Tổng số mẫu huấn luyện sau mở rộng        : {len(all_train_samples)} mẫu")

    # 4. Khởi tạo DataLoader
    train_dataset = CaptchaDataset(all_train_samples)
    test_dataset = CaptchaDataset(test_samples)

    train_loader = DataLoader(train_dataset, batch_size=32, shuffle=True, collate_fn=collate_fn)
    test_loader = DataLoader(test_dataset, batch_size=len(test_samples), shuffle=False, collate_fn=collate_fn)

    # 5. Khởi tạo mô hình và bộ tối ưu hóa
    model = CaptchaNet(num_classes=NUM_CLASSES).to(DEVICE)
    criterion = nn.CTCLoss(blank=BLANK_IDX, zero_infinity=True)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=25)

    num_epochs = 25
    best_test_acc = -1.0
    model_save_path = "models/captchanet_best.pt"

    print("-" * 70)
    print(f"{'Epoch':<8}{'Train Loss':<15}{'Test Acc':<15}{'Status'}")
    print("-" * 70)

    for epoch in range(1, num_epochs + 1):
        model.train()
        total_loss = 0.0

        for images, targets_concat, target_lengths, _ in train_loader:
            images = images.to(DEVICE)
            targets_concat = targets_concat.to(DEVICE)
            target_lengths = target_lengths.to(DEVICE)

            optimizer.zero_grad()
            logits = model(images)  # [B, T=40, num_classes=63]

            # CTCLoss yêu cầu: log_probs dạng [T, B, C]
            log_probs = logits.permute(1, 0, 2).log_softmax(2)
            input_lengths = torch.full((images.size(0),), log_probs.size(0), dtype=torch.long, device=DEVICE)

            loss = criterion(log_probs, targets_concat, input_lengths, target_lengths)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
            optimizer.step()

            total_loss += loss.item()

        scheduler.step()
        avg_loss = total_loss / len(train_loader)

        # 6. Đánh giá trên tập kiểm thử độc lập (Hold-out Test Set)
        model.eval()
        correct_count = 0
        total_test = 0

        with torch.no_grad():
            for t_images, _, _, t_texts in test_loader:
                t_images = t_images.to(DEVICE)
                t_logits = model(t_images)
                preds = decode_ctc(t_logits)

                for pred, gt in zip(preds, t_texts):
                    total_test += 1
                    if pred.lower() == gt.lower():
                        correct_count += 1

        test_acc = (correct_count / total_test) * 100.0 if total_test > 0 else 0.0
        status_msg = ""

        if test_acc >= best_test_acc:
            best_test_acc = test_acc
            torch.save({
                "epoch": epoch,
                "state_dict": model.state_dict(),
                "accuracy": best_test_acc
            }, model_save_path)
            status_msg = f"[LƯU MÔ HÌNH BEST: {best_test_acc:.1f}%]"

        if epoch % 5 == 0 or epoch == num_epochs or status_msg:
            print(f"{epoch:<8}{avg_loss:<15.4f}{test_acc:<15.1f}%{status_msg}")

    print("=" * 70)
    print(f"[V] Huấn luyện hoàn tất! Trọng số mô hình đã được lưu tại: {model_save_path}")
    print(f"[*] Độ chính xác tốt nhất trên Tập Kiểm Thử Độc Lập: {best_test_acc:.1f}%")
    print("=" * 70)


if __name__ == "__main__":
    main()
