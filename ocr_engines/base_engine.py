"""
File: ocr_engines/base_engine.py
Mục đích:
    Lớp cơ sở trừu tượng (Abstract Base Class) định nghĩa giao diện chuẩn cho tất cả
    các công cụ OCR (Tesseract, TrOCR, DeepCaptcha, v.v.).
    Đảm bảo tính độc lập module, dễ mở rộng và thống nhất định dạng dữ liệu đầu ra.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import numpy as np


class EngineResult:
    """
    Cấu trúc dữ liệu chuẩn hóa đại diện cho kết quả nhận diện từ bất kỳ engine nào.
    """
    def __init__(self, text: str, confidence: float, processing_time: float,
                 engine_name: str, details: Optional[Dict[str, Any]] = None):
        self.text = text.strip()
        self.confidence = float(confidence)
        self.processing_time = float(processing_time)
        self.engine_name = engine_name
        self.details = details or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "text": self.text,
            "confidence": self.confidence,
            "processing_time": self.processing_time,
            "engine": self.engine_name,
            "details": self.details
        }

    def __repr__(self) -> str:
        return f"<EngineResult engine={self.engine_name} text='{self.text}' conf={self.confidence:.1f}% time={self.processing_time:.3f}s>"


class BaseOCREngine(ABC):
    """
    Lớp giao diện trừu tượng cho tất cả các OCR Engine trong hệ thống.
    """
    def __init__(self, name: str):
        self.name = name
        self._is_ready = False

    @abstractmethod
    def initialize(self) -> bool:
        """Khởi tạo tài nguyên, nạp mô hình hoặc kiểm tra đường dẫn thực thi."""
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Kiểm tra xem engine đã sẵn sàng thực thi trên hệ thống hay chưa."""
        pass

    @abstractmethod
    def recognize(self, image_np: np.ndarray, **kwargs) -> EngineResult:
        """
        Nhận diện ký tự từ ảnh NumPy (BGR hoặc Grayscale).
        Đầu vào:
            image_np: Mảng NumPy ảnh OpenCV.
            kwargs: Các tham số bổ sung tùy biến theo từng engine.
        Đầu ra:
            Đối tượng EngineResult chuẩn hóa.
        """
        pass

    def get_info(self) -> Dict[str, Any]:
        """Trả về thông tin phiên bản, thiết bị tính toán và trạng thái của engine."""
        return {
            "name": self.name,
            "available": self.is_available()
        }
