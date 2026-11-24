"""
=========================================================
ADMIN ROUTES - ADMIN_ROUTES.PY
Điều hướng và API cho Cổng Quản trị viên (Admin Portal)
Tích hợp trực tiếp với Cơ sở dữ liệu SQLite:
- Bảo mật xác thực vai trò Admin (@admin_required)
- Bảng điều khiển (Dashboard) với số liệu KPI thời gian thực
- Quản lý người dùng: Xem, Tìm kiếm, Khóa/Mở khóa, Đổi quyền
- Lịch sử tệp xử lý: Xem danh sách, Xóa tệp thực tế trên đĩa
- Quản lý công cụ: Bật/Tắt tính năng theo thời gian thực
- Báo cáo & Thống kê: Phân tích lưu lượng, lượt dùng theo chu kỳ
- Cài đặt hệ thống: Quản lý tham số cấu hình toàn cục
=========================================================
"""

from functools import wraps
from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    request,
    jsonify,
    session
)

from ..services.user_service import get_user_by_email
from ..services.admin_service import (
    get_admin_dashboard_metrics,
    get_analytics_data,
    get_admin_users_list,
    toggle_user_status,
    change_user_role,
    get_admin_files_list,
    delete_file_admin,
    get_admin_tools_list,
    toggle_tool_status,
    get_system_settings_dict,
    save_system_settings
)

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


# ==============================================================================
# DECORATOR KIỂM SOÁT PHÂN QUYỀN ADMIN
# ==============================================================================

