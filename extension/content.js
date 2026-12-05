(() => {
  let isPickerActive = false;
  let hoveredElement = null;
  let overlayTooltip = null;

  function trichXuatAnhBase64(imgElement) {
    try {
      if (!imgElement) return null;

      if (imgElement.src && imgElement.src.startsWith("data:image/")) {
        return imgElement.src;
      }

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

  function timAnhCaptchaTuDong() {
    let el = document.getElementById("captcha");
    if (el && el.tagName.toLowerCase() === "img") {
      return {
        element: el,
        base64: trichXuatAnhBase64(el),
        src: el.src,
        selector: "#captcha"
      };
    }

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

  function dienMaVaoInput(text) {
    if (!text) return false;

    let input = document.getElementById("captchaInput");
    if (!input) {
      input = document.querySelector("input[name*='captcha' i], input[placeholder*='CAPTCHA' i]");
    }

    if (input) {
      input.value = text;
      input.dispatchEvent(new Event("input", { bubbles: true }));
      input.dispatchEvent(new Event("change", { bubbles: true }));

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

  chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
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

    if (request.action === "START_PICKER") {
      batCheDoPicker(sendResponse);
      return true;
    }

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

    if (request.action === "FILL_INPUT") {
      const ok = dienMaVaoInput(request.text);
      sendResponse({ success: ok });
      return true;
    }

    return false;
  });
})();
