from typing import Dict, Any, List
from .base_engine import BaseOCREngine, EngineResult
from .tesseract_engine import TesseractEngine
from .deep_captcha_engine import DeepCaptchaEngine
from .model_router import SmartOCRRouter

_ENGINE_REGISTRY = {}
_ROUTER_INSTANCE = None


def get_ocr_engine(engine_name: str = "auto", **kwargs) -> BaseOCREngine:
    global _ENGINE_REGISTRY, _ROUTER_INSTANCE
    name = str(engine_name).lower().strip()

    if name in ("auto", "router", "smart"):
        if _ROUTER_INSTANCE is None:
            tess = get_ocr_engine("tesseract")
            deep = get_ocr_engine("deep")
            _ROUTER_INSTANCE = SmartOCRRouter(tesseract_engine=tess, deep_engine=deep)
        return _ROUTER_INSTANCE

    if name not in _ENGINE_REGISTRY:
        if name in ("deep", "captchanet"):
            _ENGINE_REGISTRY[name] = DeepCaptchaEngine(**kwargs)
        else:
            _ENGINE_REGISTRY[name] = TesseractEngine(**kwargs)

    return _ENGINE_REGISTRY[name]


def list_available_engines() -> List[Dict[str, Any]]:
    results = []
    for eng_name in ("tesseract", "deep"):
        try:
            results.append(get_ocr_engine(eng_name).get_info())
        except Exception as e:
            results.append({"name": eng_name, "available": False, "error": str(e)})
    return results


__all__ = [
    "BaseOCREngine",
    "EngineResult",
    "TesseractEngine",
    "DeepCaptchaEngine",
    "SmartOCRRouter",
    "get_ocr_engine",
    "list_available_engines",
]
