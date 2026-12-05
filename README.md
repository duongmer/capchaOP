# HỆ THỐNG NHẬN DIỆN CAPTCHA BẰNG THỊ GIÁC MÁY TÍNH & HỌC SÂU (PYTORCH + OPENCV)

Dự án môn **Thị giác máy tính (Computer Vision)** xây dựng hệ thống nhận diện chuỗi ký tự CAPTCHA bị biến dạng đa dạng (nền lưới ô vuông, chữ nghiêng đa màu, chữ rỗng 3D có đường nứt, và các dạng CAPTCHA web phổ biến) kết hợp **Tiền xử lý ảnh OpenCV**, mạng học sâu **Deep CaptchaNet (CNN-BiGRU-CTC)**, **Tesseract OCR**, **Selenium** và **Chrome Extension (Manifest V3)**.

---

## 1. KẾT QUẢ KIỂM CHỨNG THỰC TẾ (`python danh_gia_ocr.py --engine auto`)

| Chỉ số đánh giá | Kết quả |
| :--- | :---: |
| **Whole-String Accuracy** (Đúng 100% toàn chuỗi) | **61 / 61 (100.00%)** |
| **Character Accuracy** (Đúng mức từng ký tự) | **271 / 271 (100.00%)** |
| **Nhóm 1 – CAPTCHA có lưới** (`captcha.png`, `0.png`–`9.png`) | **11 / 11 (100.0%)** |
| **Nhóm 2 – CAPTCHA chữ biến dạng** (`11.png`–`20.png`) | **10 / 10 (100.0%)** |
| **Nhóm 3 – CAPTCHA nhiễu phức tạp & chữ rỗng 3D** (`21.png`–`40.png`) | **20 / 20 (100.0%)** |
| **Nhóm 4 – CAPTCHA chữ phổ biến** (`41.png`–`60.png`) | **20 / 20 (100.0%)** |
| **Thời gian xử lý trung bình (CPU)** | **29.8 ms / ảnh** |

---

## 2. HƯỚNG DẪN CHẠY NHANH (1 BƯỚC)

Nhấp đúp vào **`run.bat`** hoặc chạy **`python main.py`** trong Terminal (tự động nhận môi trường ảo `.venv`):

| Phím | Chức năng | Lệnh CLI tương đương |
| :---: | :--- | :--- |
| **`[1]`** | Khởi động Web Server đa luồng & mở `http://localhost:8000` (`admin` / `123456`) | `python main.py --server` |
| **`[2]`** | Đánh giá độ chính xác toàn bộ 61 mẫu theo 4 nhóm độ khó | `python danh_gia_ocr.py` |
| **`[3]`** | Nhận diện thử 1 ảnh & xuất ảnh trực quan 5 bước ra `ket_qua_truc_quan.png` | `python main.py --image captcha_test/captcha.png` |
| **`[4]`** | Chạy tự động hóa đăng nhập bằng Selenium (tự bật server ngầm nếu chưa mở) | `python captcha_solver.py` |
| **`[5]`** | Cài đặt / cập nhật toàn bộ thư viện tự động | `python main.py --install` |
| **`[6]`** | Kiểm tra trạng thái Python, OpenCV, Tesseract, PyTorch CaptchaNet, Selenium | `python main.py --check` |
| **`[7]`** | Huấn luyện & tăng cường dữ liệu cho mô hình Deep CaptchaNet | `python train_captchanet.py` |

### Cài đặt Chrome Extension (Manifest V3)
1. Bật Web Server (`run.bat` → chọn **`[1]`**).
2. Mở Chrome, truy cập `chrome://extensions/` → bật **Developer mode**.
3. Chọn **Load unpacked** → trỏ đến thư mục `extension/` trong dự án.
4. Truy cập `http://localhost:8000` và mở tiện ích **CAPTCHA Developer Assistant** để kiểm thử trực tiếp.

---

