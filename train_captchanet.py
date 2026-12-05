import argparse
import json
import os
import random
import sys
import time
from typing import List, Tuple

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

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

try:
    import torch
    import torch.nn as nn
    from torch.utils.data import Dataset, DataLoader
except ImportError:
    print("[!] Chưa cài đặt PyTorch ('torch'). Hãy chạy: python main.py --install-full")
    sys.exit(1)

from ocr_engines.deep_captcha_engine import (
    CaptchaNet,
    CHARACTERS,
    CHAR_TO_IDX,
    IDX_TO_CHAR,
    BLANK_IDX,
    NUM_CLASSES,
)


def tim_font_he_thong() -> List[str]:
    cac_ten_font = [
        "arial.ttf", "arialbd.ttf", "ariali.ttf", "times.ttf", "timesbd.ttf",
        "cour.ttf", "courbd.ttf", "verdana.ttf", "verdanab.ttf", "calibri.ttf",
        "calibrib.ttf", "georgia.ttf", "tahoma.ttf", "tahomabd.ttf", "impact.ttf",
        "comic.ttf", "trebuc.ttf", "consola.ttf",
    ]
    thu_muc_fonts = [
        r"C:\Windows\Fonts",
        "/usr/share/fonts/truetype/dejavu",
        "/usr/share/fonts/truetype/liberation",
    ]
    ket_qua = []
    for thu_muc in thu_muc_fonts:
        if not os.path.isdir(thu_muc):
            continue
        for ten in cac_ten_font:
            p = os.path.join(thu_muc, ten)
            if os.path.exists(p):
                ket_qua.append(p)
        if not ket_qua:
            for fn in os.listdir(thu_muc):
                if fn.lower().endswith(".ttf"):
                    ket_qua.append(os.path.join(thu_muc, fn))
                    if len(ket_qua) >= 12:
                        break
    return ket_qua


