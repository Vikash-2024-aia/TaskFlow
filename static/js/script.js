/* ==========================================================================
   TaskFlow – Client-Side Interactivity
   Dark mode, mobile sidebar, modals, view switcher, password toggles,
   alert auto-dismiss, and offline-ready HTML5 Canvas dashboard charts.
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  initThemeToggle();
  initMobileSidebar();
  initFlashAlerts();
  initPasswordToggles();
  initDeleteModal();
  initAddTaskModal();
  initViewSwitcher();
  initDashboardCharts();
});

/* --------------------------------------------------------------------------
   1. Dark Mode Toggle (persisted in localStorage)
   -------------------------------------------------------------------------- */
function initThemeToggle() {
  const buttons = document.querySelectorAll("[data-theme-toggle]");
  const updateIcons = (theme) => {
    buttons.forEach((btn) => {
      const sun = btn.querySelector(".icon-sun");
      const moon = btn.querySelector(".icon-moon");
      const label = btn.querySelector(".theme-label");
      if (sun && moon) {
        sun.classList.toggle("hidden", theme !== "dark");
        moon.classList.toggle("hidden", theme === "dark");
      }
      if (label) {
        label.textContent = theme === "dark" ? "Light Mode" : "Dark Mode";
      }
      btn.setAttribute(
        "aria-label",
        theme === "dark" ? "Switch to light mode" : "Switch to dark mode"
      );
    });
  };

  const currentTheme = document.documentElement.getAttribute("data-theme") || "light";
  updateIcons(currentTheme);

  buttons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const next =
        document.documentElement.getAttribute("data-theme") === "dark"
          ? "light"
          : "dark";
      document.documentElement.setAttribute("data-theme", next);
      localStorage.setItem("taskflow-theme", next);
      updateIcons(next);
      // Redraw charts with matching dark/light label colors
      initDashboardCharts();
    });
  });
}

/* --------------------------------------------------------------------------
   2. Responsive Mobile Sidebar Drawer
   -------------------------------------------------------------------------- */
function initMobileSidebar() {
  const sidebar = document.getElementById("sidebar");
  const overlay = document.getElementById("sidebarOverlay");
  const openBtn = document.getElementById("menuToggleBtn");
  const closeBtn = document.getElementById("sidebarCloseBtn");

  if (!sidebar || !overlay) return;

  const open = () => {
    sidebar.classList.add("open");
    overlay.classList.add("open");
    document.body.style.overflow = "hidden";
  };

  const close = () => {
    sidebar.classList.remove("open");
    overlay.classList.remove("open");
    document.body.style.overflow = "";
  };

  if (openBtn) openBtn.addEventListener("click", open);
  if (closeBtn) closeBtn.addEventListener("click", close);
  overlay.addEventListener("click", close);

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && sidebar.classList.contains("open")) {
      close();
    }
  });
}

/* --------------------------------------------------------------------------
   3. Dismissible & Auto-Hiding Flash Alerts
   -------------------------------------------------------------------------- */
function initFlashAlerts() {
  document.querySelectorAll(".alert").forEach((alertEl) => {
    const closeBtn = alertEl.querySelector(".alert-close");
    if (closeBtn) {
      closeBtn.addEventListener("click", () => alertEl.remove());
    }
    // Auto-dismiss success/info alerts after 5 seconds
    if (
      alertEl.classList.contains("alert-success") ||
      alertEl.classList.contains("alert-info")
    ) {
      setTimeout(() => {
        alertEl.style.transition = "opacity 0.35s ease, transform 0.35s ease";
        alertEl.style.opacity = "0";
        alertEl.style.transform = "translateY(-6px)";
        setTimeout(() => alertEl.remove(), 350);
      }, 5000);
    }
  });
}

/* --------------------------------------------------------------------------
   4. Show / Hide Password Toggle
   -------------------------------------------------------------------------- */
function initPasswordToggles() {
  document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-toggle-password");
      const input = document.getElementById(targetId);
      if (!input) return;
      const isPassword = input.type === "password";
      input.type = isPassword ? "text" : "password";
      btn.setAttribute(
        "aria-label",
        isPassword ? "Hide password" : "Show password"
      );
      const eye = btn.querySelector(".icon-eye");
      const eyeOff = btn.querySelector(".icon-eye-off");
      if (eye && eyeOff) {
        eye.classList.toggle("hidden", isPassword);
        eyeOff.classList.toggle("hidden", !isPassword);
      }
    });
  });
}