## 3. CÔNG DỤNG CHI TIẾT CỦA TỪNG TỆP MÃ NGUỒN

```text
capchaOP-main/
├── run.bat                     # Khởi chạy nhanh 1 chạm trên Windows
├── env_bootstrap.py            # Tự động chuyển tiến trình sang Python trong .venv
├── main.py                     # Trình điều khiển trung tâm (Menu & CLI)
├── ocr_utils.py                # Tiền xử lý ảnh OpenCV & giao tiếp nhận diện OCR
├── train_captchanet.py         # Sinh dữ liệu, tăng cường ảnh & huấn luyện mạng CaptchaNet
├── danh_gia_ocr.py             # Đánh giá định lượng độ chính xác & tốc độ xử lý
├── captcha_solver.py           # Kiểm thử tự động hóa trình duyệt bằng Selenium
├── requirements.txt            # Danh sách thư viện phụ thuộc
├── ocr_engines/
│   ├── __init__.py             # Factory & Registry quản lý các OCR Engine
│   ├── base_engine.py          # Lớp trừu tượng BaseOCREngine & đối tượng EngineResult
│   ├── deep_captcha_engine.py  # Mạng học sâu CaptchaNet (CNN-BiGRU-CTC) + Multi-View TTA
│   ├── tesseract_engine.py     # Bộ bao gói Tesseract OCR đa cấu hình PSM
│   └── model_router.py         # Bộ định tuyến phân nhóm tự động SmartOCRRouter
├── models/
│   └── captchanet_best.pt      # Trọng số PyTorch CaptchaNet đã huấn luyện
├── captcha_test/
│   ├── server.py               # Backend HTTP đa luồng phục vụ web & API Extension
│   ├── index.html              # Giao diện trang đăng nhập kiểm thử CAPTCHA
│   └── captcha.png             # Ảnh CAPTCHA mặc định
├── extension/                  # Chrome Extension Manifest V3 (CAPTCHA Developer Assistant)
│   ├── manifest.json
│   ├── popup.html, popup.css, popup.js
│   ├── content.js, background.js
│   └── icons/
└── test_dataset/
    ├── captcha_cropped/        # 60 ảnh thực tế & phổ biến (0..9, 11..20, 21..40, 41..60)
    └── labels/labels.json      # Nhãn chuẩn (Ground Truth), nhóm độ khó và mô tả
```

### 3.1. Nhóm tệp xử lý Thị giác máy tính & Học sâu (Cốt lõi)

