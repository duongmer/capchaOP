# HỆ THỐNG NHẬN DIỆN VÀ GIẢI MÃ CAPTCHA BẰNG PYTHON OCR & CHROME EXTENSION

Dự án tối ưu hóa hệ thống nhận diện CAPTCHA dạng chữ và số bị méo, có nhiễu nền và đường kẻ cản trở bằng **OpenCV** và **Tesseract OCR (Pytesseract)** kết hợp tự động hóa đăng nhập với **Selenium**, kèm theo **Chrome Extension riêng (CAPTCHA Developer Assistant - Manifest V3)** dành cho nhà phát triển kiểm thử và đánh giá mô hình.

---

## 1. CÔNG NGHỆ SỬ DỤNG
- **Python 3.11 / 3.12**
- **OpenCV (`cv2`)**: Đọc ảnh, chuyển Grayscale, lọc nhiễu Bilateral, nhị phân hóa Otsu & Adaptive, phân tích thành phần liên thông (Connected Components) để xóa khung viền, phép mở hình thái học (Morphological Open) cắt râu đường kẻ và cân bằng tương phản CLAHE.
- **Tesseract OCR & Pytesseract**: Nhận diện ký tự OCR với cấu hình tối ưu `--psm 7` / `--psm 8`, trích xuất độ tin cậy (Confidence Score) và giới hạn Whitelist ký tự chữ và số.
- **Selenium**: Tự động mở trình duyệt Chrome, điền form, trích xuất ảnh CAPTCHA và đăng nhập.
- **Chrome Extension Manifest V3**: JavaScript thuần, HTML5, CSS3 hiện đại, tuân thủ nguyên tắc bảo mật (không thu thập, lưu trữ hay gửi token/cookie/mật khẩu).

---

## 2. QUY TRÌNH XỬ LÝ ẢNH (10 BƯỚC NỀN TẢNG)
1. **Bước 1**: Đọc ảnh CAPTCHA (từ file, dữ liệu bytes của Selenium, Base64 Data URL hoặc mảng NumPy).
2. **Bước 2**: Chuyển ảnh sang mức xám (Grayscale).
3. **Bước 3**: Phóng to ảnh (nếu chiều cao < 70px) bằng phép nội suy `cv2.INTER_CUBIC`.
4. **Bước 4**: Khử nhiễu bằng bộ lọc song phương **Bilateral Filter** (giữ nguyên độ sắc nét của nét chữ, không làm mòn thanh ngang chữ `t`).
5. **Bước 5**: Kiểm tra và tăng độ tương phản (CLAHE) khi ảnh bị mờ.
6. **Bước 6**: Nhị phân hóa ảnh bằng thuật toán **Otsu Threshold** tối ưu.
7. **Bước 7**: Xử lý nhiễu nền, loại bỏ khung viền hộp bao quanh và các chấm nhiễu li ti.
8. **Bước 8**: Đảo màu về **chữ đen trên nền trắng** và thêm lề an toàn (**padding 20px**) chuẩn định dạng cho Tesseract.
9. **Bước 9**: Nhận diện ký tự bằng Tesseract OCR với Whitelist, PSM tối ưu và trích xuất độ tin cậy trung bình.
10. **Bước 10**: Chuẩn hóa chuỗi, kiểm tra và xác thực kết quả.

---

