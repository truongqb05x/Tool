"""
=========================================================
DOWNLOAD ROUTES CHO HÌNH ẢNH - DOWNLOAD_ROUTES.PY
Stream trực tiếp tệp hình ảnh đã xử lý từ Google Drive về máy người dùng.
=========================================================
"""

import io
import os
from flask import jsonify, send_file
from ...services.drive_storage import get_drive_storage


def download_image_result(task_id, filename):
    """Tải tệp hình ảnh từ Google Drive (task_id là drive_file_id) và stream về client."""
    file_bytes = get_drive_storage().download_bytes(task_id)
    if file_bytes is None:
        return jsonify({'status': 'error', 'message': 'Tệp không tồn tại hoặc phiên tải đã hết hạn.'}), 404

    ext = os.path.splitext(filename)[1].lower()
    mimetypes_map = {
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.png': 'image/png',
        '.webp': 'image/webp',
        '.gif': 'image/gif',
        '.bmp': 'image/bmp',
        '.zip': 'application/zip',
    }
    mimetype = mimetypes_map.get(ext, 'application/octet-stream')

    return send_file(
        io.BytesIO(file_bytes),
        as_attachment=True,
        download_name=filename,
        mimetype=mimetype
    )


def register_download_routes(bp):
    """Đăng ký route tải file ảnh vào blueprint."""
    bp.add_url_rule('/download-anh/<task_id>/<path:filename>', view_func=download_image_result, methods=['GET'])
