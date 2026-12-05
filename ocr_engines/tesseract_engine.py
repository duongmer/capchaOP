import os
import shutil
import time
import cv2
import numpy as np
from typing import Dict, Any, Optional
from .base_engine import BaseOCREngine, EngineResult

try:
    import pytesseract
    _HAS_PYTESSERACT = True
except ImportError:
    pytesseract = None
    _HAS_PYTESSERACT = False


def detect_tesseract_cmd() -> str:
    env_cmd = os.environ.get("TESSERACT_CMD", "").strip()
    if env_cmd and os.path.exists(env_cmd):
        return env_cmd

    which_cmd = shutil.which("tesseract")
    if which_cmd:
        return which_cmd

    candidates = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
        os.path.expandvars(r"%LOCALAPPDATA%\Tesseract-OCR\tesseract.exe"),
        r"C:\Tesseract-OCR\tesseract.exe",
        r"D:\Tesseract-OCR\tesseract.exe",
        r"E:\Tesseract-OCR\tesseract.exe",
    ]
    for p in candidates:
        if p and os.path.exists(p):
            return p
    return "tesseract"


class TesseractEngine(BaseOCREngine):
    def __init__(self, tesseract_cmd: Optional[str] = None):
        super().__init__("Tesseract OCR")
        self.tesseract_cmd = tesseract_cmd or detect_tesseract_cmd()
        if _HAS_PYTESSERACT:
            pytesseract.pytesseract.tesseract_cmd = self.tesseract_cmd
        self._version = ""
        self.initialize()

    def initialize(self) -> bool:
        if not _HAS_PYTESSERACT:
            self._is_ready = False
            return False
        try:
            pytesseract.pytesseract.tesseract_cmd = self.tesseract_cmd
            self._version = str(pytesseract.get_tesseract_version())
            self._is_ready = True
            return True
        except Exception:
            self._is_ready = False
            return False

    def is_available(self) -> bool:
        return self._is_ready

    def recognize(self, image_np: np.ndarray, psm: int = 7,
                  whitelist: str = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",
                  multi_psm: bool = True, **kwargs) -> EngineResult:
        t0 = time.perf_counter()
        if not self._is_ready or image_np is None:
            return EngineResult("", 0.0, 0.0, self.name, {"error": "Engine not ready or empty image"})

        img_input = image_np.copy()
        if len(img_input.shape) == 3:
            img_input = cv2.cvtColor(img_input, cv2.COLOR_BGR2GRAY)

        psm_list = [psm, 8, 6, 13] if multi_psm else [psm]
        best_text = ""
        best_conf = 0.0
        best_psm = psm

        for p_mode in psm_list:
            config = f"--psm {p_mode} -c tessedit_char_whitelist={whitelist}"
            try:
                data = pytesseract.image_to_data(img_input, config=config, output_type=pytesseract.Output.DICT)
                confs = [float(c) for c in data.get("conf", []) if c is not None and float(c) >= 0]
                words = [w.strip() for w in data.get("text", []) if w and w.strip()]
                raw_txt = "".join(words)
                clean_txt = "".join([c for c in raw_txt if c in whitelist])

                if not clean_txt:
                    raw_str = pytesseract.image_to_string(img_input, config=config)
                    clean_txt = "".join([c for c in raw_str if c in whitelist])

                if confs and clean_txt:
                    curr_conf = round(float(np.mean(confs)), 1)
                    if curr_conf == 0.0 and 3 <= len(clean_txt) <= 6:
                        curr_conf = 10.0
                else:
                    curr_conf = 0.0

                score = curr_conf
                if 3 <= len(clean_txt) <= 6:
                    score += 15.0

                if score > (best_conf + (15.0 if 3 <= len(best_text) <= 6 else 0.0)):
                    best_text = clean_txt
                    best_conf = curr_conf
                    best_psm = p_mode

                if curr_conf >= 85.0 and 3 <= len(clean_txt) <= 6:
                    break
            except Exception:
                continue

        proc_time = round(time.perf_counter() - t0, 3)
        return EngineResult(
            text=best_text,
            confidence=best_conf,
            processing_time=proc_time,
            engine_name=self.name,
            details={"version": self._version, "selected_psm": best_psm}
        )

    def get_info(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "available": self._is_ready,
            "version": self._version,
            "path": self.tesseract_cmd,
            "device": "CPU"
        }