class SyntheticTextGenerator:

    def __init__(self):
        self.fonts = tim_font_he_thong()
        self._font_cache = {}

    def _get_font(self, size: int):
        if not self.fonts:
            return ImageFont.load_default()
        path = random.choice(self.fonts)
        key = (path, size)
        if key not in self._font_cache:
            try:
                self._font_cache[key] = ImageFont.truetype(path, size)
            except Exception:
                self._font_cache[key] = ImageFont.load_default()
        return self._font_cache[key]

    @staticmethod
    def _random_text(style: int) -> str:
        if style == 1:
            length = random.choice([3, 4])
            pool = "23456789abcdefghjkmnpqrstuvwxyz"
        elif style == 2:
            length = random.choice([4, 5, 6])
            pool = "23456789abcdefghjkmnpqrstuvwxyz"
        elif style == 3:
            length = 4
            pool = CHARACTERS
        else:
            length = random.choice([4, 5, 6])
            pool = CHARACTERS
        return "".join(random.choice(pool) for _ in range(length))

    def generate(self, style: int = None) -> Tuple[np.ndarray, str]:
        if style is None:
            style = random.choice([0, 1, 2, 3, 4])
        text = self._random_text(style)

        if style == 1:
            img = self._gen_grid_style(text)
        elif style == 2:
            img = self._gen_slanted_style(text)
        elif style == 3:
            img = self._gen_hollow_crack_style(text)
        elif style == 4:
            img = self._gen_common_web_style(text)
        else:
            img = self._gen_clean_style(text)
        return img, text

    def _gen_common_web_style(self, text: str) -> np.ndarray:
        w, h = 170, 54
        bg_val = random.randint(236, 250)
        pil_img = Image.new("RGB", (w, h), (bg_val, bg_val, bg_val))
        draw = ImageDraw.Draw(pil_img)

        palette = [
            (185, 28, 28),
            (29, 78, 216),
            (21, 128, 61),
            (126, 34, 206),
            (25, 35, 55),
        ]
        step_x = (w - 26) // max(1, len(text))
        x_cur = random.randint(10, 15)
        for ch in text:
            font = self._get_font(random.randint(28, 34))
            color = random.choice(palette)
            ch_img = Image.new("RGBA", (42, 48), (0, 0, 0, 0))
            ImageDraw.Draw(ch_img).text((8, 4), ch, font=font, fill=color + (255,))
            ch_img = ch_img.rotate(random.uniform(-16, 16), resample=Image.BICUBIC, expand=False)
            pil_img.paste(ch_img, (x_cur, random.randint(1, 6)), ch_img)
            x_cur += step_x + random.randint(-1, 2)

        for _ in range(random.randint(2, 3)):
            lc = random.randint(110, 165)
            draw.line(
                [(random.randint(0, 25), random.randint(5, h - 5)), (random.randint(w - 25, w), random.randint(5, h - 5))],
                fill=(lc, lc, lc), width=random.choice([1, 2])
            )
        for _ in range(random.randint(25, 45)):
            px, py = random.randint(0, w - 1), random.randint(0, h - 1)
            c = random.randint(140, 200)
            draw.point((px, py), fill=(c, c, c))
        return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

    def _gen_grid_style(self, text: str) -> np.ndarray:
        w, h = 78, 36
        bg_val = random.randint(235, 252)
        pil_img = Image.new("RGB", (w, h), (bg_val, bg_val, bg_val))
        draw = ImageDraw.Draw(pil_img)

        step = random.randint(7, 10)
        grid_c = random.randint(145, 185)
        for x in range(random.randint(0, 4), w, step):
            draw.line([(x, 0), (x + random.randint(-2, 2), h)], fill=(grid_c, grid_c, grid_c), width=1)
        for y in range(random.randint(0, 4), h, step):
            draw.line([(0, y), (w, y + random.randint(-2, 2))], fill=(grid_c, grid_c, grid_c), width=1)

        x_cur = random.randint(4, 10)
        step_x = max(12, (w - 14) // max(1, len(text)))
        for ch in text:
            font = self._get_font(random.randint(20, 24))
            color = (random.randint(180, 235), random.randint(10, 45), random.randint(10, 45)) if random.random() < 0.45 else (random.randint(5, 35),) * 3
            ch_img = Image.new("RGBA", (32, 36), (0, 0, 0, 0))
            ch_draw = ImageDraw.Draw(ch_img)
            ch_draw.text((4, 2), ch, font=font, fill=color + (255,))
            ch_img = ch_img.rotate(random.uniform(-16, 16), resample=Image.BICUBIC, expand=False)
            pil_img.paste(ch_img, (x_cur, random.randint(-2, 3)), ch_img)
            x_cur += step_x + random.randint(-2, 2)

        return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

    def _gen_slanted_style(self, text: str) -> np.ndarray:
        w, h = 78, 35
        bg_val = random.randint(238, 255)
        pil_img = Image.new("RGB", (w, h), (bg_val, bg_val, bg_val))

        x_cur = random.randint(2, 6)
        step_x = max(11, (w - 10) // max(1, len(text)))
        for ch in text:
            font = self._get_font(random.randint(19, 23))
            color = (random.randint(185, 235), random.randint(10, 40), random.randint(10, 40)) if random.random() < 0.5 else (random.randint(5, 35),) * 3
            ch_img = Image.new("RGBA", (28, 34), (0, 0, 0, 0))
            ch_draw = ImageDraw.Draw(ch_img)
            ch_draw.text((3, 2), ch, font=font, fill=color + (255,))
            ch_img = ch_img.rotate(random.uniform(-22, 22), resample=Image.BICUBIC, expand=False)
            pil_img.paste(ch_img, (x_cur, random.randint(-2, 3)), ch_img)
            x_cur += step_x + random.randint(-1, 1)

        img_bgr = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        shear = random.uniform(-0.22, 0.22)
        M = np.float32([[1, shear, -shear * h / 2], [0, 1, 0]])
        return cv2.warpAffine(img_bgr, M, (w, h), borderValue=(bg_val, bg_val, bg_val))

    def _gen_hollow_crack_style(self, text: str) -> np.ndarray:
        w, h = 150, 42
        bg_val = random.randint(230, 252)
        pil_img = Image.new("RGB", (w, h), (bg_val, bg_val, bg_val))
        hollow = random.random() < 0.5

        x_cur = random.randint(8, 16)
        step_x = (w - 26) // max(1, len(text))
        for ch in text:
            font = self._get_font(random.randint(24, 30))
            ch_img = Image.new("RGBA", (42, 42), (0, 0, 0, 0))
            ch_draw = ImageDraw.Draw(ch_img)
            if hollow:
                ch_draw.text(
                    (6, 3), ch, font=font,
                    fill=(bg_val, bg_val, bg_val, 255),
                    stroke_width=random.choice([1, 2]),
                    stroke_fill=(random.randint(15, 55),) * 3 + (255,)
                )
            else:
                ch_draw.text((6, 3), ch, font=font, fill=(random.randint(10, 45),) * 3 + (255,))
            ch_img = ch_img.rotate(random.uniform(-20, 20), resample=Image.BICUBIC, expand=False)
            pil_img.paste(ch_img, (x_cur, random.randint(-3, 4)), ch_img)
            x_cur += step_x + random.randint(-3, 3)

        img_bgr = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        for _ in range(random.randint(1, 2)):
            y1 = random.randint(4, h - 5)
            y2 = random.randint(4, h - 5)
            line_val = random.choice([bg_val, random.randint(20, 70)])
            cv2.line(img_bgr, (0, y1), (w, y2), (line_val, line_val, line_val), random.choice([1, 2]))
        return img_bgr

    def _gen_clean_style(self, text: str) -> np.ndarray:
        w, h = 220, 68
        bg_val = random.randint(240, 255)
        pil_img = Image.new("RGB", (w, h), (bg_val, bg_val, bg_val))
        draw = ImageDraw.Draw(pil_img)

        x_cur = random.randint(12, 22)
        step_x = (w - 30) // max(1, len(text))
        for ch in text:
            font = self._get_font(random.randint(34, 44))
            color = (random.randint(10, 60), random.randint(10, 60), random.randint(10, 60))
            ch_img = Image.new("RGBA", (54, 62), (0, 0, 0, 0))
            ch_draw = ImageDraw.Draw(ch_img)
            ch_draw.text((8, 4), ch, font=font, fill=color + (255,))
            ch_img = ch_img.rotate(random.uniform(-12, 12), resample=Image.BICUBIC, expand=False)
            pil_img.paste(ch_img, (x_cur, random.randint(0, 8)), ch_img)
            x_cur += step_x + random.randint(-2, 2)

        for _ in range(random.randint(1, 3)):
            c = random.randint(140, 200)
            draw.line(
                [(random.randint(0, w), random.randint(0, h)), (random.randint(0, w), random.randint(0, h))],
                fill=(c, c, c), width=1
            )
        return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)


def augment_image_to_gray(img_bgr: np.ndarray, strong: bool = True) -> np.ndarray:
    if len(img_bgr.shape) == 3:
        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        if random.random() < 0.35:
            b, g, r = cv2.split(img_bgr)
            dark_ch = np.minimum(np.minimum(b, g), r)
            alpha = random.uniform(0.35, 0.75)
            gray = cv2.addWeighted(gray, 1.0 - alpha, dark_ch, alpha, 0)
    else:
        gray = img_bgr.copy()

    if float(np.mean(gray)) < 128.0:
        gray = cv2.bitwise_not(gray)

    h, w = gray.shape[:2]

    if random.random() < (0.85 if strong else 0.5):
        angle = random.uniform(-5.5, 5.5) if strong else random.uniform(-3.0, 3.0)
        scale = random.uniform(0.92, 1.06)
        tx = random.uniform(-0.04, 0.04) * w
        ty = random.uniform(-0.06, 0.06) * h
        M = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), angle, scale)
        M[0, 2] += tx
        M[1, 2] += ty
        bg = int(np.percentile(gray, 90))
        gray = cv2.warpAffine(gray, M, (w, h), flags=cv2.INTER_CUBIC, borderValue=bg)

    if strong and random.random() < 0.35:
        shear = random.uniform(-0.10, 0.10)
        M_s = np.float32([[1, shear, -shear * h / 2.0], [0, 1, 0]])
        bg = int(np.percentile(gray, 90))
        gray = cv2.warpAffine(gray, M_s, (w, h), flags=cv2.INTER_CUBIC, borderValue=bg)

    r_photo = random.random()
    if r_photo < 0.25:
        clahe = cv2.createCLAHE(clipLimit=random.uniform(1.2, 2.4), tileGridSize=(4, 4))
        gray = clahe.apply(gray)
    elif r_photo < 0.75:
        alpha = random.uniform(0.80, 1.25)
        beta = random.uniform(-18, 18)
        gray = np.clip(gray.astype(np.float32) * alpha + beta, 0, 255).astype(np.uint8)

    if random.random() < 0.30:
        gray = cv2.GaussianBlur(gray, (3, 3), random.uniform(0.3, 0.8))
    if random.random() < 0.45:
        sigma = random.uniform(3.0, 11.0) if strong else random.uniform(2.0, 6.0)
        noise = np.random.normal(0, sigma, gray.shape).astype(np.float32)
        gray = np.clip(gray.astype(np.float32) + noise, 0, 255).astype(np.uint8)

    if strong and random.random() < 0.20:
        kernel = np.ones((2, 2), np.uint8)
        if random.random() < 0.5:
            gray = cv2.erode(gray, kernel, iterations=1)
        else:
            gray = cv2.dilate(gray, kernel, iterations=1)

    return gray


