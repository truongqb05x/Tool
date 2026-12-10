"""
=========================================================
LOGIC XỬ LÝ CHUYỂN ĐỔI WORD SANG PDF - WORD_SANG_PDF.PY
Tiếp nhận file Word (.docx, .doc), chuyển đổi sang PDF chuẩn
Bảo toàn định dạng văn bản, hỗ trợ lưu vào tài khoản
=========================================================
"""

import io
import os
import uuid
import tempfile
from werkzeug.utils import secure_filename
from flask import request, jsonify, current_app, session, send_file
from ...services.pdf import PdfService
from ...services.user_service import get_user_by_id
from ...services.user_file_service import save_user_file
from ...services.drive_storage import store_result_to_drive


def _extract_uploaded_word_file():
    """Kiểm tra và trích xuất tệp Word (.docx, .doc) hợp lệ từ request."""
    file = request.files.get('file')
    if not file or not file.filename:
        files = request.files.getlist('files')
        if files and len(files) > 0:
            file = files[0]

    if not file or not file.filename:
        return None, (jsonify({
            'status': 'error',
            'success': False,
            'message': 'Vui lòng chọn 1 tệp tài liệu Word (.docx, .doc).'
        }), 400)

    filename_lower = file.filename.lower()
    if not (filename_lower.endswith('.docx') or filename_lower.endswith('.doc')):
        return None, (jsonify({
            'status': 'error',
            'success': False,
            'message': 'Định dạng không được hỗ trợ. Vui lòng chọn tệp Word (.docx, .doc).'
        }), 400)

    return file, None


def api_word_to_pdf_preview():
    """Chuyển đổi tạm tệp Word sang PDF trong bộ nhớ để frontend render bản xem trước bằng PDF.js."""
    file, error_resp = _extract_uploaded_word_file()
    if error_resp:
        return error_resp

    upload_dir = os.path.join(tempfile.gettempdir(), 'toolhub_pdf')
    temp_dir = os.path.join(upload_dir, 'converted_pdf', 'temp')
    os.makedirs(temp_dir, exist_ok=True)

    task_id = str(uuid.uuid4())
    safe_name = secure_filename(file.filename) or 'tailieu.docx'
    base_name = os.path.splitext(safe_name)[0]

    temp_input_path = os.path.join(temp_dir, f"{task_id}_preview_{safe_name}")
    temp_output_path = os.path.join(temp_dir, f"{task_id}_preview.pdf")

    try:
        file.save(temp_input_path)
        PdfService.word_to_pdf(input_path=temp_input_path, output_path=temp_output_path)

        with open(temp_output_path, 'rb') as f:
            pdf_bytes = f.read()

        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype='application/pdf',
            as_attachment=False,
            download_name=f"{base_name}.pdf"
        )
    except ValueError as ve:
        return jsonify({'status': 'error', 'success': False, 'message': str(ve)}), 400
    except Exception as e:
        current_app.logger.error(f"Lỗi tạo preview Word sang PDF: {e}", exc_info=True)
        return jsonify({'status': 'error', 'success': False, 'message': f'Không thể tạo bản xem trước PDF: {str(e)}'}), 500
    finally:
        for path in (temp_input_path, temp_output_path):
            if os.path.exists(path):
                try:
                    os.remove(path)
                except Exception:
                    pass


def api_word_to_pdf():
    """API tiếp nhận file Word (.docx, .doc) và chuyển đổi sang PDF."""
    file, error_resp = _extract_uploaded_word_file()
    if error_resp:
        return error_resp

    upload_dir = os.path.join(tempfile.gettempdir(), 'toolhub_pdf')
    converted_dir = os.path.join(upload_dir, 'converted_pdf')
    temp_dir = os.path.join(converted_dir, 'temp')
    os.makedirs(temp_dir, exist_ok=True)

    task_id = str(uuid.uuid4())
    safe_name = secure_filename(file.filename) or 'tailieu.docx'
    base_name = os.path.splitext(safe_name)[0]
    download_name = f"{base_name}.pdf"

    temp_input_path = os.path.join(temp_dir, f"{task_id}_{safe_name}")
    output_path = os.path.join(converted_dir, f"{task_id}.pdf")

    try:
        file.save(temp_input_path)

        # Chuyển đổi Word sang PDF
        result = PdfService.word_to_pdf(
            input_path=temp_input_path,
            output_path=output_path
        )

        # Kiểm tra đăng nhập để lưu file vào tài khoản nếu có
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
                    drive_file_id = store_result_to_drive(output_path, 'pdf', download_name, user_id=user_id)

                    save_user_file(
                        user_id=user_id,
                        file_name=download_name,
                        file_path=f'gdrive://{drive_file_id}',
                        file_type='application/pdf',
                        file_size=result.get('result_size', 0),
                        category='pdf',
                        tool='word-sang-pdf'
                    )
                    saved_to_account = True
                    user_info = {
                        'id': user.get('id'),
                        'name': user.get('name'),
                        'email': user.get('email')
                    }
            except Exception as user_err:
                current_app.logger.warning(f"Lỗi khi lưu file vào tài khoản: {user_err}")

        download_url = f"/download/{drive_file_id}/{download_name}"

        if not drive_file_id and os.path.exists(output_path):
            drive_file_id = store_result_to_drive(output_path, 'pdf', download_name)

        if not download_url:
            download_url = f"/download/{drive_file_id}/{download_name}"

        return jsonify({
            'status': 'success',
            'success': True,
            'message': 'Chuyển đổi Word sang PDF thành công!',
            'task_id': drive_file_id,
            'download_url': download_url,
            'filename': download_name,
            'orig_size_formatted': result['orig_size_formatted'],
            'result_size': result['result_size'],
            'result_size_formatted': result['result_size_formatted'],
            'saved_to_account': saved_to_account,
            'user': user_info
        })

    except ValueError as ve:
        return jsonify({'status': 'error', 'success': False, 'message': str(ve)}), 400
    except Exception as e:
        current_app.logger.error(f"Lỗi khi chuyển đổi Word sang PDF: {e}", exc_info=True)
        return jsonify({'status': 'error', 'success': False, 'message': f'Lỗi hệ thống khi chuyển đổi file: {str(e)}'}), 500
    finally:
        if os.path.exists(temp_input_path):
            try:
                os.remove(temp_input_path)
            except Exception:
                pass


def register_word_sang_pdf_routes(bp):
    """Đăng ký route API chuyển Word sang PDF vào blueprint."""
    bp.add_url_rule('/api/word-sang-pdf', view_func=api_word_to_pdf, methods=['POST'])
    bp.add_url_rule('/api/word-sang-pdf/preview', view_func=api_word_to_pdf_preview, methods=['POST'])
