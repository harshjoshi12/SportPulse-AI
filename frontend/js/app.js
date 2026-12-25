const API_BASE = window.location.protocol === "file:" || window.location.port === "5500"
  ? "http://127.0.0.1:8000/api"
  : "/api";

async function apiFetch(endpoint, options = {}) {
  const url = `${API_BASE}${endpoint}`;
  const config = {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  };
  const res = await fetch(url, config);
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const errData = await res.json();
      if (errData.detail) detail = errData.detail;
    } catch (_) {}
    throw new Error(detail);
  }
  return res.json();
}

function initSidebar() {
  const toggleBtn = document.getElementById("mobileToggle");
  const sidebar = document.getElementById("sidebar");
  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener("click", () => sidebar.classList.toggle("open"));
  }
}

if (typeof Chart !== "undefined") {
  Chart.defaults.color = "#94a3b8";
  Chart.defaults.borderColor = "#24324d";
  Chart.defaults.font.family = "'Inter', sans-serif";
}

document.addEventListener("DOMContentLoaded", initSidebar);
