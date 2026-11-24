"""
Thư mục Services: Nơi tập trung toàn bộ tầng nghiệp vụ (Business Logic Layer).
Bao gồm:
- user_service: Xử lý nghiệp vụ người dùng, đăng ký, đăng nhập và tài khoản.
- pdf_service: Thuật toán nén, gộp, tách, chuyển đổi PDF.
- image_service: Thuật toán cắt, xoay, tách nền, chỉnh màu ảnh.
- qr_service: Thuật toán sinh mã QR và tùy biến đồ họa.
"""

from .user_service import (
    create_user,
    authenticate_user,
    get_user_by_email,
    get_user_by_id,
    validate_email
)
from .admin_service import (
    seed_initial_data,
    log_tool_usage,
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
from .image import (
    ImageService,
    compress_image,
    resize_image,
    crop_image,
    convert_to_jpg,
    convert_from_jpg
)