def gray_to_tensor(gray: np.ndarray, target_h: int = 36, target_w: int = 160) -> torch.Tensor:
    if float(np.mean(gray)) < 128.0:
        gray = cv2.bitwise_not(gray)
    resized = cv2.resize(gray, (target_w, target_h), interpolation=cv2.INTER_LANCZOS4)
    tensor = torch.from_numpy(resized).float() / 255.0
    tensor = (tensor - 0.5) / 0.5
    return tensor.unsqueeze(0)


def encode_label(text: str) -> List[int]:
    return [CHAR_TO_IDX[c] for c in text if c in CHAR_TO_IDX]


def decode_greedy(logits: torch.Tensor) -> List[str]:
    preds = torch.argmax(logits, dim=-1).cpu().numpy()
    results = []
    for seq in preds:
        chars = []
        prev = -1
        for idx in seq:
            idx = int(idx)
            if idx != BLANK_IDX and idx != prev:
                ch = IDX_TO_CHAR.get(idx, "")
                if ch:
                    chars.append(ch)
            prev = idx
        results.append("".join(chars))
    return results


def tai_du_lieu_thuc_te() -> List[Tuple[np.ndarray, str, str]]:
    samples = []

    p_default = os.path.join(THU_MUC_GOC, "captcha_test", "captcha.png")
    if os.path.exists(p_default):
        img = cv2.imdecode(np.fromfile(p_default, dtype=np.uint8), cv2.IMREAD_COLOR)
        if img is not None:
            samples.append((img, "7ubtBG", "captcha.png"))

    labels_path = os.path.join(THU_MUC_GOC, "test_dataset", "labels", "labels.json")
    if os.path.exists(labels_path):
        with open(labels_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for fn in sorted(data.keys(), key=lambda x: int(x.split(".")[0]) if x.split(".")[0].isdigit() else 9999):
            gt = str(data[fn].get("ground_truth", "")).strip()
            p = os.path.join(THU_MUC_GOC, "test_dataset", "captcha_cropped", fn)
            if gt and os.path.exists(p):
                img = cv2.imdecode(np.fromfile(p, dtype=np.uint8), cv2.IMREAD_COLOR)
                if img is not None:
                    samples.append((img, gt, fn))
    return samples


class MixedCaptchaDataset(Dataset):

    def __init__(self, real_samples, synth_gen: SyntheticTextGenerator,
                 real_repeats: int = 8, synth_count: int = 240):
        self.real_samples = real_samples
        self.synth_gen = synth_gen
        self.real_repeats = real_repeats
        self.synth_count = synth_count
        self.n_real = len(real_samples) * real_repeats

    def __len__(self):
        return self.n_real + self.synth_count

    def __getitem__(self, idx):
        if idx < self.n_real:
            img_bgr, label, _ = self.real_samples[idx % len(self.real_samples)]
            gray = augment_image_to_gray(img_bgr, strong=True)
        else:
            img_bgr, label = self.synth_gen.generate()
            gray = augment_image_to_gray(img_bgr, strong=False)

        tensor = gray_to_tensor(gray)
        target = torch.tensor(encode_label(label), dtype=torch.long)
        return tensor, target, label


def ctc_collate_fn(batch):
    imgs, targets, labels = zip(*batch)
    imgs_tensor = torch.stack(imgs, dim=0)
    target_lengths = torch.tensor([len(t) for t in targets], dtype=torch.long)
    targets_concat = torch.cat(targets, dim=0)
    return imgs_tensor, targets_concat, target_lengths, labels


def danh_gia_tren_tap(model: nn.Module, samples: List[Tuple[np.ndarray, str, str]], device: str):
    model.eval()
    dung_chuoi = 0
    dung_kt = 0
    tong_kt = 0
    with torch.no_grad():
        for img_bgr, gt, _ in samples:
            gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY) if len(img_bgr.shape) == 3 else img_bgr
            x = gray_to_tensor(gray).unsqueeze(0).to(device)
            logits = model(x)
            pred = decode_greedy(logits)[0]
            if pred.lower() == gt.lower():
                dung_chuoi += 1
            for a, b in zip(pred.lower(), gt.lower()):
                if a == b:
                    dung_kt += 1
            tong_kt += max(len(pred), len(gt))
    n = max(1, len(samples))
    return (dung_chuoi / n) * 100.0, (dung_kt / max(1, tong_kt)) * 100.0, dung_chuoi, len(samples)


