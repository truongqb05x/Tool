from flask import (
    Blueprint,
    render_template,
    send_from_directory,
    current_app,
    jsonify,
    request,
    Response
)
from ..services.sitemap_service import (
    generate_sitemap_xml,
    generate_robots_txt,
    get_all_sitemap_urls
)

main_bp = Blueprint('main', __name__)

@main_bp.app_context_processor
def inject_tool_status():
    """Inject danh sách các công cụ bị tắt vào tất cả các template Jinja2."""
    try:
        from ..services.admin_service import get_disabled_tools_map
        return {'disabled_tools_map': get_disabled_tools_map()}
    except Exception:
        return {'disabled_tools_map': {}}

@main_bp.route('/api/tools/status', methods=['GET'])
def get_tools_status_api():
    """API trả về danh sách các công cụ bị tạm dừng để frontend cập nhật hiển thị."""
    from ..services.admin_service import get_disabled_tools_map
    return jsonify({
        'success': True,
        'disabled_tools': get_disabled_tools_map()
    })

@main_bp.route('/uploads/<path:filename>')
def uploaded_file(filename):
    """Phục vụ file từ thư mục uploads (logo, tài liệu tĩnh)."""
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)

@main_bp.route('/')
def index():
    """Trang chủ ToolHub."""
    return render_template('index.html')

@main_bp.route('/trogiup')
def trogiup():
    """Trung tâm trợ giúp & FAQ."""
    return render_template('trogiup.html')

@main_bp.route('/dieukhoan')
def dieukhoan():
    """Điều khoản sử dụng & Chính sách bảo mật."""
    return render_template('dieukhoan.html')

@main_bp.route('/chon-file')
def chon_file():
    """Trang chọn file dự phòng."""
    return render_template('chon-file.html')

@main_bp.route('/xuly')
def xuly():
    """Trang xử lý file dự phòng."""
    return render_template('xuly.html')


# ==============================================================================
# SITEMAP & SEO ROUTES
# ==============================================================================

@main_bp.route('/sitemap.xml', methods=['GET'])
def sitemap_xml():
    """Tạo sitemap.xml động chuẩn Google và Bing Webmaster."""
    base_url = request.url_root.rstrip('/')
    xml_content = generate_sitemap_xml(base_url)
    return Response(xml_content, mimetype='application/xml; charset=utf-8')


@main_bp.route('/robots.txt', methods=['GET'])
def robots_txt():
    """Trả về file robots.txt chuẩn SEO cho máy chủ tìm kiếm."""
    base_url = request.url_root.rstrip('/')
    txt_content = generate_robots_txt(base_url)
    return Response(txt_content, mimetype='text/plain; charset=utf-8')


@main_bp.route('/sitemap', methods=['GET'])
@main_bp.route('/sitemap.html', methods=['GET'])
def sitemap_html():
    """Trang Sơ đồ trang web (HTML Sitemap) trực quan cho người dùng và SEO."""
    base_url = request.url_root.rstrip('/')
    urls = get_all_sitemap_urls(base_url)
    return render_template('sitemap.html', urls=urls)
