/**
 * TOOLHUB ADMIN PORTAL - ADMIN-DASHBOARD.JS (THUẦN BOOTSTRAP 5)
 * Xử lý tương tác frontend giả lập cho Bootstrap 5 Dashboard:
 * - Điều hướng Tab Menu đa năng
 * - Tích hợp Chart.js (Bar & Doughnut Charts)
 * - Tìm kiếm & Lọc dữ liệu bảng
 * - Giả lập Bật/Tắt công cụ, Khóa tài khoản, Xóa tệp
 * - Bootstrap 5 Toast thông báo
 */

let weeklyChartInstance = null;
let categoryPieInstance = null;

document.addEventListener('DOMContentLoaded', function() {
  initAdminDashboard();
});

function initAdminDashboard() {
  loadAdminProfile();
  initNavigationTabs();
  initToolSwitches();
  initBootstrapCharts();
}

/**
 * Tải thông tin tài khoản admin từ session/localStorage
 */
function loadAdminProfile() {
  const sessionData = localStorage.getItem('toolhub_admin_session');
  let admin = {
    name: 'Quản trị viên trưởng',
    role: 'Super Administrator',
    email: 'admin@toolhub.com',
    avatar: 'AD'
  };

  if (sessionData) {
    try {
      const parsed = JSON.parse(sessionData);
      admin = Object.assign(admin, parsed);
    } catch (e) {}
  }

  const nameEls = document.querySelectorAll('.admin-display-name');
  const roleEls = document.querySelectorAll('.admin-display-role');
  const avatarEls = document.querySelectorAll('.admin-display-avatar');

  nameEls.forEach(el => el.textContent = admin.name);
  roleEls.forEach(el => el.textContent = admin.role);
  avatarEls.forEach(el => el.textContent = admin.avatar || 'AD');
}

/**
 * Xử lý chuyển đổi các Tab nội dung theo menu Sidebar Bootstrap 5
 */
