"""
=========================================================
LOGIC XỬ LÝ CẮT ẢNH - CAT_ANH.PY
Tiếp nhận file ảnh và cắt theo vùng chọn pixel hoặc tỉ lệ khung hình
=========================================================
"""

import os
import uuid
import tempfile
from werkzeug.utils import secure_filename
from flask import request, jsonify, current_app, session
from ...services.image import ImageService
from ...services.user_service import get_user_by_id
from ...services.user_file_service import save_user_file
from ...services.drive_storage import store_result_to_drive


def api_crop_image():
    """API tiếp nhận file ảnh và thực hiện cắt xén."""
    file = request.files.get('file')
    if not file or not file.filename:
        files = request.files.getlist('files')
        if files and len(files) > 0:
            file = files[0]

    if not file or not file.filename:
        return jsonify({
            'status': 'error',
            'success': False,
            'message': 'Vui lòng chọn 1 tệp hình ảnh để cắt.'
        }), 400

    try:
        x = int(request.form.get('x', 0))
        y = int(request.form.get('y', 0))
        w = int(request.form.get('width', 0)) if request.form.get('width') else None
        h = int(request.form.get('height', 0)) if request.form.get('height') else None
    except (ValueError, TypeError):
        x, y, w, h = 0, 0, None, None

    aspect_ratio = request.form.get('aspect_ratio')

    converted_dir = os.path.join(tempfile.gettempdir(), 'toolhub_images')
    temp_dir = converted_dir
    os.makedirs(temp_dir, exist_ok=True)

    task_id = str(uuid.uuid4())
    safe_name = secure_filename(file.filename) or 'image.jpg'
    base_name, ext = os.path.splitext(safe_name)
    if not ext:
        ext = '.jpg'
    download_name = f"{base_name}_cropped{ext}"

    temp_input_path = os.path.join(temp_dir, f"{task_id}_{safe_name}")
    output_path = os.path.join(converted_dir, f"{task_id}{ext}")

    try:
        file.save(temp_input_path)

        result = ImageService.crop_image(
            input_path=temp_input_path,
            output_path=output_path,
            x=x,
            y=y,
            width=w,
            height=h,
            aspect_ratio=aspect_ratio
        )

        user_id = session.get('user_id')
        if not user_id:
            auth_header = request.headers.get('Authorization')
            if auth_header and auth_header.startswith('Bearer '):
                user_id = auth_header.split(' ')[1]

        drive_file_id = None
        saved_to_account = False
        user_info = None

        if user_id:
            try:
                user = get_user_by_id(user_id)
                if user:
                    drive_file_id = store_result_to_drive(output_path, 'images', download_name, user_id=user_id)
                    save_user_file(
                        user_id=user_id,
                        file_name=download_name,
                        file_path=f'gdrive://{drive_file_id}',
                        file_type='image/jpeg' if ext in ['.jpg', '.jpeg'] else 'image/png',
                        file_size=result.get('result_size', 0),
                        category='image',
                        tool='cat-anh'
                    )
                    saved_to_account = True
                    user_info = {'id': user.get('id'), 'name': user.get('name'), 'email': user.get('email')}
            except Exception as user_err:
                current_app.logger.warning(f"Lỗi khi lưu file vào tài khoản: {user_err}")

        try:
            if os.path.exists(temp_input_path):
                os.remove(temp_input_path)
        except Exception:
            pass

        if not drive_file_id and os.path.exists(output_path):
            drive_file_id = store_result_to_drive(output_path, 'images', download_name)

        return jsonify({
            'status': 'success',
            'success': True,
            'message': f"Đã cắt ảnh thành công sang kích thước {result.get('cropped_width')} x {result.get('cropped_height')} px.",
            'download_url': f"/download-anh/{drive_file_id}/{download_name}",
            'download_name': download_name,
            'task_id': drive_file_id,
            'data': result,
            'saved_to_account': saved_to_account,
            'user': user_info
        })

    except Exception as e:
        try:
            if os.path.exists(temp_input_path):
                os.remove(temp_input_path)
        except Exception:
            pass
        if not drive_file_id and os.path.exists(output_path):
            drive_file_id = store_result_to_drive(output_path, 'images', download_name)

        return jsonify({
            'status': 'error',
            'success': False,
            'message': f"Lỗi khi cắt ảnh: {str(e)}"
        }), 500


def register_cat_anh_routes(bp):
    """Đăng ký route API cắt ảnh vào Blueprint."""
    bp.add_url_rule('/api/cat-anh', view_func=api_crop_image, methods=['POST'])