## 3. CẤU TRÚC THƯ MỤC DỰ ÁN
```text
capchaOP/
│
├── ocr_utils.py             # Module cốt lõi: xử lý ảnh OpenCV, Tesseract OCR, các hàm tiền xử lý & độ tin cậy
├── giao_dien_kiem_tra.py    # Giao diện trực quan hóa 5 bước xử lý ảnh và kết quả OCR
├── danh_gia_ocr.py          # Script đánh giá độ chính xác, tỷ lệ ký tự và thời gian trên tập test
├── tao_bo_kiem_thu.py       # Tạo bộ ảnh CAPTCHA mẫu kèm phân cấp 5 Level khó và nhãn chuẩn Ground Truth
├── captcha_solver.py        # Bot tự động hóa đăng nhập web giải CAPTCHA (Selenium)
├── requirements.txt         # Danh sách thư viện cần thiết
├── ket_qua_truc_quan.png    # Ảnh tổng hợp hiển thị trực quan 5 bước
│
├── captcha_test/            # Hệ thống website nội bộ phục vụ kiểm thử đăng nhập
│   ├── index.html           # [GIỮ NGUYÊN] Giao diện web đăng nhập chuẩn có CAPTCHA
│   ├── captcha.png          # Ảnh CAPTCHA mẫu chuẩn của web
│   ├── server.py            # Backend HTTP Server phục vụ website, API đăng nhập và API Chrome Extension
│   ├── run_server.bat       # Script khởi động nhanh server cổng 8000
│   └── test_integration.py  # Script kiểm thử tích hợp tự động các API và Selenium
│
├── test_dataset/            # Bộ dữ liệu CAPTCHA tổng hợp kiểm thử kèm ground_truth.json
│   ├── ground_truth.json    # Nhãn chuẩn và siêu dữ liệu phân loại độ khó Level 1 đến Level 5
│   ├── sample_01.png .. sample_15.png
│   ├── level1_01.png, level1_02.png  # Level 1: Chữ rõ, ít nhiễu
│   ├── level2_01.png, level2_02.png  # Level 2: Chữ bị nghiêng, nhiễu nhẹ
│   ├── level3_01.png, level3_02.png  # Level 3: Chữ chồng lấn, đường nhiễu
│   ├── level4_01.png, level4_02.png  # Level 4: Nhiều màu, nền phức tạp
│   └── level5_01.png, level5_02.png  # Level 5: Chữ biến dạng, tương phản thấp
│
└── extension/               # [MỚI] Chrome Extension: CAPTCHA Developer Assistant (Manifest V3)
    ├── manifest.json        # Tệp cấu hình Manifest V3
    ├── popup.html           # Giao diện popup tiện ích gồm đầy đủ 10 khu vực chức năng
    ├── popup.css            # Phong cách giao diện hiện đại, chuyên nghiệp, responsive
    ├── popup.js             # Logic xử lý giao diện, kết nối API backend, quản lý lịch sử & xuất CSV
    ├── content.js           # Content Script tự động nhận diện phần tử ảnh & bộ chọn Element Picker
    ├── background.js        # Background Service Worker quản lý vòng đời và cấu hình mặc định
    └── icons/               # Bộ biểu tượng 16x16, 32x32, 48x48, 128x128
```

---

## 4. CHI TIẾT CÁC TỆP MỚI VÀ ĐƯỢC CHỈNH SỬA

| Tên Tệp | Trạng Thái | Lý Do & Nội Dung Chỉnh Sửa |
| :--- | :--- | :--- |
| `captcha_test/index.html` | **Giữ nguyên 100%** | Bảo toàn hoàn toàn giao diện đăng nhập cũ, màu sắc, font chữ, layout và các tính năng JavaScript. |
| `ocr_utils.py` | **Bổ sung không phá vỡ** | Giữ nguyên 10 hàm gốc; bổ sung `nhan_dien_kem_do_tin_cay()` (lấy confidence score), `tien_xu_ly_tuy_chon()` (cho phép test so sánh Grayscale, Threshold, Adaptive, Denoise, Morphology, CLAHE) và `giai_ma_cho_extension()`. |
| `captcha_test/server.py` | **Bổ sung API** | Giữ nguyên các endpoint cũ (`/api/captcha`, `/api/login`, `/api/ocr-solve`, `/api/logout`); bổ sung CORS và các endpoint chuyên biệt cho extension: `GET /api/health`, `POST /api/extension/ocr`, `GET/DELETE /api/extension/history`, `GET /api/extension/test-samples`. |
| `tao_bo_kiem_thu.py` | **Nâng cấp** | Bổ sung hàm tạo CAPTCHA theo 5 cấp độ khó chuẩn (`tao_captcha_theo_cap_do()`), tạo các mẫu Level 1 đến Level 5 và cập nhật trường metadata `level`, `difficulty` vào `ground_truth.json`. |
| `extension/*` | **Tạo mới hoàn toàn** | Bộ Chrome Extension độc lập Manifest V3 dành riêng cho nhà phát triển để kiểm thử OCR. |

