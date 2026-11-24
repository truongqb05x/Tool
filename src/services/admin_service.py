"""
=========================================================
ADMIN SERVICE - SRC/SERVICES/ADMIN_SERVICE.PY
Tầng nghiệp vụ Quản trị (Admin Business Logic):
- Xác thực và phân quyền Admin
- Thống kê Dashboard & Phân tích lưu lượng theo chu kỳ (Analytics)
- Quản lý người dùng, tệp tin, công cụ và cấu hình hệ thống
- Tự động Seed dữ liệu mặc định & Ghi nhật ký công cụ
=========================================================
"""

import os
import json
import random
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy import func, desc, and_

from ..database import (
    db_session,
    get_db,
    User,
    UserFile,
    ToolConfig,
    ToolUsageLog,
    SystemSetting,
    format_size
)


# ==============================================================================
# 1. SEED DATA MẶC ĐỊNH & KHỞI TẠO HỆ THỐNG
# ==============================================================================

DEFAULT_TOOLS = [
    # Nhóm PDF
    {"slug": "nen-pdf", "title": "Nén PDF", "category": "pdf", "description": "Giảm dung lượng tệp PDF giữ nguyên độ nét", "icon": "bi-file-earmark-zip", "route_url": "/pdf/nen-pdf"},
    {"slug": "gop-pdf", "title": "Gộp PDF", "category": "pdf", "description": "Ghép nhiều file PDF thành một tệp duy nhất", "icon": "bi-files", "route_url": "/pdf/gop-pdf"},
    {"slug": "tach-pdf", "title": "Tách PDF", "category": "pdf", "description": "Trích xuất từng trang hoặc dải trang PDF", "icon": "bi-scissors", "route_url": "/pdf/tach-pdf"},
    {"slug": "xoay-pdf", "title": "Xoay PDF", "category": "pdf", "description": "Xoay trang PDF 90, 180 hoặc 270 độ", "icon": "bi-arrow-clockwise", "route_url": "/pdf/xoay-pdf"},
    {"slug": "them-so-trang-pdf", "title": "Đánh số trang PDF", "category": "pdf", "description": "Chèn số trang với vị trí, font và định dạng tùy chỉnh", "icon": "bi-123", "route_url": "/pdf/them-so-trang-pdf"},
    {"slug": "them-watermark-pdf", "title": "Thêm Watermark PDF", "category": "pdf", "description": "Chèn đóng dấu văn bản hoặc logo bản quyền", "icon": "bi-shield-shaded", "route_url": "/pdf/them-watermark-pdf"},
    {"slug": "pdf-sang-jpg", "title": "PDF sang JPG", "category": "pdf", "description": "Chuyển trang PDF thành ảnh JPG sắc nét", "icon": "bi-file-earmark-image", "route_url": "/pdf/pdf-sang-jpg"},
    {"slug": "pdf-sang-png", "title": "PDF sang PNG", "category": "pdf", "description": "Xuất trang PDF sang ảnh trong suốt PNG", "icon": "bi-filetype-png", "route_url": "/pdf/pdf-sang-png"},
    {"slug": "pdf-sang-word", "title": "PDF sang Word", "category": "pdf", "description": "Chuyển đổi tài liệu PDF sang Word (.docx)", "icon": "bi-file-earmark-word", "route_url": "/pdf/pdf-sang-word"},
    {"slug": "mo-khoa-pdf", "title": "Mở khóa PDF", "category": "pdf", "description": "Gỡ bỏ mật khẩu bảo vệ trên file PDF", "icon": "bi-unlock", "route_url": "/pdf/mo-khoa-pdf"},
    {"slug": "dat-mat-khau-pdf", "title": "Bảo vệ PDF", "category": "pdf", "description": "Mã hóa và đặt mật khẩu bảo mật PDF", "icon": "bi-lock", "route_url": "/pdf/dat-mat-khau-pdf"},

    # Nhóm Ảnh (Image)
    {"slug": "nen-anh", "title": "Nén ảnh", "category": "image", "description": "Giảm dung lượng ảnh JPG, PNG, WebP nhanh chóng", "icon": "bi-image", "route_url": "/anh/nen-anh"},
    {"slug": "cat-anh", "title": "Cắt ảnh", "category": "image", "description": "Cắt khung hình ảnh theo kích thước và tỷ lệ tùy chọn", "icon": "bi-crop", "route_url": "/anh/cat-anh"},
    {"slug": "doi-kich-thuoc-anh", "title": "Đổi kích thước ảnh", "category": "image", "description": "Thay đổi chiều rộng, chiều cao ảnh chính xác", "icon": "bi-aspect-ratio", "route_url": "/anh/doi-kich-thuoc-anh"},
    {"slug": "chuyen-doi-dinh-dang-anh", "title": "Chuyển đổi định dạng ảnh", "category": "image", "description": "Chuyển đổi linh hoạt giữa JPG, PNG, WEBP, BMP", "icon": "bi-arrow-repeat", "route_url": "/anh/chuyen-doi-dinh-dang-anh"},
    {"slug": "xoa-phong-nen", "title": "Xóa phông nền ảnh", "category": "image", "description": "Tách nền ảnh tự động bằng thuật toán AI", "icon": "bi-person-bounding-box", "route_url": "/anh/xoa-phong-nen"},

    # Nhóm Lập trình (Developer)
    {"slug": "json-formatter", "title": "Định dạng JSON", "category": "developer", "description": "Format, làm đẹp và kiểm tra cú pháp JSON", "icon": "bi-code-square", "route_url": "/developer/json-formatter"},
    {"slug": "base64-encode", "title": "Mã hóa Base64", "category": "developer", "description": "Mã hóa và giải mã chuỗi, tệp tin sang Base64", "icon": "bi-file-earmark-binary", "route_url": "/developer/base64-encode"},
    {"slug": "url-codec", "title": "URL Encode/Decode", "category": "developer", "description": "Mã hóa và giải mã tham số liên kết URL", "icon": "bi-link-45deg", "route_url": "/developer/url-codec"},
    {"slug": "uuid-generator", "title": "Tạo UUID/GUID", "category": "developer", "description": "Sinh khóa định danh duy nhất v4, v1 ngẫu nhiên", "icon": "bi-fingerprint", "route_url": "/developer/uuid-generator"},

    # Nhóm Văn bản (Text)
    {"slug": "word-counter", "title": "Đếm từ & Ký tự", "category": "text", "description": "Thống kê số từ, ký tự, dòng và thời gian đọc", "icon": "bi-card-text", "route_url": "/text/word-counter"},
    {"slug": "case-converter", "title": "Đổi chữ hoa/thường", "category": "text", "description": "Chuyển đổi kiểu chữ HOA, thường, Title Case, camelCase", "icon": "bi-fonts", "route_url": "/text/case-converter"},
    {"slug": "diff-checker", "title": "So sánh văn bản", "category": "text", "description": "So khớp sự khác nhau giữa hai đoạn văn bản", "icon": "bi-layout-split", "route_url": "/text/diff-checker"}
]

