"""
File: ocr_engines/model_router.py
Mục đích:
    Bộ định tuyến mô hình OCR thông minh (Smart OCR Model Router).
    Tự động phân tích các đặc trưng thị giác của ảnh CAPTCHA:
    1. Nhóm 1 (Lưới ô vuông): Phát hiện qua độ lệch kênh màu R-G-B và kích thước nhỏ.
       -> Áp dụng bộ lọc tách lưới chuyên biệt (Color-Channel Mesh Decomposition) + TrOCR/Tesseract.
    2. Nhóm 3 (Nhiễu phức tạp, chữ rỗng 3D viền đen, đường nứt): Phát hiện qua tỷ lệ khung hình W/H ~ 3.6,
       mật độ cạnh viền cao.
       -> Áp dụng mô hình Vision Transformer (TrOCR) với GPU CUDA.
    3. Nhóm 2 / Chuẩn: Phối hợp linh hoạt TrOCR và Tesseract để đạt kết quả tối ưu.
"""

import time
import cv2
import numpy as np
from typing import Dict, Any, Optional, Tuple, List
from .base_engine import BaseOCREngine, EngineResult
from .tesseract_engine import TesseractEngine
from .trocr_engine import TrOCREngine
from .deep_captcha_engine import DeepCaptchaEngine


