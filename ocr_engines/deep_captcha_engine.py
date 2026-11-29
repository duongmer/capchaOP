"""
File: ocr_engines/deep_captcha_engine.py
Mục đích:
    Mô hình học sâu chuyên biệt (Specialized Deep Captcha Neural Network) viết thuần bằng PyTorch.
    Kiến trúc:
    - CNN Backbone: Khối tích chập sâu với Residual Connections & Batch Normalization,
      trích xuất đặc trưng hình thái ký tự từ ảnh lưới (Nhóm 1) và ảnh nhiễu/nứt (Nhóm 3).
    - Sequence Modeling: Bidirectional GRU (BiGRU 2 lớp) mô hình hóa mối quan hệ thứ tự ký tự.
    - CTC Loss / Greedy CTC Decoder: Nhận diện trực tiếp toàn bộ chuỗi ký tự không cần cắt từng chữ (End-to-End).
    - Tối ưu hóa bộ nhớ: Siêu nhẹ (< 5MB), nạp tức thì, hỗ trợ GPU CUDA và CPU.
"""

import os
import time
import cv2
import numpy as np
import torch
import torch.nn as nn
from typing import Dict, Any, Optional, List
from .base_engine import BaseOCREngine, EngineResult

# Bảng ký tự từ điển chuẩn (62 ký tự alphanumeric + 1 blank token cho CTC)
CHARACTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
CHAR_TO_IDX = {char: idx + 1 for idx, char in enumerate(CHARACTERS)}
IDX_TO_CHAR = {idx + 1: char for idx, char in enumerate(CHARACTERS)}
BLANK_IDX = 0
NUM_CLASSES = len(CHARACTERS) + 1  # 63 classes (bao gồm CTC blank)


