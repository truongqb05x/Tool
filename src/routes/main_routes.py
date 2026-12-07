from flask import (
    Blueprint,
    render_template,
    send_from_directory,
    current_app,
    jsonify,
    request,
    Response,
    session
)
from ..database import db_session, Feedback
from ..services.sitemap_service import (
    generate_sitemap_xml,
    generate_robots_txt,
    get_all_sitemap_urls
)

main_bp = Blueprint('main', __name__)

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


@main_bp.route('/gop-y', methods=['GET'])
def gop_y():
    """Trang gửi báo lỗi và góp ý từ người dùng."""
    return render_template('gop-y.html')


@main_bp.route('/api/feedback', methods=['POST'])
def api_submit_feedback():
    """Tiếp nhận và lưu trữ báo lỗi / góp ý vào cơ sở dữ liệu."""
    payload = request.get_json(silent=True) or request.form

    feedback_type = (payload.get('feedback_type') or 'bug').strip().lower()
    if feedback_type not in ('bug', 'suggestion', 'other'):
        feedback_type = 'other'

    tool_name = (payload.get('tool_name') or '').strip()[:120]
    extra_info = (payload.get('extra_info') or '').strip()[:255]
    subject = (payload.get('subject') or '').strip()
    message = (payload.get('message') or '').strip()
    contact_email = (payload.get('contact_email') or '').strip()[:255]
    page_url = (payload.get('page_url') or request.referrer or '').strip()[:300]

    if len(subject) < 3:
        return jsonify({'status': 'error', 'message': 'Vui lòng nhập tiêu đề tối thiểu 3 ký tự.'}), 400
    if len(subject) > 200:
        return jsonify({'status': 'error', 'message': 'Tiêu đề không được vượt quá 200 ký tự.'}), 400
    if len(message) < 10:
        return jsonify({'status': 'error', 'message': 'Vui lòng mô tả chi tiết tối thiểu 10 ký tự.'}), 400
    if len(message) > 5000:
        return jsonify({'status': 'error', 'message': 'Nội dung mô tả không được vượt quá 5000 ký tự.'}), 400
    if contact_email and ('@' not in contact_email or '.' not in contact_email.split('@')[-1]):
        return jsonify({'status': 'error', 'message': 'Địa chỉ email liên hệ không hợp lệ.'}), 400

    user_id = session.get('user_id')
    if not user_id:
        auth_id = payload.get('user_id')
        if auth_id and str(auth_id).isdigit():
            user_id = int(auth_id)

    db = db_session()
    try:
        item = Feedback(
            user_id=user_id,
            feedback_type=feedback_type,
            tool_name=tool_name or None,
            extra_info=extra_info or None,
            subject=subject,
            message=message,
            contact_email=contact_email or None,
            page_url=page_url or None,
            status='new'
        )
        db.add(item)
        db.commit()
        return jsonify({
            'status': 'success',
            'message': 'Cảm ơn bạn! Phản hồi của bạn đã được gửi thành công.',
            'data': item.to_dict()
        }), 201
    except Exception as e:
        db.rollback()
        current_app.logger.error(f"Lỗi khi lưu phản hồi: {e}", exc_info=True)
        return jsonify({'status': 'error', 'message': 'Không thể lưu phản hồi lúc này. Vui lòng thử lại sau.'}), 500
    finally:
        db.close()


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


@main_bp.route('/google776e720ad8b8e899.html', methods=['GET'])
def google_site_verification():
    """Trang xác minh quyền sở hữu Google Search Console."""
    return render_template('google776e720ad8b8e899.html')
