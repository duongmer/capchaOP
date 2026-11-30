# -*- coding: utf-8 -*-
"""
Script: export_to_word.py
Mục đích:
    Xuất toàn bộ tài liệu kỹ thuật phân tích và hướng dẫn vận hành dự án CAPTCHA OCR
    ra định dạng Microsoft Word (.docx) chuyên nghiệp, đẹp mắt và chuẩn mực.
"""

import os
import sys
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_background(cell, fill_hex):
    """Thiết lập màu nền cho ô trong bảng."""
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Thiết lập lề trong cho ô (đơn vị dxa: 20 dxa = 1 pt)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)

def add_callout(doc, text, title="LƯU Ý QUAN TRỌNG", border_color="0284C7", bg_color="F0F9FF"):
    """Tạo hộp ghi chú / callout box chuyên nghiệp."""
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_background(cell, bg_color)
    set_cell_margins(cell, top=140, bottom=140, left=200, right=200)

    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="none"/>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{border_color}"/>'
        f'<w:bottom w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(borders)

    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    run_title = p.add_run(f"📌 {title}: ")
    run_title.bold = True
    run_title.font.name = "Segoe UI"
    run_title.font.size = Pt(10.5)
    run_title.font.color.rgb = RGBColor(2, 132, 199)

    run_text = p.add_run(text)
    run_text.font.name = "Segoe UI"
    run_text.font.size = Pt(10)
    run_text.font.color.rgb = RGBColor(51, 65, 85)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)

def add_code_block(doc, code_text):
    """Tạo hộp hiển thị code hoặc cấu trúc thư mục với font monospace và nền xám."""
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_background(cell, "F8FAFC")
    set_cell_margins(cell, top=120, bottom=120, left=180, right=180)

    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="E2E8F0"/>'
        f'<w:left w:val="single" w:sz="18" w:space="0" w:color="3B82F6"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="E2E8F0"/>'
        f'<w:right w:val="single" w:sz="6" w:space="0" w:color="E2E8F0"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(borders)

    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    run = p.add_run(code_text.strip())
    run.font.name = "Consolas"
    run.font.size = Pt(9.5)
    run.font.color.rgb = RGBColor(30, 41, 59)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)

