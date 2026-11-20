/**
 * content.js - Content Script cho CAPTCHA Developer Assistant
 * Nhiệm vụ:
 * 1. Tự động tìm kiếm ảnh CAPTCHA trên trang web nội bộ được cấp phép.
 * 2. Cung cấp bộ chọn trực quan (Element Picker) để nhà phát triển nhấp chọn ảnh bất kỳ trên trang.
 * 3. Hỗ trợ tự động điền mã nhận diện vào ô input CAPTCHA khi nhà phát triển yêu cầu.
 * 4. Tuyệt đối không can thiệp vào cookie, token hay thông tin xác thực.
 */

(() => {
  // Biến quản lý trạng thái picker
  let isPickerActive = false;
  let hoveredElement = null;
  let overlayTooltip = null;

  /**
   * Trích xuất dữ liệu ảnh dưới dạng Base64 Data URL thông qua HTML5 Canvas
   * Ưu tiên sử dụng kích thước gốc (naturalWidth, naturalHeight) để giữ nguyên độ phân giải.
   */
  function trichXuatAnhBase64(imgElement) {
    try {
      if (!imgElement) return null;

      // Nếu ảnh đã là Data URL
      if (imgElement.src && imgElement.src.startsWith("data:image/")) {
        return imgElement.src;
      }

      // Vẽ lên Canvas để lấy dữ liệu pixel chuẩn
      const canvas = document.createElement("canvas");
      canvas.width = imgElement.naturalWidth || imgElement.width || 260;
      canvas.height = imgElement.naturalHeight || imgElement.height || 90;

      const ctx = canvas.getContext("2d");
      ctx.drawImage(imgElement, 0, 0, canvas.width, canvas.height);
      return canvas.toDataURL("image/png");
    } catch (e) {
      console.warn("[CAPTCHA Assistant] Không thể render canvas:", e);
      return imgElement.src || null;
    }
  }

  /**
   * Tự động dò tìm phần tử ảnh CAPTCHA phổ biến trên website
   */
  function timAnhCaptchaTuDong() {
    // 1. Dò theo ID chuẩn của hệ thống thử nghiệm
    let el = document.getElementById("captcha");
    if (el && el.tagName.toLowerCase() === "img") {
      return {
        element: el,
        base64: trichXuatAnhBase64(el),
        src: el.src,
        selector: "#captcha"
      };
    }

    // 2. Dò theo các selector ảnh CAPTCHA thường gặp
    const selectors = [
      "img[src*='captcha']",
      "img[id*='captcha']",
      "img[class*='captcha']",
      ".captcha-img-box img",
      ".captcha-row img"
    ];

    for (const sel of selectors) {
      el = document.querySelector(sel);
      if (el && el.tagName.toLowerCase() === "img") {
        return {
          element: el,
          base64: trichXuatAnhBase64(el),
          src: el.src,
          selector: sel
        };
      }
    }

    // 3. Nếu không tìm thấy bằng selector, lấy ảnh đầu tiên trong form đăng nhập
    const formImgs = document.querySelectorAll("form img, .card img");
    if (formImgs.length > 0) {
      const firstImg = formImgs[0];
      return {
        element: firstImg,
        base64: trichXuatAnhBase64(firstImg),
        src: firstImg.src,
        selector: "form img (dự phòng)"
      };
    }

    return null;
  }

  /**
   * Tạo tooltip hướng dẫn khi bật chế độ chọn ảnh
   */
  function taoTooltipHuongDan() {
    if (overlayTooltip) return overlayTooltip;
    const tip = document.createElement("div");
    tip.id = "captcha-picker-tooltip";
    tip.style.position = "fixed";
    tip.style.top = "16px";
    tip.style.left = "50%";
    tip.style.transform = "translateX(-50%)";
    tip.style.backgroundColor = "#1e293b";
    tip.style.color = "#38bdf8";
    tip.style.padding = "10px 20px";
    tip.style.borderRadius = "8px";
    tip.style.fontFamily = "system-ui, -apple-system, sans-serif";
    tip.style.fontSize = "14px";
    tip.style.fontWeight = "600";
    tip.style.boxShadow = "0 8px 24px rgba(0,0,0,0.3)";
    tip.style.zIndex = "9999999";
    tip.style.border = "1.5px solid #38bdf8";
    tip.style.pointerEvents = "none";
    tip.innerHTML = "🎯 <strong>Chế độ Chọn Ảnh CAPTCHA:</strong> Rê chuột và nhấp vào ảnh cần kiểm thử (Nhấn ESC để hủy)";
    document.body.appendChild(tip);
    overlayTooltip = tip;
    return tip;
  }

  function xoaTooltipHuongDan() {
    if (overlayTooltip) {
      overlayTooltip.remove();
      overlayTooltip = null;
    }
  }

  /**
   * Bật chế độ Element Picker
   */
  function batCheDoPicker(sendResponse) {
    if (isPickerActive) return;
    isPickerActive = true;
    taoTooltipHuongDan();

    function onMouseOver(e) {
      const target = e.target;
      if (target && target.tagName && target.tagName.toLowerCase() === "img") {
        if (hoveredElement && hoveredElement !== target) {
          hoveredElement.style.outline = "";
          hoveredElement.style.cursor = "";
        }
        hoveredElement = target;
        hoveredElement.style.outline = "3px dashed #0284c7";
        hoveredElement.style.cursor = "crosshair";
      }
    }

    function onMouseOut(e) {
      if (hoveredElement) {
        hoveredElement.style.outline = "";
        hoveredElement.style.cursor = "";
        hoveredElement = null;
      }
    }

    function onClick(e) {
      const target = e.target;
      if (target && target.tagName && target.tagName.toLowerCase() === "img") {
        e.preventDefault();
        e.stopPropagation();

        const base64Data = trichXuatAnhBase64(target);
        tatCheDoPicker();

        // Gửi thông báo đến popup
        chrome.runtime.sendMessage({
          type: "CAPTCHA_PICKED",
          data: {
            success: true,
            base64: base64Data,
            src: target.src,
            width: target.naturalWidth || target.width,
            height: target.naturalHeight || target.height
          }
        });

        if (sendResponse) {
          sendResponse({
            success: true,
            base64: base64Data
          });
        }
      }
    }

    function onKeyDown(e) {
      if (e.key === "Escape") {
        tatCheDoPicker();
        if (sendResponse) {
          sendResponse({ success: false, cancelled: true });
        }
      }
    }

    function tatCheDoPicker() {
      isPickerActive = false;
      xoaTooltipHuongDan();
      if (hoveredElement) {
        hoveredElement.style.outline = "";
        hoveredElement.style.cursor = "";
        hoveredElement = null;
      }
      document.removeEventListener("mouseover", onMouseOver, true);
      document.removeEventListener("mouseout", onMouseOut, true);
      document.removeEventListener("click", onClick, true);
      document.removeEventListener("keydown", onKeyDown, true);
    }

    document.addEventListener("mouseover", onMouseOver, true);
    document.addEventListener("mouseout", onMouseOut, true);
    document.addEventListener("click", onClick, true);
    document.addEventListener("keydown", onKeyDown, true);
  }

  /**
   * Tự động điền mã OCR vào ô nhập trên trang web
   */
  function dienMaVaoInput(text) {
    if (!text) return false;

    // Tìm input CAPTCHA
    let input = document.getElementById("captchaInput");
    if (!input) {
      input = document.querySelector("input[name*='captcha' i], input[placeholder*='CAPTCHA' i]");
    }

    if (input) {
      input.value = text;
      // Phát sự kiện input và change để trang web nhận giá trị
      input.dispatchEvent(new Event("input", { bubbles: true }));
      input.dispatchEvent(new Event("change", { bubbles: true }));

      // Hiệu ứng nhấp nháy xanh báo hiệu điền thành công
      const origBorder = input.style.borderColor;
      input.style.borderColor = "#10b981";
      input.style.boxShadow = "0 0 0 3px rgba(16, 185, 129, 0.3)";
      setTimeout(() => {
        input.style.borderColor = origBorder;
        input.style.boxShadow = "";
      }, 1000);

      return true;
    }
    return false;
  }

  // Lắng nghe yêu cầu từ Popup
  chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    // 1. Kiểm tra trạng thái trang web
    if (request.action === "GET_PAGE_INFO") {
      const captchaInfo = timAnhCaptchaTuDong();
      sendResponse({
        success: true,
        url: window.location.href,
        host: window.location.host,
        title: document.title,
        hasCaptcha: Boolean(captchaInfo),
        captchaData: captchaInfo ? {
          base64: captchaInfo.base64,
          src: captchaInfo.src,
          selector: captchaInfo.selector
        } : null
      });
      return true;
    }

    // 2. Kích hoạt bộ chọn ảnh (Element Picker)
    if (request.action === "START_PICKER") {
      batCheDoPicker(sendResponse);
      return true; // Giữ kênh kết nối async
    }

    // 3. Tự động lấy ảnh CAPTCHA
    if (request.action === "AUTO_DETECT_CAPTCHA") {
      const captchaInfo = timAnhCaptchaTuDong();
      if (captchaInfo) {
        sendResponse({
          success: true,
          base64: captchaInfo.base64,
          src: captchaInfo.src,
          selector: captchaInfo.selector
        });
      } else {
        sendResponse({
          success: false,
          error: "Không tìm thấy phần tử ảnh CAPTCHA phù hợp trên trang web."
        });
      }
      return true;
    }

    // 4. Điền kết quả vào ô nhập
    if (request.action === "FILL_INPUT") {
      const ok = dienMaVaoInput(request.text);
      sendResponse({ success: ok });
      return true;
    }

    return false;
  });
})();