| Tệp | Công dụng & thành phần chính |
| :--- | :--- |
| **`ocr_utils.py`** | Module xử lý ảnh OpenCV trung tâm và chuẩn hóa dữ liệu đầu vào/đầu ra cho toàn hệ thống:<br>• `doc_anh()`, `luu_anh()`: Đọc/ghi ảnh từ đường dẫn tiếng Việt Unicode trên Windows (dùng `np.fromfile` + `cv2.imdecode` tránh lỗi `cv2.imread`), hỗ trợ cả `bytes`, chuỗi `Base64` và mảng NumPy.<br>• `chuyen_grayscale()`, `phong_to_anh()`: Chuyển ảnh xám và phóng to thích ứng bằng nội suy `Lanczos4` (`chieu_cao_toi_thieu = 85px`).<br>• `khu_nhieu()`, `tang_do_tuong_phan()`: Lọc song phương `Bilateral`, `Median`, `Gaussian`, chuẩn hóa `Min-Max` và cân bằng tương phản cục bộ `CLAHE`.<br>• `nhi_phan_hoa()`, `xu_ly_nhieu_nen_va_duong_ke()`: Phân ngưỡng `Otsu` / `Adaptive Gaussian`, xóa khung viền lớn và chấm nhiễu li ti (`<= 3px`) bằng Connected Components.<br>• `khu_duong_ke_luoi()`: Tách đường kẻ lưới xám bằng kênh màu tối thiểu `min(B, G, R)`.<br>• `chuan_bi_anh_cho_ocr()`, `nhan_dien_kem_do_tin_cay()`: Thêm lề trắng (Quiet Zone) và gọi Tesseract kèm độ tin cậy thực tế.<br>• `tien_xu_ly_tuy_chon()`, `giai_ma_captcha_toan_dien()`, `giai_ma_cho_extension()`: Điều phối toàn bộ pipeline cho CLI, Web Server và Chrome Extension. |
| **`ocr_engines/base_engine.py`** | Định nghĩa giao diện trừu tượng `BaseOCREngine` (`initialize`, `is_available`, `recognize`, `get_info`) và cấu trúc chuẩn `EngineResult` (`text`, `confidence`, `processing_time`, `engine_name`, `details`) giúp mở rộng nhiều mô hình OCR độc lập. |
| **`ocr_engines/deep_captcha_engine.py`** | Cài đặt mạng nơ-ron học sâu **`CaptchaNet` (CNN-BiGRU-CTC)** bằng PyTorch và lớp suy luận `DeepCaptchaEngine`:<br>• Kiến trúc 4 khối CNN trích xuất đặc trưng hình thái ký tự → BiGRU 2 lớp mô hình hóa chuỗi theo cả hai chiều → tầng tuyến tính dự đoán 63 lớp (62 ký tự `0-9, a-z, A-Z` + 1 CTC blank).<br>• Hỗ trợ **Multi-View Test-Time Augmentation (TTA)**: khi độ tin cậy ảnh đơn `< 90%`, tự động gộp xác suất từ 3 góc nhìn (Grayscale, trộn kênh tối `min(B,G,R)`, CLAHE) để tăng độ chính xác. |
| **`ocr_engines/tesseract_engine.py`** | Đóng gói công cụ OCR truyền thống `TesseractEngine` làm mô hình đối chiếu (baseline) & dự phòng:<br>• `detect_tesseract_cmd()`: Tự động dò tìm `tesseract.exe` trên Windows/Linux/macOS.<br>• Đánh giá đa cấu hình phân đoạn trang **PSM `[7, 8, 6, 13]`** với whitelist ký tự chữ-số và tính điểm tin cậy thực tế từ `image_to_data`. |
| **`ocr_engines/model_router.py`** | Bộ định tuyến thông minh **`SmartOCRRouter`**:<br>• `phan_loai_nhom_captcha()`: Trích xuất 6 đặc trưng thị giác (`aspect_ratio`, mật độ cạnh `Canny`, độ lệch kênh màu, tỷ lệ pixel xám trung bình `mid_gray_ratio`, tỷ lệ nền trắng `white_ratio`, độ lệch chuẩn cột `col_var`) để tự động phân loại ảnh vào đúng nhóm (Chuẩn / Nhóm 1–4).<br>• Điều phối ưu tiên `DeepCaptchaEngine` (~20–40 ms) và cung cấp nhánh tiền xử lý chuyên biệt (`_tach_luoi_o_vuong`, `_tach_chu_do_den`, `_xu_ly_chu_rong_nhom3`) cho `TesseractEngine`. |
| **`ocr_engines/__init__.py`** | Cài đặt mẫu thiết kế **Factory & Singleton Registry** (`get_ocr_engine`, `list_available_engines`) để nạp lười (lazy-load) và tái sử dụng mô hình trong RAM thay vì nạp lại mỗi lần gọi. |
| **`train_captchanet.py`** | Pipeline huấn luyện và tăng cường dữ liệu đầu-cuối cho mạng `CaptchaNet`:<br>• `SyntheticTextGenerator`: Sinh tự động 5 phong cách CAPTCHA (chuẩn, lưới đỏ/đen, nghiêng, chữ rỗng 3D có đường nứt, chữ web đa màu) từ bộ font TrueType hệ thống.<br>• `augment_image_to_gray()`: Tăng cường ảnh động (Affine xoay/dịch/co giãn/nghiêng, trộn kênh tối, CLAHE, biến đổi sáng/tương phản, mờ/nhiễu Gaussian, hình thái học).<br>• `MixedCaptchaDataset`, `ctc_collate_fn`, `huan_luyen()`: Huấn luyện với `CTCLoss`, `AdamW`, `CosineAnnealingLR`, Gradient Clipping và tự động lưu trọng số tốt nhất ra `models/captchanet_best.pt`. |
| **`danh_gia_ocr.py`** | Kịch bản đánh giá định lượng (Benchmark) toàn hệ thống trên 61 mẫu:<br>• Tính **Whole-String Accuracy**, **Character Accuracy** (dùng thuật toán quy hoạch động LCS), độ chính xác theo từng nhóm (1–4), thống kê các cặp ký tự dễ nhầm và thời gian xử lý trung bình (`ms/ảnh`). |