DEFAULT_SETTINGS = {
    "app_name": ("ToolHub Portal", "Tên hiển thị của nền tảng"),
    "max_upload_size_mb": ("100", "Dung lượng tệp tải lên tối đa (MB)"),
    "file_retention_days": ("30", "Số ngày lưu trữ tệp kết quả trước khi tự động dọn dẹp"),
    "maintenance_mode": ("false", "Bật chế độ bảo trì toàn bộ hệ thống (true/false)"),
    "allow_registration": ("true", "Cho phép người dùng mới đăng ký tài khoản tự do (true/false)"),
    "default_admin_email": ("admin@toolhub.com", "Email liên hệ quản trị viên chính")
}


def seed_initial_data():
    """Khởi tạo tài khoản Admin mặc định, danh sách công cụ, cài đặt và dữ liệu mẫu nếu chưa có."""
    session = db_session()
    try:
        # 1. Kiểm tra và tạo Super Admin mặc định
        admin_email = "admin@toolhub.com"
        admin_user = session.query(User).filter(User.email == admin_email).first()
        if not admin_user:
            admin_user = User(
                email=admin_email,
                role='admin',
                is_active=True,
                created_at=datetime.utcnow() - timedelta(days=90)
            )
            admin_user.set_password("admin123")
            session.add(admin_user)
            session.commit()
            print(f"[Admin Service] Đã tạo tài khoản Super Admin mặc định: {admin_email} / admin123")
        elif admin_user.role != 'admin':
            admin_user.role = 'admin'
            session.commit()

        # 2. Seed danh sách công cụ ToolConfig
        existing_tools_count = session.query(ToolConfig).count()
        if existing_tools_count == 0:
            for idx, tool_data in enumerate(DEFAULT_TOOLS):
                tool = ToolConfig(
                    slug=tool_data["slug"],
                    title=tool_data["title"],
                    category=tool_data["category"],
                    description=tool_data["description"],
                    icon=tool_data["icon"],
                    route_url=tool_data.get("route_url"),
                    is_enabled=True,
                    sort_order=idx + 1,
                    created_at=datetime.utcnow()
                )
                session.add(tool)
            session.commit()
            print(f"[Admin Service] Đã khởi tạo {len(DEFAULT_TOOLS)} công cụ vào database.")

        # 3. Seed cấu hình SystemSetting
        for key, (val, desc_text) in DEFAULT_SETTINGS.items():
            setting = session.query(SystemSetting).filter(SystemSetting.key == key).first()
            if not setting:
                new_setting = SystemSetting(
                    key=key,
                    value=val,
                    description=desc_text,
                    updated_at=datetime.utcnow()
                )
                session.add(new_setting)
        session.commit()

    except Exception as e:
        session.rollback()
        print(f"[Admin Service Warning] Lỗi khi seed initial data: {e}")


