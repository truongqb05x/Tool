import os
import uuid
import shutil
from werkzeug.utils import secure_filename
from flask import Blueprint, render_template, current_app, request, jsonify, send_file, session
from ..services.txt_service import process_txt_tool
from ..services.user_service import get_user_by_id
from ..services.user_file_service import save_user_file

txt_bp = Blueprint('txt', __name__)

TXT_TOOLS = [
    ('gop-file-txt', 'Gộp file txt', 'Nối nhiều file text .txt thành một file duy nhất với tùy chọn ngăn cách.', 'fas fa-object-group', 'gop file txt merge txt files join txt'),
    ('tach-file-txt', 'Tách file txt', 'Chia tách file txt dung lượng lớn theo số dòng hoặc số phần bằng nhau.', 'fas fa-cut', 'tach file txt split txt file'),
    ('nen-file-txt', 'Nén file txt (.zip)', 'Nén một hoặc nhiều file văn bản txt thành file nén zip tiết kiệm bộ nhớ.', 'fas fa-file-archive', 'nen file txt zip txt compress text'),
    ('txt-sang-pdf', 'Chuyển đổi txt sang pdf', 'Chuyển đổi nội dung file TXT thành tài liệu PDF chuẩn định dạng.', 'fas fa-file-pdf', 'chuyen doi txt sang pdf txt to pdf convert'),
    ('pdf-sang-txt', 'Chuyển đổi pdf sang txt', 'Trích xuất toàn bộ văn bản thuần từ tài liệu PDF ra file TXT.', 'fas fa-file-alt', 'chuyen doi pdf sang txt pdf to txt extract text'),
    ('txt-sang-docx', 'Chuyển đổi txt sang docx', 'Chuyển đổi văn bản TXT sang tài liệu Microsoft Word (.docx).', 'fas fa-file-word', 'chuyen doi txt sang docx txt to word docx'),
    ('docx-sang-txt', 'Chuyển đổi docx sang txt', 'Xuất nội dung từ tài liệu Word (.docx) sang file văn bản thuần TXT.', 'fas fa-file-alt', 'chuyen doi docx sang txt word to txt'),
    ('txt-sang-html', 'Chuyển đổi txt sang html', 'Định dạng văn bản TXT thành mã HTML hoàn chỉnh với các thẻ p, pre.', 'fas fa-file-code', 'chuyen doi txt sang html txt to html'),
    ('html-sang-txt', 'Chuyển đổi html sang txt', 'Bóc tách thẻ mã HTML giữ lại nội dung văn bản thuần túy.', 'fas fa-file-alt', 'chuyen doi html sang txt html to txt strip html'),
    ('txt-sang-csv', 'Chuyển đổi txt sang csv', 'Chuyển file văn bản phân cách theo khoảng trắng/tab sang bảng tính CSV.', 'fas fa-file-csv', 'chuyen doi txt sang csv txt to csv convert'),
    ('csv-sang-txt', 'Chuyển đổi csv sang txt', 'Chuyển dữ liệu từ bảng tính CSV sang file văn bản text phẳng.', 'fas fa-file-alt', 'chuyen doi csv sang txt csv to txt'),
    ('ma-hoa-file-txt', 'Mã hóa file txt', 'Bảo vệ nội dung file TXT bằng thuật toán mã hóa mật khẩu an toàn.', 'fas fa-lock', 'ma hoa file txt encrypt txt file password protect'),
    ('giai-ma-file-txt', 'Giải mã file txt', 'Mở khóa và phục hồi nội dung file TXT đã mã hóa với mật khẩu chính xác.', 'fas fa-unlock-alt', 'giai ma file txt decrypt txt file decode'),
    ('sua-loi-encoding-txt', 'Sửa lỗi encoding txt', 'Tự động phát hiện và khắc phục lỗi font chữ tiếng Việt, ký tự lạ trong file txt.', 'fas fa-tools', 'sua loi encoding txt fix encoding charset utf8 font'),
    ('utf-8-sang-ansi', 'Chuyển đổi UTF-8 sang ANSI', 'Chuyển bảng mã từ UTF-8 quốc tế sang ANSI tương thích phần mềm cũ.', 'fas fa-exchange-alt', 'chuyen doi utf 8 sang ansi utf8 to ansi encoding'),
    ('ansi-sang-utf-8', 'Chuyển đổi ANSI sang UTF-8', 'Chuyển bảng mã ANSI sang chuẩn UTF-8 hỗ trợ đầy đủ tiếng Việt Unicode.', 'fas fa-sync-alt', 'chuyen doi ansi sang utf 8 ansi to utf8 unicode'),
    ('utf-8-sang-utf-8-bom', 'Chuyển đổi UTF-8 sang UTF-8 BOM', 'Thêm hoặc sửa dấu nhận dạng BOM (Byte Order Mark) cho file UTF-8.', 'fas fa-file-signature', 'chuyen doi utf 8 sang utf 8 bom add bom byte order mark'),
    ('doi-ten-hang-loat-file-txt', 'Đổi tên hàng loạt file txt', 'Đổi tên nhiều file txt cùng lúc theo mẫu, thêm tiền tố hoặc số thứ tự.', 'fas fa-edit', 'doi ten hang loat file txt batch rename txt files'),
]


@txt_bp.route('/txt', methods=['GET'])
@txt_bp.route('/txt/', methods=['GET'])
@txt_bp.route('/txt/index.html', methods=['GET'])
def index():
    """Trang danh mục tất cả công cụ File TXT."""
    return render_template('txt/index.html', txt_tools=TXT_TOOLS)