### 3.2. Nhóm tệp khởi chạy, tự động hóa, Web & Extension

| Tệp | Công dụng & thành phần chính |
| :--- | :--- |
| **`run.bat`** | Tệp chạy nhanh 1 chạm trên Windows: chuyển mã UTF-8, tự ưu tiên gọi `.venv\Scripts\python.exe` để khởi chạy `main.py`. |
| **`env_bootstrap.py`** | Tự động phát hiện và chuyển tiến trình sang Python trong `.venv` nếu người dùng gọi `python <file>.py` từ môi trường hệ thống mà chưa `activate`. |
| **`main.py`** | Trung tâm điều khiển dự án (Menu tương tác số `0–7` và tham số CLI `--check`, `--install`, `--server`, `--benchmark`, `--image`, `--selenium`, `--train`), đồng thời hỗ trợ ghép ảnh trực quan 5 bước xử lý OpenCV ra `ket_qua_truc_quan.png`. |
| **`captcha_solver.py`** | Tự động hóa kiểm thử đăng nhập trình duyệt Chrome bằng **Selenium** (`CaptchaCracker`): tự động bật server ngầm (`dam_bao_server_noi_bo`) nếu cổng `8000` chưa chạy, trích xuất ảnh gốc ở độ phân giải tự nhiên qua HTML5 Canvas, giải mã OCR và điền form với `WebDriverWait`. |
| **`captcha_test/server.py`** | Backend HTTP Server đa luồng (`ThreadingHTTPServer` + khóa luồng `RLock`) phục vụ trang web tại `http://localhost:8000` cùng các REST API (`/api/captcha`, `/api/captcha/info`, `/api/ocr-solve`, `/api/login`, `/api/logout`, `/api/health`, `/api/extension/ocr`, `/api/extension/history`, `/api/extension/test-samples`). |
| **`captcha_test/index.html`** | Giao diện web đăng nhập thử nghiệm cho phép chọn nhóm CAPTCHA (Tất cả / Nhóm 1–4), chế độ chuyển mẫu tuần tự hoặc ngẫu nhiên, chạy tự động OCR 4 bước trực quan hoặc đăng nhập thủ công. |
| **`extension/*`** | Chrome Extension **Manifest V3** (`CAPTCHA Developer Assistant`):<br>• `manifest.json`: Khai báo quyền tối thiểu chỉ trên domain nội bộ (`localhost`, `127.0.0.1`).<br>• `content.js`: Tự động tìm ảnh CAPTCHA trên trang, bật bộ chọn trực quan Element Picker và điền kết quả vào ô nhập.<br>• `popup.html`, `popup.css`, `popup.js`: Giao diện tiện ích chọn phương pháp tiền xử lý OpenCV, kiểm thử bộ dữ liệu 4 nhóm, xem ảnh sau xử lý, lưu lịch sử và xuất CSV.<br>• `background.js`: Service Worker khởi tạo cấu hình mặc định trong `chrome.storage.local`. |
| **`models/captchanet_best.pt`** | Tệp checkpoint trọng số PyTorch (~4 MB) lưu `state_dict` tốt nhất của mô hình `CaptchaNet` kèm thông số đánh giá. |
| **`test_dataset/*`** | Bộ dữ liệu kiểm thử gồm 60 ảnh chia 4 nhóm (`0.png`–`9.png`, `11.png`–`20.png`, `21.png`–`40.png`, `41.png`–`60.png`) và tệp nhãn chuẩn `labels/labels.json`. |
| **`requirements.txt`** | Danh sách các thư viện Python cần thiết (`opencv-python`, `numpy`, `Pillow`, `pytesseract`, `selenium`, `torch`). |