/* --------------------------------------------------------------------------
   5. Delete Confirmation Modal
   -------------------------------------------------------------------------- */
function initDeleteModal() {
  const modal = document.getElementById("deleteModal");
  const form = document.getElementById("deleteModalForm");
  const titleSpan = document.getElementById("deleteModalTaskTitle");
  const nextInput = document.getElementById("deleteModalNext");

  if (!modal || !form) return;

  const closeModal = () => {
    modal.classList.remove("open");
    document.body.style.overflow = "";
  };

  document.querySelectorAll("[data-delete-trigger]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const actionUrl = btn.getAttribute("data-delete-url");
      const taskTitle = btn.getAttribute("data-task-title") || "this task";
      const nextUrl = btn.getAttribute("data-next-url") || "";
      form.action = actionUrl;
      if (titleSpan) titleSpan.textContent = taskTitle;
      if (nextInput) nextInput.value = nextUrl;
      modal.classList.add("open");
      document.body.style.overflow = "hidden";
    });
  });

  modal.querySelectorAll("[data-modal-close]").forEach((btn) => {
    btn.addEventListener("click", closeModal);
  });

  modal.addEventListener("click", (e) => {
    if (e.target === modal) closeModal();
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && modal.classList.contains("open")) {
      closeModal();
    }
  });
}

/* --------------------------------------------------------------------------
   6. Quick Add Task Modal
   -------------------------------------------------------------------------- */
function initAddTaskModal() {
  const modal = document.getElementById("addTaskModal");
  if (!modal) return;

  const openModal = () => {
    modal.classList.add("open");
    document.body.style.overflow = "hidden";
    const titleInput = modal.querySelector("input[name='title']");
    if (titleInput) setTimeout(() => titleInput.focus(), 80);
  };

  const closeModal = () => {
    modal.classList.remove("open");
    document.body.style.overflow = "";
  };

  document.querySelectorAll("[data-open-add-modal]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.preventDefault();
      openModal();
    });
  });

  modal.querySelectorAll("[data-modal-close]").forEach((btn) => {
    btn.addEventListener("click", closeModal);
  });

  modal.addEventListener("click", (e) => {
    if (e.target === modal) closeModal();
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && modal.classList.contains("open")) {
      closeModal();
    }
  });
}

/* --------------------------------------------------------------------------
   7. Task List View Switcher (Table View vs Card View)
   -------------------------------------------------------------------------- */
function initViewSwitcher() {
  const tableView = document.getElementById("tasksTableView");
  const cardView = document.getElementById("tasksCardView");
  const buttons = document.querySelectorAll("[data-view-mode]");

  if (!tableView || !cardView || buttons.length === 0) return;

  const applyMode = (mode) => {
    const isCards = mode === "cards";
    tableView.classList.toggle("hidden", isCards);
    cardView.classList.toggle("hidden", !isCards);
    buttons.forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-view-mode") === mode);
    });
  };

  const savedMode = localStorage.getItem("taskflow-view-mode") || "table";
  applyMode(savedMode);

  buttons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const mode = btn.getAttribute("data-view-mode");
      localStorage.setItem("taskflow-view-mode", mode);
      applyMode(mode);
    });
  });
}

/* --------------------------------------------------------------------------
   8. Offline-Ready HTML5 Canvas Dashboard Charts
   -------------------------------------------------------------------------- */
function initDashboardCharts() {
  const dataEl = document.getElementById("dashboardChartData");
  if (!dataEl) return;

  let chartData;
  try {
    chartData = JSON.parse(dataEl.textContent);
  } catch {
    return;
  }

  const isDark = document.documentElement.getAttribute("data-theme") === "dark";
  const textColor = isDark ? "#e2e8f0" : "#0f172a";
  const mutedColor = isDark ? "#94a3b8" : "#64748b";
  const trackColor = isDark ? "#1e293b" : "#f1f5f9";
  const gridColor = isDark ? "#243044" : "#e5e7eb";

  drawStatusDonut(chartData.status, { textColor, mutedColor, trackColor });
  drawPriorityBars(chartData.priority, { textColor, mutedColor, gridColor });
}

function setupCanvas(canvas, logicalWidth, logicalHeight) {
  const dpr = window.devicePixelRatio || 1;
  canvas.width = Math.round(logicalWidth * dpr);
  canvas.height = Math.round(logicalHeight * dpr);
  canvas.style.width = `${logicalWidth}px`;
  canvas.style.height = `${logicalHeight}px`;
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, logicalWidth, logicalHeight);
  return ctx;
}

