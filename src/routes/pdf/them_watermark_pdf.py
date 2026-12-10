"""
=========================================================
LOGIC XỬ LÝ THÊM WATERMARK PDF - THEM_WATERMARK_PDF.PY
Tiếp nhận file PDF và các tham số watermark (nội dung, góc xoay, độ mờ)
Chèn hình mờ bằng PyMuPDF và hỗ trợ lưu vào tài khoản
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


def api_add_watermark():
    """API tiếp nhận file PDF và tham số đóng dấu bản quyền watermark."""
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

    watermark_type = request.form.get('watermark_type', 'text').strip().lower()
    watermark_text = request.form.get('watermark_text', 'BẢN QUYỀN').strip()
    if not watermark_text:
        watermark_text = 'BẢN QUYỀN'

    position = request.form.get('position', 'middle-center').strip().lower()
    is_mosaic = request.form.get('is_mosaic', 'false').lower() in ('true', '1', 'yes')
    rotation = request.form.get('rotation', 45)
    opacity = request.form.get('opacity', 0.25)
    from_page = request.form.get('from_page', 1)
    to_page = request.form.get('to_page')
    layer = request.form.get('layer', 'over').strip().lower()
    color_hex = request.form.get('color_hex', '#888888').strip()
    font_family = request.form.get('font_family', 'Arial').strip()
    font_size = request.form.get('font_size', 36)
    is_bold = request.form.get('is_bold', 'false').lower() in ('true', '1', 'yes')
    is_italic = request.form.get('is_italic', 'false').lower() in ('true', '1', 'yes')
    is_underline = request.form.get('is_underline', 'false').lower() in ('true', '1', 'yes')

    try:
        rotation = int(rotation)
    except (ValueError, TypeError):
        rotation = 45

    try:
        opacity = float(opacity)
    except (ValueError, TypeError):
        opacity = 0.25

    try:
        from_page = int(from_page)
    except (ValueError, TypeError):
        from_page = 1

    try:
        to_page = int(to_page) if to_page else None
    except (ValueError, TypeError):
        to_page = None

    try:
        font_size = float(font_size)
    except (ValueError, TypeError):
        font_size = 36.0

    upload_dir = os.path.join(tempfile.gettempdir(), 'toolhub_pdf')
    watermarked_dir = os.path.join(upload_dir, 'watermarked')
    temp_dir = os.path.join(watermarked_dir, 'temp')
    os.makedirs(temp_dir, exist_ok=True)

    task_id = str(uuid.uuid4())
    safe_name = secure_filename(file.filename) or 'tailieu.pdf'
    base_name = os.path.splitext(safe_name)[0]
    download_name = f"{base_name}_watermark.pdf"

    temp_input_path = os.path.join(temp_dir, f"{task_id}_{safe_name}")
    output_path = os.path.join(watermarked_dir, f"{task_id}_watermark.pdf")

    temp_image_path = None
    watermark_image_file = request.files.get('watermark_image')
    if watermark_type == 'image' and watermark_image_file and watermark_image_file.filename:
        safe_img_name = secure_filename(watermark_image_file.filename) or 'watermark.png'
        temp_image_path = os.path.join(temp_dir, f"{task_id}_{safe_img_name}")
        watermark_image_file.save(temp_image_path)

    try:
        file.save(temp_input_path)

        # Thực thi chèn watermark bằng PyMuPDF
        result = PdfService.add_watermark(
            temp_input_path,
            output_path,
            watermark_type=watermark_type,
            watermark_text=watermark_text,
            watermark_image_path=temp_image_path,
            position=position,
            is_mosaic=is_mosaic,
            rotation=rotation,
            opacity=opacity,
            from_page=from_page,
            to_page=to_page,
            layer=layer,
            color_hex=color_hex,
            font_family=font_family,
            font_size=font_size,
            is_bold=is_bold,
            is_italic=is_italic,
            is_underline=is_underline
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
                tool_slug='them-watermark-pdf',
                tool_title='Thêm watermark PDF',
                meta_dict={
                    'task_id': drive_file_id,
                    'total_pages': result['total_pages'],
                    'watermark_text': result['watermark_text'],
                    'rotation': result['rotation'],
                    'opacity': result['opacity'],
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
            'message': f"Đã chèn dấu bản quyền thành công vào toàn bộ {result['total_pages']} trang!",
            'data': {
                'task_id': drive_file_id,
                'download_url': download_url,
                'download_name': download_name,
                'total_pages': result['total_pages'],
                'watermark_text': result['watermark_text'],
                'rotation': result['rotation'],
                'opacity': result['opacity'],
                'result_size': result['result_size'],
                'result_size_formatted': result['result_size_formatted'],
                'saved_in_account': saved_in_account,
                'user_file_id': user_file_id
            }
        })

    except Exception as e:
        current_app.logger.error(f"[THEM_WATERMARK_PDF] Lỗi xử lý: {str(e)}", exc_info=True)
        return jsonify({
            'status': 'error',
            'message': f"Lỗi trong quá trình chèn watermark: {str(e)}"
        }), 500

    finally:
        # Dọn dẹp file tạm nguồn và ảnh tạm nếu có
        if os.path.exists(temp_input_path):
            try:
                os.remove(temp_input_path)
            except Exception:
                pass
        if temp_image_path and os.path.exists(temp_image_path):
            try:
                os.remove(temp_image_path)
            except Exception:
                pass


def register_them_watermark_pdf_routes(bp):
    """Đăng ký các route liên quan đến thêm watermark PDF."""
    bp.add_url_rule(
        '/api/them-watermark-pdf',
        view_func=api_add_watermark,
        methods=['POST']
    )
