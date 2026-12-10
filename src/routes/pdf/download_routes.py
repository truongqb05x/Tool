"""
=========================================================
DOWNLOAD ROUTES CHO TỆP PDF - DOWNLOAD_ROUTES.PY
Stream trực tiếp tệp kết quả từ Google Drive về máy người dùng.
=========================================================
"""

import io
import os
from flask import jsonify, send_file
from ...services.drive_storage import get_drive_storage


def download_pdf_result(task_id, filename):
    """Tải tệp kết quả từ Google Drive (task_id là drive_file_id) và stream về client."""
    file_bytes = get_drive_storage().download_bytes(task_id)
    if file_bytes is None:
        return jsonify({'status': 'error', 'message': 'Tệp không tồn tại hoặc phiên tải đã hết hạn.'}), 404

    ext = os.path.splitext(filename)[1].lower()
    mimetypes_map = {
        '.pdf': 'application/pdf',
        '.zip': 'application/zip',
        '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        '.pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
        '.json': 'application/json',
    }
    target_mimetype = mimetypes_map.get(ext, 'application/octet-stream')

    return send_file(
        io.BytesIO(file_bytes),
        as_attachment=True,
        download_name=filename,
        mimetype=target_mimetype
    )


def register_download_routes(bp):
    """Đăng ký route tải file PDF vào blueprint."""
    bp.add_url_rule('/download/<task_id>/<path:filename>', view_func=download_pdf_result, methods=['GET'])
