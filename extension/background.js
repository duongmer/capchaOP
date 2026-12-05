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
});
