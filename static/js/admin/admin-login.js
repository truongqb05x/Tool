/**
 * TOOLHUB ADMIN PORTAL - ADMIN-LOGIN.JS (THUẦN BOOTSTRAP 5)
 * Xử lý tương tác frontend giả lập đăng nhập quản trị viên
 */

document.addEventListener('DOMContentLoaded', function() {
  initAdminLogin();
});

function initAdminLogin() {
  const form = document.getElementById('adminLoginForm');
  const pwdInput = document.getElementById('adminPassword');
  const toggleBtn = document.getElementById('togglePasswordBtn');

  // Toggle ẩn/hiện mật khẩu
  if (toggleBtn && pwdInput) {
    toggleBtn.addEventListener('click', function() {
      const type = pwdInput.getAttribute('type') === 'password' ? 'text' : 'password';
      pwdInput.setAttribute('type', type);
      const icon = toggleBtn.querySelector('i');
      if (icon) {
        icon.classList.toggle('bi-eye');
        icon.classList.toggle('bi-eye-slash');
      }
    });
  }

  // Xử lý submit form đăng nhập giả lập
  if (form) {
    form.addEventListener('submit', function(e) {
      e.preventDefault();
      handleAdminLoginSubmit();
    });
  }
}

/**
 * Điền nhanh tài khoản demo
 */
function fillDemoAdmin() {
  const emailInput = document.getElementById('adminEmail');
  const pwdInput = document.getElementById('adminPassword');

  if (emailInput) emailInput.value = 'admin@toolhub.com';
  if (pwdInput) pwdInput.value = 'admin123';

  showAdminAlert('Đã điền tài khoản quản trị Demo!', 'success');
}

/**
 * Xử lý đăng nhập thực tế qua Backend Flask API
 */
async function handleAdminLoginSubmit() {
  const email = document.getElementById('adminEmail').value.trim();
  const password = document.getElementById('adminPassword').value;
  const remember = document.getElementById('rememberAdmin') ? document.getElementById('rememberAdmin').checked : true;
  const submitBtn = document.getElementById('btnSubmitLogin');

  if (!email) {
    showAdminAlert('Vui lòng nhập email quản trị.', 'danger');
    return;
  }

  if (!password) {
    showAdminAlert('Vui lòng nhập mật khẩu quản trị.', 'danger');
    return;
  }

  // Hiệu ứng loading Bootstrap
  if (submitBtn) {
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Đang xác thực...';
  }

  try {
    const res = await fetch('/admin/login', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json'
      },
      body: JSON.stringify({ email, password, remember })
    });

    const data = await res.json();

    if (res.ok && data.success) {
      // Lưu thông tin admin hiển thị vào localStorage
      if (data.admin) {
        localStorage.setItem('toolhub_admin_session', JSON.stringify(data.admin));
      }
      showAdminAlert(data.message || 'Đăng nhập thành công! Đang chuyển hướng...', 'success');
      setTimeout(() => {
        window.location.href = data.redirect || '/admin/dashboard';
      }, 500);
    } else {
      showAdminAlert(data.message || 'Email hoặc mật khẩu không chính xác.', 'danger');
      if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.innerHTML = 'Đăng nhập Quản trị <i class="bi bi-arrow-right ms-1"></i>';
      }
    }
  } catch (err) {
    showAdminAlert('Lỗi kết nối máy chủ: ' + err.message, 'danger');
    if (submitBtn) {
      submitBtn.disabled = false;
      submitBtn.innerHTML = 'Đăng nhập Quản trị <i class="bi bi-arrow-right ms-1"></i>';
    }
  }
}

/**
 * Hiển thị thông báo Alert chuẩn 100% Bootstrap 5
 */
function showAdminAlert(message, type) {
  const alertBox = document.getElementById('adminAlert');
  if (!alertBox) return;

  const bsClass = type === 'success' ? 'alert-success' : 'alert-danger';
  alertBox.className = 'alert ' + bsClass + ' d-flex align-items-center gap-2 py-2 px-3 small rounded-3';
  const icon = type === 'success' ? 'bi-check-circle-fill' : 'bi-exclamation-triangle-fill';
  alertBox.innerHTML = `<i class="bi ${icon} fs-5"></i> <div>${message}</div>`;
}
