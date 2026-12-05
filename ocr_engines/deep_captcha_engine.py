from __future__ import annotations

import os
import time
import cv2
import numpy as np
from typing import Dict, Any, Optional, Tuple
from .base_engine import BaseOCREngine, EngineResult

try:
    import torch
    import torch.nn as nn
    _HAS_TORCH = True
except ImportError:
    torch = None
    nn = None
    _HAS_TORCH = False

CHARACTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
CHAR_TO_IDX = {char: idx + 1 for idx, char in enumerate(CHARACTERS)}
IDX_TO_CHAR = {idx + 1: char for idx, char in enumerate(CHARACTERS)}
BLANK_IDX = 0
NUM_CLASSES = len(CHARACTERS) + 1


if _HAS_TORCH:
    class CaptchaNet(nn.Module):
        def __init__(self, num_classes: int = NUM_CLASSES):
            super().__init__()
            self.features = nn.Sequential(
                nn.Conv2d(1, 32, kernel_size=3, padding=1),
                nn.BatchNorm2d(32),
                nn.LeakyReLU(0.1, inplace=True),
                nn.MaxPool2d(2, 2),

                nn.Conv2d(32, 64, kernel_size=3, padding=1),
                nn.BatchNorm2d(64),
                nn.LeakyReLU(0.1, inplace=True),
                nn.MaxPool2d(2, 2),

                nn.Conv2d(64, 128, kernel_size=3, padding=1),
                nn.BatchNorm2d(128),
                nn.LeakyReLU(0.1, inplace=True),
                nn.MaxPool2d(kernel_size=(2, 1), stride=(2, 1)),

                nn.Conv2d(128, 256, kernel_size=3, padding=1),
                nn.BatchNorm2d(256),
                nn.LeakyReLU(0.1, inplace=True),
                nn.MaxPool2d(kernel_size=(4, 1), stride=(4, 1)),
                nn.Dropout(0.2)
            )

            self.rnn = nn.GRU(
                input_size=256,
                hidden_size=128,
                num_layers=2,
                bidirectional=True,
                batch_first=True,
                dropout=0.2
            )

            self.fc = nn.Linear(256, num_classes)

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            conv_out = self.features(x)
            conv_out = conv_out.squeeze(2)
            seq_in = conv_out.permute(0, 2, 1)

            rnn_out, _ = self.rnn(seq_in)
            logits = self.fc(rnn_out)
            return logits
else:
    CaptchaNet = None