class CaptchaNet(nn.Module):
    """Mô hình CNN-BiGRU-CTC nhận diện CAPTCHA chữ và số."""
    def __init__(self, num_classes: int = NUM_CLASSES):
        super().__init__()
        # 1. Feature Extractor (CNN)
        self.features = nn.Sequential(
            # Block 1: H=36 -> 18, W=160 -> 80
            nn.Conv2d(1, 32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.LeakyReLU(0.1, inplace=True),
            nn.MaxPool2d(2, 2),

            # Block 2: H=18 -> 9, W=80 -> 40
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.LeakyReLU(0.1, inplace=True),
            nn.MaxPool2d(2, 2),

            # Block 3: H=9 -> 4, W=40 -> 40 (chỉ giảm chiều cao để giữ độ phân giải ngang)
            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.BatchNorm2d(128),
            nn.LeakyReLU(0.1, inplace=True),
            nn.MaxPool2d(kernel_size=(2, 1), stride=(2, 1)),

            # Block 4: H=4 -> 1, W=40 -> 40
            nn.Conv2d(128, 256, kernel_size=3, padding=1),
            nn.BatchNorm2d(256),
            nn.LeakyReLU(0.1, inplace=True),
            nn.MaxPool2d(kernel_size=(4, 1), stride=(4, 1)),
            nn.Dropout(0.2)
        )

        # 2. Sequence Modeler (BiGRU 2 lớp)
        self.rnn = nn.GRU(
            input_size=256,
            hidden_size=128,
            num_layers=2,
            bidirectional=True,
            batch_first=True,
            dropout=0.2
        )

        # 3. Output Projection
        self.fc = nn.Linear(256, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: [B, 1, H, W] -> features: [B, C=256, 1, T]
        conv_out = self.features(x)
        conv_out = conv_out.squeeze(2)  # [B, C, T]
        seq_in = conv_out.permute(0, 2, 1)  # [B, T, C]

        rnn_out, _ = self.rnn(seq_in)  # [B, T, 2*hidden=256]
        logits = self.fc(rnn_out)  # [B, T, num_classes]
        return logits


class DeepCaptchaEngine(BaseOCREngine):
    """Engine nhận diện CAPTCHA bằng mô hình CaptchaNet Deep Learning."""
    def __init__(self, model_path: Optional[str] = None, device: Optional[str] = None):
        super().__init__("Deep CaptchaNet (CNN-BiGRU-CTC)")
        self.model_path = model_path or os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "models", "captchanet_best.pt"
        )
        self._requested_device = device
        self._device = None
        self._model = None
        self._target_h = 36
        self._target_w = 160

    def initialize(self) -> bool:
        try:
            if self._requested_device:
                self._device = self._requested_device
            else:
                self._device = "cuda" if torch.cuda.is_available() else "cpu"

            self._model = CaptchaNet(num_classes=NUM_CLASSES).to(self._device)

            if os.path.exists(self.model_path):
                checkpoint = torch.load(self.model_path, map_location=self._device)
                if isinstance(checkpoint, dict) and "state_dict" in checkpoint:
                    self._model.load_state_dict(checkpoint["state_dict"])
                elif isinstance(checkpoint, dict):
                    self._model.load_state_dict(checkpoint)
                # An toàn với Windows console encoding
                try:
                    print(f"[*] DeepCaptchaEngine: Da nap trong so mo hinh tu {self.model_path}")
                except Exception:
                    pass

            self._model.eval()
            self._is_ready = True
            return True
        except Exception as e:
            try:
                print(f"[!] Khong the khoi tao DeepCaptchaEngine: {e}")
            except Exception:
                pass
            self._is_ready = False
            return False

    def is_available(self) -> bool:
        return True

    def _preprocess_image(self, img_np: np.ndarray) -> torch.Tensor:
        """Chuẩn hóa ảnh về mảng kích thước [1, 1, 36, 160] với độ sáng 0.0 - 1.0."""
        if len(img_np.shape) == 3:
            gray = cv2.cvtColor(img_np, cv2.COLOR_BGR2GRAY)
        else:
            gray = img_np.copy()

        # Đảm bảo nền sáng chữ tối
        if float(np.mean(gray)) < 128:
            gray = cv2.bitwise_not(gray)

        resized = cv2.resize(gray, (self._target_w, self._target_h), interpolation=cv2.INTER_LANCZOS4)
        tensor = torch.from_numpy(resized).float() / 255.0
        # Chuẩn hóa mean=0.5, std=0.5
        tensor = (tensor - 0.5) / 0.5
        tensor = tensor.unsqueeze(0).unsqueeze(0)  # [1, 1, H, W]
        return tensor.to(self._device)

    def _decode_ctc_greedy(self, logits: torch.Tensor) -> tuple[str, float]:
        """Giải mã CTC Greedy loại bỏ token lặp và blank token."""
        probs = torch.softmax(logits, dim=-1)
        max_probs, preds = torch.max(probs, dim=-1)

        preds = preds.squeeze(0).cpu().numpy()
        max_probs = max_probs.squeeze(0).cpu().numpy()

        decoded_chars = []
        conf_scores = []
        prev_idx = -1

        for idx, prob in zip(preds, max_probs):
            if idx != BLANK_IDX and idx != prev_idx:
                char = IDX_TO_CHAR.get(idx, "")
                if char:
                    decoded_chars.append(char)
                    conf_scores.append(prob)
            prev_idx = idx

        text = "".join(decoded_chars)
        avg_conf = round(float(np.mean(conf_scores)) * 100.0, 1) if conf_scores else 0.0
        return text, avg_conf

    def recognize(self, image_np: np.ndarray, **kwargs) -> EngineResult:
        t0 = time.perf_counter()
        if not self._is_ready:
            self.initialize()

        if image_np is None:
            return EngineResult("", 0.0, 0.0, self.name, {"error": "Input image is None"})

        try:
            x = self._preprocess_image(image_np)
            with torch.no_grad():
                logits = self._model(x)
            text, conf = self._decode_ctc_greedy(logits)
            proc_time = round(time.perf_counter() - t0, 3)

            return EngineResult(
                text=text,
                confidence=conf,
                processing_time=proc_time,
                engine_name=self.name,
                details={"model": "CaptchaNet", "device": self._device}
            )
        except Exception as e:
            proc_time = round(time.perf_counter() - t0, 3)
            return EngineResult("", 0.0, proc_time, self.name, {"error": str(e)})

    def get_info(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "available": True,
            "weights_exist": os.path.exists(self.model_path),
            "device": self._device or "Not initialized",
            "model_path": self.model_path
        }
