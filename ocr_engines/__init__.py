"""
Package: ocr_engines
Mục đích:
    Hệ thống module OCR độc lập cung cấp các engine nhận diện đa dạng:
    - TesseractEngine: Baseline OCR chuẩn
    - TrOCREngine: Deep Learning Vision Transformer (Microsoft TrOCR)
    - DeepCaptchaEngine: PyTorch CaptchaNet chuyên biệt
    - SmartOCRRouter: Bộ định tuyến mô hình AI Vision thông minh
"""

from typing import Dict, Any, List
from .base_engine import BaseOCREngine, EngineResult
from .tesseract_engine import TesseractEngine
from .trocr_engine import TrOCREngine
from .deep_captcha_engine import DeepCaptchaEngine
from .model_router import SmartOCRRouter

_ENGINE_REGISTRY = {}
_ROUTER_INSTANCE = None


def get_ocr_engine(engine_name: str = "auto", **kwargs) -> BaseOCREngine:
    """
    Factory function nạp hoặc tái sử dụng OCR Engine theo tên:
    - 'tesseract': Tesseract OCR
    - 'trocr': Microsoft Vision Transformer
    - 'deep': PyTorch CaptchaNet
    - 'auto' / 'router': SmartOCRRouter (Mặc định)
    """
    global _ENGINE_REGISTRY, _ROUTER_INSTANCE
    name = str(engine_name).lower().strip()

    if name in ["auto", "router", "smart"]:
        if _ROUTER_INSTANCE is None:
            tess = get_ocr_engine("tesseract")
            trocr = get_ocr_engine("trocr")
            deep = get_ocr_engine("deep")
            _ROUTER_INSTANCE = SmartOCRRouter(tesseract_engine=tess, trocr_engine=trocr, deep_engine=deep)
        return _ROUTER_INSTANCE

    if name not in _ENGINE_REGISTRY:
        if name == "tesseract":
            _ENGINE_REGISTRY[name] = TesseractEngine(**kwargs)
        elif name == "trocr":
            _ENGINE_REGISTRY[name] = TrOCREngine(**kwargs)
        elif name in ["deep", "captchanet"]:
            _ENGINE_REGISTRY[name] = DeepCaptchaEngine(**kwargs)
        else:
            # Fallback về Tesseract
            _ENGINE_REGISTRY[name] = TesseractEngine(**kwargs)

    return _ENGINE_REGISTRY[name]


def list_available_engines() -> List[Dict[str, Any]]:
    """Liệt kê trạng thái và thông tin của tất cả các engine có sẵn."""
    engines_to_check = ["tesseract", "trocr", "deep"]
    results = []
    for eng_name in engines_to_check:
        try:
            eng = get_ocr_engine(eng_name)
            results.append(eng.get_info())
        except Exception as e:
            results.append({"name": eng_name, "available": False, "error": str(e)})
    return results


__all__ = [
    "BaseOCREngine",
    "EngineResult",
    "TesseractEngine",
    "TrOCREngine",
    "DeepCaptchaEngine",
    "SmartOCRRouter",
    "get_ocr_engine",
    "list_available_engines"
]