class DeepCaptchaEngine(BaseOCREngine):
    def __init__(self, model_path: Optional[str] = None, device: Optional[str] = None):
        super().__init__("Deep CaptchaNet (CNN-BiGRU-CTC)")
        self.model_path = model_path or os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "models", "captchanet_best.pt"
        )
        self._requested_device = device
        self._device = None
        self._model = None
        self._init_failed = False
        self._target_h = 36
        self._target_w = 160

    def initialize(self) -> bool:
        if self._is_ready and self._model is not None:
            return True
        if self._init_failed or not _HAS_TORCH:
            self._is_ready = False
            return False
        if not os.path.exists(self.model_path):
            self._init_failed = True
            self._is_ready = False
            return False

        try:
            if self._requested_device:
                self._device = self._requested_device
            else:
                self._device = "cuda" if torch.cuda.is_available() else "cpu"

            self._model = CaptchaNet(num_classes=NUM_CLASSES).to(self._device)

            try:
                checkpoint = torch.load(self.model_path, map_location=self._device, weights_only=True)
            except TypeError:
                checkpoint = torch.load(self.model_path, map_location=self._device)
            except Exception:
                checkpoint = torch.load(self.model_path, map_location=self._device, weights_only=False)

            if isinstance(checkpoint, dict) and "state_dict" in checkpoint:
                self._model.load_state_dict(checkpoint["state_dict"])
            elif isinstance(checkpoint, dict):
                self._model.load_state_dict(checkpoint)

            try:
                print(f"[*] DeepCaptchaEngine: Đã nạp mô hình từ {self.model_path} ({self._device})")
            except Exception:
                pass

            self._model.eval()
            self._is_ready = True
            return True
        except Exception as e:
            try:
                print(f"[!] Không thể khởi tạo DeepCaptchaEngine: {e}")
            except Exception:
                pass
            self._init_failed = True
            self._is_ready = False
            return False

    def is_available(self) -> bool:
        return bool(_HAS_TORCH and os.path.exists(self.model_path) and not self._init_failed)

    def _to_normalized_tensor(self, gray: np.ndarray) -> torch.Tensor:
        if float(np.mean(gray)) < 128.0:
            gray = cv2.bitwise_not(gray)
        resized = cv2.resize(gray, (self._target_w, self._target_h), interpolation=cv2.INTER_LANCZOS4)
        tensor = torch.from_numpy(resized).float() / 255.0
        tensor = (tensor - 0.5) / 0.5
        return tensor.unsqueeze(0)

    def _preprocess_image(self, img_np: np.ndarray) -> torch.Tensor:
        if len(img_np.shape) == 3:
            gray = cv2.cvtColor(img_np, cv2.COLOR_BGR2GRAY)
        else:
            gray = img_np.copy()
        return self._to_normalized_tensor(gray).unsqueeze(0).to(self._device)

    def _preprocess_tta_views(self, img_np: np.ndarray) -> torch.Tensor:
        if len(img_np.shape) == 3:
            gray = cv2.cvtColor(img_np, cv2.COLOR_BGR2GRAY)
            b, g, r = cv2.split(img_np)
            dark_ch = np.minimum(np.minimum(b, g), r)
            blended_dark = cv2.addWeighted(gray, 0.5, dark_ch, 0.5, 0)
        else:
            gray = img_np.copy()
            blended_dark = cv2.normalize(gray, None, 0, 255, cv2.NORM_MINMAX)

        clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(4, 4))
        clahe_gray = clahe.apply(gray)

        views = [
            self._to_normalized_tensor(gray),
            self._to_normalized_tensor(blended_dark),
            self._to_normalized_tensor(clahe_gray),
        ]
        return torch.stack(views, dim=0).to(self._device)

    @staticmethod
    def _decode_probs_greedy(probs_2d: np.ndarray) -> Tuple[str, float]:
        preds = np.argmax(probs_2d, axis=-1)
        max_probs = np.max(probs_2d, axis=-1)

        decoded_chars = []
        conf_scores = []
        prev_idx = -1

        for idx, prob in zip(preds, max_probs):
            if idx != BLANK_IDX and idx != prev_idx:
                char = IDX_TO_CHAR.get(int(idx), "")
                if char:
                    decoded_chars.append(char)
                    conf_scores.append(float(prob))
            prev_idx = int(idx)

        text = "".join(decoded_chars)
        avg_conf = round(float(np.mean(conf_scores)) * 100.0, 1) if conf_scores else 0.0
        return text, avg_conf

    def _decode_ctc_greedy(self, logits: torch.Tensor) -> Tuple[str, float]:
        probs = torch.softmax(logits, dim=-1).squeeze(0).cpu().numpy()
        return self._decode_probs_greedy(probs)

    def recognize(self, image_np: np.ndarray, use_tta: bool = True, **kwargs) -> EngineResult:
        t0 = time.perf_counter()
        if not self._is_ready:
            if not self.initialize():
                return EngineResult("", 0.0, 0.0, self.name, {"error": "DeepCaptchaEngine unavailable"})

        if image_np is None:
            return EngineResult("", 0.0, 0.0, self.name, {"error": "Input image is None"})

        try:
            x = self._preprocess_image(image_np)
            with torch.no_grad():
                logits = self._model(x)
            text, conf = self._decode_ctc_greedy(logits)
            used_tta = False

            if use_tta and (conf < 90.0 or len(text) < 3):
                x_tta = self._preprocess_tta_views(image_np)
                with torch.no_grad():
                    logits_tta = self._model(x_tta)
                    probs_tta = torch.softmax(logits_tta, dim=-1).cpu().numpy()
                weights = np.array([0.50, 0.30, 0.20], dtype=np.float32)[:, None, None]
                avg_probs = np.sum(probs_tta * weights, axis=0)
                tta_text, tta_conf = self._decode_probs_greedy(avg_probs)
                if tta_text and (tta_conf >= conf or len(text) < 3):
                    text, conf = tta_text, tta_conf
                    used_tta = True

            proc_time = round(time.perf_counter() - t0, 3)

            return EngineResult(
                text=text,
                confidence=conf,
                processing_time=proc_time,
                engine_name=self.name,
                details={"model": "CaptchaNet", "device": self._device, "tta": used_tta}
            )
        except Exception as e:
            proc_time = round(time.perf_counter() - t0, 3)
            return EngineResult("", 0.0, proc_time, self.name, {"error": str(e)})

    def get_info(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "available": self.is_available(),
            "weights_exist": os.path.exists(self.model_path),
            "device": self._device or ("CUDA/CPU Ready" if _HAS_TORCH else "PyTorch not installed"),
            "model_path": self.model_path
        }
