"""
=========================================================
LOGIC XỬ LÝ THÊM SỐ TRANG PDF - THEM_SO_TRANG_PDF.PY
Tiếp nhận file PDF và các tham số cấu hình đánh số trang
Chèn số trang bằng PyMuPDF và hỗ trợ lưu vào tài khoản
=========================================================
"""

import os
import uuid
import tempfile
from werkzeug.utils import secure_filename
from flask import request, jsonify, current_app, session
from ...services.pdf import PdfService
from ...services.user_service import get_user_by_id
from ...services.user_file_service import save_user_file
from ...services.drive_storage import store_result_to_drive


def api_add_page_numbers():
    """API tiếp nhận file PDF và tham số đánh số trang."""
    file = request.files.get('file')
    if not file or not file.filename:
        files = request.files.getlist('files')
        if files and len(files) > 0:
            file = files[0]

    if not file or not file.filename.lower().endswith('.pdf'):
        return jsonify({
            'status': 'error',
            'message': 'Vui lòng chọn 1 tệp tài liệu định dạng PDF hợp lệ.'
        }), 400

    position = request.form.get('position', 'bottom-center').strip().lower()
    format_type = request.form.get('format_type', 'page_only').strip().lower()
    from_page = request.form.get('from_page', 1)
    start_number = request.form.get('start_number', 1)
    margin_level = request.form.get('margin_level', 'recommended').strip().lower()
    font_family = request.form.get('font_family', 'Arial').strip()
    font_size = request.form.get('font_size', 11)
    is_bold = request.form.get('is_bold', 'false').lower() in ('true', '1', 'yes')
    is_italic = request.form.get('is_italic', 'false').lower() in ('true', '1', 'yes')
    is_underline = request.form.get('is_underline', 'false').lower() in ('true', '1', 'yes')
    font_color = request.form.get('font_color', '#000000').strip()

    try:
        from_page = int(from_page)
    except (ValueError, TypeError):
        from_page = 1

    try:
        start_number = int(start_number)
    except (ValueError, TypeError):
        start_number = 1

    try:
        font_size = float(font_size)
    except (ValueError, TypeError):
        font_size = 11.0

    margin_map = {
        'small': 18.0,
        'recommended': 36.0,
        'standard': 36.0,
        'large': 54.0
    }
    margin = margin_map.get(margin_level, 36.0)
    # Nếu form truyền trực tiếp số margin
    custom_margin = request.form.get('margin')
    if custom_margin:
        try:
            margin = float(custom_margin)
        except (ValueError, TypeError):
            pass

    upload_dir = os.path.join(tempfile.gettempdir(), 'toolhub_pdf')
    numbered_dir = os.path.join(upload_dir, 'numbered_pages')
    temp_dir = os.path.join(numbered_dir, 'temp')
    os.makedirs(temp_dir, exist_ok=True)

    task_id = str(uuid.uuid4())
    safe_name = secure_filename(file.filename) or 'tailieu.pdf'
    base_name = os.path.splitext(safe_name)[0]
    download_name = f"{base_name}_da_danh_so.pdf"

    temp_input_path = os.path.join(temp_dir, f"{task_id}_{safe_name}")
    output_path = os.path.join(numbered_dir, f"{task_id}_numbered.pdf")

    try:
        file.save(temp_input_path)

        # Thực thi chèn số trang bằng PyMuPDF
        result = PdfService.add_page_numbers(
            temp_input_path,
            output_path,
            position=position,
            format_type=format_type,
            from_page=from_page,
            start_number=start_number,
            font_size=font_size,
            margin=margin,
            font_family=font_family,
            is_bold=is_bold,
            is_italic=is_italic,
            is_underline=is_underline,
            color_hex=font_color
        )

        # Kiểm tra đăng nhập
        user_id = session.get('user_id')
        if not user_id:
            auth_id = request.headers.get('X-User-Id') or request.form.get('user_id')
            if auth_id and str(auth_id).isdigit():
                user_id = int(auth_id)

        user = get_user_by_id(user_id) if user_id else None

        drive_file_id = None
        saved_in_account = False
        user_file_id = None
        download_url = None

        if user and user.is_active:
            drive_file_id = store_result_to_drive(output_path, 'pdf', download_name, user_id=user.id)

            user_file = save_user_file(
                user_id=user.id,
                original_name=file.filename,
                file_name=download_name,
                file_path=f'gdrive://{drive_file_id}',
                file_size=result['result_size'],
                file_type='pdf',
                tool_slug='them-so-trang-pdf',
                tool_title='Thêm số trang PDF',
                meta_dict={
                    'task_id': drive_file_id,
                    'total_pages': result['total_pages'],
                    'from_page': result['from_page'],
                    'position': result['position'],
                    'format_type': result['format_type'],
                    'result_size_formatted': result['result_size_formatted']
                }
            )
            saved_in_account = True
            user_file_id = user_file.id

        if not drive_file_id and os.path.exists(output_path):
            drive_file_id = store_result_to_drive(output_path, 'pdf', download_name)

        if not download_url:
            download_url = f"/download/{drive_file_id}/{download_name}"

        return jsonify({
            'status': 'success',
            'message': f"Đã đánh số trang thành công cho toàn bộ {result['total_pages']} trang!",
            'data': {
                'task_id': drive_file_id,
                'download_url': download_url,
                'download_name': download_name,
                'total_pages': result['total_pages'],
                'from_page': result['from_page'],
                'position': result['position'],
                'format_type': result['format_type'],
                'result_size': result['result_size'],
                'result_size_formatted': result['result_size_formatted'],
                'saved_in_account': saved_in_account,
                'user_file_id': user_file_id
            }
        })

    except Exception as e:
        current_app.logger.error(f"[THEM_SO_TRANG_PDF] Lỗi xử lý: {str(e)}", exc_info=True)
        return jsonify({
            'status': 'error',
            'message': f"Lỗi trong quá trình đánh số trang: {str(e)}"
        }), 500

    finally:
        # Dọn dẹp file tạm nguồn
        if os.path.exists(temp_input_path):
            try:
                os.remove(temp_input_path)
            except Exception:
                pass


def register_them_so_trang_pdf_routes(bp):
    """Đăng ký các route liên quan đến thêm số trang PDF."""
    bp.add_url_rule(
        '/api/them-so-trang-pdf',
        view_func=api_add_page_numbers,
        methods=['POST']
    )
