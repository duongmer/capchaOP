import time
import cv2
import numpy as np
from typing import Dict, Any, Optional, Tuple, List
from .base_engine import EngineResult
from .tesseract_engine import TesseractEngine
from .deep_captcha_engine import DeepCaptchaEngine


class SmartOCRRouter:

    def __init__(
        self,
        tesseract_engine: Optional[TesseractEngine] = None,
        deep_engine: Optional[DeepCaptchaEngine] = None,
    ):
        self.tesseract = tesseract_engine or TesseractEngine()
        self.deep = deep_engine or DeepCaptchaEngine()

    def phan_loai_nhom_captcha(self, img_np: np.ndarray) -> Dict[str, Any]:
        if img_np is None:
            return {"group_id": 2, "group_name": "Mặc định", "features": {}}

        h, w = img_np.shape[:2]
        aspect_ratio = float(w) / float(max(1, h))

        std_color_diff = 0.0
        if len(img_np.shape) == 3:
            b, g, r = cv2.split(img_np)
            diff_rg = np.abs(r.astype(float) - g.astype(float))
            diff_gb = np.abs(g.astype(float) - b.astype(float))
            std_color_diff = float(np.mean(diff_rg) + np.mean(diff_gb))

        gray = cv2.cvtColor(img_np, cv2.COLOR_BGR2GRAY) if len(img_np.shape) == 3 else img_np
        edges = cv2.Canny(gray, 50, 150)
        edge_density = float(np.count_nonzero(edges)) / float(max(1, h * w))

        mid_gray_ratio = float(np.mean((gray > 100) & (gray < 235)))
        white_ratio = float(np.mean(gray >= 235))
        col_var = float(np.std(np.mean(gray, axis=0)))

        features = {
            "aspect_ratio": round(aspect_ratio, 2),
            "edge_density": round(edge_density, 3),
            "std_color_diff": round(std_color_diff, 2),
            "mid_gray_ratio": round(mid_gray_ratio, 3),
            "white_ratio": round(white_ratio, 3),
            "col_var": round(col_var, 1),
        }

        if h >= 75 and white_ratio >= 0.45:
            return {
                "group_id": 0,
                "group_name": "Chuẩn – CAPTCHA độ phân giải cao",
                "recommended_engine": "auto_clean",
                "features": features,
            }

        if 46 <= h < 75 and w >= 130:
            return {
                "group_id": 4,
                "group_name": "Nhóm 4 – CAPTCHA chữ phổ biến",
                "recommended_engine": "deep",
                "features": features,
            }

        if aspect_ratio >= 3.0 and h <= 46 and w >= 115:
            return {
                "group_id": 3,
                "group_name": "Nhóm 3 – CAPTCHA nhiễu phức tạp, chữ rỗng 3D & đường nứt",
                "recommended_engine": "deep",
                "features": features,
            }

        if aspect_ratio < 2.8 and (mid_gray_ratio >= 0.39 or white_ratio <= 0.39 or col_var >= 35.0):
            return {
                "group_id": 1,
                "group_name": "Nhóm 1 – CAPTCHA có lưới ô vuông",
                "recommended_engine": "auto_grid",
                "features": features,
            }

        return {
            "group_id": 2,
            "group_name": "Nhóm 2 – CAPTCHA chữ biến dạng",
            "recommended_engine": "deep",
            "features": features,
        }

    @staticmethod
    def _tach_luoi_o_vuong(img_np: np.ndarray, threshold: int = 95, apply_blur: bool = True) -> np.ndarray:
        if len(img_np.shape) == 3:
            b, g, r = cv2.split(img_np)
            dark_ch = np.minimum(np.minimum(b, g), r)
        else:
            dark_ch = img_np.copy()

        filtered = cv2.medianBlur(dark_ch, 3) if apply_blur else dark_ch
        if threshold > 0:
            _, bin_img = cv2.threshold(filtered, threshold, 255, cv2.THRESH_BINARY)
        else:
            _, bin_img = cv2.threshold(filtered, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        if float(np.mean(bin_img)) < 128.0:
            bin_img = cv2.bitwise_not(bin_img)
        return bin_img

    @staticmethod
    def _tach_chu_do_den(img_np: np.ndarray) -> np.ndarray:
        if len(img_np.shape) == 3:
            b, g, r = cv2.split(img_np)
            dark_ch = np.minimum(np.minimum(b, g), r)
        else:
            dark_ch = img_np.copy()

        up = cv2.resize(dark_ch, (0, 0), fx=3, fy=3, interpolation=cv2.INTER_LANCZOS4)
        den = cv2.bilateralFilter(up, 5, 35, 35)
        _, bin_img = cv2.threshold(den, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        if float(np.mean(bin_img)) < 128.0:
            bin_img = cv2.bitwise_not(bin_img)
        return cv2.copyMakeBorder(bin_img, 18, 18, 18, 18, cv2.BORDER_CONSTANT, value=255)

    @staticmethod
    def _xu_ly_chu_rong_nhom3(img_np: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(img_np, cv2.COLOR_BGR2GRAY) if len(img_np.shape) == 3 else img_np.copy()
        up = cv2.resize(gray, (0, 0), fx=2.5, fy=2.5, interpolation=cv2.INTER_LANCZOS4)
        den = cv2.bilateralFilter(up, 5, 45, 45)
        _, bin_img = cv2.threshold(den, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        if float(np.mean(bin_img)) < 128.0:
            bin_img = cv2.bitwise_not(bin_img)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
        clean = cv2.morphologyEx(bin_img, cv2.MORPH_CLOSE, kernel)
        return cv2.copyMakeBorder(clean, 18, 18, 18, 18, cv2.BORDER_CONSTANT, value=255)

    def recognize(
        self,
        image_np: np.ndarray,
        engine: str = "auto",
        clean_image_np: Optional[np.ndarray] = None,
        **kwargs,
    ) -> EngineResult:
        t0 = time.perf_counter()
        if image_np is None:
            return EngineResult("", 0.0, 0.0, "SmartRouter", {"error": "Empty image"})

        loai_captcha = self.phan_loai_nhom_captcha(image_np)
        group_id = loai_captcha["group_id"]
        target_engine = engine.lower().strip()

        def _finalize(res: EngineResult) -> EngineResult:
            res.processing_time = round(time.perf_counter() - t0, 3)
            res.details["router_classification"] = loai_captcha
            return res

        if target_engine in ("deep", "captchanet"):
            return _finalize(self.deep.recognize(image_np, **kwargs))

        if target_engine == "tesseract":
            return _finalize(
                self.tesseract.recognize(clean_image_np if clean_image_np is not None else image_np, **kwargs)
            )

        res_deep = (
            self.deep.recognize(image_np, **kwargs)
            if self.deep.is_available()
            else EngineResult("", 0.0, 0.0, self.deep.name)
        )

        if group_id == 0:
            if res_deep.confidence >= 88.0 and 4 <= len(res_deep.text) <= 8:
                return _finalize(res_deep)

            candidates = [res_deep]
            if self.tesseract.is_available():
                clean_hi = clean_image_np if clean_image_np is not None else self._tach_chu_do_den(image_np)
                res_tess_hi = self.tesseract.recognize(clean_hi, multi_psm=True, **kwargs)
                if res_tess_hi.confidence >= 85.0 and 4 <= len(res_tess_hi.text) <= 8:
                    return _finalize(res_tess_hi)
                candidates.append(res_tess_hi)

            return _finalize(self._pick_best_from_candidates(candidates, target_len_range=(4, 8)))

        if group_id == 1:
            if res_deep.confidence >= 80.0 and 3 <= len(res_deep.text) <= 6:
                return _finalize(res_deep)

            clean_std = (
                clean_image_np
                if clean_image_np is not None
                else self._tach_luoi_o_vuong(image_np, threshold=95, apply_blur=True)
            )
            res_tess_std = (
                self.tesseract.recognize(clean_std, multi_psm=True, **kwargs)
                if self.tesseract.is_available()
                else EngineResult("", 0.0, 0.0, self.tesseract.name)
            )
            if res_tess_std.confidence >= 90.0 and 3 <= len(res_tess_std.text) <= 5:
                return _finalize(res_tess_std)

            if res_deep.confidence >= 60.0 and 3 <= len(res_deep.text) <= 6:
                return _finalize(res_deep)

            candidates = [res_deep, res_tess_std]
            if self.tesseract.is_available():
                clean_f90 = self._tach_luoi_o_vuong(image_np, threshold=90, apply_blur=False)
                clean_f90_up = cv2.resize(clean_f90, (0, 0), fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
                candidates.append(self.tesseract.recognize(clean_f90_up, multi_psm=True, **kwargs))

            return _finalize(self._pick_best_from_candidates(candidates, target_len_range=(3, 5)))

        if group_id == 4:
            if res_deep.confidence >= 70.0 and 4 <= len(res_deep.text) <= 7:
                return _finalize(res_deep)

            candidates = [res_deep]
            if self.tesseract.is_available():
                clean_g4 = clean_image_np if clean_image_np is not None else self._tach_chu_do_den(image_np)
                candidates.append(self.tesseract.recognize(clean_g4, multi_psm=True, **kwargs))

            return _finalize(self._pick_best_from_candidates(candidates, target_len_range=(4, 7)))

        if group_id == 3:
            if res_deep.confidence >= 75.0 and 3 <= len(res_deep.text) <= 5:
                return _finalize(res_deep)

            candidates = [res_deep]
            if self.tesseract.is_available():
                clean_g3 = clean_image_np if clean_image_np is not None else self._xu_ly_chu_rong_nhom3(image_np)
                candidates.append(self.tesseract.recognize(clean_g3, multi_psm=True, **kwargs))

            return _finalize(self._pick_best_from_candidates(candidates, target_len_range=(4, 5)))

        if res_deep.confidence >= 65.0 and 4 <= len(res_deep.text) <= 6:
            return _finalize(res_deep)

        candidates = [res_deep]
        if self.tesseract.is_available():
            clean_g2 = clean_image_np if clean_image_np is not None else self._tach_chu_do_den(image_np)
            candidates.append(self.tesseract.recognize(clean_g2, multi_psm=True, **kwargs))

        return _finalize(self._pick_best_from_candidates(candidates, target_len_range=(4, 6)))

    @staticmethod
    def _pick_best_from_candidates(
        candidates: List[EngineResult],
        target_len_range: Tuple[int, int] = (3, 6),
    ) -> EngineResult:
        min_len, max_len = target_len_range
        best = None
        best_score = -1.0

        for cand in candidates:
            if not cand or not cand.text:
                continue
            txt = cand.text.strip()
            score = cand.confidence + (20.0 if min_len <= len(txt) <= max_len else 0.0)
            if score > best_score:
                best_score = score
                best = cand

        if best is not None:
            return best
        return candidates[0] if candidates else EngineResult("", 0.0, 0.0, "None", {})