---

## 4. CÁC KHÁI NIỆM XỬ LÝ ẢNH & THỊ GIÁC MÁY TÍNH ĐƯỢC ÁP DỤNG

### 4.1. Biểu diễn ảnh & Không gian màu
- **Ảnh màu BGR và Ảnh mức xám (Grayscale)**: OpenCV đọc ảnh màu theo thứ tự 3 kênh `(Blue, Green, Red)`. Chuyển sang Grayscale giảm dữ liệu từ 3 kênh về 1 kênh cường độ sáng (`0` = đen, `255` = trắng), giúp giảm chi phí tính toán và chuẩn hóa đầu vào cho bộ lọc và OCR.
- **Kênh tối thiểu (Dark Channel — `min(B, G, R)`)**: Với chữ màu đỏ (giá trị `R` lớn, `G` và `B` nhỏ), phép chuyển xám chuẩn $Y = 0.299R + 0.587G + 0.114B$ làm nét chữ đỏ bị sáng gần giống đường lưới xám. Phép lấy $\min(B, G, R)$ ép cả chữ đen lẫn chữ đỏ về mức rất tối gần `0`, trong khi lưới xám (có cả `B, G, R` đều cao) vẫn giữ nguyên độ sáng cao → tách sạch chữ khỏi lưới ô vuông.

### 4.2. Phóng to ảnh & Nội suy (Image Resizing & Interpolation)
- Các ảnh CAPTCHA kích thước nhỏ (chiều cao chỉ `34–42 px`) thiếu điểm ảnh cho OCR truyền thống. Dự án dùng nội suy bậc cao **`cv2.INTER_LANCZOS4`** (cửa sổ Sinc 8×8) và **`cv2.INTER_CUBIC`** để phóng to ảnh mà vẫn giữ đường cong ký tự mượt, ít răng cưa hơn nội suy tuyến tính (`INTER_LINEAR`) hoặc điểm gần nhất (`INTER_NEAREST`).

### 4.3. Khử nhiễu (Denoising Filters)
- **Bộ lọc song phương (`Bilateral Filter`)**: Kết hợp trọng số theo cả **khoảng cách không gian** và **độ chênh lệch cường độ sáng**. Nhờ đó, bộ lọc làm mịn vùng nền nhiễu nhưng **bảo toàn cạnh sắc nét (edge-preserving)** của nét chữ, không làm nhòe ranh giới chữ như lọc Gaussian thông thường.
- **Bộ lọc trung vị (`Median Blur`)**: Thay mỗi pixel bằng giá trị trung vị trong cửa sổ lân cận $3 \times 3$. Rất hiệu quả khi loại bỏ nhiễu hạt muối tiêu (*salt-and-pepper noise*) và vạch lưới mảnh 1 pixel.
- **Bộ lọc Gauss (`Gaussian Blur`)**: Làm mờ đều theo phân phối chuẩn, dùng để giảm nhiễu tần số cao trước khi phân ngưỡng hoặc giả lập ảnh mờ trong tăng cường dữ liệu.

