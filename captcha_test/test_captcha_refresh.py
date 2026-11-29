import urllib.request
import urllib.parse
from http.cookiejar import CookieJar
import json
import time
import subprocess
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

proc = subprocess.Popen([sys.executable, 'captcha_test/server.py'])
time.sleep(1.5)

try:
    cj = CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

    print("==================================================================")
    print("  KIỂM THỬ 10 LẦN CHUYỂN ẢNH CAPTCHA LIÊN TỤC VÀ ĐỒNG BỘ SESSION")
    print("==================================================================")

    # Lần 0: Khởi tạo ban đầu
    res0 = opener.open("http://127.0.0.1:8000/api/captcha")
    info0 = json.loads(opener.open("http://127.0.0.1:8000/api/captcha/info").read())
    print(f"Khởi tạo ban đầu -> File: {info0['id']:12s} | Group: {info0['group_name']} | Code: {res0.headers.get('X-Captcha-Id')}")

    previous_id = info0['id']
    history = [previous_id]

    # 10 lần liên tục
    for i in range(1, 11):
        res = opener.open(f"http://127.0.0.1:8000/api/captcha?group=all&mode=next&t={time.time()}")
        data_len = len(res.read())
        cache_header = res.headers.get('Cache-Control', '')
        captcha_id = res.headers.get('X-Captcha-Id', '')

        # Kiểm tra API Info
        info_res = json.loads(opener.open("http://127.0.0.1:8000/api/captcha/info").read())
        assert info_res['id'] == captcha_id, f"Lỗi đồng bộ: header={captcha_id}, info={info_res['id']}"

        print(f"Lần {i:2d} -> File: {captcha_id:12s} | Size: {data_len:5d} bytes | Cache: {cache_header[:18]}... | Đã đổi: {captcha_id != previous_id}")
        assert captcha_id != previous_id, f"Lỗi: Ảnh lần {i} bị trùng lặp với ảnh ngay trước đó!"
        assert "no-cache" in cache_header and "no-store" in cache_header, "Lỗi: Chưa cấu hình header chống cache"

        previous_id = captcha_id
        history.append(captcha_id)

    print("\n[V] Kiểm thử 10 lần đổi ảnh liên tục thành công 100%! Không bị trùng lặp, không cache.")

    # Kiểm tra chuyển ảnh theo nhóm
    print("\n==================================================================")
    print("  KIỂM THỬ CHUYỂN ẢNH THEO NHÓM ĐỘ KHÓ (GROUP 1, 2, 3)")
    print("==================================================================")
    for grp in [1, 2, 3]:
        res_g = opener.open(f"http://127.0.0.1:8000/api/captcha?group={grp}&mode=next&t={time.time()}")
        info_g = json.loads(opener.open("http://127.0.0.1:8000/api/captcha/info").read())
        print(f"Nhóm {grp} -> File: {info_g['id']:12s} | Group ID: {info_g['group_id']} ({info_g['group_name']})")
        assert info_g['group_id'] == grp, f"Lỗi: Nhóm không khớp (yêu cầu {grp}, nhận {info_g['group_id']})"

    print("\n[V] Kiểm thử chuyển ảnh theo nhóm thành công!")

    # Kiểm tra đồng bộ đáp án và đăng nhập
    print("\n==================================================================")
    print("  KIỂM THỬ ĐỒNG BỘ ĐÁP ÁN VÀ XÁC THỰC ĐĂNG NHẬP")
    print("==================================================================")
    # Tải mẫu 1.png (wmm)
    opener.open(f"http://127.0.0.1:8000/api/captcha?group=all&mode=next&t={time.time()}")
    # Lấy thông tin session
    sess_res = json.loads(opener.open("http://127.0.0.1:8000/api/session").read())
    # Thử đăng nhập sai
    login_fail = json.loads(opener.open(urllib.request.Request(
        "http://127.0.0.1:8000/api/login",
        data=json.dumps({"username": "admin", "password": "123456", "captcha": "WRONG"}).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )).read())
    print(f"Thử CAPTCHA sai: Thành công={login_fail.get('success')}, Lỗi=\"{login_fail.get('error')}\"")
    assert login_fail.get('success') is False

finally:
    proc.terminate()

print("\n=> TẤT CẢ CÁC BÀI TEST CHUYỂN ẢNH VÀ XÁC THỰC HOÀN TẤT THÀNH CÔNG!")
