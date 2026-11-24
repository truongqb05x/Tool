/**
 * TOOLHUB ADMIN PORTAL - ADMIN-COMMON.JS (THUẦN BOOTSTRAP 5)
 * Tiện ích dùng chung cho các trang Admin:
 * - Tải thông tin tài khoản Admin
 * - Xử lý Đăng xuất
 * - Hiển thị Bootstrap 5 Toast thông báo
 */

document.addEventListener('DOMContentLoaded', function() {
  loadAdminProfile();
  initGlobalAdminSearch();
});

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
 * Đăng xuất Admin
 */
async function logoutAdmin() {
  if (confirm('Bạn có chắc chắn muốn đăng xuất khỏi cổng Quản trị ToolHub?')) {
    try {
      await fetch('/admin/logout', { method: 'POST' });
    } catch (e) {}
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

/**
 * =========================================================
 * CHỨC NĂNG TÌM KIẾM NHANH TRANG ADMIN (MENU & TÊN TÍNH NĂNG)
 * =========================================================
 */

// 1. Danh sách các Nav Menu trong Admin
const ADMIN_NAV_MENUS = [
  { name: 'Bảng điều khiển', url: '/admin/dashboard', icon: 'bi-speedometer2', desc: 'KPI tổng quan, lưu lượng và hoạt động hệ thống' },
  { name: 'Quản lý người dùng', url: '/admin/users', icon: 'bi-people', desc: 'Danh sách tài khoản, khóa / mở khóa và đổi quyền' },
  { name: 'Lịch sử tệp xử lý', url: '/admin/files', icon: 'bi-file-earmark-text', desc: 'Danh sách tệp tin kết quả, tải xuống và xóa tệp' },
  { name: 'Quản lý công cụ', url: '/admin/tools', icon: 'bi-tools', desc: 'Bật / tắt công cụ và cập nhật lý do bảo trì' },
  { name: 'Báo cáo & Thống kê lưu lượng', url: '/admin/analytics', icon: 'bi-graph-up-arrow', desc: 'Biểu đồ lượt dùng và băng thông theo chu kỳ' },
  { name: 'Cài đặt hệ thống', url: '/admin/settings', icon: 'bi-sliders', desc: 'Cấu hình tham số máy chủ, bảo mật và lưu trữ' }
];

// 2. Cache danh sách Tính Năng / Công Cụ
let ADMIN_FEATURES_CACHE = [];

async function loadAdminFeatures() {
  try {
    const res = await fetch('/admin/api/tools');
    if (res.ok) {
      const tools = await res.json();
      if (Array.isArray(tools)) {
        ADMIN_FEATURES_CACHE = tools;
      }
    }
  } catch (e) {
    // Fallback nếu API có lỗi
    ADMIN_FEATURES_CACHE = [
      { slug: 'nen-pdf', title: 'Nén PDF', category: 'pdf', icon: 'bi-file-earmark-zip', is_enabled: true },
      { slug: 'gop-pdf', title: 'Gộp PDF', category: 'pdf', icon: 'bi-files', is_enabled: true },
      { slug: 'tach-pdf', title: 'Tách PDF', category: 'pdf', icon: 'bi-scissors', is_enabled: true },
      { slug: 'xoay-pdf', title: 'Xoay PDF', category: 'pdf', icon: 'bi-arrow-clockwise', is_enabled: true },
      { slug: 'them-so-trang-pdf', title: 'Đánh số trang PDF', category: 'pdf', icon: 'bi-123', is_enabled: true },
      { slug: 'them-watermark-pdf', title: 'Thêm Watermark PDF', category: 'pdf', icon: 'bi-shield-shaded', is_enabled: true },
      { slug: 'pdf-sang-jpg', title: 'PDF sang JPG', category: 'pdf', icon: 'bi-file-earmark-image', is_enabled: true },
      { slug: 'pdf-sang-word', title: 'PDF sang Word', category: 'pdf', icon: 'bi-file-earmark-word', is_enabled: true },
      { slug: 'nen-anh', title: 'Nén ảnh', category: 'image', icon: 'bi-image', is_enabled: true },
      { slug: 'cat-anh', title: 'Cắt ảnh', category: 'image', icon: 'bi-crop', is_enabled: true },
      { slug: 'xoa-phong-nen', title: 'Xóa phông nền ảnh', category: 'image', icon: 'bi-person-bounding-box', is_enabled: true },
      { slug: 'json-formatter', title: 'Định dạng JSON', category: 'developer', icon: 'bi-code-square', is_enabled: true },
      { slug: 'word-counter', title: 'Đếm từ & Ký tự', category: 'text', icon: 'bi-card-text', is_enabled: true }
    ];
  }
}

/**
 * Khởi tạo bộ tìm kiếm nhanh toàn diện
 */
function initGlobalAdminSearch() {
  const input = document.getElementById('globalSearchInput');
  const resultsDropdown = document.getElementById('globalSearchResults');
  const clearBtn = document.getElementById('clearSearchBtn');

  if (!input || !resultsDropdown) return;

  // Nạp danh sách tính năng
  loadAdminFeatures();

  // Bắt sự kiện gõ phím
  input.addEventListener('input', function() {
    const term = this.value.trim().toLowerCase();

    if (clearBtn) {
      clearBtn.classList.toggle('d-none', term.length === 0);
    }

    if (term.length === 0) {
      resultsDropdown.style.display = 'none';
      return;
    }

    renderGlobalSearchResults(term);
  });

  // Focus khi click vào ô tìm kiếm
  input.addEventListener('focus', function() {
    if (this.value.trim().length > 0) {
      resultsDropdown.style.display = 'block';
    }
  });

  // Đóng khi click ra ngoài
  document.addEventListener('click', function(e) {
    if (!input.contains(e.target) && !resultsDropdown.contains(e.target)) {
      resultsDropdown.style.display = 'none';
    }
  });

  // Phím tắt toàn cục: Ctrl + K hoặc Cmd + K để tìm kiếm
  document.addEventListener('keydown', function(e) {
    if ((e.ctrlKey || e.metaKey) && (e.key === 'k' || e.key === 'K')) {
      e.preventDefault();
      input.focus();
      input.select();
    } else if (e.key === 'Escape') {
      resultsDropdown.style.display = 'none';
    }
  });
}

/**
 * Xóa nội dung tìm kiếm
 */
function clearAdminSearch() {
  const input = document.getElementById('globalSearchInput');
  const resultsDropdown = document.getElementById('globalSearchResults');
  const clearBtn = document.getElementById('clearSearchBtn');

  if (input) {
    input.value = '';
    input.focus();
  }
  if (clearBtn) clearBtn.classList.add('d-none');
  if (resultsDropdown) resultsDropdown.style.display = 'none';

  if (typeof filterUserTable === 'function') filterUserTable('');
  if (typeof filterFileTable === 'function') filterFileTable('');
  if (typeof filterToolsTable === 'function') filterToolsTable('');
}

/**
 * Lọc và hiển thị kết quả theo 2 mục: Nav Menu & Tên Tính Năng (Tương phản cao, sáng rõ)
 */
function renderGlobalSearchResults(term) {
  const resultsDropdown = document.getElementById('globalSearchResults');
  const menuContainer = document.getElementById('navMenuResults');
  const featureContainer = document.getElementById('featuresResults');
  const menuSection = document.getElementById('navMenuSection');
  const featureSection = document.getElementById('featuresSection');
  const noResultsNotice = document.getElementById('noResultsNotice');
  const menuCountBadge = document.getElementById('navMenuCountBadge');
  const featureCountBadge = document.getElementById('featuresCountBadge');

  if (!resultsDropdown || !menuContainer || !featureContainer) return;

  // 1. Tìm trong Nav Menu
  const matchedMenus = ADMIN_NAV_MENUS.filter(m => 
    m.name.toLowerCase().includes(term) || (m.desc && m.desc.toLowerCase().includes(term))
  );

  // 2. Tìm trong Tên Tính Năng
  const matchedFeatures = ADMIN_FEATURES_CACHE.filter(f =>
    f.title.toLowerCase().includes(term) || 
    f.slug.toLowerCase().includes(term) || 
    (f.description && f.description.toLowerCase().includes(term))
  );

  // Render mục 1: Nav Menu
  if (matchedMenus.length > 0) {
    menuSection.classList.remove('d-none');
    if (menuCountBadge) menuCountBadge.textContent = matchedMenus.length;
    menuContainer.innerHTML = matchedMenus.map(m => `
      <a href="${m.url}" class="dropdown-item rounded-2 py-2 px-3 d-flex align-items-center gap-3 mb-1 text-decoration-none" style="background:#ffffff; border:1px solid #e2e8f0; transition:all 0.15s ease;" onmouseover="this.style.background='#f1f5f9'" onmouseout="this.style.background='#ffffff'">
        <span class="badge bg-primary text-white p-2 rounded-2 fs-6 shadow-sm">
          <i class="bi ${m.icon}"></i>
        </span>
        <div class="flex-grow-1 overflow-hidden">
          <div class="fw-bold text-dark text-truncate" style="color: #0f172a !important; font-size: 0.88rem;">${highlightMatch(m.name, term)}</div>
          <div class="text-secondary text-truncate small" style="color: #64748b !important; font-size: 0.76rem;">${m.desc}</div>
        </div>
        <i class="bi bi-chevron-right text-muted small"></i>
      </a>
    `).join('');
  } else {
    menuSection.classList.add('d-none');
    menuContainer.innerHTML = '';
  }

  // Render mục 2: Tên Tính Năng
  if (matchedFeatures.length > 0) {
    featureSection.classList.remove('d-none');
    if (featureCountBadge) featureCountBadge.textContent = matchedFeatures.length;
    featureContainer.innerHTML = matchedFeatures.map(f => {
      const isEnabled = f.is_enabled !== false;
      const statusBadge = isEnabled
        ? '<span class="badge text-bg-success py-1 px-2 fw-semibold" style="font-size:0.68rem;"><i class="bi bi-check-circle me-1"></i>Đang bật</span>'
        : '<span class="badge text-bg-danger py-1 px-2 fw-semibold" style="font-size:0.68rem;"><i class="bi bi-pause-circle me-1"></i>Tạm dừng</span>';
      
      const routeUrl = f.route_url || ('/' + (f.category || 'pdf') + '/' + f.slug);

      return `
        <div class="dropdown-item rounded-2 py-2 px-3 d-flex align-items-center justify-content-between gap-2 mb-1" style="background:#ffffff; border:1px solid #e2e8f0; cursor:pointer; transition:all 0.15s ease;" onmouseover="this.style.background='#f1f5f9'" onmouseout="this.style.background='#ffffff'">
          <div class="d-flex align-items-center gap-3 overflow-hidden flex-grow-1" onclick="window.location.href='/admin/tools?q=${encodeURIComponent(f.slug)}'">
            <span class="badge bg-success text-white p-2 rounded-2 fs-6 shadow-sm">
              <i class="bi ${f.icon || 'bi-tools'}"></i>
            </span>
            <div class="overflow-hidden">
              <div class="fw-bold text-dark text-truncate" style="color: #0f172a !important; font-size: 0.88rem;">${highlightMatch(f.title, term)}</div>
              <div class="text-secondary font-monospace" style="color: #64748b !important; font-size: 0.74rem;">${f.slug} &bull; <span class="badge bg-secondary-subtle text-dark border px-1" style="font-size:0.65rem;">${(f.category || 'pdf').toUpperCase()}</span></div>
            </div>
          </div>
          <div class="d-flex align-items-center gap-2">
            ${statusBadge}
            <a href="${routeUrl}" target="_blank" class="btn btn-sm btn-outline-primary py-0 px-2" style="font-size:0.75rem; text-decoration:none;" title="Xem trang người dùng" onclick="event.stopPropagation()">
              Xem web <i class="bi bi-box-arrow-up-right" style="font-size:0.68rem;"></i>
            </a>
          </div>
        </div>
      `;
    }).join('');
  } else {
    featureSection.classList.add('d-none');
    featureContainer.innerHTML = '';
  }

  // Xử lý khi cả 2 mục đều rỗng
  const hasResults = (matchedMenus.length > 0 || matchedFeatures.length > 0);
  noResultsNotice.classList.toggle('d-none', hasResults);

  resultsDropdown.style.display = 'block';
}

function highlightMatch(text, term) {
  if (!text || !term) return text;
  const idx = text.toLowerCase().indexOf(term);
  if (idx === -1) return text;
  const match = text.substring(idx, idx + term.length);
  return text.substring(0, idx) + `<mark style="background:#fef08a; color:#854d0e; font-weight:700; padding:1px 4px; border-radius:3px;">${match}</mark>` + text.substring(idx + term.length);
}