function initNavigationTabs() {
  const navItems = document.querySelectorAll('#sidebarMenu .nav-link[data-tab]');
  const tabContents = document.querySelectorAll('.admin-tab-content');
  const pageTitle = document.getElementById('currentPageTitle');
  const pageSubtitle = document.getElementById('currentPageSubtitle');

  const titlesMap = {
    'dashboard': {
      title: 'Bảng điều khiển hệ thống',
      subtitle: 'Tổng hợp hoạt động, lưu lượng và hiệu suất các công cụ ToolHub'
    },
    'users': {
      title: 'Quản lý người dùng',
      subtitle: 'Danh sách tài khoản thành viên, phân quyền và lịch sử hoạt động'
    },
    'files': {
      title: 'Lịch sử tệp xử lý',
      subtitle: 'Quản lý toàn bộ tệp PDF, tài liệu và hình ảnh được người dùng xử lý'
    },
    'tools': {
      title: 'Quản lý công cụ hệ thống',
      subtitle: 'Bật / Tắt hoạt động và kiểm soát trạng thái các công cụ tiện ích'
    },
    'analytics': {
      title: 'Báo cáo & Thống kê lưu lượng',
      subtitle: 'Chi tiết lượt chuyển đổi, tài nguyên máy chủ và hiệu suất xử lý'
    },
    'settings': {
      title: 'Cài đặt hệ thống ToolHub',
      subtitle: 'Cấu hình tham số lưu trữ, bảo mật và chế độ bảo trì máy chủ'
    },
    'logs': {
      title: 'Nhật ký hệ thống (Logs)',
      subtitle: 'Bản ghi sự kiện thời gian thực từ các worker và API endpoints'
    }
  };

  navItems.forEach(item => {
    item.addEventListener('click', function(e) {
      e.preventDefault();
      const targetTab = this.dataset.tab;

      // Đổi active nav
      navItems.forEach(n => {
        n.classList.remove('active');
        n.classList.add('text-body-secondary');
      });
      this.classList.add('active');
      this.classList.remove('text-body-secondary');

      // Đổi active content
      tabContents.forEach(content => {
        if (content.id === 'tabContent_' + targetTab) {
          content.classList.remove('d-none');
        } else {
          content.classList.add('d-none');
        }
      });

      // Cập nhật tiêu đề trang
      if (titlesMap[targetTab]) {
        if (pageTitle) pageTitle.textContent = titlesMap[targetTab].title;
        if (pageSubtitle) pageSubtitle.textContent = titlesMap[targetTab].subtitle;
      }

      // Đóng mobile offcanvas nếu đang mở
      const offcanvasEl = document.getElementById('sidebarMenu');
      if (offcanvasEl && typeof bootstrap !== 'undefined' && bootstrap.Offcanvas) {
        const bsOffcanvas = bootstrap.Offcanvas.getInstance(offcanvasEl);
        if (bsOffcanvas) bsOffcanvas.hide();
      }

      // Cuộn lên đầu
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
  });
}

/**
 * Khởi tạo biểu đồ Chart.js chuyên nghiệp
 */
function initBootstrapCharts() {
  if (typeof Chart === 'undefined') return;

  // 1. Biểu đồ lưu lượng 7 ngày gần nhất (Bar Chart)
  const weeklyCanvas = document.getElementById('weeklyChartCanvas');
  if (weeklyCanvas) {
    const ctx = weeklyCanvas.getContext('2d');
    weeklyChartInstance = new Chart(ctx, {
      type: 'bar',
      data: {
        labels: ['Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7', 'Chủ Nhật'],
        datasets: [{
          label: 'Lượt xử lý tệp',
          data: [1240, 1580, 1420, 1890, 2100, 1650, 1380],
          backgroundColor: 'rgba(13, 110, 253, 0.85)',
          borderRadius: 6,
          borderSkipped: false
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            padding: 10,
            cornerRadius: 8
          }
        },
        scales: {
          x: { grid: { display: false } },
          y: {
            beginAtZero: true,
            grid: { color: '#e9ecef' },
            ticks: { precision: 0 }
          }
        }
      }
    });
  }

  // 2. Biểu đồ Doughnut phân bổ nhóm công cụ
  const pieCanvas = document.getElementById('categoryPieCanvas');
  if (pieCanvas) {
    const ctxPie = pieCanvas.getContext('2d');
    categoryPieInstance = new Chart(ctxPie, {
      type: 'doughnut',
      data: {
        labels: ['Công cụ PDF', 'Chuyển đổi Office/Ảnh', 'Chỉnh sửa ảnh', 'Tiện ích'],
        datasets: [{
          data: [58, 24, 12, 6],
          backgroundColor: ['#0d6efd', '#0dcaf0', '#198754', '#ffc107'],
          borderWidth: 2,
          borderColor: '#ffffff'
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: function(context) {
                return ` ${context.label}: ${context.raw}%`;
              }
            }
          }
        },
        cutout: '70%'
      }
    });
  }

  // Render danh sách chi tiết bên dưới pie chart
  const listContainer = document.getElementById('toolDistributionList');
  if (listContainer) {
    const items = [
      { name: 'Công cụ PDF', percent: 58, color: '#0d6efd' },
      { name: 'Chuyển đổi Office/Ảnh', percent: 24, color: '#0dcaf0' },
      { name: 'Chỉnh sửa ảnh', percent: 12, color: '#198754' },
      { name: 'Tiện ích văn bản & QR', percent: 6, color: '#ffc107' }
    ];
    listContainer.innerHTML = items.map(it => `
      <div class="d-flex align-items-center justify-content-between mb-1">
        <span class="d-flex align-items-center gap-2">
          <span style="width:10px; height:10px; border-radius:50%; background:${it.color}; display:inline-block;"></span>
          ${it.name}
        </span>
        <strong class="text-dark">${it.percent}%</strong>
      </div>
    `).join('');
  }
}

/**
 * Xử lý Bật/Tắt công cụ ToolHub
 */
function initToolSwitches() {
  const switches = document.querySelectorAll('.tool-status-switch');
  switches.forEach(sw => {
    sw.addEventListener('change', function() {
      const toolName = this.dataset.toolName || 'Công cụ';
      const isEnabled = this.checked;
      showToast(`${toolName} đã được ${isEnabled ? 'BẬT' : 'TẠM TẮT'} thành công!`, isEnabled ? 'success' : 'warn');
    });
  });
}

/**
 * Khóa / Mở khóa người dùng giả lập
 */
function toggleUserLock(userId, btn) {
  const row = btn.closest('tr');
  const badge = row.querySelector('.badge');

  if (badge.classList.contains('text-bg-success')) {
    badge.className = 'badge text-bg-danger';
    badge.innerHTML = '<i class="bi bi-lock me-1"></i>Đã khóa';
    btn.innerHTML = '<i class="bi bi-unlock me-1"></i>Mở';
    btn.className = 'btn btn-outline-success btn-sm py-1 px-2';
    showToast(`Đã khóa tài khoản thành viên #${userId}`, 'warn');
  } else {
    badge.className = 'badge text-bg-success';
    badge.innerHTML = '<i class="bi bi-check-circle me-1"></i>Hoạt động';
    btn.innerHTML = '<i class="bi bi-lock me-1"></i>Khóa';
    btn.className = 'btn btn-outline-danger btn-sm py-1 px-2';
    showToast(`Đã mở khóa tài khoản thành viên #${userId}`, 'success');
  }
}

/**
 * Xóa tệp giả lập khỏi danh sách
 */
function deleteFileItem(fileId, btn) {
  if (confirm(`Bạn có chắc chắn muốn xóa vĩnh viễn tệp #${fileId} khỏi máy chủ?`)) {
    const row = btn.closest('tr');
    row.style.opacity = '0.3';
    setTimeout(() => {
      row.remove();
      showToast(`Đã xóa vĩnh viễn tệp #${fileId}`, 'success');
    }, 250);
  }
}

/**
 * Lọc bảng người dùng
 */
function filterUserTable(keyword) {
  const rows = document.querySelectorAll('#userTableBody tr');
  const val = keyword.toLowerCase().trim();

  rows.forEach(row => {
    const text = row.textContent.toLowerCase();
    row.style.display = text.includes(val) ? '' : 'none';
  });
}

/**
 * Lọc bảng tệp xử lý
 */
function filterFileTable(keyword) {
  const rows = document.querySelectorAll('#fileTableBody tr');
  const val = keyword.toLowerCase().trim();

  rows.forEach(row => {
    const text = row.textContent.toLowerCase();
    row.style.display = text.includes(val) ? '' : 'none';
  });
}

/**
 * Lưu cấu hình cài đặt hệ thống giả lập
 */
function saveSystemSettings() {
  const btn = document.getElementById('btnSaveSettings');
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1" role="status" aria-hidden="true"></span> Đang lưu...';
  }

  setTimeout(() => {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = '<i class="bi bi-floppy me-1"></i> Lưu cấu hình hệ thống';
    }
    showToast('Đã lưu cấu hình cài đặt hệ thống thành công!', 'success');
  }, 500);
}