# ==============================================================================
# 2. GHI NHẬT KÝ SỬ DỤNG CÔNG CỤ (LOGGING)
# ==============================================================================

def log_tool_usage(
    tool_slug: str,
    user_id: Optional[int] = None,
    status: str = 'success',
    file_size: int = 0,
    duration_ms: int = 0,
    ip_address: Optional[str] = None,
    error_message: Optional[str] = None
) -> Optional[ToolUsageLog]:
    """
    Ghi nhận một lượt sử dụng công cụ vào CSDL phục vụ thống kê lưu lượng.
    Có thể gọi từ bất kỳ API công cụ PDF, Ảnh hay Tiện ích nào.
    """
    try:
        session = db_session()
        log_entry = ToolUsageLog(
            tool_slug=tool_slug,
            user_id=user_id,
            status=status,
            file_size=max(0, file_size),
            duration_ms=max(0, duration_ms),
            ip_address=ip_address,
            error_message=error_message,
            created_at=datetime.utcnow()
        )
        session.add(log_entry)
        session.commit()
        return log_entry
    except Exception as e:
        print(f"[Logging Warning] Không thể ghi nhận tool usage log: {e}")
        return None


# ==============================================================================
# 3. THỐNG KÊ DASHBOARD TỔNG QUAN
# ==============================================================================

