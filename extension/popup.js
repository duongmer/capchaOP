document.addEventListener("DOMContentLoaded", () => {
  let currentImageBase64 = null;
  let currentGroundTruth = "";
  let backendBaseUrl = "http://localhost:8000";
  let testSamples = [];
  let testHistory = [];

  const connBadge = document.getElementById("connBadge");
  const connStatusText = document.getElementById("connStatusText");
  const currentDomainEl = document.getElementById("currentDomain");
  const domainAuthStatusEl = document.getElementById("domainAuthStatus");

  const tabLiveSite = document.getElementById("tabLiveSite");
  const tabSynthetic = document.getElementById("tabSynthetic");
  const panelLiveSite = document.getElementById("panelLiveSite");
  const panelSynthetic = document.getElementById("panelSynthetic");

  const btnPickFromPage = document.getElementById("btnPickFromPage");
  const btnAutoDetect = document.getElementById("btnAutoDetect");
  const selectDatasetSample = document.getElementById("selectDatasetSample");
  const sampleMetaBox = document.getElementById("sampleMetaBox");
  const sampleLevelBadge = document.getElementById("sampleLevelBadge");
  const sampleDesc = document.getElementById("sampleDesc");

  const previewPlaceholder = document.getElementById("previewPlaceholder");
  const previewImg = document.getElementById("previewImg");
  const previewDetails = document.getElementById("previewDetails");
  const imgDimensions = document.getElementById("imgDimensions");
  const imgSourceLabel = document.getElementById("imgSourceLabel");
  const btnDownloadImg = document.getElementById("btnDownloadImg");

  const selectPreprocessing = document.getElementById("selectPreprocessing");
  const btnRunOcr = document.getElementById("btnRunOcr");
  const ocrBtnSpinner = document.getElementById("ocrBtnSpinner");
  const ocrBtnText = document.getElementById("ocrBtnText");

  const resultCard = document.getElementById("resultCard");
  const resultText = document.getElementById("resultText");
  const resultMatchBadge = document.getElementById("resultMatchBadge");
  const btnCopyResult = document.getElementById("btnCopyResult");
  const btnFillInput = document.getElementById("btnFillInput");
  const gtRow = document.getElementById("gtRow");
  const gtText = document.getElementById("gtText");
  const metricTime = document.getElementById("metricTime");
  const metricConf = document.getElementById("metricConf");
  const metricMethod = document.getElementById("metricMethod");
  const processedPreviewBox = document.getElementById("processedPreviewBox");
  const processedImg = document.getElementById("processedImg");

  const historyCount = document.getElementById("historyCount");
  const historyBody = document.getElementById("historyBody");
  const btnClearHistory = document.getElementById("btnClearHistory");
  const btnExportCsv = document.getElementById("btnExportCsv");

  const inputBackendUrl = document.getElementById("inputBackendUrl");
  const btnSaveBackend = document.getElementById("btnSaveBackend");
  const btnTestConn = document.getElementById("btnTestConn");
  const settingsStatusMsg = document.getElementById("settingsStatusMsg");

  function khoiTao() {
    chrome.storage.local.get(["backendUrl", "localHistory"], (data) => {
      if (data.backendUrl) {
        backendBaseUrl = data.backendUrl;
        inputBackendUrl.value = backendBaseUrl;
      }
      if (Array.isArray(data.localHistory)) {
        testHistory = data.localHistory;
        hienThiLichSu();
      }
      kiemTraKetNoiBackend();
      kiemTraDomainTrangHienTai();
      taiDanhSachMauKiemThu();
    });
  }

  async function kiemTraKetNoiBackend() {
    datTrangThaiKetNoi("checking", "Đang kiểm tra...");
    try {
      const res = await fetch(`${backendBaseUrl}/api/health`, {
        method: "GET",
        headers: { "Accept": "application/json" }
      });
      if (res.ok) {
        const data = await res.json();
        if (data.status === "ok") {
          datTrangThaiKetNoi("online", "Đã kết nối");
          return true;
        }
      }
      datTrangThaiKetNoi("offline", "Mất kết nối");
      return false;
    } catch (e) {
      datTrangThaiKetNoi("offline", "Mất kết nối");
      return false;
    }
  }

  function datTrangThaiKetNoi(trangThai, text) {
    connBadge.className = `status-badge ${trangThai}`;
    connStatusText.textContent = text;
  }

  function kiemTraDomainTrangHienTai() {
    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
      if (!tabs || tabs.length === 0) {
        currentDomainEl.textContent = "Không xác định";
        datHopLeDomain(false);
        return;
      }

      const tab = tabs[0];
      const urlStr = tab.url || "";
      try {
        const parsed = new URL(urlStr);
        const host = parsed.hostname;
        const port = parsed.port ? `:${parsed.port}` : "";
        currentDomainEl.textContent = `${host}${port}`;

        const isInternal = (
          host === "localhost" ||
          host === "127.0.0.1" ||
          host.startsWith("192.168.") ||
          host.startsWith("10.") ||
          parsed.protocol === "file:"
        );

        datHopLeDomain(isInternal);

        if (isInternal) {
          chrome.tabs.sendMessage(tab.id, { action: "GET_PAGE_INFO" }, (res) => {
            if (chrome.runtime.lastError) {
              return;
            }
            if (res && res.hasCaptcha && res.captchaData && res.captchaData.base64) {
              ganAnhXemTruoc(res.captchaData.base64, "Tự động phát hiện từ trang web");
            }
          });
        }
      } catch (e) {
        currentDomainEl.textContent = urlStr.substring(0, 30) || "Trang nội bộ";
        datHopLeDomain(true);
      }
    });
  }

  function datHopLeDomain(isHopLe) {
    if (isHopLe) {
      domainAuthStatusEl.textContent = "Hợp lệ";
      domainAuthStatusEl.className = "tag-status valid";
      btnPickFromPage.disabled = false;
      btnAutoDetect.disabled = false;
    } else {
      domainAuthStatusEl.textContent = "Chưa cấp quyền";
      domainAuthStatusEl.className = "tag-status invalid";
      btnPickFromPage.disabled = true;
      btnAutoDetect.disabled = true;
    }
  }

  tabLiveSite.addEventListener("click", () => {
    tabLiveSite.classList.add("active");
    tabSynthetic.classList.remove("active");
    panelLiveSite.classList.add("active");
    panelSynthetic.classList.remove("active");
    currentGroundTruth = "";
    gtRow.style.display = "none";
  });

  tabSynthetic.addEventListener("click", () => {
    tabSynthetic.classList.add("active");
    tabLiveSite.classList.remove("active");
    panelSynthetic.classList.add("active");
    panelLiveSite.classList.remove("active");
    if (selectDatasetSample.value) {
      chonMauKiemThu(selectDatasetSample.value);
    }
  });

  btnPickFromPage.addEventListener("click", () => {
    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
      if (!tabs || tabs.length === 0) return;
      const tabId = tabs[0].id;

      chrome.tabs.sendMessage(tabId, { action: "START_PICKER" }, (response) => {
        if (chrome.runtime.lastError) {
          alert("Không thể kết nối đến trang web. Vui lòng tải lại (F5) trang web kiểm thử rồi thử lại.");
          return;
        }
        if (response && response.success && response.base64) {
          ganAnhXemTruoc(response.base64, "Đã chọn từ trang web");
        }
      });
      window.close();
    });
  });

  chrome.runtime.onMessage.addListener((msg) => {
    if (msg.type === "CAPTCHA_PICKED" && msg.data && msg.data.base64) {
      ganAnhXemTruoc(msg.data.base64, "Đã chọn từ trang web");
    }
  });

  btnAutoDetect.addEventListener("click", () => {
    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
      if (!tabs || tabs.length === 0) return;
      chrome.tabs.sendMessage(tabs[0].id, { action: "AUTO_DETECT_CAPTCHA" }, (res) => {
        if (chrome.runtime.lastError) {
          alert("Vui lòng tải lại (F5) trang web kiểm thử để nạp tiện ích.");
          return;
        }
        if (res && res.success && res.base64) {
          ganAnhXemTruoc(res.base64, `Tìm thấy tại '${res.selector}'`);
        } else {
          alert(res?.error || "Không tìm thấy phần tử CAPTCHA phù hợp trên trang.");
        }
      });
    });
  });

  async function taiDanhSachMauKiemThu() {
    try {
      const res = await fetch(`${backendBaseUrl}/api/extension/test-samples`);
      if (!res.ok) return;
      const data = await res.json();
      if (data.success && Array.isArray(data.samples)) {
        testSamples = data.samples;
        hienThiDanhSachMau(testSamples);
      }
    } catch (e) {
      console.warn("Không thể tải danh sách test samples:", e);
    }
  }

  function hienThiDanhSachMau(samples) {
    selectDatasetSample.innerHTML = '<option value="">-- Chọn ảnh CAPTCHA để kiểm thử --</option>';

    const groups = {
      1: "Nhóm 1: CAPTCHA có lưới ô vuông",
      2: "Nhóm 2: CAPTCHA chữ biến dạng",
      3: "Nhóm 3: CAPTCHA nhiễu phức tạp & chữ rỗng 3D",
      4: "Nhóm 4: CAPTCHA chữ phổ biến"
    };

    for (let lvl = 1; lvl <= 4; lvl++) {
      const optGroup = document.createElement("optgroup");
      optGroup.label = `📌 ${groups[lvl]}`;

      const itemsInLvl = samples.filter(s => s.level === lvl);
      itemsInLvl.forEach(s => {
        const opt = document.createElement("option");
        opt.value = s.filename;
        opt.textContent = `${s.filename} [Đáp án: ${s.ground_truth}] - ${s.mo_ta || ''}`;
        optGroup.appendChild(opt);
      });

      if (itemsInLvl.length > 0) {
        selectDatasetSample.appendChild(optGroup);
      }
    }
  }

  selectDatasetSample.addEventListener("change", (e) => {
    const fn = e.target.value;
    if (fn) {
      chonMauKiemThu(fn);
    } else {
      sampleMetaBox.style.display = "none";
    }
  });

  async function chonMauKiemThu(filename) {
    const sample = testSamples.find(s => s.filename === filename);
    if (!sample) return;

    currentGroundTruth = sample.ground_truth;

    sampleLevelBadge.textContent = `Nhóm ${sample.level}`;
    sampleDesc.textContent = `${sample.mo_ta} (Chuẩn: ${sample.ground_truth})`;
    sampleMetaBox.style.display = "flex";

    try {
      const imgUrl = `${backendBaseUrl}${sample.image_url}`;
      const res = await fetch(imgUrl);
      const blob = await res.blob();
      const reader = new FileReader();
      reader.onloadend = () => {
        ganAnhXemTruoc(reader.result, `Bộ dữ liệu: ${sample.filename}`);
      };
      reader.readAsDataURL(blob);
    } catch (e) {
      alert("Không thể tải ảnh mẫu từ Backend: " + e.message);
    }
  }

  function ganAnhXemTruoc(dataUrl, sourceLabel) {
    currentImageBase64 = dataUrl;
    previewImg.src = dataUrl;
    previewImg.style.display = "block";
    previewPlaceholder.style.display = "none";
    previewDetails.style.display = "flex";
    imgSourceLabel.textContent = `Nguồn: ${sourceLabel}`;
    btnDownloadImg.disabled = false;
    btnRunOcr.disabled = false;

    const tempImg = new Image();
    tempImg.onload = () => {
      imgDimensions.textContent = `Kích thước: ${tempImg.naturalWidth} x ${tempImg.naturalHeight} px`;
    };
    tempImg.src = dataUrl;
  }

  btnDownloadImg.addEventListener("click", () => {
    if (!currentImageBase64) return;
    const a = document.createElement("a");
    a.href = currentImageBase64;
    a.download = `captcha_${Date.now()}.png`;
    document.body.appendChild(a);
    a.click();
    a.remove();
  });

  btnRunOcr.addEventListener("click", async () => {
    if (!currentImageBase64) {
      alert("Vui lòng chọn ảnh CAPTCHA trước khi chạy OCR.");
      return;
    }

    btnRunOcr.disabled = true;
    ocrBtnSpinner.style.display = "inline-block";
    ocrBtnText.textContent = "Đang xử lý OCR...";

    const phuongPhap = selectPreprocessing.value;

    try {
      const res = await fetch(`${backendBaseUrl}/api/extension/ocr`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          image: currentImageBase64,
          preprocessing: phuongPhap,
          ground_truth: currentGroundTruth,
          psm: 7
        })
      });

      const data = await res.json();
      if (data.success) {
        hienThiKetQuaOcr(data);
        luuVaoLichSu(data);
      } else {
        alert("Lỗi OCR: " + (data.error || "Không nhận diện được"));
      }
    } catch (e) {
      alert("Lỗi kết nối máy chủ OCR: " + e.message + "\nVui lòng kiểm tra xem Backend localhost:8000 đã chạy chưa.");
      datTrangThaiKetNoi("offline", "Mất kết nối");
    } finally {
      btnRunOcr.disabled = false;
      ocrBtnSpinner.style.display = "none";
      ocrBtnText.textContent = "🚀 Chạy OCR (Nhận Diện)";
    }
  });

  function hienThiKetQuaOcr(res) {
    resultCard.style.display = "block";
    resultText.textContent = res.recognized_text || "(Trống)";

    if (res.ground_truth) {
      gtRow.style.display = "flex";
      gtText.textContent = res.ground_truth;

      if (res.is_correct === true) {
        resultMatchBadge.textContent = "✅ CHÍNH XÁC";
        resultMatchBadge.className = "match-badge correct";
      } else {
        resultMatchBadge.textContent = "❌ SAI LỆCH";
        resultMatchBadge.className = "match-badge incorrect";
      }
    } else {
      gtRow.style.display = "none";
      resultMatchBadge.textContent = "ℹ️ Đã nhận diện";
      resultMatchBadge.className = "match-badge";
    }

    const timeInMs = Math.round(res.processing_time * 1000);
    metricTime.textContent = `${timeInMs} ms (~${res.processing_time}s)`;
    metricConf.textContent = `${res.confidence}%`;
    metricMethod.textContent = res.preprocessing_method || selectPreprocessing.options[selectPreprocessing.selectedIndex].text;

    if (res.preview_processed) {
      processedImg.src = res.preview_processed;
      processedPreviewBox.style.display = "block";
    } else {
      processedPreviewBox.style.display = "none";
    }
  }

  btnCopyResult.addEventListener("click", () => {
    const text = resultText.textContent;
    if (!text || text === "(Trống)") return;
    navigator.clipboard.writeText(text).then(() => {
      const orig = btnCopyResult.textContent;
      btnCopyResult.textContent = "✅ Đã copy!";
      setTimeout(() => { btnCopyResult.textContent = orig; }, 1200);
    });
  });

  btnFillInput.addEventListener("click", () => {
    const text = resultText.textContent;
    if (!text || text === "(Trống)") return;

    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
      if (!tabs || tabs.length === 0) return;
      chrome.tabs.sendMessage(tabs[0].id, { action: "FILL_INPUT", text: text }, (res) => {
        if (chrome.runtime.lastError || !res || !res.success) {
          alert("Không tìm thấy ô nhập CAPTCHA trên trang hiện tại!");
        } else {
          const orig = btnFillInput.textContent;
          btnFillInput.textContent = "✅ Đã điền!";
          setTimeout(() => { btnFillInput.textContent = orig; }, 1200);
        }
      });
    });
  });

  function luuVaoLichSu(res) {
    const item = {
      id: Date.now(),
      time: new Date().toLocaleTimeString(),
      thumb: currentImageBase64,
      recognized_text: res.recognized_text,
      ground_truth: res.ground_truth || "",
      confidence: res.confidence,
      processing_time: res.processing_time,
      preprocessing_method: res.preprocessing_method,
      is_correct: res.is_correct
    };

    testHistory.unshift(item);
    if (testHistory.length > 50) {
      testHistory.pop();
    }
    chrome.storage.local.set({ localHistory: testHistory });
    hienThiLichSu();
  }

  function hienThiLichSu() {
    historyCount.textContent = testHistory.length;
    if (testHistory.length === 0) {
      historyBody.innerHTML = '<tr class="empty-row"><td colspan="6">Chưa có lượt kiểm thử nào.</td></tr>';
      return;
    }

    historyBody.innerHTML = testHistory.map(h => {
      let statusTag = '<span class="history-status-tag">-</span>';
      if (h.ground_truth) {
        statusTag = h.is_correct ?
          '<span class="history-status-tag ok">ĐÚNG</span>' :
          '<span class="history-status-tag fail">SAI</span>';
      }

      return `
        <tr>
          <td><img src="${h.thumb}" class="history-thumb" alt="Thumb"></td>
          <td><strong>${escapeHtml(h.recognized_text)}</strong></td>
          <td>${escapeHtml(h.ground_truth || '-')}</td>
          <td>${h.confidence}%</td>
          <td>${Math.round(h.processing_time * 1000)}ms</td>
          <td>${statusTag}</td>
        </tr>
      `;
    }).join("");
  }

  btnClearHistory.addEventListener("click", async () => {
    if (!confirm("Bạn có chắc chắn muốn xóa toàn bộ lịch sử kiểm thử?")) return;
    testHistory = [];
    chrome.storage.local.set({ localHistory: [] });
    hienThiLichSu();

    try {
      await fetch(`${backendBaseUrl}/api/extension/history`, { method: "DELETE" });
    } catch (e) {}
  });

  btnExportCsv.addEventListener("click", () => {
    if (testHistory.length === 0) {
      alert("Chưa có dữ liệu lịch sử để xuất CSV.");
      return;
    }

    const headers = ["Thời gian", "Kết quả OCR", "Đáp án chuẩn", "Độ tin cậy (%)", "Thời gian xử lý (s)", "Phương pháp tiền xử lý", "Trạng thái"];
    const rows = testHistory.map(h => [
      `"${h.time}"`,
      `"${h.recognized_text}"`,
      `"${h.ground_truth || ''}"`,
      h.confidence,
      h.processing_time,
      `"${h.preprocessing_method || ''}"`,
      `"${h.is_correct === true ? 'ĐÚNG' : (h.is_correct === false ? 'SAI' : 'N/A')}"`
    ]);

    const csvContent = "\uFEFF" + [headers.join(","), ...rows.map(r => r.join(","))].join("\r\n");
    const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `captcha_test_results_${new Date().toISOString().slice(0, 10)}.csv`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  });

  btnSaveBackend.addEventListener("click", () => {
    const url = inputBackendUrl.value.trim().replace(/\/+$/, "");
    if (!url) {
      alert("Vui lòng nhập địa chỉ URL hợp lệ.");
      return;
    }
    backendBaseUrl = url;
    chrome.storage.local.set({ backendUrl: url }, () => {
      settingsStatusMsg.textContent = "Đã lưu!";
      settingsStatusMsg.className = "status-msg ok";
      setTimeout(() => { settingsStatusMsg.textContent = ""; }, 1500);
      kiemTraKetNoiBackend();
      taiDanhSachMauKiemThu();
    });
  });

  btnTestConn.addEventListener("click", async () => {
    settingsStatusMsg.textContent = "Đang kiểm tra...";
    settingsStatusMsg.className = "status-msg";
    const ok = await kiemTraKetNoiBackend();
    if (ok) {
      settingsStatusMsg.textContent = "Kết nối thành công!";
      settingsStatusMsg.className = "status-msg ok";
    } else {
      settingsStatusMsg.textContent = "Không thể kết nối!";
      settingsStatusMsg.className = "status-msg err";
    }
  });

  function escapeHtml(text) {
    if (!text) return "";
    return text.replace(/[&<>"']/g, (m) => {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' }[m];
    });
  }

  khoiTao();
});