---

## 5. HƯỚNG DẪN CÀI ĐẶT VÀ SỬ DỤNG CHROME EXTENSION

### Bước 1: Cài đặt thư viện Python
Mở Terminal hoặc PowerShell tại thư mục dự án và cài đặt:
```powershell
pip install -r requirements.txt
```
*(Đảm bảo máy tính đã cài Tesseract-OCR, ví dụ tại `C:\Program Files\Tesseract-OCR\tesseract.exe` hoặc `E:\Tesseract-OCR\tesseract.exe`)*.

---

### Bước 2: Khởi động Backend Server
Mở Terminal tại thư mục `captcha_test` và khởi động máy chủ:
```powershell
cd captcha_test
python server.py
```
Hoặc nhấp đúp chạy tệp `captcha_test/run_server.bat`.  
Máy chủ sẽ chạy tại địa chỉ: `http://localhost:8000`.

---

### Bước 3: Cài đặt Extension vào trình duyệt Google Chrome
1. Mở trình duyệt Google Chrome.
2. Trên thanh địa chỉ, truy cập: `chrome://extensions/`
3. Ở góc trên cùng bên phải, bật công tắc **Developer mode** (Chế độ dành cho nhà phát triển).
4. Nhấn vào nút **Load unpacked** (Tải tiện ích đã giải nén) ở góc trên bên trái.
5. Duyệt đến và chọn thư mục: `E:\capchaOP\extension`
6. Tiện ích **CAPTCHA Developer Assistant** sẽ xuất hiện trên danh sách tiện ích của Chrome. Bạn có thể ghim (Pin) tiện ích lên thanh công cụ để tiện sử dụng.

---

### Bước 4: Kiểm thử trên Website Nội Bộ
1. Trên trình duyệt Chrome, mở website nội bộ: `http://localhost:8000`
2. Nhấp vào biểu tượng tiện ích **CAPTCHA Developer Assistant** trên thanh công cụ:
   - **Khu vực 1 & 2**: Tiện ích tự động kiểm tra trạng thái Backend (`🟢 Đã kết nối`) và xác nhận domain `localhost:8000` (`Hợp lệ`).
   - **Khu vực 3 (Chọn ảnh CAPTCHA)**:
     - Nhấp **"⚡ Tự động tìm"**: Tiện ích tự động định vị phần tử `#captcha` trên trang web và nạp vào khung xem trước.
     - Hoặc nhấp **"🎯 Chọn ảnh trên trang"**: Rê chuột lên ảnh CAPTCHA trên trang web (sẽ có viền nét đứt xanh nổi bật) và nhấp chuột để chọn.
   - **Khu vực 4 (Xem trước)**: Hiển thị kích thước ảnh pixel, nguồn ảnh, và có nút **"💾 Tải ảnh"** để lưu ảnh về máy tính.
   - **Khu vực tiền xử lý**: Lựa chọn phương pháp muốn thử nghiệm:
     - *Toàn diện (Bilateral + Otsu + Morphology)* [Khuyên dùng]
     - *Grayscale* (Ảnh mức xám)
     - *Fixed Threshold* (Ngưỡng cố định 180)
     - *Adaptive Threshold* (Ngưỡng thích ứng Gaussian)
     - *Denoising* (Bộ lọc song phương Bilateral Filter)
     - *Morphological Processing* (Phép mở hình thái học)
     - *Image Enhancement* (Tăng tương phản cục bộ CLAHE)
   - **Khu vực 5 (Run OCR)**: Nhấn nút **"🚀 Chạy OCR (Nhận Diện)"**.
   - **Khu vực 6 & 7 (Kết quả)**:
     - Hiển thị chuỗi ký tự nhận diện to rõ.
     - Có nút **"📋 Copy"** để chép vào bộ nhớ đệm.
     - Có nút **"✍️ Điền vào web"** để tự động điền mã nhận diện vào ô `#captchaInput` của trang web!
     - Hiển thị thời gian thực hiện (ms), độ tin cậy (Confidence %) và ảnh đã qua xử lý trước khi đưa vào Tesseract.