/**
 * Đăng xuất Admin
 */
function logoutAdmin() {
  if (confirm('Bạn có chắc chắn muốn đăng xuất khỏi cổng Quản trị ToolHub?')) {
    localStorage.removeItem('toolhub_admin_session');
    sessionStorage.removeItem('toolhub_admin_active');
    window.location.href = '/admin/login';
  }
}

/**
 * Hiển thị Toast thông báo nhanh bằng Bootstrap 5 Toast thuần
 */
function showToast(message, type = 'info') {
  let toastContainer = document.getElementById('adminToastContainer');
  if (!toastContainer) {
    toastContainer = document.createElement('div');
    toastContainer.id = 'adminToastContainer';
    toastContainer.className = 'toast-container position-fixed bottom-0 end-0 p-3';
    toastContainer.style.zIndex = '1090';
    document.body.appendChild(toastContainer);
  }

  const bgClass = type === 'success' ? 'text-bg-success' : (type === 'warn' ? 'text-bg-warning' : 'text-bg-primary');
  const icon = type === 'success' ? 'bi-check-circle' : (type === 'warn' ? 'bi-exclamation-circle' : 'bi-info-circle');

  const toastEl = document.createElement('div');
  toastEl.className = `toast align-items-center ${bgClass} border-0 shadow`;
  toastEl.setAttribute('role', 'alert');
  toastEl.setAttribute('aria-live', 'assertive');
  toastEl.setAttribute('aria-atomic', 'true');

  toastEl.innerHTML = `
    <div class="d-flex">
      <div class="toast-body small fw-semibold">
        <i class="bi ${icon} me-1"></i> ${message}
      </div>
      <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
    </div>
  `;

  toastContainer.appendChild(toastEl);
  if (typeof bootstrap !== 'undefined' && bootstrap.Toast) {
    const bsToast = new bootstrap.Toast(toastEl, { delay: 2800 });
    bsToast.show();
    toastEl.addEventListener('hidden.bs.toast', () => toastEl.remove());
  } else {
    setTimeout(() => toastEl.remove(), 2800);
  }
}