def admin_required(f):
    """
    Decorator kiểm tra quyền Admin:
    Nếu chưa đăng nhập hoặc không có quyền admin:
    - Với request HTML thông thường: chuyển hướng về trang /admin/login
    - Với request AJAX/JSON: trả về lỗi 401 Unauthorized
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        is_admin = session.get('is_admin')
        admin_id = session.get('admin_user_id')

        if not is_admin or not admin_id:
            # Nếu là AJAX/API request
            if request.path.startswith('/admin/api/') or request.is_json:
                return jsonify({
                    'success': False,
                    'message': 'Phiên quản trị đã hết hạn hoặc không có quyền truy cập.'
                }), 401
            # Nếu là duyệt web HTML
            return redirect(url_for('admin.login', next=request.path))

        return f(*args, **kwargs)
    return decorated_function


# ==============================================================================
# ROUTE ĐĂNG NHẬP / ĐĂNG XUẤT ADMIN
# ==============================================================================

@admin_bp.route('/login', methods=['GET', 'POST'], strict_slashes=False)
def login():
    """Trang và xử lý đăng nhập Quản trị viên từ Cơ sở dữ liệu."""
    if request.method == 'GET':
        # Nếu đã đăng nhập admin rồi thì đưa thẳng vào Dashboard
        if session.get('is_admin') and session.get('admin_user_id'):
            return redirect(url_for('admin.dashboard'))
        return render_template('admin/login.html')

    # Xử lý POST (hỗ trợ cả JSON fetch và Form submit)
    data = request.get_json(silent=True) or request.form.to_dict()
    email = (data.get('email') or '').strip().lower()
    password = data.get('password') or ''
    remember = data.get('remember', True)

    if not email or not password:
        msg = "Vui lòng nhập đầy đủ email và mật khẩu quản trị."
        if request.is_json:
            return jsonify({'success': False, 'message': msg}), 400
        return render_template('admin/login.html', error=msg)

    user = get_user_by_email(email)
    if not user:
        msg = "Tài khoản quản trị không tồn tại trong hệ thống."
        if request.is_json:
            return jsonify({'success': False, 'message': msg}), 401
        return render_template('admin/login.html', error=msg)

    if not user.is_active:
        msg = "Tài khoản quản trị này đang bị tạm khóa."
        if request.is_json:
            return jsonify({'success': False, 'message': msg}), 403
        return render_template('admin/login.html', error=msg)

    if user.role != 'admin':
        msg = "Tài khoản của bạn không có đặc quyền truy cập trang Quản trị."
        if request.is_json:
            return jsonify({'success': False, 'message': msg}), 403
        return render_template('admin/login.html', error=msg)

    if not user.check_password(password):
        msg = "Mật khẩu quản trị không chính xác."
        if request.is_json:
            return jsonify({'success': False, 'message': msg}), 401
        return render_template('admin/login.html', error=msg)

    # Đăng nhập thành công -> Thiết lập Admin Session
    session['admin_user_id'] = user.id
    session['is_admin'] = True
    session['admin_email'] = user.email
    session['admin_name'] = user.email.split('@')[0].capitalize()
    session.permanent = bool(remember)

    if request.is_json:
        return jsonify({
            'success': True,
            'message': 'Đăng nhập Quản trị viên thành công!',
            'redirect': url_for('admin.dashboard'),
            'admin': {
                'id': user.id,
                'email': user.email,
                'name': session['admin_name'],
                'role': 'Super Admin'
            }
        }), 200

    next_url = request.args.get('next') or url_for('admin.dashboard')
    return redirect(next_url)


@admin_bp.route('/logout', methods=['GET', 'POST'], strict_slashes=False)
def logout():
    """Đăng xuất phiên Admin."""
    session.pop('admin_user_id', None)
    session.pop('is_admin', None)
    session.pop('admin_email', None)
    session.pop('admin_name', None)

    if request.is_json:
        return jsonify({'success': True, 'message': 'Đã đăng xuất phiên Quản trị.'})

    return redirect(url_for('admin.login'))


# ==============================================================================
# CÁC TRANG GIAO DIỆN QUẢN TRỊ (HTML PAGES)
# ==============================================================================

@admin_bp.route('', strict_slashes=False)
@admin_bp.route('/', strict_slashes=False)
@admin_bp.route('/dashboard', strict_slashes=False)
@admin_required
def dashboard():
    """Trang Bảng điều khiển (Dashboard) với số liệu KPI thực tế."""
    metrics = get_admin_dashboard_metrics()
    return render_template('admin/dashboard.html', active_page='dashboard', metrics=metrics)


@admin_bp.route('/users', strict_slashes=False)
@admin_required
def users():
    """Trang Quản lý người dùng với dữ liệu thực tế."""
    search = request.args.get('q', '')
    users_data = get_admin_users_list(search=search, page=1, per_page=100)
    return render_template(
        'admin/users.html',
        active_page='users',
        users=users_data['users'],
        total_users=users_data['total'],
        search_query=search
    )


@admin_bp.route('/files', strict_slashes=False)
@admin_required
def files():
    """Trang Lịch sử tệp xử lý của toàn bộ hệ thống."""
    search = request.args.get('q', '')
    files_list = get_admin_files_list(search=search, limit=100)
    return render_template(
        'admin/files.html',
        active_page='files',
        files=files_list,
        search_query=search
    )


@admin_bp.route('/tools', strict_slashes=False)
@admin_required
def tools():
    """Trang Quản lý danh sách và trạng thái Bật/Tắt công cụ."""
    tools_list = get_admin_tools_list()
    enabled_count = sum(1 for t in tools_list if t['is_enabled'])
    return render_template(
        'admin/tools.html',
        active_page='tools',
        tools=tools_list,
        enabled_count=enabled_count,
        total_count=len(tools_list)
    )


@admin_bp.route('/analytics', strict_slashes=False)
@admin_required
def analytics():
    """Trang Báo cáo & Thống kê lưu lượng, lượt dùng có biểu đồ theo chu kỳ."""
    period = request.args.get('period', '7days')
    analytics_data = get_analytics_data(period=period)
    return render_template(
        'admin/analytics.html',
        active_page='analytics',
        data=analytics_data,
        period=period
    )


@admin_bp.route('/settings', strict_slashes=False)
@admin_required
def settings():
    """Trang Cài đặt cấu hình hệ thống."""
    settings_dict = get_system_settings_dict()
    return render_template(
        'admin/settings.html',
        active_page='settings',
        settings=settings_dict
    )


# ==============================================================================
# ADMIN RESTFUL API ENDPOINTS (DÀNH CHO AJAX/FETCH TƯƠNG TÁC)
# ==============================================================================

@admin_bp.route('/api/analytics', methods=['GET'], strict_slashes=False)
@admin_required
def api_analytics():
    """API lấy dữ liệu thống kê lưu lượng và biểu đồ theo chu kỳ (Hôm nay, 7 ngày, 30 ngày, Tháng, Năm)."""
    period = request.args.get('period', '7days')
    data = get_analytics_data(period=period)
    return jsonify({'success': True, 'data': data})


@admin_bp.route('/api/users', methods=['GET'], strict_slashes=False)
@admin_required
def api_users():
    """API lấy danh sách người dùng phân trang và tìm kiếm."""
    search = request.args.get('q', '')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    result = get_admin_users_list(search=search, page=page, per_page=per_page)
    return jsonify({'success': True, **result})


@admin_bp.route('/api/users/<int:user_id>/toggle-status', methods=['POST'], strict_slashes=False)
@admin_required
def api_toggle_user_status(user_id):
    """API Khóa hoặc Mở khóa tài khoản người dùng trực tiếp vào DB."""
    success, message, is_active = toggle_user_status(user_id)
    if not success:
        return jsonify({'success': False, 'message': message}), 404
    return jsonify({'success': True, 'message': message, 'is_active': is_active})


@admin_bp.route('/api/users/<int:user_id>/role', methods=['POST'], strict_slashes=False)
@admin_required
def api_change_user_role(user_id):
    """API Thay đổi vai trò (role) của người dùng."""
    data = request.get_json(silent=True) or request.form.to_dict()
    new_role = data.get('role', 'user')
    success, message = change_user_role(user_id, new_role)
    if not success:
        return jsonify({'success': False, 'message': message}), 400
    return jsonify({'success': True, 'message': message, 'role': new_role})


@admin_bp.route('/api/files/<int:file_id>', methods=['DELETE', 'POST'], strict_slashes=False)
@admin_required
def api_delete_file(file_id):
    """API Xóa vĩnh viễn tệp tin khỏi đĩa cứng và DB."""
    success, message = delete_file_admin(file_id)
    if not success:
        return jsonify({'success': False, 'message': message}), 404
    return jsonify({'success': True, 'message': message})


@admin_bp.route('/api/tools/<slug>/toggle', methods=['POST'], strict_slashes=False)
@admin_required
def api_toggle_tool(slug):
    """API Bật hoặc Tắt trạng thái công cụ trong DB kèm thông báo lý do tắt."""
    data = request.get_json(silent=True) or {}
    is_enabled = data.get('is_enabled')
    disabled_reason = data.get('disabled_reason')
    success, message, current_status, reason = toggle_tool_status(slug, is_enabled, disabled_reason)
    if not success:
        return jsonify({'success': False, 'message': message}), 404
    return jsonify({
        'success': True,
        'message': message,
        'is_enabled': current_status,
        'disabled_reason': reason
    })


@admin_bp.route('/api/settings', methods=['POST'], strict_slashes=False)
@admin_required
def api_save_settings():
    """API Lưu các thiết lập cấu hình hệ thống."""
    data = request.get_json(silent=True) or request.form.to_dict()
    if not data:
        return jsonify({'success': False, 'message': 'Không có dữ liệu gửi lên.'}), 400

    saved = save_system_settings(data)
    if saved:
        return jsonify({'success': True, 'message': 'Đã cập nhật cài đặt hệ thống thành công!'})
    return jsonify({'success': False, 'message': 'Lưu cài đặt thất bại.'}), 500