---

### Bước 5: Kiểm thử Bộ Dữ Liệu Tổng Hợp 5 Mức Độ Khó (Level 1 - 5)
Trong giao diện popup, chuyển sang tab **"🧪 Bộ Dữ Liệu Test (L1-L5)"**:
- **Level 1**: Chữ rõ nét, độ tương phản cao, nền trắng sạch, ít nhiễu (Ví dụ: `level1_01.png` - A7K29).
- **Level 2**: Chữ xoay nghiêng ngẫu nhiên (-12° đến +12°), 2-3 đường kẻ mảnh mờ (Ví dụ: `level2_01.png` - X7R3N).
- **Level 3**: Chữ chồng lấn sát mép, 5-8 đường kẻ nhiễu và hạt muối tiêu (Ví dụ: `level3_01.png` - 8B6G2Z).
- **Level 4**: Nhiều màu sắc, nền gradient đa sắc phức tạp (Ví dụ: `level4_01.png` - m2k8w).
- **Level 5**: Biến dạng méo sóng, chữ xám trên nền xám nhạt (tương phản thấp) mô phỏng CAPTCHA bảo vệ mạnh (Ví dụ: `level5_01.png` - F5P9Y).

Khi chọn mẫu kiểm thử:
- Hệ thống hiển thị sẵn **Đáp án chuẩn (Ground Truth)**.
- Khi nhấn **Run OCR**, tiện ích tự động đối soát:
  - Nếu kết quả khớp đáp án: hiển thị huy hiệu `[CHÍNH XÁC]`.
  - Nếu sai lệch: hiển thị `[SAI LỆCH]`.

---

### Bước 6: Lịch Sử Kiểm Thử & Xuất Báo Cáo CSV
- Mọi lượt chạy OCR đều được ghi nhận tự động vào bảng **Lịch sử kiểm thử** kèm ảnh thu nhỏ, kết quả OCR, đáp án chuẩn, độ tin cậy, thời gian xử lý và trạng thái đúng/sai.
- Nhấn nút **"📥 Xuất CSV"** để tải về tệp bảng tính CSV (`captcha_test_results_YYYY-MM-DD.csv`) phục vụ phân tích, báo cáo độ chính xác.
- Nhấn nút **"🗑️ Xóa"** để làm sạch lịch sử khi muốn bắt đầu lượt kiểm thử mới.

---

## 6. KIỂM THỬ ĐỘ CHÍNH XÁC TOÀN HỆ THỐNG (BENCHMARK)
Bạn có thể đánh giá độ chính xác tổng quan trên toàn bộ 25 mẫu kiểm thử bằng lệnh console:
```powershell
python danh_gia_ocr.py
```
Chương trình sẽ tự động tính toán:
1. **Whole-String Accuracy**: Tỷ lệ ảnh nhận diện chính xác 100% toàn chuỗi.
2. **Character Accuracy**: Tỷ lệ chính xác từng ký tự riêng biệt.
3. **Thống kê nhầm lẫn**: Phân tích tần suất nhầm lẫn giữa các cặp ký tự dễ nhầm (`O/0`, `I/1`, `S/5`, `B/8`, `Z/2`, `G/6`).
4. **Thời gian xử lý trung bình** (ms/ảnh).

---

## 7. KIỂM TRA TỰ ĐỘNG HÓA VÀ INTEGRATION TEST
Chạy tệp kiểm thử tự động toàn diện tích hợp cả API và Selenium:
```powershell
python captcha_test/test_integration.py
```
Bài kiểm thử xác nhận 100% các API cốt lõi hoạt động hoàn hảo và Selenium tự động mở trình duyệt đăng nhập thành công.