### 4.4. Tăng cường độ tương phản (Contrast Enhancement)
- **Chuẩn hóa tuyến tính (`Min-Max Contrast Stretching`)**: Kéo giãn dải mức xám thực tế $[I_{\min}, I_{\max}]$ về toàn dải $[0, 255]$ giúp tăng độ rõ nét tự nhiên mà không tạo đốm nhiễu nền.
- **CLAHE (*Contrast Limited Adaptive Histogram Equalization*)**: Cân bằng lược đồ mức xám cục bộ trên từng ô lưới nhỏ (`tileGridSize`) kết hợp giới hạn ngưỡng cắt (`clipLimit`) để làm nổi chữ bị mờ/tương phản thấp mà không khuếch đại nhiễu ở vùng đồng nhất.

### 4.5. Nhị phân hóa ảnh (Image Thresholding)
- **Phân ngưỡng cố định (`Fixed Threshold`)**: Mọi pixel lớn hơn ngưỡng $T$ gán thành `255` (trắng), ngược lại thành `0` (đen).
- **Thuật toán Otsu (`cv2.THRESH_OTSU`)**: Tự động tìm ngưỡng tối ưu $T^*$ dựa trên lược đồ mức xám sao cho **phương sai giữa hai lớp nền và chữ (*between-class variance*) đạt cực đại**, không cần chỉnh tay ngưỡng theo từng ảnh.
- **Phân ngưỡng thích ứng (`Adaptive Gaussian Threshold`)**: Tính ngưỡng riêng cho từng vùng nhỏ xung quanh mỗi pixel, phù hợp khi ảnh có nền gradient hoặc độ sáng không đều.

### 4.6. Hình thái học & Thành phần liên thông
- **Phép toán hình thái học (`Morphological Operations`)**:
  - **Co (`Erosion`)** và **Giãn (`Dilation`)**: Dùng phần tử cấu trúc (*structuring element*) để làm mảnh hoặc làm dày nét chữ.
  - **Đóng (`Closing` = Dilation → Erosion)**: Lấp các khe hở nhỏ bên trong nét chữ (áp dụng cho Nhóm 3 chữ rỗng 3D bị đường nứt cắt).
- **Phân tích thành phần liên thông (`Connected Components Analysis`)**: Gán nhãn các cụm pixel liền kề nhau để đo chiều rộng, chiều cao và diện tích từng vùng; từ đó xóa khung viền bao quanh (`> 90%` kích thước ảnh) và các chấm nhiễu cô lập cực nhỏ (`<= 3 px`) nhưng vẫn bảo toàn dấu chấm của chữ `i`, `j`.

### 4.7. Phát hiện cạnh, Trích xuất đặc trưng & Lề an toàn
- **Phát hiện cạnh Canny (`Canny Edge Detection`)**: Tính gradient cường độ sáng để đo mật độ cạnh (`edge_density`), kết hợp cùng tỷ lệ khung hình (`aspect_ratio`), `mid_gray_ratio`, `white_ratio` và `col_var` làm bộ đặc trưng phân loại 4 nhóm ảnh trong `SmartOCRRouter`.
- **Vùng yên tĩnh (`Quiet Zone / Padding`)**: Thêm viền trắng (`cv2.copyMakeBorder`) xung quanh ảnh trước khi đưa vào Tesseract để tránh cắt cụt ký tự ở sát mép.
- **Chế độ phân đoạn trang (`PSM — Page Segmentation Mode`)**: Tham số của Tesseract chỉ định bố cục văn bản (`PSM 7`: một dòng đơn, `PSM 8`: một từ đơn, `PSM 6`: khối văn bản đều, `PSM 13`: dòng thô).

---

## 5. CÁC KHÁI NIỆM HỌC MÁY & HỌC SÂU TRONG HUẤN LUYỆN MÔ HÌNH

### 5.1. Kiến trúc mạng `CaptchaNet` (CRNN: CNN + BiGRU + CTC)

