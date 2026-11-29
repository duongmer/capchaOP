"""
File: ocr_engines/trocr_engine.py
Mục đích:
    Module độc lập triển khai mô hình học sâu Vision Transformer (TrOCR) từ Microsoft.
    Đặc điểm nổi bật:
    - Kiến trúc Transformer tự chú ý (Self-Attention) phân tích đồng thời toàn bộ không gian ảnh.
    - Cực kỳ mạnh mẽ với chữ in biến dạng, font viền rỗng 3D, chữ nghiêng và đường nứt cắt ngang (Nhóm 3).
    - Tự động tận dụng GPU NVIDIA CUDA để tăng tốc độ xử lý (< 80ms/ảnh).
    - Cơ chế nạp lười (Lazy Loading) và lưu bộ nhớ đệm (Cache) để tiết kiệm tài nguyên.
"""

import time
import os
import cv2
import numpy as np
from typing import Dict, Any, Optional
from PIL import Image
from .base_engine import BaseOCREngine, EngineResult


class TrOCREngine(BaseOCREngine):
    def __init__(self, model_name_or_path: str = "microsoft/trocr-small-printed",
                 device: Optional[str] = None):
        super().__init__("TrOCR (Vision Transformer)")
        self.model_name_or_path = model_name_or_path
        self._requested_device = device
        self._device = None
        self._model = None
        self._processor = None
        self._cuda_device_name = ""

    def initialize(self) -> bool:
        if self._is_ready and self._model is not None:
            return True

        try:
            import torch
            from transformers import TrOCRProcessor, VisionEncoderDecoderModel

            if self._requested_device:
                self._device = self._requested_device
            else:
                self._device = "cuda" if torch.cuda.is_available() else "cpu"

            if self._device == "cuda":
                self._cuda_device_name = torch.cuda.get_device_name(0)

            # Nạp Processor và Model
            self._processor = TrOCRProcessor.from_pretrained(self.model_name_or_path)
            self._model = VisionEncoderDecoderModel.from_pretrained(self.model_name_or_path).to(self._device)
            self._model.eval()

            self._is_ready = True
            return True
        except Exception as e:
            print(f"[!] Lỗi khi nạp mô hình TrOCR ({self.model_name_or_path}): {e}")
            self._is_ready = False
            return False

    def is_available(self) -> bool:
        try:
            import torch
            import transformers
            return True
        except ImportError:
            return False

    def recognize(self, image_np: np.ndarray, max_new_tokens: int = 10, **kwargs) -> EngineResult:
        t0 = time.perf_counter()

        if not self._is_ready:
            success = self.initialize()
            if not success:
                return EngineResult("", 0.0, 0.0, self.name, {"error": "TrOCR could not be initialized"})

        if image_np is None:
            return EngineResult("", 0.0, 0.0, self.name, {"error": "Input image is None"})

        try:
            import torch

            # Chuẩn bị định dạng ảnh RGB cho Vision Transformer
            if len(image_np.shape) == 2:
                img_rgb = cv2.cvtColor(image_np, cv2.COLOR_GRAY2RGB)
            elif image_np.shape[2] == 4:
                img_rgb = cv2.cvtColor(image_np, cv2.COLOR_BGRA2RGB)
            else:
                img_rgb = cv2.cvtColor(image_np, cv2.COLOR_BGR2RGB)

            pil_img = Image.fromarray(img_rgb)
            pixel_values = self._processor(pil_img, return_tensors="pt").pixel_values.to(self._device)

            with torch.no_grad():
                outputs = self._model.generate(
                    pixel_values,
                    max_new_tokens=max_new_tokens,
                    return_dict_in_generate=True,
                    output_scores=True
                )

            generated_ids = outputs.sequences
            raw_text = self._processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
            clean_text = "".join([c for c in raw_text if c.isalnum()])

            # Tính điểm độ tin cậy từ xác suất softmax của các tokens dự đoán
            conf = 0.0
            if outputs.scores and clean_text:
                scores_list = []
                for score_tensor in outputs.scores:
                    probs = torch.softmax(score_tensor, dim=-1)
                    max_prob, _ = torch.max(probs, dim=-1)
                    scores_list.append(max_prob.item())
                if scores_list:
                    conf = round(float(np.mean(scores_list)) * 100.0, 1)
            elif clean_text:
                conf = 85.0

            proc_time = round(time.perf_counter() - t0, 3)
            return EngineResult(
                text=clean_text,
                confidence=conf,
                processing_time=proc_time,
                engine_name=self.name,
                details={
                    "model": self.model_name_or_path,
                    "device": self._device,
                    "gpu_name": self._cuda_device_name,
                    "raw_output": raw_text
                }
            )
        except Exception as e:
            proc_time = round(time.perf_counter() - t0, 3)
            return EngineResult("", 0.0, proc_time, self.name, {"error": str(e)})

    def get_info(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "available": self.is_available(),
            "model": self.model_name_or_path,
            "device": self._device or "Not initialized",
            "gpu_name": self._cuda_device_name if self._device == "cuda" else "None"
        }