def get_admin_dashboard_metrics() -> Dict[str, Any]:
    """
    Lấy các chỉ số KPI thực tế từ CSDL cho Bảng điều khiển (Dashboard).
    """
    session = db_session()
    now = datetime.utcnow()
    today_start = datetime(now.year, now.month, now.day, 0, 0, 0)

    # 1. Tổng người dùng
    total_users = session.query(func.count(User.id)).scalar() or 0
    active_users = session.query(func.count(User.id)).filter(User.is_active == True).scalar() or 0

    # 2. Xử lý hôm nay (Lượt dùng trong ngày)
    today_requests = session.query(func.count(ToolUsageLog.id)).filter(
        ToolUsageLog.created_at >= today_start
    ).scalar() or 0

    # 3. Tiết kiệm lưu trữ & Tổng dung lượng file
    total_file_size = session.query(func.sum(UserFile.file_size)).scalar() or 0
    total_files = session.query(func.count(UserFile.id)).scalar() or 0
    # Ước tính dung lượng nén tiết kiệm (khoảng 60% dữ liệu gốc)
    saved_size_estimated = int(total_file_size * 1.5)

    # 4. Tỷ lệ thành công toàn hệ thống
    total_logs = session.query(func.count(ToolUsageLog.id)).scalar() or 1
    success_logs = session.query(func.count(ToolUsageLog.id)).filter(
        ToolUsageLog.status == 'success'
    ).scalar() or 0
    success_rate = round((success_logs / total_logs) * 100, 2) if total_logs > 0 else 100.0

    # 5. Hoạt động gần đây (5 bản ghi mới nhất)
    recent_logs = session.query(ToolUsageLog).order_by(
        ToolUsageLog.created_at.desc()
    ).limit(8).all()

    recent_activities = []
    # Bản đồ tên công cụ
    tools_map = {t.slug: t.title for t in session.query(ToolConfig).all()}

    for log in recent_logs:
        tool_name = tools_map.get(log.tool_slug, log.tool_slug)
        user_display = "Khách vãng lai"
        if log.user_id:
            user_obj = session.query(User).filter(User.id == log.user_id).first()
            if user_obj:
                user_display = user_obj.email.split('@')[0].capitalize()

        recent_activities.append({
            'tool_title': tool_name,
            'user_display': user_display,
            'file_size_formatted': format_size(log.file_size),
            'status': log.status,
            'duration_sec': round(log.duration_ms / 1000.0, 2) if log.duration_ms else 0.5,
            'created_at_formatted': log.created_at.strftime('%H:%M:%S - %d/%m/%Y')
        })

    return {
        'total_users': total_users,
        'active_users': active_users,
        'today_requests': today_requests,
        'total_files': total_files,
        'total_file_size_formatted': format_size(total_file_size),
        'saved_storage_formatted': format_size(saved_size_estimated),
        'success_rate': success_rate,
        'recent_activities': recent_activities
    }


# ==============================================================================
# 4. BÁO CÁO & THỐNG KÊ LƯU LƯỢNG THEO CHU KỲ (ANALYTICS)
# ==============================================================================