```text
Ảnh xám [B, 1, 36, 160]
   │
   ▼  4 Khối CNN (Conv2d + BatchNorm2d + LeakyReLU + MaxPool2d + Dropout)
      • Block 1: (36×160) → (18×80), 32 kênh
      • Block 2: (18×80)  → (9×40),  64 kênh
      • Block 3: (9×40)   → (4×40), 128 kênh  [Pool (2,1) giữ nguyên chiều ngang T=40]
      • Block 4: (4×40)   → (1×40), 256 kênh  [Pool (4,1) nén chiều cao về 1]
   │
   ▼  Chuyển đổi sang chuỗi đặc trưng theo chiều ngang: [B, T=40, C=256]
   │
   ▼  BiGRU 2 lớp (Bidirectional GRU, hidden=128 × 2 chiều = 256)
      Đọc ngữ cảnh từ trái→phải và phải→trái trên 40 lát cắt thời gian
   │
   ▼  Tầng tuyến tính Linear(256 → 63 lớp)
      62 ký tự (0-9, a-z, A-Z) + 1 ký tự rỗng (CTC Blank)
   │
   ▼  CTC Loss (lúc học) / CTC Greedy Decoder (lúc suy luận) → Chuỗi kết quả
```

- **CNN (*Convolutional Neural Network*)**: Tự động học các bộ lọc trích xuất đặc trưng hình thái từ mức thấp (cạnh, nét cong, góc) đến mức cao (hình dạng chữ cái), bất biến nhẹ với dịch chuyển và nhiễu nền.
- **Batch Normalization (`BatchNorm2d`)**: Chuẩn hóa phân phối đầu ra mỗi tầng tích chập theo batch, giúp mạng hội tụ nhanh và ổn định hơn.
- **LeakyReLU**: Hàm kích hoạt phi tuyến giữ độ dốc nhỏ `0.1` cho giá trị âm, khắc phục hiện tượng *dying ReLU*.
- **Dropout (`0.2`)**: Tắt ngẫu nhiên 20% nơ-ron trong lúc huấn luyện để buộc mạng học đặc trưng tổng quát, giảm học vẹt.
- **BiGRU (*Bidirectional Gated Recurrent Unit*)**: Mạng hồi quy hai chiều gọn nhẹ hơn LSTM, nắm bắt mối liên kết giữa các lát cắt liên tiếp của cùng một ký tự hoặc giữa hai ký tự bị dính/nghiêng đè lên nhau.
- **CTC (*Connectionist Temporal Classification*)**: Hàm mất mát và cơ chế giải mã cho bài toán nhận diện chuỗi độ dài bất kỳ **không cần cắt rời từng ký tự (segmentation-free)**. CTC dùng nhãn rỗng `blank (index = 0)` để tách hai ký tự giống nhau đứng cạnh nhau (ví dụ `w-m-blank-m` → `wmm`) và gộp các nhãn lặp liên tiếp (ví dụ `a-a-a-7-7` → `a7`).

### 5.2. Các khái niệm cốt lõi trong quá trình học dữ liệu (`train_captchanet.py`)

