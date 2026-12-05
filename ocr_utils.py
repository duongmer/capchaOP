import base64
import os
import sys
import time
import cv2
import numpy as np

try:
    import pytesseract
except ImportError:
    pytesseract = None

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

try:
    from ocr_engines import get_ocr_engine, list_available_engines
    from ocr_engines.tesseract_engine import detect_tesseract_cmd
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from ocr_engines import get_ocr_engine, list_available_engines
    from ocr_engines.tesseract_engine import detect_tesseract_cmd


def thiet_lap_tesseract():
    duong_dan = detect_tesseract_cmd()
    if pytesseract is not None:
        pytesseract.pytesseract.tesseract_cmd = duong_dan
    return duong_dan


thiet_lap_tesseract()


def doc_anh(nguon_anh):
    if nguon_anh is None:
        return None

    if isinstance(nguon_anh, np.ndarray):
        return nguon_anh.copy()

    if isinstance(nguon_anh, bytes):
        mang_byte = np.frombuffer(nguon_anh, dtype=np.uint8)
        return cv2.imdecode(mang_byte, cv2.IMREAD_COLOR)

    if isinstance(nguon_anh, str):
        if "base64," in nguon_anh:
            try:
                du_lieu_base64 = nguon_anh.split("base64,", 1)[1]
                mang_byte = np.frombuffer(base64.b64decode(du_lieu_base64), dtype=np.uint8)
                anh = cv2.imdecode(mang_byte, cv2.IMREAD_COLOR)
                if anh is not None:
                    return anh
            except Exception as e:
                print(f"[LỖI] Không thể giải mã Base64 Data URL: {e}")
                return None

        if len(nguon_anh) > 200 and not os.path.exists(nguon_anh):
            try:
                mang_byte = np.frombuffer(base64.b64decode(nguon_anh), dtype=np.uint8)
                anh = cv2.imdecode(mang_byte, cv2.IMREAD_COLOR)
                if anh is not None:
                    return anh
            except Exception:
                pass

        if not os.path.exists(nguon_anh):
            print(f"[LỖI] Không tìm thấy file ảnh: {nguon_anh}")
            return None
        try:
            du_lieu_file = np.fromfile(nguon_anh, dtype=np.uint8)
            anh = cv2.imdecode(du_lieu_file, cv2.IMREAD_COLOR)
        except Exception:
            anh = cv2.imread(nguon_anh)
        return anh

    return None


def luu_anh(duong_dan, anh):
    if anh is None or not duong_dan:
        return False
    try:
        os.makedirs(os.path.dirname(os.path.abspath(duong_dan)), exist_ok=True)
        duoi_file = os.path.splitext(duong_dan)[1] or ".png"
        thanh_cong, buffer = cv2.imencode(duoi_file, anh)
        if thanh_cong:
            buffer.tofile(duong_dan)
            return True
    except Exception as e:
        print(f"[LỖI] Không thể lưu ảnh tại {duong_dan}: {e}")
    return False


def chuyen_grayscale(anh_mau):
    if anh_mau is None:
        return None
    if len(anh_mau.shape) == 2:
        return anh_mau
    return cv2.cvtColor(anh_mau, cv2.COLOR_BGR2GRAY)


def phong_to_anh(anh_dau_vao, chieu_cao_toi_thieu=85, he_so_phong_to=None, noi_suy="lanczos"):
    if anh_dau_vao is None:
        return None

    chieu_cao, chieu_rong = anh_dau_vao.shape[:2]
    if he_so_phong_to is not None:
        ty_le = float(he_so_phong_to)
    elif chieu_cao < chieu_cao_toi_thieu:
        ty_le = max(2.2, float(chieu_cao_toi_thieu) / float(chieu_cao))
    else:
        ty_le = 1.0

    if ty_le != 1.0:
        bang_noi_suy = {
            "lanczos": cv2.INTER_LANCZOS4,
            "cubic": cv2.INTER_CUBIC,
            "linear": cv2.INTER_LINEAR,
            "nearest": cv2.INTER_NEAREST,
        }
        che_do = bang_noi_suy.get(str(noi_suy).lower(), cv2.INTER_LANCZOS4)
        return cv2.resize(
            anh_dau_vao,
            (int(round(chieu_rong * ty_le)), int(round(chieu_cao * ty_le))),
            interpolation=che_do,
        )
    return anh_dau_vao