def main():
    doc = Document()

    # Thiết lập lề trang chuẩn A4
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

    # Đổi font mặc định
    doc.styles['Normal'].font.name = 'Segoe UI'
    doc.styles['Normal'].font.size = Pt(10.5)
    doc.styles['Normal'].font.color.rgb = RGBColor(30, 41, 59)

    # --------------------------------------------------------------------------
    # TRANG BÌA / TIÊU ĐỀ CHÍNH
    # --------------------------------------------------------------------------
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(12)
    p_title.paragraph_format.space_after = Pt(4)
    run_title = p_title.add_run("TÀI LIỆU KỸ THUẬT VÀ PHÂN TÍCH TOÀN BỘ DỰ ÁN\nHỆ THỐNG GIẢI MÃ CAPTCHA OCR & TỰ ĐỘNG HÓA TRÌNH DUYỆT")
    run_title.bold = True
    run_title.font.name = "Segoe UI"
    run_title.font.size = Pt(18)
    run_title.font.color.rgb = RGBColor(15, 23, 42)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(18)
    run_sub = p_sub.add_run("Kiến trúc Đa Mô Hình (Smart OCR Router: CaptchaNet • TrOCR • Tesseract) • Chrome Extension • Selenium Bot • Backend Server")
    run_sub.font.name = "Segoe UI"
    run_sub.font.size = Pt(11)
    run_sub.font.italic = True
    run_sub.font.color.rgb = RGBColor(100, 116, 139)

    doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # --------------------------------------------------------------------------
    # BẢNG TÓM TẮT THÔNG TIN DỰ ÁN
    # --------------------------------------------------------------------------
    meta_table = doc.add_table(rows=5, cols=2)
    meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_data = [
        ("Dự Án / Mã Nguồn", "Hệ thống nhận diện CAPTCHA chữ & số nội bộ (capchaOP)"),
        ("Môi Trường Thực Thi", "Python 3.12, PyTorch 2.6 (CUDA/CPU), OpenCV 4.x, Tesseract 5.5"),
        ("Hiệu Năng Hiện Tại", "Nhóm 1: 90% | Nhóm 2: 100% | Nhóm 3: 75% | Toàn hệ thống: 85.0%"),
        ("Các Giao Diện Tương Tác", "Web Browser UI (localhost:8000), Chrome Extension (V3), Selenium WebDriver"),
        ("Ngày Xuất Tài Liệu", "Tháng 11/2026 - Bản hoàn chỉnh kỹ thuật và hướng dẫn vận hành")
    ]
    for idx, (label, val) in enumerate(meta_data):
        row = meta_table.rows[idx]
        c1, c2 = row.cells[0], row.cells[1]
        c1.width = Inches(2.2)
        c2.width = Inches(4.8)
        set_cell_background(c1, "F1F5F9")
        set_cell_background(c2, "FFFFFF")
        set_cell_margins(c1, 80, 80, 120, 120)
        set_cell_margins(c2, 80, 80, 120, 120)

        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_after = Pt(0)
        r1 = p1.add_run(label)
        r1.bold = True
        r1.font.size = Pt(9.5)
        r1.font.color.rgb = RGBColor(30, 41, 59)

        p2 = c2.paragraphs[0]
        p2.paragraph_format.space_after = Pt(0)
        r2 = p2.add_run(val)
        r2.font.size = Pt(9.5)
        r2.font.color.rgb = RGBColor(51, 65, 85)

    doc.add_paragraph().paragraph_format.space_after = Pt(12)

    # --------------------------------------------------------------------------
    # PHẦN 1: GIẢI THÍCH TỔNG QUAN KIẾN TRÚC
    # --------------------------------------------------------------------------
    h1 = doc.add_heading("PHẦN 1. GIẢI THÍCH TỔNG QUAN KIẾN TRÚC HỆ THỐNG", level=1)
    h1.paragraph_format.space_before = Pt(14)
    h1.paragraph_format.space_after = Pt(8)

    doc.add_paragraph(
        "Dự án được xây dựng theo kiến trúc hướng module (Modular Architecture), phân tách độc lập giữa "
        "Giao diện Web/Extension, Máy chủ Backend HTTP, Bộ xử lý ảnh OpenCV, Bộ định tuyến mô hình AI Vision (Smart Router) "
        "và Công cụ tự động hóa trình duyệt (Selenium)."
    )

    doc.add_heading("1. Cấu Trúc Thư Mục Thực Tế", level=2)
    tree_text = (
        "e:/capchaOP/\n"
        "├── captcha_test/                  # Web Server và Giao diện thử nghiệm nội bộ\n"
        "│   ├── index.html                 # Trang web đăng nhập xác thực và giao diện kiểm thử\n"
        "│   ├── server.py                  # HTTP Backend Server (REST API, Session, Cookie)\n"
        "│   ├── run_server.bat             # Script khởi động nhanh server trên Windows\n"
        "│   └── captcha.png                # Ảnh CAPTCHA mẫu mặc định (7ubtBG)\n"
        "├── extension/                     # Chrome Extension (Manifest V3)\n"
        "│   ├── manifest.json              # Khai báo cấu hình, quyền và entry points của Extension\n"
        "│   ├── background.js              # Service worker chạy ngầm, quản lý cấu hình mặc định\n"
        "│   ├── content.js                 # Script nhúng vào DOM: dò tìm ảnh, bộ chọn trực quan, tự điền\n"
        "│   ├── popup.html                 # Giao diện cửa sổ tiện ích mở rộng\n"
        "│   ├── popup.js                   # Logic điều khiển, gọi API OCR, xem trước ảnh, lưu lịch sử\n"
        "│   └── popup.css                  # Bố cục giao diện Dark-mode hiện đại của Extension\n"
        "├── models/                        # Trọng số mô hình Deep Learning đã huấn luyện\n"
        "│   └── captchanet_best.pt         # Trọng số PyTorch CaptchaNet (CNN-BiGRU-CTC, ~4MB)\n"
        "├── ocr_engines/                   # Hệ thống Engine OCR độc lập (Factory & Strategy Pattern)\n"
        "│   ├── __init__.py                # Engine Factory (get_ocr_engine, list_available_engines)\n"
        "│   ├── base_engine.py             # Lớp trừu tượng BaseOCREngine & cấu trúc dữ liệu EngineResult\n"
        "│   ├── deep_captcha_engine.py     # CaptchaNet CNN-BiGRU-CTC viết thuần PyTorch\n"
        "│   ├── trocr_engine.py            # Vision Transformer (Microsoft TrOCR Small Printed)\n"
        "│   ├── tesseract_engine.py        # Tesseract OCR đa cấu hình PSM (Baseline đối chiếu)\n"
        "│   └── model_router.py            # SmartOCRRouter tự động phân loại đặc trưng thị giác\n"
        "├── test_dataset/                  # Dữ liệu thử nghiệm đã được chuẩn hóa và gán nhãn\n"
        "│   ├── captcha_cropped/           # 40 ảnh CAPTCHA thực tế (từ 0.png đến 40.png)\n"
        "│   └── labels/labels.json         # Ground truth phân theo 3 nhóm (Lưới, Biến dạng, Nhiễu 3D)\n"
        "├── captcha_solver.py              # Kịch bản tự động hóa Selenium tương tác trực tiếp trình duyệt\n"
        "├── ocr_utils.py                   # Thư viện tiền xử lý OpenCV & cầu nối trung gian gọi OCR\n"
        "└── requirements.txt               # Danh sách các thư viện phụ thuộc của Python"
    )
    add_code_block(doc, tree_text)

    doc.add_heading("2. Phân Tích Chi Tiết Từng File Trong Dự Án (6 Tiêu Chí Kỹ Thuật)", level=2)

    files_analysis = [
        {
            "name": "captcha_test/server.py",
            "purpose": "Là máy chủ web HTTP Backend chính của dự án chạy tại cổng 8000. Cung cấp file HTML/CSS giao diện tĩnh, quản lý phiên làm việc (Session), phục vụ ảnh CAPTCHA và cung cấp các REST API cho cả giao diện web lẫn Chrome Extension.",
            "components": "Lớp CaptchaLoginHandler(BaseHTTPRequestHandler), hàm tai_danh_sach_tat_ca_captcha(), lay_hoac_tao_session_id(), chay_server(cong=8000).",
            "caller": "Được thực thi trực tiếp qua captcha_test/run_server.bat hoặc lệnh dòng lệnh python captcha_test/server.py.",
            "calls": "Thư viện chuẩn http.server, http.cookies, json, time, uuid, os, sys, urllib.parse và module nội bộ ocr_utils.py.",
            "io": "Đầu vào: HTTP Request từ trình duyệt/Extension (kèm Cookie, JSON body hoặc query parameter). Đầu ra: File HTML/ảnh PNG nhị phân hoặc chuỗi phản hồi JSON (status, captcha, recognized_text, confidence, v.v.).",
            "mandatory": "BẮT BUỘC. Không có file này, hệ thống web và Extension không thể hoạt động."
        },
        {
            "name": "captcha_test/index.html",
            "purpose": "Giao diện web kiểm thử đăng nhập người dùng trực quan, tích hợp quy trình 4 bước tự động hóa OCR và khu vực Dashboard sau đăng nhập.",
            "components": "Cấu trúc HTML giao diện, các lớp CSS (.card, .step-item), và mã JavaScript: lamMoiCaptcha(), capNhatThongTinCaptcha(), capNhatBuoc(), chayTuDongDangNhap(), dangNhapThuCong(), dangXuat().",
            "caller": "Được trình duyệt web tải về khi truy cập địa chỉ http://localhost:8000/.",
            "calls": "Gọi trực tiếp các API Backend: /api/captcha, /api/captcha/info, /api/ocr-solve, /api/login, /api/logout.",
            "io": "Đầu vào: Tương tác click/nhập liệu từ người dùng. Đầu ra: Gửi Request HTTP và cập nhật DOM hiển thị kết quả.",
            "mandatory": "BẮT BUỘC cho kịch bản kiểm thử giao diện người dùng và bot Selenium."
        },
        {
            "name": "captcha_test/run_server.bat",
            "purpose": "File thực thi lệnh Batch trên Windows để thiết lập mã hóa tiếng Việt UTF-8 (Code Page 65001) và khởi chạy Backend Server với một cú click đúp chuột.",
            "components": "Chuỗi lệnh batch: chcp 65001, cd /d \"%~dp0\", py -3.11 server.py || python server.py.",
            "caller": "Người dùng kích hoạt thủ công bằng tay trên Windows Explorer.",
            "calls": "Triệu gọi trình thông dịch Python chạy file captcha_test/server.py.",
            "io": "Không có tham số đầu vào; kích hoạt tiến trình dòng lệnh lắng nghe tại cổng 8000.",
            "mandatory": "Không bắt buộc tuyệt đối (có thể gõ lệnh thủ công trong PowerShell/CMD), nhưng cực kỳ tiện lợi cho vận hành."
        },
        {
            "name": "extension/ (Thư mục Chrome Extension)",
            "purpose": "Tiện ích mở rộng chạy trực tiếp trên Google Chrome / Microsoft Edge (chuẩn Manifest V3), giúp nhà phát triển tự động chụp ảnh CAPTCHA trên form web, gửi về Backend OCR để nhận diện và tự động điền lại vào ô input.",
            "components": "manifest.json (cấu hình quyền), background.js (service worker), content.js (trích xuất canvas, element picker, tự điền), popup.html/popup.js/popup.css (giao diện điều khiển).",
            "caller": "Được trình duyệt Chrome nạp từ tính năng 'Load unpacked' (Tải tiện ích đã giải nén).",
            "calls": "Giao tiếp với API Backend qua fetch('http://localhost:8000/api/extension/...').",
            "io": "Đầu vào: Phần tử <img> trên trang web. Đầu ra: Chuỗi Base64 gửi lên Backend, nhận lại kết quả OCR và điền vào form.",
            "mandatory": "Bắt buộc khi người dùng muốn giải CAPTCHA tự động bằng trình duyệt thực tế mà không cần dùng code Python."
        },
        {
            "name": "models/captchanet_best.pt",
            "purpose": "Chứa file lưu trữ trọng số (weights tensor) của mạng nơ-ron học sâu CaptchaNet được huấn luyện chuyên biệt cho nhận dạng CAPTCHA chữ và số.",
            "components": "File nhị phân PyTorch chứa state dictionary (state_dict) của các khối Convolution, BatchNorm, BiGRU và Linear.",
            "caller": "Được nạp bởi class DeepCaptchaEngine trong ocr_engines/deep_captcha_engine.py.",
            "calls": "Không gọi file khác (file dữ liệu tĩnh).",
            "io": "Được nạp vào RAM/VRAM khi khởi tạo DeepCaptchaEngine.",
            "mandatory": "BẮT BUỘC đối với DeepCaptchaEngine. Nếu thiếu file này, hệ thống sẽ tự động chuyển hướng sang TrOCR và Tesseract."
        },
        {
            "name": "ocr_engines/base_engine.py",
            "purpose": "Định nghĩa giao diện mẫu chuẩn (Abstract Base Class) và lớp đóng gói kết quả nhận dạng EngineResult. Đảm bảo mọi engine OCR đều tuân thủ cùng một cấu trúc gọi hàm và trả về cùng một định dạng dữ liệu.",
            "components": "Dataclass EngineResult (text, confidence, processing_time, engine_name, details), Lớp trừu tượng BaseOCREngine(ABC).",
            "caller": "Được kế thừa bởi TesseractEngine, TrOCREngine, DeepCaptchaEngine.",
            "calls": "Thư viện abc, time, typing, numpy.",
            "io": "Định nghĩa khuôn mẫu hàm recognize(image_np) -> EngineResult.",
            "mandatory": "BẮT BUỘC. Là nền tảng hướng đối tượng của toàn bộ gói ocr_engines."
        },
        {
            "name": "ocr_engines/deep_captcha_engine.py",
            "purpose": "Triển khai mô hình nơ-ron chuyên biệt End-to-End CaptchaNet (CNN 4 tầng + BiGRU 2 tầng + Greedy CTC Decoder). Nhận diện toàn bộ chuỗi ký tự đồng thời mà không cần cắt rời từng chữ cái.",
            "components": "Lớp CaptchaNet(nn.Module), ctc_greedy_decode(), lớp DeepCaptchaEngine(BaseOCREngine).",
            "caller": "Được gọi bởi ocr_engines/__init__.py và ocr_engines/model_router.py.",
            "calls": "torch, torch.nn, cv2, numpy.",
            "io": "Đầu vào: Mảng ảnh numpy. Tự động resize về [36, 160], chuẩn hóa float. Đầu ra: EngineResult với chuỗi ký tự và độ tin cậy.",
            "mandatory": "BẮT BUỘC để đạt độ chính xác 100% ở Nhóm 2 và hỗ trợ Nhóm 1."
        },
        {
            "name": "ocr_engines/trocr_engine.py",
            "purpose": "Triển khai mô hình học sâu Vision Transformer (microsoft/trocr-small-printed) từ Hugging Face. Có cơ chế tự chú ý (Self-Attention) toàn cục, chuyên trị CAPTCHA chữ rỗng 3D, ký tự biến dạng và đường nứt phức tạp (Nhóm 3).",
            "components": "Lớp TrOCREngine(BaseOCREngine), hàm initialize(), recognize(image_np, max_new_tokens=10).",
            "caller": "Được khởi tạo bởi ocr_engines/__init__.py và điều phối bởi ocr_engines/model_router.py.",
            "calls": "torch, transformers.TrOCRProcessor, transformers.VisionEncoderDecoderModel, PIL.Image, cv2.",
            "io": "Đầu vào: Ảnh numpy BGR/Grayscale -> chuyển đổi PIL RGB -> Tensor Pixel Values. Đầu ra: EngineResult từ Decoder tự sinh.",
            "mandatory": "BẮT BUỘC cho CAPTCHA Nhóm 3 (nhiễu 3D, đường nứt) và hỗ trợ Nhóm 2."
        },
        {
            "name": "ocr_engines/tesseract_engine.py",
            "purpose": "Đóng gói thư viện Tesseract OCR truyền thống làm công cụ đối chiếu chuẩn (Baseline Benchmark) và chuyên giải quyết các ảnh sau khi đã bóc tách đường lưới ô vuông hoàn toàn.",
            "components": "Lớp TesseractEngine(BaseOCREngine), hàm _detect_tesseract_path(), recognize(image_np, psm=7, multi_psm=True).",
            "caller": "Được gọi bởi ocr_engines/__init__.py và ocr_engines/model_router.py.",
            "calls": "pytesseract, cv2, numpy.",
            "io": "Đầu vào: Ảnh nhị phân/mức xám. Đầu ra: EngineResult kèm thông số PSM tối ưu nhất.",
            "mandatory": "BẮT BUỘC. Đảm bảo nhận dạng chính xác cho ảnh Nhóm 1 (như mẫu 0.png -> yap với độ tin cậy 96%)."
        },
        {
            "name": "ocr_engines/model_router.py",
            "purpose": "Bộ não định tuyến thông minh (Smart OCR Model Router). Tự động phân tích các chỉ số hình học và quang học của ảnh đầu vào để xếp loại vào 1 trong 3 nhóm CAPTCHA, sau đó kích hoạt pipeline tiền xử lý và điều phối các Engine OCR thích hợp nhất.",
            "components": "Lớp SmartOCRRouter: phan_loai_nhom_captcha(), _tach_luoi_o_vuong(), recognize(), _pick_best_from_candidates().",
            "caller": "Được gọi bởi ocr_engines/__init__.py khi chọn engine='auto' hoặc thông qua ocr_utils.py.",
            "calls": "Gọi cả 3 Engine con (TesseractEngine, TrOCREngine, DeepCaptchaEngine) và cv2, numpy.",
            "io": "Đầu vào: Ảnh CAPTCHA gốc chưa qua xử lý. Đầu ra: EngineResult với độ chính xác cao nhất toàn hệ thống (85.0% tổng thể).",
            "mandatory": "BẮT BUỘC. Quyết định sự thông minh và độ chính xác của toàn bộ dự án."
        },
        {
            "name": "captcha_solver.py",
            "purpose": "Module tự động hóa hoàn toàn quy trình mở trình duyệt, điều hướng đến trang web đăng nhập, lấy ảnh CAPTCHA, giải mã bằng Smart Router, điền form và ấn nút Đăng nhập thông qua thư viện Selenium WebDriver.",
            "components": "Lớp CaptchaCracker: __khoi_tao_driver(), lay_du_lieu_anh_captcha(), nhan_dien_captcha_bytes(), solve().",
            "caller": "Chạy độc lập từ dòng lệnh: python captcha_solver.py.",
            "calls": "selenium.webdriver, selenium.webdriver.common.by.By, base64, time, và ocr_utils.py.",
            "io": "Đầu vào: URL web, XPath form đăng nhập, username, password. Đầu ra: Trạng thái đăng nhập thành công (True/False).",
            "mandatory": "Không bắt buộc đối với máy chủ Backend hay Extension, nhưng là công cụ cốt lõi khi cần tự động hóa hoàn toàn End-to-End bằng bot Selenium."
        },
        {
            "name": "ocr_utils.py",
            "purpose": "Kho lưu trữ thuật toán xử lý ảnh OpenCV chuyên sâu và là tầng giao tiếp trung gian (Bridge Layer) giữa Backend Server với các OCR Engine.",
            "components": "doc_anh_da_nguon(), danh_gia_chat_luong_anh(), khu_duong_ke_luoi(), ap_dung_phuong_phap_loc(), giai_ma_captcha_toan_dien(), giai_ma_cho_extension().",
            "caller": "Được gọi bởi captcha_test/server.py và captcha_solver.py.",
            "calls": "cv2, numpy, pytesseract, và gói ocr_engines/.",
            "io": "Đầu vào: File ảnh, mảng bytes hoặc chuỗi Base64. Đầu ra: Từ điển kết quả OCR chuẩn hóa.",
            "mandatory": "BẮT BUỘC. Chứa toàn bộ các hàm xử lý dữ liệu ảnh của dự án."
        },
        {
            "name": "requirements.txt",
            "purpose": "Liệt kê danh sách các thư viện Python bên ngoài và phiên bản yêu cầu tối thiểu để chạy dự án.",
            "components": "opencv-python, Pillow, numpy, pytesseract, selenium, torch, transformers, sentencepiece, tiktoken, protobuf.",
            "caller": "Được trình quản lý gói pip đọc khi chạy lệnh: pip install -r requirements.txt.",
            "calls": "Các kho lưu trữ thư viện PyPI.",
            "io": "File văn bản thuần (plaintext).",
            "mandatory": "BẮT BUỘC khi thiết lập môi trường mới."
        }
    ]

    for item in files_analysis:
        p_f = doc.add_paragraph()
        p_f.paragraph_format.space_before = Pt(8)
        p_f.paragraph_format.space_after = Pt(2)
        r_fn = p_f.add_run(f"📁 {item['name']}")
        r_fn.bold = True
        r_fn.font.size = Pt(11.5)
        r_fn.font.color.rgb = RGBColor(14, 116, 144)

        tbl_f = doc.add_table(rows=6, cols=2)
        tbl_f.alignment = WD_TABLE_ALIGNMENT.CENTER
        rows_data = [
            ("1. Chức năng chính", item["purpose"]),
            ("2. Class / Function", item["components"]),
            ("3. Được gọi từ đâu", item["caller"]),
            ("4. Gọi thư viện nào", item["calls"]),
            ("5. Dữ liệu Vào / Ra", item["io"]),
            ("6. Tính bắt buộc", item["mandatory"])
        ]
        for r_idx, (k, v) in enumerate(rows_data):
            cell_k, cell_v = tbl_f.rows[r_idx].cells[0], tbl_f.rows[r_idx].cells[1]
            cell_k.width = Inches(1.8)
            cell_v.width = Inches(5.2)
            set_cell_background(cell_k, "F8FAFC")
            set_cell_background(cell_v, "FFFFFF")
            set_cell_margins(cell_k, 50, 50, 100, 100)
            set_cell_margins(cell_v, 50, 50, 100, 100)

            pk = cell_k.paragraphs[0]
            pk.paragraph_format.space_after = Pt(0)
            rk = pk.add_run(k)
            rk.bold = True
            rk.font.size = Pt(9)
            rk.font.color.rgb = RGBColor(71, 85, 105)

            pv = cell_v.paragraphs[0]
            pv.paragraph_format.space_after = Pt(0)
            rv = pv.add_run(v)
            rv.font.size = Pt(9)
            if k == "6. Tính bắt buộc" and "BẮT BUỘC" in v:
                rv.bold = True
                rv.font.color.rgb = RGBColor(185, 28, 28)
            else:
                rv.font.color.rgb = RGBColor(51, 65, 85)

        doc.add_paragraph().paragraph_format.space_after = Pt(4)

    # --------------------------------------------------------------------------
    # PHẦN 2: MÔ TẢ LUỒNG CHẠY TOÀN BỘ CHƯƠNG TRÌNH
    # --------------------------------------------------------------------------
    h2 = doc.add_heading("PHẦN 2. MÔ TẢ LUỒNG CHẠY TOÀN BỘ CHƯƠNG TRÌNH", level=1)
    h2.paragraph_format.space_before = Pt(14)
    h2.paragraph_format.space_after = Pt(8)

    doc.add_paragraph(
        "Quy trình vận hành từ khi khởi động đến khi hoàn tất một phiên giải mã và đăng nhập diễn ra qua 10 bước nối tiếp nhau:"
    )

    steps_data = [
        ("Bước 1: Khởi động Backend", "Người dùng chạy captcha_test/run_server.bat hoặc gõ lệnh python captcha_test/server.py."),
        ("Bước 2: Khởi tạo Máy chủ HTTP", "Hàm chay_server(8000) khởi chạy HTTPServer. Hàm tai_danh_sach_tat_ca_captcha() quét thư mục test_dataset/labels/labels.json và nạp sẵn 41 mẫu CAPTCHA vào bộ nhớ RAM."),
        ("Bước 3: Người dùng Mở Giao Diện Web", "Trình duyệt truy cập http://localhost:8000. Hàm lay_hoac_tao_session_id() sinh mã UUID mới, đính kèm Cookie session_id và trả về mã HTML của index.html."),
        ("Bước 4: Tải Ảnh CAPTCHA Ban Đầu", "JavaScript gọi hàm lamMoiCaptcha(). Trình duyệt gửi GET /api/captcha. Backend lấy ảnh tương ứng từ SESSIONS[sid], trả về luồng byte ảnh PNG kèm header chống cache (no-cache, no-store)."),
        ("Bước 5: Kích Hoạt Tự Động Nhận Diện", "Người dùng nhấn nút '⚡ Tự Động Nhận Diện & Đăng Nhập', hàm async chayTuDongDangNhap() trong index.html được kích hoạt."),
        ("Bước 6: Gửi Ảnh Đến API OCR", "JavaScript gửi yêu cầu POST /api/ocr-solve. Backend lấy image_bytes trong phiên SESSIONS[sid] và chuyển giao cho hàm ocr_utils.giai_ma_cho_extension(..., engine='auto')."),
        ("Bước 7: Bộ Định Tuyến Thông Minh SmartOCRRouter Xử Lý", "Hàm phan_loai_nhom_captcha() đo đạc tỷ lệ W/H, độ lệch màu và mật độ cạnh Canny. Tự động điều hướng: Nhóm 1 dùng tách lưới + Tesseract/CaptchaNet; Nhóm 2 dùng CaptchaNet (ngưỡng 70%) + TrOCR; Nhóm 3 dùng TrOCR Vision Transformer."),
        ("Bước 8: Backend Đóng Gói Kết Quả", "Kết quả trả về qua đối tượng EngineResult gồm chuỗi ký tự (text), độ tin cậy (confidence), thời gian xử lý (processing_time) và tên Engine."),
        ("Bước 9: Điền Kết Quả Vào Ô Nhập", "API trả về chuỗi JSON. JavaScript nhận dữ liệu và gán tự động vào ô nhập: captchaInput.value = data.captcha, cập nhật thanh tiến trình Bước 3 thành công."),
        ("Bước 10: Xác Thực Đăng Nhập Hoàn Tất", "JavaScript tự động gửi POST /api/login kèm tài khoản và mã vừa nhận diện. Backend so khớp mã. Nếu đúng, trả về success=True, giao diện tự động ẩn form đăng nhập và hiển thị màn hình Dashboard.")
    ]

    for s_title, s_desc in steps_data:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(2)
        r_st = p.add_run(f"🔹 {s_title}: ")
        r_st.bold = True
        r_st.font.size = Pt(10)
        r_st.font.color.rgb = RGBColor(2, 132, 199)
        r_sd = p.add_run(s_desc)
        r_sd.font.size = Pt(10)
        r_sd.font.color.rgb = RGBColor(51, 65, 85)

    doc.add_paragraph().paragraph_format.space_after = Pt(8)

    # --------------------------------------------------------------------------
    # PHẦN 3: GIẢI THÍCH GIAO DIỆN WEB KIỂM THỬ
    # --------------------------------------------------------------------------
    h3 = doc.add_heading("PHẦN 3. GIẢI THÍCH GIAO DIỆN WEB KIỂM THỬ (index.html)", level=1)
    h3.paragraph_format.space_before = Pt(14)
    h3.paragraph_format.space_after = Pt(8)

    doc.add_paragraph(
        "Toàn bộ giao diện kiểm thử tập trung trọn vẹn trong file captcha_test/index.html, được chia thành 3 phần rõ rệt:"
    )

    doc.add_heading("1. Cấu Trúc Giao Diện (HTML) và Định Kiểu (CSS)", level=2)
    doc.add_paragraph(
        "- Khung đăng nhập chính (#loginCard): Chứa logo, tiêu đề, ô nhập Tên đăng nhập (#username), Mật khẩu (#password).\n"
        "- Hàng hiển thị CAPTCHA (.captcha-row): Thẻ bọc ảnh (#captchaBox), thẻ ảnh (#captcha), nút xoay đổi ảnh (#refreshBtn), ô nhập (#captchaInput).\n"
        "- Hàng tùy chọn kiểm thử: Thẻ <select id='groupSelect'> (Nhóm 1, Nhóm 2, Nhóm 3 hoặc Tất cả), thẻ <select id='modeSelect'> (Tuần tự hoặc Ngẫu nhiên).\n"
        "- Thanh tiến trình 4 bước (#stepContainer): Hiển thị trực quan từng trạng thái (Đang tải -> Hoàn thành -> Thất bại).\n"
        "- Khung bảng điều khiển (#dashboard): Ẩn mặc định (display: none), tự động xuất hiện khi đăng nhập thành công."
    )

    doc.add_heading("2. Chi Tiết Các Function JavaScript Quan Trọng", level=2)
    js_funcs = [
        ("lamMoiCaptcha(cheDo, nhom)", "Xóa sạch các ô nhập, đặt lại hiệu ứng loading, yêu cầu ảnh CAPTCHA mới theo nhóm độ khó từ máy chủ.", "GET /api/captcha?group=...&mode=..."),
        ("capNhatThongTinCaptcha()", "Lấy thông tin ID mẫu, nhóm độ khó và số thứ tự hiện tại (vd: Mẫu: 0.png (Nhóm 1) [1/41]).", "GET /api/captcha/info"),
        ("datLaiTienTrinh()", "Xóa các class trạng thái của 4 bước xử lý về trạng thái ban đầu.", "Không (xử lý DOM)"),
        ("capNhatBuoc(soBuoc, trangThai, ghiChu)", "Cập nhật icon spinner, dấu tích xanh hoặc dấu chéo đỏ cùng ghi chú tương ứng cho từng bước (1 đến 4).", "Không (xử lý DOM)"),
        ("chayTuDongDangNhap()", "Hàm tự động hóa trung tâm: Lần lượt gọi API lấy ảnh -> gọi API OCR -> tự điền mã vào ô #captchaInput -> gọi API xác thực đăng nhập.", "POST /api/ocr-solve, POST /api/login"),
        ("dangNhapThuCong()", "Dành cho người dùng tự gõ phím mã CAPTCHA bằng tay và bấm 'Đăng Nhập' để kiểm tra tính năng truyền thống.", "POST /api/login"),
        ("dangXuat()", "Đưa tài khoản về trạng thái chưa đăng nhập, ẩn Dashboard và quay lại màn hình Login.", "POST /api/logout")
    ]
    tbl_js = doc.add_table(rows=len(js_funcs)+1, cols=3)
    tbl_js.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers = ["Tên Function JavaScript", "Vai trò trong giao diện", "Tương tác API Backend"]
    for c_idx, h_text in enumerate(headers):
        c = tbl_js.rows[0].cells[c_idx]
        set_cell_background(c, "0F172A")
        set_cell_margins(c, 80, 80, 100, 100)
        p = c.paragraphs[0]
        r = p.add_run(h_text)
        r.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(255, 255, 255)

    for r_idx, (fn, role, api) in enumerate(js_funcs):
        row = tbl_js.rows[r_idx+1]
        c0, c1, c2 = row.cells[0], row.cells[1], row.cells[2]
        c0.width = Inches(2.2)
        c1.width = Inches(3.2)
        c2.width = Inches(1.6)
        bg = "FFFFFF" if r_idx % 2 == 0 else "F8FAFC"
        set_cell_background(c0, bg)
        set_cell_background(c1, bg)
        set_cell_background(c2, bg)
        set_cell_margins(c0, 60, 60, 80, 80)
        set_cell_margins(c1, 60, 60, 80, 80)
        set_cell_margins(c2, 60, 60, 80, 80)

        p0 = c0.paragraphs[0]
        r0 = p0.add_run(fn)
        r0.bold = True
        r0.font.name = "Consolas"
        r0.font.size = Pt(8.5)
        r0.font.color.rgb = RGBColor(14, 116, 144)

        p1 = c1.paragraphs[0]
        r1 = p1.add_run(role)
        r1.font.size = Pt(9)
        r1.font.color.rgb = RGBColor(51, 65, 85)

        p2 = c2.paragraphs[0]
        r2 = p2.add_run(api)
        r2.font.size = Pt(8.5)
        r2.font.color.rgb = RGBColor(30, 41, 59)

    doc.add_paragraph().paragraph_format.space_after = Pt(8)

    # --------------------------------------------------------------------------
    # PHẦN 4: GIẢI THÍCH TIỆN ÍCH CHROME EXTENSION
    # --------------------------------------------------------------------------
    h4 = doc.add_heading("PHẦN 4. GIẢI THÍCH TIỆN ÍCH CHROME EXTENSION (extension/)", level=1)
    h4.paragraph_format.space_before = Pt(14)
    h4.paragraph_format.space_after = Pt(8)

    doc.add_paragraph(
        "Thư mục extension/ được xây dựng theo chuẩn Google Chrome Manifest V3, hoạt động như một trợ lý ảo độc lập trên trình duyệt."
    )

    ext_subsections = [
        ("1. Khai Báo Cấu Hình (manifest.json)",
         "- manifest_version: 3: Chuẩn tiện ích mới nhất của Chrome, bảo đảm an toàn bộ nhớ.\n"
         "- permissions: activeTab (tương tác tab hiện tại), storage (lưu cấu hình URL máy chủ), scripting.\n"
         "- host_permissions: Giới hạn nghiêm ngặt chỉ được gửi request đến các địa chỉ nội bộ: http://localhost/*, http://127.0.0.1/*.\n"
         "- content_scripts: Tự động nhúng content.js khi người dùng duyệt web tại localhost."),
        ("2. Background Service Worker (background.js)",
         "Chạy ngầm ở tầng hệ thống của Chrome, tự động thiết lập cấu hình mặc định: backendUrl = 'http://localhost:8000' và danh sách domain được phép."),
        ("3. Content Script (content.js)",
         "- Lấy ảnh CAPTCHA qua HTML5 Canvas: Tạo thẻ <canvas> ẩn, đọc kích thước gốc (naturalWidth, naturalHeight), vẽ lại và xuất chuỗi Base64 Data URL.\n"
         "- Tự động tìm kiếm ảnh CAPTCHA: Quét qua các selector thông dụng (#captcha, img[src*='captcha'], v.v.).\n"
         "- Bộ chọn trực quan (Element Picker): Cho phép người dùng click chọn ảnh bất kỳ trên trang với con trỏ chuột crosshair và viền nét đứt màu xanh dương rực rỡ.\n"
         "- Tự động điền mã: Gán giá trị vào ô input, phát sự kiện input và change, tạo hiệu ứng nhấp nháy viền xanh lá báo hiệu thành công."),
        ("4. Cửa Sổ Điều Khiển Popup (popup.html / popup.js / popup.css)",
         "- Kiểm tra kết nối máy chủ (/api/health).\n"
         "- Hỗ trợ 2 nguồn ảnh: Lấy từ web hiện tại hoặc Bộ dữ liệu kiểm thử tổng hợp 5 cấp độ.\n"
         "- Gửi request POST /api/extension/ocr kèm tùy chọn phương pháp tiền xử lý OpenCV.\n"
         "- Hiển thị kết quả nhận diện, thời gian xử lý, độ tin cậy và lưu lịch sử vào bộ nhớ cục bộ.")
    ]

    for stit, sdesc in ext_subsections:
        doc.add_heading(stit, level=2)
        doc.add_paragraph(sdesc)

    doc.add_paragraph().paragraph_format.space_after = Pt(8)

    # --------------------------------------------------------------------------
    # PHẦN 5: GIẢI THÍCH SELENIUM VÀ TỰ ĐỘNG HÓA TRÌNH DUYỆT
    # --------------------------------------------------------------------------
    h5 = doc.add_heading("PHẦN 5. GIẢI THÍCH SELENIUM VÀ TỰ ĐỘNG HÓA TRÌNH DUYỆT", level=1)
    h5.paragraph_format.space_before = Pt(14)
    h5.paragraph_format.space_after = Pt(8)

    add_callout(
        doc,
        "Thư viện Selenium ĐÃ ĐƯỢC TÍCH HỢP HOÀN CHỈNH và có mã nguồn thực thi thực tế tại file captcha_solver.py, "
        "đồng thời được khai báo trong requirements.txt (selenium>=4.10.0). Đây là bot tự động hóa End-to-End độc lập của dự án.",
        title="XÁC NHẬN THỰC TẾ MÃ NGUỒN"
    )

    doc.add_heading("1. Phân Biệt Các Khái Niệm Trong Hệ Thống", level=2)
    tbl_diff = doc.add_table(rows=5, cols=3)
    tbl_diff.alignment = WD_TABLE_ALIGNMENT.CENTER
    diff_headers = ["Thành phần", "Cơ chế hoạt động", "Bản chất"]
    for c_idx, h_text in enumerate(diff_headers):
        c = tbl_diff.rows[0].cells[c_idx]
        set_cell_background(c, "0F172A")
        set_cell_margins(c, 80, 80, 100, 100)
        p = c.paragraphs[0]
        r = p.add_run(h_text)
        r.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(255, 255, 255)

    diff_data = [
        ("Selenium (captcha_solver.py)", "Sử dụng giao thức WebDriver để điều khiển một tiến trình Chrome độc lập từ bên ngoài. Tự động gõ phím, tự click, tự cuộn trang mà không cần con người can thiệp.", "Bot tự động hóa End-to-End (Dùng cho kiểm thử tải, tự động hóa quy trình nghiệp vụ)."),
        ("Chrome Extension (extension/)", "Cài trực tiếp vào trình duyệt cá nhân của người dùng, lắng nghe tương tác chuột trên giao diện người dùng thật (Human-in-the-loop).", "Công cụ hỗ trợ nhà phát triển (Dev Assistant)."),
        ("Backend Python (server.py)", "Lắng nghe các cổng mạng TCP/IP, tiếp nhận dữ liệu nhị phân/JSON và điều phối thuật toán.", "Máy chủ cung cấp dịch vụ xử lý (Service Provider)."),
        ("OCR Engines (ocr_engines/)", "Nhận ma trận điểm ảnh (Numpy Array), thực hiện các phép tính tích chập ma trận và thuật toán học sâu để trả về chuỗi ký tự.", "Lõi nhận dạng thị giác máy tính (AI Core).")
    ]
    for r_idx, (c0_text, c1_text, c2_text) in enumerate(diff_data):
        row = tbl_diff.rows[r_idx+1]
        c0, c1, c2 = row.cells[0], row.cells[1], row.cells[2]
        c0.width = Inches(1.8)
        c1.width = Inches(3.4)
        c2.width = Inches(1.8)
        bg = "FFFFFF" if r_idx % 2 == 0 else "F8FAFC"
        set_cell_background(c0, bg)
        set_cell_background(c1, bg)
        set_cell_background(c2, bg)
        set_cell_margins(c0, 60, 60, 80, 80)
        set_cell_margins(c1, 60, 60, 80, 80)
        set_cell_margins(c2, 60, 60, 80, 80)

        p0 = c0.paragraphs[0]
        r0 = p0.add_run(c0_text)
        r0.bold = True
        r0.font.size = Pt(9)
        r0.font.color.rgb = RGBColor(14, 116, 144)

        p1 = c1.paragraphs[0]
        r1 = p1.add_run(c1_text)
        r1.font.size = Pt(9)
        r1.font.color.rgb = RGBColor(51, 65, 85)

        p2 = c2.paragraphs[0]
        r2 = p2.add_run(c2_text)
        r2.font.size = Pt(9)
        r2.font.color.rgb = RGBColor(30, 41, 59)

    doc.add_heading("2. Phân Tích 10 Khía Cạnh Kỹ Thuật Của Selenium Trong captcha_solver.py", level=2)
    sel_points = [
        ("1. Khởi tạo WebDriver", "Trong hàm __khoi_tao_driver(), lớp webdriver.Chrome() được gọi. Selenium 4 tự động quản lý driver qua Selenium Manager."),
        ("2. Cấu hình Trình duyệt", "Cấu hình ChromeOptions với các cờ: --no-sandbox (vượt sandbox OS), --disable-dev-shm-usage (tránh tràn RAM ảo) và hỗ trợ cờ headless."),
        ("3. Mở Trình duyệt & Điều hướng", "Gọi self.driver.maximize_window() phóng to màn hình và self.driver.get(url) truy cập địa chỉ web."),
        ("4. Định vị Phần tử Web", "Sử dụng module By kết hợp chuỗi biểu thức XPath tuyệt đối hoặc tương đối: By.XPATH, '//*[@id=\"...\"]'."),
        ("5. Trích xuất Ảnh qua HTML5 Canvas", "Thực thi đoạn mã JavaScript trong trang web tạo thẻ Canvas và xuất chuỗi Base64 Data URL theo kích thước gốc naturalWidth/naturalHeight."),
        ("6. Nhập Liệu Vào Biểu Mẫu", "Gọi .clear() làm trống ô nhập, sau đó sử dụng .send_keys(username) và .send_keys(answer) mô phỏng chính xác thao tác gõ phím."),
        ("7. Phối Hợp Với AI Vision OCR", "Truyền byte ảnh vào hàm ocr_utils.giai_ma_captcha_toan_dien(image_bytes, engine='auto') để Smart Router nhận diện."),
        ("8. Đọc Trạng Thái & Kiểm Tra Kết Quả", "Kiểm tra sự hiển thị của thẻ #dashboard hoặc nội dung phản hồi từ thẻ #result (nếu chứa 'thành công' hoặc 'correct')."),
        ("9. Cơ Chế Thử Lại (Retry Mechanism)", "Vòng lặp for attempt in range(1, max_retries + 1) cho phép thử lại tối đa 3 lần nếu nhận diện sai hoặc CAPTCHA đổi mã."),
        ("10. Giải Phóng Tài Nguyên", "Khối lệnh finally ở hàm main đảm bảo câu lệnh crack.driver.quit() luôn luôn được thực thi, đóng toàn bộ tiến trình Chrome ngầm.")
    ]
    for sp_t, sp_d in sel_points:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(2)
        r_pt = p.add_run(f"✔ {sp_t}: ")
        r_pt.bold = True
        r_pt.font.size = Pt(9.5)
        r_pt.font.color.rgb = RGBColor(16, 185, 129)
        r_pd = p.add_run(sp_d)
        r_pd.font.size = Pt(9.5)
        r_pd.font.color.rgb = RGBColor(51, 65, 85)

    doc.add_paragraph().paragraph_format.space_after = Pt(8)

    # --------------------------------------------------------------------------
    # PHẦN 6: GIẢI THÍCH CÁC OCR ENGINE
    # --------------------------------------------------------------------------
    h6 = doc.add_heading("PHẦN 6. GIẢI THÍCH CÁC OCR ENGINE (ocr_engines/)", level=1)
    h6.paragraph_format.space_before = Pt(14)
    h6.paragraph_format.space_after = Pt(8)

    doc.add_paragraph(
        "Gói ocr_engines/ được tổ chức theo mô hình thiết kế Strategy Pattern kết hợp Factory Pattern:"
    )

    engines_detail = [
        {
            "name": "DeepCaptchaEngine (models/captchanet_best.pt)",
            "tech": "Mạng nơ-ron sâu lai ghép (CRNN: Convolutional Recurrent Neural Network) huấn luyện với hàm mất mát Connectionist Temporal Classification (CTC Loss).",
            "libs": "torch, torch.nn, cv2, numpy.",
            "init": "Nạp file trọng số models/captchanet_best.pt. Tự động nạp lên GPU NVIDIA CUDA nếu có, hoặc chạy trên CPU.",
            "proc": "Resize ảnh về kích thước chuẩn (H=36, W=160), chuẩn hóa mảng pixel về khoảng [0.0, 1.0].",
            "pros": "Cực nhẹ (< 5MB), tốc độ suy luận siêu tốc (~5 miligiây/ảnh). Đạt độ chính xác tuyệt đối 100% trên Nhóm 2 (chữ biến dạng) và tỷ lệ cao trên Nhóm 1.",
            "cons": "Được huấn luyện tối ưu theo đặc trưng chữ CAPTCHA chuẩn, với ảnh chữ viền rỗng 3D kích thước lớn (Nhóm 3) cần phối hợp với TrOCR.",
            "status": "LUÔN ĐƯỢC GỌI ĐẦU TIÊN trong chế độ engine='auto' vì tốc độ vượt trội."
        },
        {
            "name": "TrOCREngine (microsoft/trocr-small-printed)",
            "tech": "Kiến trúc Vision Transformer (ViT) kết hợp ngôn ngữ tự sinh (Encoder-Decoder) từ nghiên cứu của Microsoft.",
            "libs": "transformers, torch, PIL, sentencepiece.",
            "init": "Tự động tải hoặc đọc từ cache mô hình microsoft/trocr-small-printed. Tận dụng GPU RTX với độ trễ thấp (< 80ms).",
            "proc": "Chuyển đổi mảng numpy sang PIL Image RGB, đi qua TrOCRProcessor để trích xuất Feature Map dạng tensor đa chiều.",
            "pros": "Khả năng phân tích ngữ cảnh không gian cực mạnh. Nhận dạng xuất sắc các ký tự rỗng 3D, chữ gãy nét, đường nứt đè lên chữ (đạt 75.0% ở Nhóm 3).",
            "cons": "Dung lượng mô hình lớn (~250MB), tiêu tốn tài nguyên bộ nhớ hơn CaptchaNet.",
            "status": "Là Engine chủ lực cho Nhóm 3 và phương án dự phòng chất lượng cao cho Nhóm 2."
        },
        {
            "name": "TesseractEngine (pytesseract)",
            "tech": "Công cụ nhận dạng ký tự quang học truyền thống dựa trên phân tích đường biên dạng hình học kết hợp mạng LSTM.",
            "libs": "pytesseract và phần mềm cài đặt ngoài Tesseract-OCR của Google.",
            "init": "Tự động quét các thư mục cài đặt chuẩn trên ổ đĩa C: và E:.",
            "proc": "Thử nghiệm đồng thời nhiều chế độ phân đoạn trang (PSM 7: dòng đơn, PSM 8: từ đơn, PSM 6: khối văn bản). Trích xuất điểm tin cậy trung bình.",
            "pros": "Không cần GPU, rất mạnh trên ảnh nhị phân nền trắng chữ đen có cấu trúc rõ ràng. Đạt độ chính xác 96% trên các mẫu chữ sạch sau tách lưới (0.png -> yap).",
            "cons": "Dễ bị nhiễu và đứt nét khi gặp lưới hoặc đường gạch ngang.",
            "status": "Là Engine đối chiếu chuẩn và giải quyết dứt điểm các ảnh sau khi đã bóc tách đường lưới ở Nhóm 1."
        },
        {
            "name": "SmartOCRRouter (ocr_engines/model_router.py)",
            "tech": "Bộ não định tuyến thông minh kết hợp phân tích đặc trưng hình thái học và quang sai kênh màu.",
            "libs": "Tích hợp cả 3 engine con ở trên cùng OpenCV và NumPy.",
            "init": "Khởi tạo thông qua Factory pattern: get_ocr_engine('auto').",
            "proc": "Đo tỷ lệ W/H, đáy màu min(B,G,R), mật độ cạnh Canny. Điều phối pipeline tiền xử lý và chấm điểm chọn ứng viên tốt nhất.",
            "pros": "Phát huy điểm mạnh nhất của từng mô hình, đẩy độ chính xác tổng thể lên 85.0% (Nhóm 1: 90%, Nhóm 2: 100%, Nhóm 3: 75%).",
            "cons": "Cần duy trì sự cân bằng giữa các ngưỡng tin cậy để không chọn nhầm ứng viên.",
            "status": "Là Engine mặc định được gọi trong toàn bộ hệ thống API và kịch bản tự động hóa."
        }
    ]

    for eng in engines_detail:
        doc.add_heading(eng["name"], level=2)
        tbl_e = doc.add_table(rows=6, cols=2)
        tbl_e.alignment = WD_TABLE_ALIGNMENT.CENTER
        eng_rows = [
            ("Công nghệ", eng["tech"]),
            ("Thư viện", eng["libs"]),
            ("Khởi tạo", eng["init"]),
            ("Xử lý ảnh", eng["proc"]),
            ("Ưu điểm", eng["pros"]),
            ("Thực tế luồng chạy", eng["status"])
        ]
        for idx, (ek, ev) in enumerate(eng_rows):
            ck, cv = tbl_e.rows[idx].cells[0], tbl_e.rows[idx].cells[1]
            ck.width = Inches(1.8)
            cv.width = Inches(5.2)
            set_cell_background(ck, "F8FAFC")
            set_cell_background(cv, "FFFFFF")
            set_cell_margins(ck, 50, 50, 100, 100)
            set_cell_margins(cv, 50, 50, 100, 100)

            pk = ck.paragraphs[0]
            pk.paragraph_format.space_after = Pt(0)
            rk = pk.add_run(ek)
            rk.bold = True
            rk.font.size = Pt(9)
            rk.font.color.rgb = RGBColor(71, 85, 105)

            pv = cv.paragraphs[0]
            pv.paragraph_format.space_after = Pt(0)
            rv = pv.add_run(ev)
            rv.font.size = Pt(9)
            rv.font.color.rgb = RGBColor(51, 65, 85)

        doc.add_paragraph().paragraph_format.space_after = Pt(4)

    # --------------------------------------------------------------------------
    # PHẦN 7: SƠ ĐỒ LUỒNG HOẠT ĐỘNG
    # --------------------------------------------------------------------------
    h7 = doc.add_heading("PHẦN 7. MÔ TẢ SƠ ĐỒ LUỒNG HOẠT ĐỘNG", level=1)
    h7.paragraph_format.space_before = Pt(14)
    h7.paragraph_format.space_after = Pt(8)

    doc.add_paragraph(
        "Dưới đây là 5 sơ đồ cấu trúc và luồng điều khiển thể hiện trực quan chiều di chuyển dữ liệu giữa các thành phần:"
    )

    diagrams_text = [
        ("Sơ Đồ 1: Kiến Trúc Tổng Thể Toàn Hệ Thống",
         "[Giao Diện Web / Extension / Selenium]\n"
         "                   │ HTTP Request / Direct Call\n"
         "                   ▼\n"
         "       [Backend Server :8000 (server.py)] <───> [Bộ nhớ Session & Dataset]\n"
         "                   │\n"
         "                   ▼\n"
         "       [Tiền Xử Lý OpenCV (ocr_utils.py)]\n"
         "                   │\n"
         "                   ▼\n"
         "       [Bộ Định Tuyến Thông Minh (model_router.py)]\n"
         "          ├── Nhóm 1 ──► [Tách Lưới min(B,G,R)] ──► [Tesseract OCR & CaptchaNet]\n"
         "          ├── Nhóm 2 ──► [CaptchaNet (ngưỡng 70%)] & [TrOCR Vision Transformer]\n"
         "          └── Nhóm 3 ──► [TrOCR Vision Transformer (CUDA)]"),
        ("Sơ Đồ 2: Luồng Tự Động Hóa Từ Giao Diện Web",
         "1. Người dùng bấm '⚡ Tự Động Nhận Diện & Đăng Nhập'\n"
         "2. JavaScript gửi POST /api/ocr-solve\n"
         "3. Backend trích xuất ảnh PNG từ phiên SESSIONS[sid]\n"
         "4. ocr_utils gọi SmartOCRRouter nhận diện ra chuỗi ký tự (vd: 'yap')\n"
         "5. JavaScript tự điền input.value = 'yap'\n"
         "6. JavaScript gửi POST /api/login với tài khoản và mã vừa nhận diện\n"
         "7. Backend kiểm tra mã: Nếu đúng, trả về success=True -> Chuyển sang màn hình Dashboard!"),
        ("Sơ Đồ 3: Luồng Giao Tiếp Chrome Extension Và Backend",
         "1. Nhà phát triển bật Popup Extension -> Nhấp '🎯 Chọn ảnh trên trang'\n"
         "2. Content Script kích hoạt Element Picker (con trỏ crosshair, viền nét đứt xanh)\n"
         "3. Người dùng click vào thẻ <img> -> Canvas trích xuất Base64 Data URL gốc\n"
         "4. Popup gửi POST /api/extension/ocr {image: base64, preprocessing: 'full'}\n"
         "5. Backend chạy Smart Router -> Trả JSON kết quả kèm độ tin cậy\n"
         "6. Người dùng nhấp '✍️ Điền vào web' -> Content Script tự gán giá trị vào ô input."),
        ("Sơ Đồ 4: Luồng Bot Tự Động Hóa Selenium",
         "1. Chạy lệnh: python captcha_solver.py\n"
         "2. Khởi tạo Chrome WebDriver với các cờ tối ưu (--no-sandbox, --disable-dev-shm-usage)\n"
         "3. Mở trang web http://localhost:8000, tự điền tài khoản ('admin') và mật khẩu ('123456')\n"
         "4. Chạy JavaScript Canvas trích xuất dữ liệu ảnh gốc từ phần tử DOM\n"
         "5. Gọi hàm ocr_utils.giai_ma_captcha_toan_dien() nhận diện mã CAPTCHA\n"
         "6. Tự động điền kết quả vào ô #captchaInput và click nút #submitBtn\n"
         "7. Đọc phản hồi DOM từ #result hoặc #dashboard: Nếu thành công, dừng màn hình 4s rồi đóng trình duyệt; nếu sai, tự động thử lại tối đa 3 lần."),
        ("Sơ Đồ 5: Luồng Điều Phối Của SmartOCRRouter",
         "Ảnh Đầu Vào ──► phan_loai_nhom_captcha()\n"
         "  ├── Tỷ lệ W/H < 2.5 & Rộng ≤ 95px  ──► NHÓM 1: _tach_luoi_o_vuong() -> Tesseract / CaptchaNet\n"
         "  ├── Kích thước ~76x35px             ──► NHÓM 2: Chạy song song CaptchaNet (70%) & TrOCR\n"
         "  └── Tỷ lệ W/H ≥ 3.2 & Rộng ≥ 120px ──► NHÓM 3: TrOCR Vision Transformer (CUDA)\n"
         "Đóng gói đối tượng EngineResult (text, confidence, processing_time, details)")
    ]

    for d_title, d_code in diagrams_text:
        doc.add_heading(d_title, level=2)
        add_code_block(doc, d_code)

    doc.add_paragraph().paragraph_format.space_after = Pt(8)

    # --------------------------------------------------------------------------
    # PHẦN 8: TỔNG KẾT VÀ HƯỚNG DẪN VẬN HÀNH
    # --------------------------------------------------------------------------
    h8 = doc.add_heading("PHẦN 8. TỔNG KẾT VÀ HƯỚNG DẪN VẬN HÀNH", level=1)
    h8.paragraph_format.space_before = Pt(14)
    h8.paragraph_format.space_after = Pt(8)

    doc.add_heading("1. Hướng Dẫn Khởi Động Toàn Bộ Hệ Thống (Từng Bước)", level=2)
    doc.add_paragraph(
        "Bước 1: Mở terminal tại thư mục e:\\capchaOP, cài đặt thư viện phụ thuộc:\n"
        "        pip install -r requirements.txt\n\n"
        "Bước 2: Khởi động máy chủ Backend HTTP:\n"
        "        Click đúp vào file captcha_test/run_server.bat hoặc gõ lệnh: python captcha_test/server.py\n"
        "        Màn hình xuất hiện thông báo lắng nghe tại http://localhost:8000.\n\n"
        "Bước 3: Mở trình duyệt web truy cập http://localhost:8000 để kiểm thử giao diện đăng nhập tự động.\n\n"
        "Bước 4: Cài đặt Chrome Extension (nếu muốn dùng trên trình duyệt):\n"
        "        Vào chrome://extensions/ -> Bật 'Developer mode' -> Chọn 'Load unpacked' -> Trỏ tới e:\\capchaOP\\extension.\n\n"
        "Bước 5: Chạy bot tự động hóa Selenium (tùy chọn kiểm thử bot):\n"
        "        Mở terminal mới, gõ lệnh: python captcha_solver.py"
    )

    doc.add_heading("2. Bảng Xử Lý Các Lỗi Thường Gặp (Troubleshooting)", level=2)
    tbl_err = doc.add_table(rows=6, cols=3)
    tbl_err.alignment = WD_TABLE_ALIGNMENT.CENTER
    err_headers = ["Hiện tượng lỗi", "Nguyên nhân gốc rễ", "Cách khắc phục triệt để"]
    for c_idx, h_text in enumerate(err_headers):
        c = tbl_err.rows[0].cells[c_idx]
        set_cell_background(c, "0F172A")
        set_cell_margins(c, 80, 80, 100, 100)
        p = c.paragraphs[0]
        r = p.add_run(h_text)
        r.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(255, 255, 255)

    err_data = [
        ("Server not running on 8000 / Mất kết nối", "Chưa chạy server.py hoặc cổng 8000 bị phần mềm khác chiếm dụng.", "Kiểm tra lại cửa sổ chạy server.py. Nếu trùng cổng, mở dòng cuối server.py đổi thành chay_server(8080)."),
        ("tesseract is not installed / not in PATH", "Chưa cài đặt Tesseract OCR hoặc đường dẫn không chuẩn.", "Cài đặt Tesseract OCR vào C:\\Program Files\\Tesseract-OCR\\tesseract.exe. Hệ thống sẽ tự động nhận diện."),
        ("CUDA out of memory khi nạp TrOCR", "VRAM của GPU NVIDIA không đủ khi chạy nhiều tác vụ nặng.", "Hệ thống tự động fallback về CPU, hoặc có thể chỉ định cờ device='cpu' trong ocr_engines/trocr_engine.py."),
        ("Extension báo lỗi kết nối máy chủ", "Extension chưa được cấp quyền gọi domain hoặc URL cấu hình sai.", "Mở popup Extension, đảm bảo URL máy chủ cấu hình đúng là http://localhost:8000."),
        ("Selenium báo SessionNotCreatedException", "Phiên bản Google Chrome tự động cập nhật mới hơn driver cũ.", "Chạy pip install --upgrade selenium. Selenium 4.x có Selenium Manager tự động tải driver tương thích hoàn toàn.")
    ]
    for r_idx, (e0, e1, e2) in enumerate(err_data):
        row = tbl_err.rows[r_idx+1]
        c0, c1, c2 = row.cells[0], row.cells[1], row.cells[2]
        c0.width = Inches(2.0)
        c1.width = Inches(2.5)
        c2.width = Inches(2.5)
        bg = "FFFFFF" if r_idx % 2 == 0 else "F8FAFC"
        set_cell_background(c0, bg)
        set_cell_background(c1, bg)
        set_cell_background(c2, bg)
        set_cell_margins(c0, 60, 60, 80, 80)
        set_cell_margins(c1, 60, 60, 80, 80)
        set_cell_margins(c2, 60, 60, 80, 80)

        p0 = c0.paragraphs[0]
        r0 = p0.add_run(e0)
        r0.bold = True
        r0.font.size = Pt(9)
        r0.font.color.rgb = RGBColor(220, 38, 38)

        p1 = c1.paragraphs[0]
        r1 = p1.add_run(e1)
        r1.font.size = Pt(9)
        r1.font.color.rgb = RGBColor(71, 85, 105)

        p2 = c2.paragraphs[0]
        r2 = p2.add_run(e2)
        r2.font.size = Pt(9)
        r2.font.color.rgb = RGBColor(30, 41, 59)

    doc.add_heading("3. Khả Năng Nâng Cấp Độc Lập Của Từng Module", level=2)
    doc.add_paragraph(
        "Hệ thống được thiết kế theo nguyên tắc đóng mở (Open/Closed Principle):\n"
        "1. Thêm mô hình OCR mới (như PaddleOCR, docTR): Tạo file mới trong ocr_engines/, kế thừa BaseOCREngine, đăng ký vào ocr_engines/__init__.py. Giao diện web và Extension không cần sửa đổi.\n"
        "2. Tinh chỉnh tiền xử lý ảnh OpenCV: Chỉnh sửa các hàm trong ocr_utils.py độc lập với máy chủ HTTP.\n"
        "3. Mở rộng kịch bản Selenium: Tái sử dụng captcha_solver.py cho website bất kỳ bằng cách thay đổi URL và XPath form đăng nhập."
    )

    # --------------------------------------------------------------------------
    # LƯU FILE
    # --------------------------------------------------------------------------
    output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "TAI_LIEU_PHAN_TICH_DU_AN_CAPTCHA_OCR.docx")
    doc.save(output_path)
    print(f"[OK] Da xuat thanh cong tai lieu Word tai: {output_path}")

if __name__ == "__main__":
    main()