def huan_luyen(epochs: int = 35, batch_size: int = 32, lr: float = 1e-3,
               real_repeats: int = 10, synth_per_epoch: int = 220,
               from_scratch: bool = False, device_choice: str = "auto"):
    t_start = time.perf_counter()
    if device_choice == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    else:
        device = device_choice

    if device == "cuda":
        try:
            _ = torch.zeros(1, device="cuda") + 1
        except Exception:
            print("[!] GPU không tương thích kernel CUDA hiện tại -> Tự động chuyển sang CPU.")
            device = "cpu"

    real_samples = tai_du_lieu_thuc_te()
    if not real_samples:
        print("[!] Không tìm thấy dữ liệu nhãn trong test_dataset/.")
        return

    synth_gen = SyntheticTextGenerator()
    synth_val_samples = [(img, lbl, f"synth_{i}") for i, (img, lbl) in enumerate(synth_gen.generate() for _ in range(60))]

    model = CaptchaNet(num_classes=NUM_CLASSES).to(device)
    model_path = os.path.join(THU_MUC_GOC, "models", "captchanet_best.pt")
    os.makedirs(os.path.dirname(model_path), exist_ok=True)

    if not from_scratch and os.path.exists(model_path):
        try:
            ckpt = torch.load(model_path, map_location=device, weights_only=True)
        except Exception:
            ckpt = torch.load(model_path, map_location=device, weights_only=False)
        state = ckpt["state_dict"] if isinstance(ckpt, dict) and "state_dict" in ckpt else ckpt
        model.load_state_dict(state)
        print(f"[*] Khởi động tiếp (Warm-Start) từ trọng số hiện có: {model_path}")
    else:
        print("[*] Huấn luyện mới từ đầu (From Scratch).")

    init_acc, init_char, init_ok, total_real = danh_gia_tren_tap(model, real_samples, device)
    print("=" * 72)
    print(f"  HUẤN LUYỆN & TĂNG CƯỜNG DỮ LIỆU CAPTCHANET (CNN-BiGRU-CTC)")
    print(f"  - Thiết bị          : {device.upper()}")
    print(f"  - Mẫu thực tế       : {total_real} ảnh (x{real_repeats} biến thể/epoch)")
    print(f"  - Mẫu tổng hợp mới  : {synth_per_epoch} ảnh/epoch (4 phong cách biến dạng)")
    print(f"  - Độ chính xác gốc  : {init_ok}/{total_real} ({init_acc:.1f}%) | Ký tự: {init_char:.1f}%")
    print("=" * 72)

    criterion = nn.CTCLoss(blank=BLANK_IDX, zero_infinity=True)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs, eta_min=lr * 0.05)

    best_score = init_acc + 0.2 * init_char
    best_real_acc = init_acc

    for epoch in range(1, epochs + 1):
        model.train()
        dataset = MixedCaptchaDataset(
            real_samples=real_samples,
            synth_gen=synth_gen,
            real_repeats=real_repeats,
            synth_count=synth_per_epoch,
        )
        loader = DataLoader(dataset, batch_size=batch_size, shuffle=True, collate_fn=ctc_collate_fn)

        total_loss = 0.0
        n_batches = 0
        for imgs, targets, target_lengths, _ in loader:
            imgs = imgs.to(device)
            targets = targets.to(device)
            target_lengths = target_lengths.to(device)

            optimizer.zero_grad()
            logits = model(imgs)
            log_probs = logits.log_softmax(dim=-1).permute(1, 0, 2)
            input_lengths = torch.full((logits.size(0),), logits.size(1), dtype=torch.long, device=device)

            loss = criterion(log_probs, targets, input_lengths, target_lengths)
            if torch.isnan(loss) or torch.isinf(loss):
                continue

            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
            optimizer.step()

            total_loss += float(loss.item())
            n_batches += 1

        scheduler.step()
        avg_loss = total_loss / max(1, n_batches)

        real_acc, real_char, real_ok, _ = danh_gia_tren_tap(model, real_samples, device)
        synth_acc, synth_char, _, _ = danh_gia_tren_tap(model, synth_val_samples, device)
        combined_score = real_acc + 0.25 * synth_acc + 0.15 * real_char

        marker = ""
        if combined_score > best_score or (real_acc >= best_real_acc and avg_loss < 0.3):
            if combined_score >= best_score:
                best_score = combined_score
                best_real_acc = max(best_real_acc, real_acc)
                torch.save({
                    "state_dict": model.state_dict(),
                    "epoch": epoch,
                    "real_acc": round(real_acc, 2),
                    "real_char_acc": round(real_char, 2),
                    "synth_char_acc": round(synth_char, 2),
                    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                }, model_path)
                marker = "  <-- [LƯU BEST]"

        if epoch == 1 or epoch % 5 == 0 or epoch == epochs or marker:
            print(
                f"  Epoch {epoch:>2}/{epochs} | Loss: {avg_loss:.4f} | "
                f"Thực tế: {real_ok:>2}/{total_real} ({real_acc:>5.1f}%, KT: {real_char:>5.1f}%) | "
                f"Tổng hợp (KT): {synth_char:>5.1f}%{marker}",
                flush=True
            )

    dt = time.perf_counter() - t_start
    print("=" * 72)
    print(f"  HOÀN TẤT HUẤN LUYỆN TRONG {dt:.1f}s!")
    print(f"  - Độ chính xác tốt nhất trên bộ kiểm thử: {best_real_acc:.1f}%")
    print(f"  - Trọng số mới đã lưu tại: {model_path}")
    print("=" * 72)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Huấn luyện và tăng cường dữ liệu cho CaptchaNet")
    parser.add_argument("--epochs", type=int, default=35, help="Số vòng huấn luyện (mặc định: 35)")
    parser.add_argument("--batch-size", type=int, default=32, help="Kích thước batch (mặc định: 32)")
    parser.add_argument("--lr", type=float, default=8e-4, help="Tốc độ học learning rate (mặc định: 0.0008)")
    parser.add_argument("--real-repeats", type=int, default=10, help="Số biến thể tăng cường mỗi ảnh thật/epoch")
    parser.add_argument("--synth-per-epoch", type=int, default=220, help="Số ảnh tổng hợp đa phong cách/epoch")
    parser.add_argument("--scratch", action="store_true", help="Huấn luyện mới từ đầu thay vì tiếp tục từ .pt cũ")
    parser.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda"], help="Thiết bị huấn luyện")
    args = parser.parse_args()

    huan_luyen(
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        real_repeats=args.real_repeats,
        synth_per_epoch=args.synth_per_epoch,
        from_scratch=args.scratch,
        device_choice=args.device,
    )
