# HỆ THỐNG NHẬN DIỆN VÀ GIẢI MÃ CAPTCHA BẰNG PYTHON OCR

Dự án tối ưu hóa hệ thống nhận diện CAPTCHA dạng chữ và số bị méo, có nhiễu nền và đường kẻ cản trở bằng **OpenCV** và **Tesseract OCR (Pytesseract)** kết hợp tự động hóa đăng nhập với **Selenium**.

---

## 1. CÔNG NGHỆ SỬ DỤNG
- **Python 3.11**
- **OpenCV (`cv2`)**: Đọc ảnh, chuyển Grayscale, lọc nhiễu Bilateral, nhị phân hóa Otsu, phân tích thành phần liên thông (Connected Components) để xóa khung viền và cắt râu đường kẻ.
- **Tesseract OCR & Pytesseract**: Nhận diện ký tự OCR với cấu hình tối ưu `--psm 7` / `--psm 8` và giới hạn Whitelist ký tự chữ và số.
- **Selenium**: Tự động mở trình duyệt Chrome, điền form, trích xuất ảnh CAPTCHA và đăng nhập.

---

## 2. QUY TRÌNH XỬ LÝ ẢNH (10 BƯỚC)
1. **Bước 1**: Đọc ảnh CAPTCHA (từ file hoặc từ dữ liệu bytes của Selenium).
2. **Bước 2**: Chuyển ảnh sang mức xám (Grayscale).
3. **Bước 3**: Phóng to ảnh (nếu chiều cao < 70px) bằng phép nội suy `cv2.INTER_CUBIC`.
4. **Bước 4**: Khử nhiễu bằng bộ lọc song phương **Bilateral Filter** (giữ nguyên độ sắc nét của nét chữ, không làm mòn thanh ngang chữ `t`).
5. **Bước 5**: Kiểm tra và tăng độ tương phản (CLAHE) khi ảnh bị mờ.
6. **Bước 6**: Nhị phân hóa ảnh bằng thuật toán **Otsu Threshold** tối ưu.
7. **Bước 7**: Xử lý nhiễu nền, loại bỏ khung viền hộp bao quanh và các chấm nhiễu li ti.
8. **Bước 8**: Đảo màu về **chữ đen trên nền trắng** và thêm lề an toàn (**padding 20px**) chuẩn định dạng cho Tesseract.
9. **Bước 9**: Nhận diện ký tự bằng Tesseract OCR với Whitelist và PSM tối ưu.
10. **Bước 10**: Chuẩn hóa chuỗi và kiểm tra kết quả.

---

## 3. CẤU TRÚC THƯ MỤC DỰ ÁN
```text
capchaOP/
│
├── ocr_utils.py             # Module chứa toàn bộ hàm xử lý ảnh & Tesseract OCR
├── giao_dien_kiem_tra.py    # Giao diện trực quan hóa 5 bước xử lý ảnh và kết quả OCR
├── danh_gia_ocr.py          # Script đánh giá độ chính xác, tỷ lệ ký tự và thời gian
├── tao_bo_kiem_thu.py       # Tạo bộ 15 ảnh CAPTCHA mẫu kèm nhãn chuẩn
├── captcha_solver.py        # Bot tự động hóa đăng nhập web giải CAPTCHA (Selenium)
├── requirements.txt         # Danh sách thư viện cần thiết
├── ket_qua_truc_quan.png    # Ảnh tổng hợp hiển thị trực quan 5 bước
│
├── captcha_test/            # Trang web mẫu phục vụ kiểm thử đăng nhập
│   ├── index.html           # Giao diện web đăng nhập có CAPTCHA
│   ├── captcha.png          # Ảnh CAPTCHA mẫu chuẩn của web
│   └── run_server.bat       # File chạy nhanh web server cổng 8000
│
└── test_dataset/            # Bộ dữ liệu 15 ảnh CAPTCHA kiểm thử kèm ground_truth.json
```

---

## 4. HƯỚNG DẪN CÀI ĐẶT VÀ CHẠY CHƯƠNG TRÌNH

### Bước 1: Cài đặt thư viện Python
Mở Terminal hoặc PowerShell tại thư mục dự án và chạy:
```powershell
pip install -r requirements.txt
```

*(Đảm bảo máy tính đã cài Tesseract-OCR, ví dụ tại `E:\Tesseract-OCR\tesseract.exe` hoặc `C:\Program Files\Tesseract-OCR\tesseract.exe`)*.

---

### Bước 2: Chạy kiểm tra trực quan từng bước xử lý ảnh
Chạy lệnh sau để xem ảnh qua từng bước (Ảnh gốc -> Grayscale -> Khử nhiễu -> Threshold -> OCR):
```powershell
# Kiểm tra tự động các ảnh mẫu
python giao_dien_kiem_tra.py

# Hoặc kiểm tra một ảnh cụ thể:
python giao_dien_kiem_tra.py captcha_test/captcha.png
```
Kết quả trực quan 5 bước sẽ được lưu vào file: `ket_qua_truc_quan.png`.

---

### Bước 3: Đánh giá độ chính xác (Benchmark)
Chạy script đánh giá độ chính xác thực tế trên toàn bộ tập kiểm thử:
```powershell
python danh_gia_ocr.py
```
Chương trình sẽ in bảng thống kê chi tiết:
- Tỷ lệ chính xác toàn chuỗi (Whole-String Accuracy)
- Tỷ lệ chính xác từng ký tự (Character Accuracy)
- Thống kê các ký tự hay nhầm lẫn (O/0, I/1, S/5, B/8, Z/2, G/6)
- Thời gian nhận diện trung bình (ms)

---

### Bước 4: Chạy tự động giải CAPTCHA và đăng nhập Web
1. **Khởi động web server mẫu**:
   Mở Terminal 1:
   ```powershell
   cd captcha_test
   python -m http.server 8000
   ```
   *(Trang web kiểm thử sẽ chạy tại `http://localhost:8000`)*.

2. **Chạy bot tự động giải CAPTCHA & Đăng nhập**:
   Mở Terminal 2 tại thư mục gốc:
   ```powershell
   python captcha_solver.py
   ```
   Trình duyệt Chrome sẽ tự động mở lên, điền username/password, giải mã CAPTCHA chính xác và đăng nhập thành công vào Dashboard!