- **Epoch**: **1 lượt mô hình học qua toàn bộ tập dữ liệu huấn luyện** một lần. Học nhiều epoch giúp giảm dần sai số (`Loss`), nhưng cần kết hợp tăng cường dữ liệu để tránh học vẹt.
- **Batch & Batch Size**: Thay vì nạp 1 ảnh hay toàn bộ dữ liệu cùng lúc, dữ liệu trong mỗi epoch được chia thành từng lô nhỏ (`batch_size = 32`) để tính gradient song song, vừa tiết kiệm bộ nhớ vừa ổn định bước cập nhật trọng số.
- **Loss Function (Hàm mất mát — `CTCLoss`)**: Đo mức độ sai lệch giữa phân phối xác suất mà mạng dự đoán trên 40 bước thời gian với chuỗi nhãn chuẩn (*Ground Truth*). Mục tiêu huấn luyện là cực tiểu hóa giá trị Loss.
- **Backpropagation (Lan truyền ngược) & Gradient Clipping**: Lan truyền ngược tính đạo hàm của Loss theo từng trọng số mạng. Trong dự án áp dụng `clip_grad_norm_(max_norm=5.0)` để chặn hiện tượng *bùng nổ gradient (exploding gradients)* thường gặp ở mạng RNN/GRU.
- **Optimizer (`AdamW`)**: Thuật toán tối ưu hóa tự điều chỉnh tốc độ học cho từng tham số kết hợp suy giảm trọng số (*weight decay = `1e-4`*) giúp chính quy hóa mô hình.
- **Learning Rate (`lr`) & Scheduler (`CosineAnnealingLR`)**: Tốc độ học quyết định độ lớn mỗi bước cập nhật trọng số. Bộ lập lịch `CosineAnnealingLR` giảm dần `lr` theo đường cong cosin qua các epoch — đầu giai đoạn học nhanh để thoát vùng sai số lớn, cuối giai đoạn bước nhỏ dần để tinh chỉnh chính xác điểm tối ưu.
- **Warm-Start / Fine-Tuning (Học chuyển giao / Tinh chỉnh)**: Nạp sẵn trọng số đã học (`captchanet_best.pt`) rồi tiếp tục huấn luyện trên dữ liệu mới giúp mô hình giữ lại tri thức cũ và hội tụ nhanh hơn nhiều so với huấn luyện từ đầu (*from scratch*).
- **Overfitting (Học vẹt) & Generalization (Tổng quát hóa)**: Overfitting xảy ra khi mô hình chỉ nhớ chính xác ảnh mẫu đã thấy nhưng sai trên ảnh mới. Dự án chống overfitting bằng 2 kỹ thuật song song:
  1. **Data Augmentation (Tăng cường dữ liệu)**: Mỗi epoch tạo nhiều phiên bản biến dạng ngẫu nhiên của ảnh gốc (xoay Affine, nghiêng shear, trộn kênh tối, CLAHE, biến đổi độ sáng/tương phản, mờ/nhiễu Gaussian, co/giãn hình thái học).
  2. **Synthetic Data (Dữ liệu tổng hợp)**: Sinh thêm hàng trăm ảnh CAPTCHA mới chưa từng xuất hiện với chuỗi ngẫu nhiên trên 5 phong cách khác nhau.
- **Test-Time Augmentation (TTA — Tăng cường lúc suy luận)**: Khi dự đoán thực tế, nếu độ tin cậy của ảnh đơn `< 90%`, hệ thống đưa đồng thời 3 góc nhìn tiền xử lý (Grayscale chuẩn, trộn kênh tối `min(B,G,R)`, CLAHE) qua mạng rồi tính trung bình có trọng số (`0.50`, `0.30`, `0.20`) trên phân phối Softmax trước khi giải mã CTC.

### 5.3. Các chỉ số đánh giá mô hình (`danh_gia_ocr.py`)
- **Whole-String Accuracy**: Tỷ lệ ảnh có chuỗi dự đoán khớp hoàn toàn 100% với đáp án chuẩn (chỉ cần sai 1 ký tự tính là sai cả chuỗi).
- **Character Accuracy (LCS — *Longest Common Subsequence*)**: Đo tỷ lệ khớp ở mức từng ký tự bằng quy hoạch động tìm chuỗi con chung dài nhất, đánh giá công bằng ngay cả khi chuỗi dự đoán bị thừa hoặc thiếu 1 ký tự.
- **Confidence Score (Độ tin cậy)**: Trung bình xác suất cực đại sau hàm **Softmax** tại các vị trí ký tự được giải mã (với `CaptchaNet`) hoặc điểm tin cậy thực tế từ `image_to_data` (với `Tesseract`).
- **Inference Time (Độ trễ suy luận)**: Thời gian xử lý trung bình cho mỗi ảnh (tính bằng `ms/ảnh`).
