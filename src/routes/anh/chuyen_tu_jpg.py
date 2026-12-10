"""
=========================================================
LOGIC XỬ LÝ CHUYỂN TỪ JPG - CHUYEN_TU_JPG.PY
Tiếp nhận file JPG và chuyển sang PNG, WEBP, GIF, BMP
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


def api_convert_from_jpg():
    """API tiếp nhận file JPG và chuyển sang định dạng khác."""
    file = request.files.get('file')
    if not file or not file.filename:
        files = request.files.getlist('files')
        if files and len(files) > 0:
            file = files[0]

    if not file or not file.filename:
        return jsonify({
            'status': 'error',
            'success': False,
            'message': 'Vui lòng chọn 1 tệp JPG để chuyển đổi.'
        }), 400

    target_format = request.form.get('target_format', 'png').lower().strip()
    if target_format not in ['png', 'webp', 'gif', 'bmp']:
        target_format = 'png'

    converted_dir = os.path.join(tempfile.gettempdir(), 'toolhub_images')
    temp_dir = converted_dir
    os.makedirs(temp_dir, exist_ok=True)

    task_id = str(uuid.uuid4())
    safe_name = secure_filename(file.filename) or 'image.jpg'
    base_name = os.path.splitext(safe_name)[0]
    download_name = f"{base_name}.{target_format}"

    temp_input_path = os.path.join(temp_dir, f"{task_id}_{safe_name}")
    output_path = os.path.join(converted_dir, f"{task_id}.{target_format}")

    try:
        file.save(temp_input_path)

        result = ImageService.convert_from_jpg(
            input_path=temp_input_path,
            output_path=output_path,
            target_format=target_format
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
                        file_type=f"image/{target_format}",
                        file_size=result.get('result_size', 0),
                        category='image',
                        tool='chuyen-tu-jpg'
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
            'message': f"Đã chuyển đổi sang định dạng {target_format.upper()} thành công!",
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
            'message': f"Lỗi khi chuyển từ JPG: {str(e)}"
        }), 500


def register_chuyen_tu_jpg_routes(bp):
    """Đăng ký route API chuyển đổi từ JPG vào Blueprint."""
    bp.add_url_rule('/api/chuyen-tu-jpg', view_func=api_convert_from_jpg, methods=['POST'])
