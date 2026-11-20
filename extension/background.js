/**
 * background.js - Background Service Worker cho CAPTCHA Developer Assistant
 * Manifest V3 tuân thủ nguyên tắc bảo mật:
 * - Không lưu trữ hoặc gửi token, cookie, session ra ngoài.
 * - Chỉ hoạt động với domain nội bộ được cấp phép.
 */

// Thiết lập cấu hình mặc định khi cài đặt extension
chrome.runtime.onInstalled.addListener(() => {
  chrome.storage.local.get(["backendUrl", "allowedDomains"], (res) => {
    const defaults = {};
    if (!res.backendUrl) {
      defaults.backendUrl = "http://localhost:8000";
    }
    if (!res.allowedDomains) {
      defaults.allowedDomains = ["localhost", "127.0.0.1"];
    }
    if (Object.keys(defaults).length > 0) {
      chrome.storage.local.set(defaults);
    }
  });
  console.log("[CAPTCHA Assistant] Background service worker đã khởi động thành công.");
});

// Lắng nghe và điều phối thông điệp (nếu cần giữa content script và popup)
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.type === "PING") {
    sendResponse({ status: "PONG" });
    return true;
  }
  return false;
});