function drawStatusDonut(statusObj, theme) {
  const canvas = document.getElementById("statusChart");
  if (!canvas || !statusObj) return;

  const size = 190;
  const ctx = setupCanvas(canvas, size, size);
  const cx = size / 2;
  const cy = size / 2;
  const radius = 72;
  const lineWidth = 22;

  const segments = [
    { label: "Pending", value: statusObj["Pending"] || 0, color: "#64748b" },
    { label: "In Progress", value: statusObj["In Progress"] || 0, color: "#3b82f6" },
    { label: "Completed", value: statusObj["Completed"] || 0, color: "#10b981" },
  ];
  const total = segments.reduce((sum, s) => sum + s.value, 0);

  if (total === 0) {
    ctx.beginPath();
    ctx.arc(cx, cy, radius, 0, Math.PI * 2);
    ctx.strokeStyle = theme.trackColor;
    ctx.lineWidth = lineWidth;
    ctx.stroke();
  } else {
    let startAngle = -Math.PI / 2;
    segments.forEach((seg) => {
      if (seg.value <= 0) return;
      const slice = (seg.value / total) * Math.PI * 2;
      ctx.beginPath();
      ctx.arc(cx, cy, radius, startAngle, startAngle + slice);
      ctx.strokeStyle = seg.color;
      ctx.lineWidth = lineWidth;
      ctx.lineCap = "butt";
      ctx.stroke();
      startAngle += slice;
    });
  }

  // Center text
  ctx.fillStyle = theme.textColor;
  ctx.font = "800 28px Inter, system-ui, sans-serif";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(String(total), cx, cy - 8);

  ctx.fillStyle = theme.mutedColor;
  ctx.font = "600 12px Inter, system-ui, sans-serif";
  ctx.fillText(total === 1 ? "Task" : "Tasks", cx, cy + 16);
}

function drawPriorityBars(priorityObj, theme) {
  const canvas = document.getElementById("priorityChart");
  if (!canvas || !priorityObj) return;

  const container = canvas.parentElement;
  const width = Math.max(240, container ? container.clientWidth : 340);
  const height = 200;
  const ctx = setupCanvas(canvas, width, height);

  const items = [
    { label: "High", value: priorityObj["High"] || 0, color: "#ef4444" },
    { label: "Medium", value: priorityObj["Medium"] || 0, color: "#f59e0b" },
    { label: "Low", value: priorityObj["Low"] || 0, color: "#10b981" },
  ];

  const maxVal = Math.max(1, ...items.map((i) => i.value));
  const padLeft = 72;
  const padRight = 38;
  const padTop = 24;
  const rowGap = 54;
  const barHeight = 26;
  const trackWidth = Math.max(80, width - padLeft - padRight);

  items.forEach((item, idx) => {
    const y = padTop + idx * rowGap;

    // Label
    ctx.fillStyle = theme.textColor;
    ctx.font = "600 13px Inter, system-ui, sans-serif";
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    ctx.fillText(item.label, padLeft - 14, y + barHeight / 2);

    // Background track
    roundRect(ctx, padLeft, y, trackWidth, barHeight, 8);
    ctx.fillStyle = theme.gridColor;
    ctx.fill();

    // Filled bar
    if (item.value > 0) {
      const fillW = Math.max(14, (item.value / maxVal) * trackWidth);
      roundRect(ctx, padLeft, y, fillW, barHeight, 8);
      ctx.fillStyle = item.color;
      ctx.fill();
    }

    // Value label
    ctx.fillStyle = theme.mutedColor;
    ctx.font = "700 13px Inter, system-ui, sans-serif";
    ctx.textAlign = "left";
    ctx.fillText(String(item.value), padLeft + trackWidth + 12, y + barHeight / 2);
  });
}

function roundRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.lineTo(x + w - r, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + r);
  ctx.lineTo(x + w, y + h - r);
  ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  ctx.lineTo(x + r, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - r);
  ctx.lineTo(x, y + r);
  ctx.quadraticCurveTo(x, y, x + r, y);
  ctx.closePath();
}

// Re-render responsive priority bar chart when resizing window
let resizeTimer;
window.addEventListener("resize", () => {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(initDashboardCharts, 140);
});