def make_txt_view_func(slug):
    """Tạo hàm render view cho từng công cụ TXT."""
    def view_func():
        return render_template(f'txt/{slug}.html')
    view_func.__name__ = f"txt_tool_{slug.replace('-', '_')}"
    return view_func


def make_txt_api_func(slug, title):
    """Tạo endpoint POST /txt/api/<slug> xử lý thực tế cho từng công cụ TXT."""
    def api_func():
        uploaded_files = request.files.getlist('files')
        if not uploaded_files or not any(f and f.filename for f in uploaded_files):
            single = request.files.get('file')
            if single and single.filename:
                uploaded_files = [single]
            else:
                uploaded_files = []

        text_content = request.form.get('text_content')
        if not uploaded_files and (text_content is None or not text_content.strip()):
            return jsonify({
                'status': 'error',
                'success': False,
                'message': 'Vui lòng chọn tệp hoặc nhập nội dung văn bản.'
            }), 400

        upload_dir = current_app.config.get('UPLOAD_FOLDER', 'uploads')
        converted_dir = os.path.join(upload_dir, 'converted_txt')
        temp_dir = os.path.join(converted_dir, 'temp')
        os.makedirs(temp_dir, exist_ok=True)

        task_id = str(uuid.uuid4())
        input_paths = []
        try:
            for idx, f in enumerate(uploaded_files, 1):
                if not f or not f.filename:
                    continue
                safe_name = secure_filename(f.filename) or f'input_{idx}.txt'
                in_path = os.path.join(temp_dir, f"{task_id}_{idx}_{safe_name}")
                f.save(in_path)
                input_paths.append(in_path)

            options = {
                'separator': request.form.get('separator', '\\n'),
                'output_name': request.form.get('output_name', ''),
                'split_mode': request.form.get('split_mode', 'lines'),
                'split_value': request.form.get('split_value', '100'),
                'password': request.form.get('password', ''),
                'line_ending': request.form.get('line_ending', 'keep'),
                'delimiter': request.form.get('delimiter', ','),
                'html_mode': request.form.get('html_mode', 'p'),
                'prefix': request.form.get('prefix', 'tai-lieu-'),
                'suffix': request.form.get('suffix', ''),
                'start_index': request.form.get('start_index', '1'),
            }

            result = process_txt_tool(
                slug=slug,
                input_paths=input_paths,
                output_dir=converted_dir,
                task_id=task_id,
                text_override=text_content,
                options=options,
            )

            download_name = result['download_name']
            output_path = result['output_path']

            user_id = session.get('user_id')
            if not user_id:
                auth_header = request.headers.get('Authorization')
                if auth_header and auth_header.startswith('Bearer '):
                    user_id = auth_header.split(' ')[1]

            saved_to_account = False
            user_info = None
            if user_id:
                try:
                    user = get_user_by_id(user_id)
                    if user:
                        user_folder = os.path.join(upload_dir, 'users', str(user_id), 'txt')
                        os.makedirs(user_folder, exist_ok=True)
                        user_dest_path = os.path.join(user_folder, f"{task_id}_{download_name}")
                        shutil.copy2(output_path, user_dest_path)
                        save_user_file(
                            user_id=user_id,
                            file_name=download_name,
                            file_path=user_dest_path,
                            file_type='application/octet-stream',
                            file_size=result.get('result_size', 0),
                            category='txt',
                            tool=slug
                        )
                        saved_to_account = True
                        user_info = {'id': user.get('id'), 'name': user.get('name'), 'email': user.get('email')}
                except Exception as user_err:
                    current_app.logger.warning(f"Lỗi khi lưu file TXT vào tài khoản: {user_err}")

            return jsonify({
                'status': 'success',
                'success': True,
                'message': f"Đã xử lý {title} thành công!",
                'download_url': f"/txt/download/{task_id}/{download_name}",
                'download_name': download_name,
                'task_id': task_id,
                'data': result,
                'saved_to_account': saved_to_account,
                'user': user_info,
            })
        except ValueError as ve:
            return jsonify({'status': 'error', 'success': False, 'message': str(ve)}), 400
        except Exception as e:
            return jsonify({'status': 'error', 'success': False, 'message': f"Lỗi xử lý {title}: {str(e)}"}), 500
        finally:
            for p in input_paths:
                try:
                    if os.path.exists(p):
                        os.remove(p)
                except Exception:
                    pass

    api_func.__name__ = f"api_txt_{slug.replace('-', '_')}"
    return api_func


@txt_bp.route('/txt/download/<task_id>/<path:filename>', methods=['GET'])
def download_txt_result(task_id, filename):
    """Tải file kết quả từ uploads/converted_txt."""
    upload_dir = current_app.config.get('UPLOAD_FOLDER', 'uploads')
    converted_dir = os.path.join(upload_dir, 'converted_txt')
    safe_task_id = secure_filename(task_id)
    safe_filename = os.path.basename(filename)
    file_path = os.path.join(converted_dir, f"{safe_task_id}_{safe_filename}")
    if not os.path.exists(file_path):
        return jsonify({'status': 'error', 'message': 'File không tồn tại hoặc đã hết hạn.'}), 404
    return send_file(file_path, as_attachment=True, download_name=safe_filename)


for slug, title, desc, icon, _ in TXT_TOOLS:
    view_fn = make_txt_view_func(slug)
    txt_bp.add_url_rule(f'/{slug}', view_func=view_fn, methods=['GET'])
    txt_bp.add_url_rule(f'/{slug}.html', view_func=view_fn, methods=['GET'])

    api_fn = make_txt_api_func(slug, title)
    txt_bp.add_url_rule(f'/txt/api/{slug}', view_func=api_fn, methods=['POST'])
