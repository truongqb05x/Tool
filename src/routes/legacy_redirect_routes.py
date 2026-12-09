"""
=========================================================
CHUYỂN HƯỚNG 301 URL CŨ & XỬ LÝ 404 - LEGACY_REDIRECT_ROUTES.PY
Tự động chuyển hướng vĩnh viễn (HTTP 301) các URL cũ còn lưu trên Google:
- URL có tiền tố danh mục cũ: /pdf/<slug>, /anh/<slug>, /txt/<slug>, /van-ban/<slug>, /developer/<slug>
- URL các công cụ đã xóa hoặc gộp: chuyển về công cụ thay thế phù hợp hoặc trang danh mục cha
- Trang lỗi 404 đồng nhất giao diện ToolHub (hoặc JSON cho API)
=========================================================
"""

from flask import request, redirect, render_template, jsonify
from .pdf.view_routes import PDF_TOOLS
from .anh.view_routes import IMAGE_TOOLS, LEGACY_ALIASES
from .txt_routes import TXT_TOOLS
from .text_routes import ALL_TEXT_TOOLS
from .developer_routes import DEVELOPER_TOOLS

LEGACY_CATEGORY_PREFIXES = ('pdf', 'anh', 'txt', 'van-ban', 'developer')

SKIP_PREFIXES = (
    '/static/',
    '/api/',
    '/txt/api/',
    '/txt/download/',
    '/download/',
    '/download-anh/',
    '/admin/',
)

# Tập hợp tất cả slug công cụ đang hoạt động ở root
ACTIVE_TOOL_SLUGS = (
    {t[0] for t in PDF_TOOLS}
    | {t[0] for t in IMAGE_TOOLS}
    | set(LEGACY_ALIASES.keys())
    | {t[0] for t in TXT_TOOLS}
    | {t[0] for t in ALL_TEXT_TOOLS}
    | {t[0] for t in DEVELOPER_TOOLS}
)

# Bản đồ chuyển hướng các công cụ đã xóa / gộp về công cụ tương đương hoặc trang danh mục
REMOVED_TOOL_REDIRECTS = {
    # Ảnh đã xóa
    'tao-anh-che': '/anh',
    'thay-doi-kich-thuoc': '/anh',
    'thay-doi-kich-thuoc-anh': '/anh',
    'chinh-sua-anh': '/anh',

    # TXT đã xóa
    'xoa-noi-dung-file-txt': '/txt',
    'nen-file-txt': '/txt',
    'doi-ten-hang-loat-file-txt': '/txt',
    'csv-sang-txt': '/txt',
    'utf-8-sang-ansi': '/sua-loi-encoding-txt',
    'ansi-sang-utf-8': '/sua-loi-encoding-txt',
    'utf-8-sang-utf-8-bom': '/sua-loi-encoding-txt',

    # Văn bản & Danh sách đã gộp / xóa
    'dem-ky-tu': '/dem-tu',
    'dem-dong': '/dem-tu',
    'dem-cau': '/dem-tu',
    'dem-doan-van': '/dem-tu',
    'chuyen-chu-hoa': '/chuyen-chu-thuong',
    'viet-hoa-chu-cai-dau': '/chuyen-chu-thuong',
    'viet-hoa-dau-moi-tu': '/chuyen-chu-thuong',
    'sap-xep-dong-a-z': '/sap-xep-danh-sach',
    'sap-xep-dong-z-a': '/sap-xep-danh-sach',
    'sap-xep-dong-theo-do-dai': '/sap-xep-danh-sach',
    'them-dau-phay-vao-danh-sach': '/them-hau-to-tung-dong',
    'them-dau-cham-phay-vao-danh-sach': '/them-hau-to-tung-dong',
    'xoa-phan-tu-trung-lap': '/loai-bo-dong-trung-lap',
    'dao-nguoc-danh-sach': '/dao-nguoc-tung-dong',
    'so-sanh-hai-danh-sach': '/so-sanh-van-ban',
    'kiem-tra-van-ban-trung-lap': '/so-sanh-van-ban',
    'loc-danh-sach': '/loc-dong-chua-tu-khoa',
    'tim-va-thay-the': '/van-ban',
    'dao-nguoc-van-ban': '/dao-nguoc-tung-dong',
    'tao-van-ban-lorem-ipsum': '/van-ban',
    'chuyen-van-ban-sang-markdown': '/van-ban',
    'chuyen-markdown-sang-van-ban-thuan': '/van-ban',
}


def _build_target_url(target_path: str) -> str:
    if request.query_string:
        qs = request.query_string.decode('utf-8', errors='ignore')
        if qs:
            return f"{target_path}?{qs}"
    return target_path


def register_legacy_redirects(app):
    """Đăng ký middleware chuyển hướng 301 và trang xử lý lỗi 404."""

    @app.before_request
    def handle_legacy_redirects():
        if request.method not in ('GET', 'HEAD'):
            return None

        path = request.path or '/'
        if path.startswith(SKIP_PREFIXES):
            return None

        stripped = path.strip('/')
        if not stripped:
            return None

        parts = stripped.split('/')

        # Trường hợp 1: URL có tiền tố danh mục cũ (/pdf/<slug>, /anh/<slug>, /txt/<slug>, /van-ban/<slug>, /developer/<slug>)
        if len(parts) == 2 and parts[0] in LEGACY_CATEGORY_PREFIXES:
            sub = parts[1]
            if sub in ('', 'index.html'):
                return None

            slug = sub[:-5] if sub.endswith('.html') else sub
            if slug in REMOVED_TOOL_REDIRECTS:
                return redirect(_build_target_url(REMOVED_TOOL_REDIRECTS[slug]), code=301)
            if slug in ACTIVE_TOOL_SLUGS:
                return redirect(_build_target_url(f'/{slug}'), code=301)
            return None

        # Trường hợp 2: URL không có tiền tố nhưng thuộc công cụ đã xóa/gộp (/<removed_slug> hoặc /<removed_slug>.html)
        if len(parts) == 1:
            slug = parts[0][:-5] if parts[0].endswith('.html') else parts[0]
            if slug in REMOVED_TOOL_REDIRECTS:
                return redirect(_build_target_url(REMOVED_TOOL_REDIRECTS[slug]), code=301)

        return None

    @app.errorhandler(404)
    def handle_not_found(err):
        path = request.path or ''
        if path.startswith(('/api/', '/txt/api/', '/admin/api/')):
            return jsonify({
                'status': 'error',
                'success': False,
                'message': 'Không tìm thấy tài nguyên hoặc API yêu cầu.'
            }), 404
        return render_template('404.html'), 404