def khu_nhieu(anh_xam, phuong_phap="bilateral"):
    if anh_xam is None:
        return None
    if phuong_phap == "bilateral":
        return cv2.bilateralFilter(anh_xam, 5, 35, 35)
    if phuong_phap == "median":
        return cv2.medianBlur(anh_xam, 3)
    if phuong_phap == "gaussian":
        return cv2.GaussianBlur(anh_xam, (3, 3), 0)
    return anh_xam


def tang_do_tuong_phan(anh_xam, dung_clahe=False):
    if anh_xam is None:
        return None
    do_lech = int(anh_xam.max()) - int(anh_xam.min())
    std_val = float(np.std(anh_xam))

    if not dung_clahe and do_lech >= 80 and std_val >= 45:
        return anh_xam
    if dung_clahe or (do_lech < 60 and std_val < 30):
        clahe = cv2.createCLAHE(clipLimit=1.6, tileGridSize=(6, 6))
        return clahe.apply(anh_xam)
    return cv2.normalize(anh_xam, None, alpha=0, beta=255, norm_type=cv2.NORM_MINMAX)


def nhi_phan_hoa(anh_xam, phuong_phap="otsu", nguong_co_dinh=180, dao_nguoc=False):
    if anh_xam is None:
        return None

    if phuong_phap == "adaptive":
        anh_nhi_phan = cv2.adaptiveThreshold(
            anh_xam, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )
    elif phuong_phap == "threshold":
        _, anh_nhi_phan = cv2.threshold(anh_xam, nguong_co_dinh, 255, cv2.THRESH_BINARY)
    else:
        _, anh_nhi_phan = cv2.threshold(anh_xam, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    if float(np.mean(anh_nhi_phan)) < 128.0:
        anh_nhi_phan = cv2.bitwise_not(anh_nhi_phan)
    if dao_nguoc:
        anh_nhi_phan = cv2.bitwise_not(anh_nhi_phan)
    return anh_nhi_phan


def xu_ly_nhieu_nen_va_duong_ke(anh_nhi_phan):
    if anh_nhi_phan is None:
        return None

    la_nen_trang = float(np.mean(anh_nhi_phan)) >= 128.0
    fg_mask = cv2.bitwise_not(anh_nhi_phan) if la_nen_trang else anh_nhi_phan.copy()
    cao, rong = fg_mask.shape[:2]

    so_nhan, cac_nhan, thong_so, _ = cv2.connectedComponentsWithStats(fg_mask)
    for i in range(1, so_nhan):
        cw = thong_so[i, cv2.CC_STAT_WIDTH]
        ch = thong_so[i, cv2.CC_STAT_HEIGHT]
        dien_tich = thong_so[i, cv2.CC_STAT_AREA]
        if (cw > rong * 0.90 and ch > cao * 0.90) or dien_tich <= 3:
            fg_mask[cac_nhan == i] = 0

    return cv2.bitwise_not(fg_mask)


def khu_duong_ke_luoi(anh_mau_hoac_xam):
    if anh_mau_hoac_xam is None:
        return None
    if len(anh_mau_hoac_xam.shape) == 3:
        b, g, r = cv2.split(anh_mau_hoac_xam)
        dark_ch = np.minimum(np.minimum(b, g), r)
    else:
        dark_ch = anh_mau_hoac_xam.copy()

    filtered = cv2.medianBlur(dark_ch, 3)
    _, bin_img = cv2.threshold(filtered, 95, 255, cv2.THRESH_BINARY)
    if float(np.mean(bin_img)) < 128.0:
        bin_img = cv2.bitwise_not(bin_img)
    return bin_img


def chuan_bi_anh_cho_ocr(anh_dau_vao, padding=15):
    if anh_dau_vao is None:
        return None
    anh = anh_dau_vao.copy()
    if len(anh.shape) == 3:
        anh = cv2.cvtColor(anh, cv2.COLOR_BGR2GRAY)
    if float(np.mean(anh)) < 128.0:
        anh = cv2.bitwise_not(anh)
    return cv2.copyMakeBorder(
        anh, padding, padding, padding, padding, cv2.BORDER_CONSTANT, value=255
    )


def nhan_dien_kem_do_tin_cay(anh_ocr, psm=7, chi_chu_hoa_va_so=False):
    if anh_ocr is None or pytesseract is None:
        return "", 0.0

    whitelist = (
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
        if chi_chu_hoa_va_so
        else "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    )
    cau_hinh = f"--psm {psm} -c tessedit_char_whitelist={whitelist}"

    try:
        data = pytesseract.image_to_data(anh_ocr, config=cau_hinh, output_type=pytesseract.Output.DICT)
        confs = [float(c) for c in data.get("conf", []) if c is not None and float(c) > 0]
        words = [w.strip() for w in data.get("text", []) if w and w.strip()]
        chuoi_sach = "".join(k for k in "".join(words) if k in whitelist)

        if not chuoi_sach:
            chuoi_str = pytesseract.image_to_string(anh_ocr, config=cau_hinh)
            chuoi_sach = "".join(k for k in chuoi_str if k in whitelist)

        do_tin_cay_tb = round(float(np.mean(confs)), 1) if (confs and chuoi_sach) else 0.0
        return chuoi_sach, do_tin_cay_tb
    except Exception as e:
        print(f"[LỖI TESSERACT OCR] {e}")
        return "", 0.0


def xu_ly_loi_nhan_dien(ket_qua_ocr, danh_sach_hop_le=None):
    if not ket_qua_ocr:
        return ""
    chuoi_ket_qua = ket_qua_ocr.strip()
    if danh_sach_hop_le and isinstance(danh_sach_hop_le, list):
        chuoi_lower = chuoi_ket_qua.lower()
        for hop_le in danh_sach_hop_le:
            if chuoi_lower == hop_le.lower():
                return hop_le
    return chuoi_ket_qua


def giai_ma_captcha_toan_dien(nguon_anh, psm_chinh=7, chi_chu_hoa_va_so=False, danh_sach_hop_le=None, engine="auto"):
    anh_goc = doc_anh(nguon_anh)
    if anh_goc is None:
        return "", {}

    anh_phong_to = phong_to_anh(anh_goc, chieu_cao_toi_thieu=85)
    anh_xam = chuyen_grayscale(anh_phong_to)
    anh_tuong_phan = tang_do_tuong_phan(anh_xam)
    anh_khu_nhieu = khu_nhieu(anh_tuong_phan, phuong_phap="bilateral")
    anh_nhi_phan = nhi_phan_hoa(anh_khu_nhieu, phuong_phap="otsu")
    anh_sach = xu_ly_nhieu_nen_va_duong_ke(anh_nhi_phan)
    anh_ocr = chuan_bi_anh_cho_ocr(anh_sach, padding=15)

    eng_name = str(engine).lower().strip()
    if eng_name in ("auto", "router", "smart"):
        router = get_ocr_engine("auto")
        anh_tach_luoi = None
        if len(anh_phong_to.shape) == 3:
            b, g, r = cv2.split(anh_phong_to)
            if np.std(r.astype(float) - g.astype(float)) > 10:
                bin_grid = khu_duong_ke_luoi(anh_phong_to)
                anh_tach_luoi = chuan_bi_anh_cho_ocr(bin_grid, padding=15)
                anh_sach = bin_grid

        res_eng = router.recognize(anh_goc, engine="auto", clean_image_np=anh_tach_luoi, psm=psm_chinh)
        ket_qua, conf = res_eng.text, res_eng.confidence
    elif eng_name in ("deep", "captchanet"):
        res_eng = get_ocr_engine("deep").recognize(anh_goc)
        ket_qua, conf = res_eng.text, res_eng.confidence
    else:
        ket_qua, conf = nhan_dien_kem_do_tin_cay(anh_ocr, psm=psm_chinh, chi_chu_hoa_va_so=chi_chu_hoa_va_so)

    if eng_name not in ("deep", "captchanet") and (len(ket_qua) < 3 or conf < 45.0):
        ket_qua_8, conf_8 = nhan_dien_kem_do_tin_cay(anh_ocr, psm=8, chi_chu_hoa_va_so=chi_chu_hoa_va_so)
        if len(ket_qua_8) >= 3 and conf_8 > conf + 10.0:
            ket_qua, conf = ket_qua_8, conf_8

    ket_qua_cuoi = xu_ly_loi_nhan_dien(ket_qua, danh_sach_hop_le=danh_sach_hop_le)
    tu_dien_anh_cac_buoc = {
        "anh_goc": anh_goc,
        "anh_grayscale": anh_xam,
        "anh_khu_nhieu": anh_khu_nhieu,
        "anh_threshold": anh_sach,
        "anh_ocr": anh_ocr,
    }
    return ket_qua_cuoi, tu_dien_anh_cac_buoc


def chuyen_anh_sang_base64(anh_np):
    if anh_np is None:
        return ""
    try:
        thanh_cong, buffer = cv2.imencode(".png", anh_np)
        if not thanh_cong:
            return ""
        return f"data:image/png;base64,{base64.b64encode(buffer).decode('utf-8')}"
    except Exception:
        return ""


def tien_xu_ly_tuy_chon(nguon_anh, phuong_phap="clean"):
    anh_goc = doc_anh(nguon_anh)
    if anh_goc is None:
        return None, None, "Không hợp lệ"

    anh_phong_to = phong_to_anh(anh_goc, chieu_cao_toi_thieu=85)
    anh_xam = chuyen_grayscale(anh_phong_to)

    if phuong_phap == "original":
        return anh_goc, anh_goc, "Original (Ảnh gốc nguyên bản)"
    if phuong_phap == "grayscale":
        return anh_xam, anh_goc, "Grayscale (Mức xám chuẩn Lanczos)"
    if phuong_phap == "clean":
        anh_norm = tang_do_tuong_phan(anh_xam, dung_clahe=False)
        return khu_nhieu(anh_norm, phuong_phap="bilateral"), anh_goc, "Clean (Tương phản mượt + Bilateral)"
    if phuong_phap == "threshold":
        return nhi_phan_hoa(anh_xam, phuong_phap="otsu"), anh_goc, "Threshold (Otsu chuẩn)"
    if phuong_phap == "adaptive":
        return nhi_phan_hoa(anh_xam, phuong_phap="adaptive"), anh_goc, "Adaptive Threshold (Gaussian)"
    if phuong_phap == "denoise":
        return khu_nhieu(anh_xam, phuong_phap="bilateral"), anh_goc, "Denoising (Bilateral Filter)"
    if phuong_phap == "morphology":
        anh_bin = nhi_phan_hoa(anh_xam, phuong_phap="otsu")
        return xu_ly_nhieu_nen_va_duong_ke(anh_bin), anh_goc, "Morphology (Otsu + Khử nhiễu)"
    if phuong_phap == "clahe":
        return tang_do_tuong_phan(anh_xam, dung_clahe=True), anh_goc, "CLAHE (Tăng tương phản cục bộ)"
    if phuong_phap == "grid_removal":
        return khu_duong_ke_luoi(anh_phong_to), anh_goc, "Grid Removal (Khử lưới ô vuông)"
    if phuong_phap == "median":
        return khu_nhieu(anh_xam, phuong_phap="median"), anh_goc, "Median Blur"
    if phuong_phap == "gaussian":
        return khu_nhieu(anh_xam, phuong_phap="gaussian"), anh_goc, "Gaussian Blur"

    if len(anh_phong_to.shape) == 3:
        b, g, r = cv2.split(anh_phong_to)
        if np.std(r.astype(float) - g.astype(float)) > 12:
            return khu_duong_ke_luoi(anh_phong_to), anh_goc, "Full Adaptive (Khử lưới ô vuông)"

    anh_tuong_phan = tang_do_tuong_phan(anh_xam)
    anh_khu_nhieu = khu_nhieu(anh_tuong_phan, phuong_phap="bilateral")
    anh_bin = nhi_phan_hoa(anh_khu_nhieu, phuong_phap="otsu")
    return xu_ly_nhieu_nen_va_duong_ke(anh_bin), anh_goc, "Full Pipeline (Lanczos + Denoise + Otsu)"


def giai_ma_cho_extension(nguon_anh, phuong_phap="clean", psm=7, ground_truth=None, engine="auto"):
    t_start = time.perf_counter()

    anh_xu_ly, anh_goc, ten_phuong_phap = tien_xu_ly_tuy_chon(nguon_anh, phuong_phap=phuong_phap)
    if anh_xu_ly is None:
        return {
            "success": False,
            "error": "Không thể xử lý hoặc đọc nội dung ảnh.",
            "processing_time": 0.0,
        }

    h_goc, w_goc = anh_goc.shape[:2]
    h_xl, w_xl = anh_xu_ly.shape[:2]
    anh_ocr_padded = chuan_bi_anh_cho_ocr(anh_xu_ly, padding=15)

    eng_choice = str(engine).lower().strip()
    if eng_choice in ("auto", "router", "smart"):
        router = get_ocr_engine("auto")
        clean_ref = anh_ocr_padded if phuong_phap in ("grid_removal", "full") else None
        res_eng = router.recognize(anh_goc, engine="auto", clean_image_np=clean_ref, psm=psm)
        ket_qua, do_tin_cay = res_eng.text, res_eng.confidence
        engine_used_name = f"SmartRouter ({res_eng.engine_name})"
    elif eng_choice in ("deep", "captchanet"):
        res_eng = get_ocr_engine("deep").recognize(anh_goc)
        ket_qua, do_tin_cay = res_eng.text, res_eng.confidence
        engine_used_name = res_eng.engine_name
    else:
        ket_qua, do_tin_cay = nhan_dien_kem_do_tin_cay(anh_ocr_padded, psm=psm)
        if len(ket_qua) < 3 and psm == 7:
            ket_qua_8, do_tin_cay_8 = nhan_dien_kem_do_tin_cay(anh_ocr_padded, psm=8)
            if len(ket_qua_8) >= 3 and do_tin_cay_8 > do_tin_cay:
                ket_qua, do_tin_cay = ket_qua_8, do_tin_cay_8
        engine_used_name = "Tesseract OCR"

    processing_time = round(time.perf_counter() - t_start, 3)

    is_correct = None
    if ground_truth is not None and str(ground_truth).strip() != "":
        is_correct = ket_qua.lower() == str(ground_truth).strip().lower()

    is_recognized = bool(ket_qua and len(ket_qua) >= 2 and do_tin_cay >= 35.0)
    if is_correct is True:
        status_str = "verified_correct"
    elif is_correct is False:
        status_str = "verified_incorrect"
    elif not is_recognized:
        status_str = "unrecognized_low_confidence"
    else:
        status_str = "predicted_unverified"

    return {
        "success": True,
        "recognized_text": ket_qua,
        "predicted_text": ket_qua,
        "confidence": do_tin_cay,
        "processing_time": processing_time,
        "engine_used": engine_used_name,
        "is_recognized": is_recognized,
        "is_verified": is_correct is True,
        "status": status_str,
        "preprocessing_method": ten_phuong_phap,
        "preprocessing_key": phuong_phap,
        "ground_truth": ground_truth or "",
        "is_correct": is_correct,
        "original_width": w_goc,
        "original_height": h_goc,
        "processed_width": w_xl,
        "processed_height": h_xl,
        "preview_processed": chuyen_anh_sang_base64(anh_xu_ly),
        "preview_original": chuyen_anh_sang_base64(anh_goc),
    }