def get_analytics_data(period: str = '7days') -> Dict[str, Any]:
    """
    Tổng hợp dữ liệu lưu lượng và lượt dùng các công cụ theo chu kỳ:
    - 'today': Hôm nay (nhóm theo các khung giờ trong ngày)
    - '7days': 7 ngày qua (nhóm theo từng ngày)
    - '30days': 30 ngày qua (nhóm theo từng ngày)
    - 'month': Tháng này (nhóm theo các mốc tuần/ngày)
    - 'year': Năm nay (nhóm theo 12 tháng)
    """
    session = db_session()
    now = datetime.utcnow()

    # Xác định mốc thời gian bắt đầu lọc
    if period == 'today':
        start_date = datetime(now.year, now.month, now.day, 0, 0, 0)
        group_mode = 'hourly'
        period_label = "Hôm nay"
    elif period == '7days':
        start_date = now - timedelta(days=7)
        group_mode = 'daily_7'
        period_label = "7 ngày qua"
    elif period == '30days':
        start_date = now - timedelta(days=30)
        group_mode = 'daily_30'
        period_label = "30 ngày qua"
    elif period == 'month':
        start_date = datetime(now.year, now.month, 1, 0, 0, 0)
        group_mode = 'month_days'
        period_label = f"Tháng {now.month}/{now.year}"
    elif period == 'year':
        start_date = datetime(now.year, 1, 1, 0, 0, 0)
        group_mode = 'monthly'
        period_label = f"Năm {now.year}"
    else:
        start_date = now - timedelta(days=7)
        group_mode = 'daily_7'
        period_label = "7 ngày qua"

    # Lọc danh sách log trong khoảng thời gian
    logs = session.query(ToolUsageLog).filter(
        ToolUsageLog.created_at >= start_date
    ).order_by(ToolUsageLog.created_at.asc()).all()

    # Tổng hợp các chỉ số KPI theo chu kỳ
    total_requests = len(logs)
    total_bandwidth_bytes = sum(log.file_size for log in logs)
    success_count = sum(1 for log in logs if log.status == 'success')
    success_rate = round((success_count / total_requests * 100), 1) if total_requests > 0 else 100.0
    total_duration = sum(log.duration_ms for log in logs)
    avg_duration_ms = int(total_duration / total_requests) if total_requests > 0 else 0
    avg_duration_sec = round(avg_duration_ms / 1000.0, 2)

    # 1. Dựng mốc thời gian và nhóm dữ liệu cho biểu đồ Thời gian (Line/Area Chart)
    labels = []
    counts_map = {}
    bandwidth_map = {}

    if group_mode == 'hourly':
        # 8 mốc khung giờ hôm nay: 00:00, 03:00, 06:00, 09:00, 12:00, 15:00, 18:00, 21:00
        for h in range(0, 24, 3):
            label = f"{h:02d}:00"
            labels.append(label)
            counts_map[label] = 0
            bandwidth_map[label] = 0

        for log in logs:
            hour_bucket = (log.created_at.hour // 3) * 3
            bucket_label = f"{hour_bucket:02d}:00"
            if bucket_label in counts_map:
                counts_map[bucket_label] += 1
                bandwidth_map[bucket_label] += round(log.file_size / (1024 * 1024), 2)

    elif group_mode in ('daily_7', 'daily_30', 'month_days'):
        num_days = 7 if group_mode == 'daily_7' else (30 if group_mode == 'daily_30' else (now.day))
        for d in range(num_days - 1, -1, -1):
            day_target = now - timedelta(days=d)
            label = day_target.strftime('%d/%m')
            labels.append(label)
            counts_map[label] = 0
            bandwidth_map[label] = 0

        for log in logs:
            label = log.created_at.strftime('%d/%m')
            if label in counts_map:
                counts_map[label] += 1
                bandwidth_map[label] += round(log.file_size / (1024 * 1024), 2)

    elif group_mode == 'monthly':
        for m in range(1, 13):
            label = f"T{m}"
            labels.append(label)
            counts_map[label] = 0
            bandwidth_map[label] = 0

        for log in logs:
            label = f"T{log.created_at.month}"
            if label in counts_map:
                counts_map[label] += 1
                bandwidth_map[label] += round(log.file_size / (1024 * 1024), 2)

    chart_time_series = {
        'labels': labels,
        'counts': [counts_map.get(lbl, 0) for lbl in labels],
        'bandwidth_mb': [round(bandwidth_map.get(lbl, 0), 2) for lbl in labels]
    }

    # 2. Phân bổ lượt dùng theo từng công cụ (Doughnut Chart)
    tool_counts = {}
    tool_bandwidth = {}
    tool_success = {}
    tool_durations = {}

    for log in logs:
        s = log.tool_slug
        tool_counts[s] = tool_counts.get(s, 0) + 1
        tool_bandwidth[s] = tool_bandwidth.get(s, 0) + log.file_size
        tool_durations[s] = tool_durations.get(s, 0) + log.duration_ms
        if log.status == 'success':
            tool_success[s] = tool_success.get(s, 0) + 1

    # Lấy thông tin chi tiết tên và icon của công cụ từ DB
    all_tools = {t.slug: t for t in session.query(ToolConfig).all()}

    # Sắp xếp top công cụ nhiều lượt dùng nhất
    sorted_tools = sorted(tool_counts.items(), key=lambda item: item[1], reverse=True)
    
    top_tool_labels = []
    top_tool_counts = []
    top_tool_percentages = []

    for slug, count in sorted_tools[:6]:
        tool_obj = all_tools.get(slug)
        title = tool_obj.title if tool_obj else slug
        top_tool_labels.append(title)
        top_tool_counts.append(count)
        pct = round((count / total_requests * 100), 1) if total_requests > 0 else 0
        top_tool_percentages.append(pct)

    chart_tool_distribution = {
        'labels': top_tool_labels,
        'counts': top_tool_counts,
        'percentages': top_tool_percentages
    }

    # 3. Danh sách bảng thống kê chi tiết từng công cụ
    table_tools = []
    for slug, count in sorted_tools:
        tool_obj = all_tools.get(slug)
        title = tool_obj.title if tool_obj else slug
        category = tool_obj.category.upper() if tool_obj else "PDF"
        is_enabled = tool_obj.is_enabled if tool_obj else True
        bw = tool_bandwidth.get(slug, 0)
        succ = tool_success.get(slug, 0)
        rate = round((succ / count * 100), 1) if count > 0 else 100.0
        dur_avg = round((tool_durations.get(slug, 0) / count) / 1000.0, 2) if count > 0 else 0.5

        table_tools.append({
            'slug': slug,
            'title': title,
            'category': category,
            'count': count,
            'bandwidth_formatted': format_size(bw),
            'avg_duration_sec': dur_avg,
            'success_rate': rate,
            'is_enabled': is_enabled
        })

    # Nếu chu kỳ chưa có công cụ nào trong log, lấy danh sách công cụ mặc định
    if not table_tools:
        for t in list(all_tools.values())[:10]:
            table_tools.append({
                'slug': t.slug,
                'title': t.title,
                'category': t.category.upper(),
                'count': 0,
                'bandwidth_formatted': "0 B",
                'avg_duration_sec': 0.65,
                'success_rate': 100.0,
                'is_enabled': t.is_enabled
            })

    return {
        'period': period,
        'period_label': period_label,
        'total_requests': total_requests,
        'total_bandwidth_formatted': format_size(total_bandwidth_bytes),
        'total_bandwidth_mb': round(total_bandwidth_bytes / (1024 * 1024), 2),
        'success_rate': success_rate,
        'avg_duration_ms': avg_duration_ms,
        'avg_duration_sec': avg_duration_sec,
        'time_series': chart_time_series,
        'tool_distribution': chart_tool_distribution,
        'tools_table': table_tools
    }


# ==============================================================================
# 5. QUẢN LÝ NGƯỜI DÙNG (USERS CRUD)
# ==============================================================================

def get_admin_users_list(search: str = '', page: int = 1, per_page: int = 50) -> Dict[str, Any]:
    """Lấy danh sách người dùng từ CSDL kèm bộ lọc tìm kiếm và phân trang."""
    session = db_session()
    query = session.query(User)

    if search:
        search_pattern = f"%{search.strip().lower()}%"
        query = query.filter(User.email.ilike(search_pattern))

    total = query.count()
    users = query.order_by(User.id.desc()).offset((page - 1) * per_page).limit(per_page).all()

    return {
        'total': total,
        'page': page,
        'per_page': per_page,
        'users': [u.to_dict() for u in users]
    }


def toggle_user_status(user_id: int) -> Tuple[bool, str, bool]:
    """Khóa hoặc Mở khóa tài khoản người dùng."""
    session = db_session()
    user = session.query(User).filter(User.id == user_id).first()
    if not user:
        return False, "Không tìm thấy người dùng.", False

    user.is_active = not user.is_active
    session.commit()
    status_text = "được kích hoạt" if user.is_active else "bị tạm khóa"
    return True, f"Tài khoản {user.email} đã {status_text}.", user.is_active


def change_user_role(user_id: int, new_role: str) -> Tuple[bool, str]:
    """Thay đổi vai trò người dùng ('admin' hoặc 'user')."""
    if new_role not in ('admin', 'user'):
        return False, "Vai trò không hợp lệ."

    session = db_session()
    user = session.query(User).filter(User.id == user_id).first()
    if not user:
        return False, "Không tìm thấy người dùng."

    user.role = new_role
    session.commit()
    return True, f"Đã cập nhật vai trò cho {user.email} thành {new_role}."


# ==============================================================================
# 6. QUẢN LÝ TỆP TIN (FILES CRUD)
# ==============================================================================

def get_admin_files_list(search: str = '', limit: int = 100) -> List[Dict[str, Any]]:
    """Lấy danh sách tệp tin xử lý của toàn bộ hệ thống từ UserFile."""
    session = db_session()
    query = session.query(UserFile).join(User, UserFile.user_id == User.id, isouter=True)

    if search:
        pattern = f"%{search.strip().lower()}%"
        query = query.filter(
            (UserFile.file_name.ilike(pattern)) |
            (UserFile.original_name.ilike(pattern)) |
            (UserFile.tool_title.ilike(pattern))
        )

    files = query.order_by(UserFile.created_at.desc()).limit(limit).all()
    results = []
    for f in files:
        data = f.to_dict()
        data['user_email'] = f.user.email if f.user else "Khách vãng lai"
        results.append(data)
    return results


def delete_file_admin(file_id: int) -> Tuple[bool, str]:
    """Xóa file thực tế khỏi đĩa cứng và bản ghi CSDL."""
    session = db_session()
    user_file = session.query(UserFile).filter(UserFile.id == file_id).first()
    if not user_file:
        return False, "Không tìm thấy tệp tin cần xóa."

    # Xóa file vật lý trên đĩa
    if user_file.file_path and os.path.exists(user_file.file_path):
        try:
            os.remove(user_file.file_path)
        except Exception as e:
            print(f"[File Delete Warning] Không thể xóa tệp vật lý {user_file.file_path}: {e}")

    session.delete(user_file)
    session.commit()
    return True, f"Đã xóa vĩnh viễn tệp '{user_file.file_name}' khỏi hệ thống."


# ==============================================================================
# 7. QUẢN LÝ CÔNG CỤ (TOOLS CRUD)
# ==============================================================================

def get_admin_tools_list() -> List[Dict[str, Any]]:
    """Lấy danh sách tất cả các công cụ hệ thống."""
    session = db_session()
    tools = session.query(ToolConfig).order_by(ToolConfig.sort_order.asc(), ToolConfig.id.asc()).all()
    return [t.to_dict() for t in tools]


def toggle_tool_status(slug: str, is_enabled: Optional[bool] = None, disabled_reason: Optional[str] = None) -> Tuple[bool, str, bool, Optional[str]]:
    """Bật hoặc Tắt trạng thái hoạt động của một công cụ trong DB, kèm lý do thông báo khi tắt."""
    session = db_session()
    tool = session.query(ToolConfig).filter(ToolConfig.slug == slug).first()
    if not tool:
        return False, f"Không tìm thấy công cụ '{slug}'.", False, None

    if is_enabled is not None:
        tool.is_enabled = is_enabled
    else:
        tool.is_enabled = not tool.is_enabled

    if not tool.is_enabled and disabled_reason:
        tool.disabled_reason = disabled_reason.strip()
    elif tool.is_enabled:
        tool.disabled_reason = None

    session.commit()
    status_text = "Đã BẬT" if tool.is_enabled else "Đã TẮT"
    return True, f"{status_text} công cụ '{tool.title}'.", tool.is_enabled, tool.disabled_reason


def get_disabled_tools_map() -> Dict[str, str]:
    """Lấy danh sách các công cụ đang bị tạm tắt kèm thông báo hiển thị cho người dùng."""
    session = db_session()
    tools = session.query(ToolConfig).filter(ToolConfig.is_enabled == False).all()
    result = {}
    for t in tools:
        reason = t.disabled_reason or "Tính năng này hiện đang được tạm dừng để bảo trì nâng cấp, vui lòng quay lại sau."
        result[t.slug] = reason
        if t.route_url:
            result[t.route_url] = reason
    return result


# ==============================================================================
# 8. CẤU HÌNH HỆ THỐNG (SYSTEM SETTINGS)
# ==============================================================================

def get_system_settings_dict() -> Dict[str, str]:
    """Lấy từ điển các cài đặt cấu hình hệ thống."""
    session = db_session()
    settings = session.query(SystemSetting).all()
    return {s.key: s.value for s in settings}


def save_system_settings(settings_dict: Dict[str, str]) -> bool:
    """Lưu nhiều cài đặt hệ thống vào CSDL."""
    session = db_session()
    try:
        for key, value in settings_dict.items():
            setting = session.query(SystemSetting).filter(SystemSetting.key == key).first()
            if setting:
                setting.value = str(value)
                setting.updated_at = datetime.utcnow()
            else:
                new_setting = SystemSetting(
                    key=key,
                    value=str(value),
                    description="Cấu hình hệ thống",
                    updated_at=datetime.utcnow()
                )
                session.add(new_setting)
        session.commit()
        return True
    except Exception as e:
        session.rollback()
        print(f"[Settings Error] Lỗi lưu cấu hình: {e}")
        return False