class SmartOCRRouter:
    """
    Bộ định tuyến thông minh kết hợp đa mô hình Deep Learning & Vision:
    - CaptchaNet (CNN-BiGRU-CTC): Huấn luyện chuyên biệt theo đặc trưng chữ CAPTCHA.
    - TrOCR (Vision Transformer): Kiến trúc Transformer xử lý chữ rỗng 3D và đường nứt phức tạp.
    - Tesseract OCR: Đối chiếu chuẩn và giải quyết ảnh sau khi tách lưới ô vuông.
    """
    def __init__(self, tesseract_engine: Optional[TesseractEngine] = None,
                 trocr_engine: Optional[TrOCREngine] = None,
                 deep_engine: Optional[DeepCaptchaEngine] = None):
        self.tesseract = tesseract_engine or TesseractEngine()
        self.trocr = trocr_engine or TrOCREngine()
        self.deep = deep_engine or DeepCaptchaEngine()

    def phan_loai_nhom_captcha(self, img_np: np.ndarray) -> Dict[str, Any]:
        """
        Phân loại nhóm CAPTCHA dựa trên đặc trưng hình học và màu sắc:
        - group_id: 1 (Lưới), 2 (Chữ biến dạng), 3 (Nhiễu/Đường nứt)
        - confidence: Độ tin cậy của việc phân loại
        - features: Các đặc trưng đo đạc được
        """
        if img_np is None:
            return {"group_id": 2, "group_name": "Mặc định", "features": {}}

        h, w = img_np.shape[:2]
        aspect_ratio = float(w) / float(max(1, h))

        # Phân tích kênh màu
        std_color_diff = 0.0
        if len(img_np.shape) == 3:
            b, g, r = cv2.split(img_np)
            diff_rg = np.abs(r.astype(float) - g.astype(float))
            diff_gb = np.abs(g.astype(float) - b.astype(float))
            std_color_diff = float(np.mean(diff_rg) + np.mean(diff_gb))

        # Đo độ phức tạp cạnh biên bằng Canny
        gray = cv2.cvtColor(img_np, cv2.COLOR_BGR2GRAY) if len(img_np.shape) == 3 else img_np
        edges = cv2.Canny(gray, 50, 150)
        edge_density = float(np.count_nonzero(edges)) / float(max(1, h * w))

        # QUY TẮC ĐỊNH TUYẾN:
        # Nhóm 3: CAPTCHA tỷ lệ rộng W/H ~ 3.4 - 4.2 (148x41px), chữ viền rỗng 3D, đường nứt
        if aspect_ratio >= 3.2 and w >= 120:
            return {
                "group_id": 3,
                "group_name": "Nhóm 3 – CAPTCHA nhiễu phức tạp, chữ rỗng 3D & đường nứt",
                "recommended_engine": "trocr",
                "features": {
                    "aspect_ratio": round(aspect_ratio, 2),
                    "edge_density": round(edge_density, 3),
                    "std_color_diff": round(std_color_diff, 2)
                }
            }

        # Nhóm 1: CAPTCHA có lưới ô vuông (chiều rộng nhỏ ~77px, có độ lệch màu giữa chữ và lưới)
        if (aspect_ratio < 2.5 and w <= 95) and (std_color_diff >= 6.0 or np.mean(gray) > 165):
            return {
                "group_id": 1,
                "group_name": "Nhóm 1 – CAPTCHA có lưới ô vuông",
                "recommended_engine": "auto_grid",
                "features": {
                    "aspect_ratio": round(aspect_ratio, 2),
                    "edge_density": round(edge_density, 3),
                    "std_color_diff": round(std_color_diff, 2)
                }
            }

        # Nhóm 2: CAPTCHA chữ nghiêng biến dạng (~76x35px)
        return {
            "group_id": 2,
            "group_name": "Nhóm 2 – CAPTCHA chữ biến dạng",
            "recommended_engine": "trocr",
            "features": {
                "aspect_ratio": round(aspect_ratio, 2),
                "edge_density": round(edge_density, 3),
                "std_color_diff": round(std_color_diff, 2)
            }
        }

    @staticmethod
    def _tach_luoi_o_vuong(img_np: np.ndarray, threshold: int = 95, apply_blur: bool = True) -> np.ndarray:
        """Tách lưới ô vuông bằng phân tích kênh màu min(B,G,R) kết hợp lọc trung vị và chuẩn hóa nền trắng."""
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

    def recognize(self, image_np: np.ndarray, engine: str = "auto",
                  clean_image_np: Optional[np.ndarray] = None, **kwargs) -> EngineResult:
        """
        Nhận diện ký tự với định tuyến thông minh:
        - engine='auto': Tự động phân tích ảnh và điều hướng đến engine mạnh nhất.
        - engine='deep': Sử dụng PyTorch CaptchaNet chuyên biệt.
        - engine='trocr': Ưu tiên Vision Transformer (TrOCR).
        - engine='tesseract': Sử dụng Tesseract OCR (đối chiếu).
        """
        t0 = time.perf_counter()
        if image_np is None:
            return EngineResult("", 0.0, 0.0, "SmartRouter", {"error": "Empty image"})

        loai_captcha = self.phan_loai_nhom_captcha(image_np)
        group_id = loai_captcha["group_id"]
        target_engine = engine.lower().strip()

        # 1. Nếu chỉ định cụ thể một engine
        if target_engine in ["deep", "captchanet"]:
            res = self.deep.recognize(image_np, **kwargs)
            res.details["router_classification"] = loai_captcha
            res.processing_time = round(time.perf_counter() - t0, 3)
            return res

        if target_engine == "trocr":
            res = self.trocr.recognize(image_np, **kwargs)
            res.details["router_classification"] = loai_captcha
            res.processing_time = round(time.perf_counter() - t0, 3)
            return res

        if target_engine == "tesseract":
            res = self.tesseract.recognize(clean_image_np if clean_image_np is not None else image_np, **kwargs)
            res.details["router_classification"] = loai_captcha
            res.processing_time = round(time.perf_counter() - t0, 3)
            return res

        # 2. CHẾ ĐỘ TỰ ĐỘNG THÔNG MINH (engine='auto')
        # Chạy CaptchaNet (mô hình PyTorch siêu nhanh ~5ms)
        res_deep = self.deep.recognize(image_np, **kwargs)

        # NHÓM 1: CAPTCHA CÓ LƯỚI Ô VUÔNG
        if group_id == 1:
            # 1. Tách lưới tiêu chuẩn (medianBlur 3 + threshold 95)
            clean_std = clean_image_np if clean_image_np is not None else self._tach_luoi_o_vuong(image_np, threshold=95, apply_blur=True)
            res_tess_std = self.tesseract.recognize(clean_std, multi_psm=True, **kwargs)

            # Nếu Tesseract trên ảnh tách lưới chuẩn đạt độ tin cậy rất cao (vd: 0.png -> yap 96%)
            if res_tess_std.confidence >= 90.0 and 3 <= len(res_tess_std.text) <= 5:
                res_tess_std.processing_time = round(time.perf_counter() - t0, 3)
                res_tess_std.details["router_classification"] = loai_captcha
                return res_tess_std

            # 2. Nếu CaptchaNet đạt độ tin cậy cao (1, 2, 4, 5, 6, 8, 9.png đều >= 85%)
            if res_deep.confidence >= 85.0 and 3 <= len(res_deep.text) <= 5:
                res_deep.processing_time = round(time.perf_counter() - t0, 3)
                res_deep.details["router_classification"] = loai_captcha
                return res_deep

            # 3. Thử phương án tách lưới ngưỡng cố định 90 + phóng to 3x (bắt trường hợp 7.png -> Byeb)
            clean_f90 = self._tach_luoi_o_vuong(image_np, threshold=90, apply_blur=False)
            clean_f90_up = cv2.resize(clean_f90, (0, 0), fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
            res_tess_f90 = self.tesseract.recognize(clean_f90_up, multi_psm=True, **kwargs)

            if res_tess_f90.confidence >= 10.0 and 3 <= len(res_tess_f90.text) <= 5:
                res_tess_f90.processing_time = round(time.perf_counter() - t0, 3)
                res_tess_f90.details["router_classification"] = loai_captcha
                return res_tess_f90

            # 4. Dự phòng: chọn ứng viên tốt nhất
            res_trocr = self.trocr.recognize(clean_std, **kwargs)
            best_res = self._pick_best_from_candidates(
                [res_deep, res_tess_std, res_tess_f90, res_trocr], target_len_range=(3, 5)
            )
            best_res.processing_time = round(time.perf_counter() - t0, 3)
            best_res.details["router_classification"] = loai_captcha
            return best_res

        # NHÓM 3: CAPTCHA NHIỄU PHỨC TẠP, CHỮ RỖNG 3D & ĐƯỜNG NỨT
        elif group_id == 3:
            res_trocr = self.trocr.recognize(image_np, max_new_tokens=6, **kwargs)

            # Nếu TrOCR phát hiện chuẩn (chuỗi 4 ký tự và độ tin cậy cao như YRS3, 7NYP)
            if res_trocr.confidence >= 80.0 and len(res_trocr.text) == 4:
                res_trocr.processing_time = round(time.perf_counter() - t0, 3)
                res_trocr.details["router_classification"] = loai_captcha
                return res_trocr

            # Nếu CaptchaNet đạt độ tin cậy cao
            if res_deep.confidence >= 85.0 and 3 <= len(res_deep.text) <= 5:
                res_deep.processing_time = round(time.perf_counter() - t0, 3)
                res_deep.details["router_classification"] = loai_captcha
                return res_deep

            best_res = self._pick_best_from_candidates([res_trocr, res_deep], target_len_range=(4, 5))
            best_res.processing_time = round(time.perf_counter() - t0, 3)
            best_res.details["router_classification"] = loai_captcha
            return best_res

        # NHÓM 2 HOẶC CAPTCHA THƯỜNG
        else:
            # Luôn chạy cả Deep và TrOCR để có nhiều ứng viên nhất
            res_trocr = self.trocr.recognize(image_np, **kwargs)

            # Hạ ngưỡng CaptchaNet từ 85% → 70% cho Group 2 (5-6 ký tự phức tạp)
            if res_deep.confidence >= 70.0 and 4 <= len(res_deep.text) <= 6:
                res_deep.processing_time = round(time.perf_counter() - t0, 3)
                res_deep.details["router_classification"] = loai_captcha
                return res_deep

            if res_trocr.confidence >= 85.0 and 4 <= len(res_trocr.text) <= 6:
                res_trocr.processing_time = round(time.perf_counter() - t0, 3)
                res_trocr.details["router_classification"] = loai_captcha
                return res_trocr

            # Thử Tesseract với CLAHE + Otsu + phóng to 3x làm phương án dự phòng
            gray_g2 = cv2.cvtColor(image_np, cv2.COLOR_BGR2GRAY) if len(image_np.shape) == 3 else image_np
            clahe = cv2.createCLAHE(clipLimit=2, tileGridSize=(4, 4))
            enhanced_g2 = clahe.apply(gray_g2)
            _, thresh_g2 = cv2.threshold(enhanced_g2, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            upscaled_g2 = cv2.resize(thresh_g2, (0, 0), fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
            res_tess = self.tesseract.recognize(
                clean_image_np if clean_image_np is not None else upscaled_g2, multi_psm=True, **kwargs
            )

            best_res = self._pick_best_from_candidates(
                [res_deep, res_trocr, res_tess], target_len_range=(4, 6)
            )
            best_res.processing_time = round(time.perf_counter() - t0, 3)
            best_res.details["router_classification"] = loai_captcha
            return best_res

    @staticmethod
    def _pick_best_from_candidates(candidates: List[EngineResult],
                                   target_len_range: Tuple[int, int] = (3, 6)) -> EngineResult:
        """Lựa chọn kết quả tốt nhất từ danh sách các ứng viên dựa trên độ dài hợp lệ và điểm tin cậy."""
        min_len, max_len = target_len_range
        best = None
        best_score = -1.0

        for cand in candidates:
            if not cand or not cand.text:
                continue
            txt = cand.text.strip()
            score = cand.confidence
            if min_len <= len(txt) <= max_len:
                score += 20.0
            if score > best_score:
                best_score = score
                best = cand

        if best is not None:
            return best
        return candidates[0] if candidates else EngineResult("", 0.0, 0.0, "None", {})
