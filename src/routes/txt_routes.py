import io
import os
import uuid
import tempfile
from werkzeug.utils import secure_filename
from flask import Blueprint, render_template, current_app, request, jsonify, send_file, session
from ..services.txt_service import process_txt_tool
from ..services.user_service import get_user_by_id
from ..services.user_file_service import save_user_file
from ..services.drive_storage import get_drive_storage, store_result_to_drive, build_download_response

txt_bp = Blueprint('txt', __name__)

TXT_TOOLS = [
    ('gop-file-txt', 'Gộp file txt', 'Nối nhiều file text .txt thành một file duy nhất với tùy chọn ngăn cách.', 'fas fa-object-group', 'gop file txt merge txt files join txt'),
    ('tach-file-txt', 'Tách file txt', 'Chia tách file txt dung lượng lớn theo số dòng hoặc số phần bằng nhau.', 'fas fa-cut', 'tach file txt split txt file'),
    ('txt-sang-pdf', 'Chuyển đổi txt sang pdf', 'Chuyển đổi nội dung file TXT thành tài liệu PDF chuẩn định dạng.', 'fas fa-file-pdf', 'chuyen doi txt sang pdf txt to pdf convert'),
    ('pdf-sang-txt', 'Chuyển đổi pdf sang txt', 'Trích xuất toàn bộ văn bản thuần từ tài liệu PDF ra file TXT.', 'fas fa-file-alt', 'chuyen doi pdf sang txt pdf to txt extract text'),
    ('txt-sang-docx', 'Chuyển đổi txt sang docx', 'Chuyển đổi văn bản TXT sang tài liệu Microsoft Word (.docx).', 'fas fa-file-word', 'chuyen doi txt sang docx txt to word docx'),
    ('docx-sang-txt', 'Chuyển đổi docx sang txt', 'Xuất nội dung từ tài liệu Word (.docx) sang file văn bản thuần TXT.', 'fas fa-file-alt', 'chuyen doi docx sang txt word to txt'),
    ('txt-sang-html', 'Chuyển đổi txt sang html', 'Định dạng văn bản TXT thành mã HTML hoàn chỉnh với các thẻ p, pre.', 'fas fa-file-code', 'chuyen doi txt sang html txt to html'),
    ('html-sang-txt', 'Chuyển đổi html sang txt', 'Bóc tách thẻ mã HTML giữ lại nội dung văn bản thuần túy.', 'fas fa-file-alt', 'chuyen doi html sang txt html to txt strip html'),
    ('txt-sang-csv', 'Chuyển đổi txt sang csv', 'Chuyển file văn bản phân cách theo khoảng trắng/tab sang bảng tính CSV.', 'fas fa-file-csv', 'chuyen doi txt sang csv txt to csv convert'),
    ('ma-hoa-file-txt', 'Mã hóa file txt', 'Bảo vệ nội dung file TXT bằng thuật toán mã hóa mật khẩu an toàn.', 'fas fa-lock', 'ma hoa file txt encrypt txt file password protect'),
    ('giai-ma-file-txt', 'Giải mã file txt', 'Mở khóa và phục hồi nội dung file TXT đã mã hóa với mật khẩu chính xác.', 'fas fa-unlock-alt', 'giai ma file txt decrypt txt file decode'),
    ('sua-loi-encoding-txt', 'Sửa lỗi encoding txt', 'Tự động phát hiện và khắc phục lỗi font chữ tiếng Việt, ký tự lạ trong file txt.', 'fas fa-tools', 'sua loi encoding txt fix encoding charset utf8 font'),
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

        task_id = str(uuid.uuid4())
        try:
            with tempfile.TemporaryDirectory() as tmp_dir:
                input_paths = []
                for idx, f in enumerate(uploaded_files, 1):
                    if not f or not f.filename:
                        continue
                    safe_name = secure_filename(f.filename) or f'input_{idx}.txt'
                    in_path = os.path.join(tmp_dir, f"{task_id}_{idx}_{safe_name}")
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
                    output_dir=tmp_dir,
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

                user = get_user_by_id(user_id) if user_id and str(user_id).isdigit() else None
                active_user_id = user.id if (user and user.is_active) else None

                drive_file_id = store_result_to_drive(
                    local_path=output_path,
                    category='txt',
                    download_name=download_name,
                    user_id=active_user_id,
                )

                saved_to_account = False
                user_info = None
                if active_user_id:
                    try:
                        ext = os.path.splitext(download_name)[1].lstrip('.').lower() or 'txt'
                        orig_name = uploaded_files[0].filename if uploaded_files else f"{slug}.txt"
                        save_user_file(
                            user_id=active_user_id,
                            original_name=orig_name,
                            file_name=download_name,
                            file_path=f"gdrive://{drive_file_id}",
                            file_size=result.get('result_size', 0),
                            file_type=ext,
                            tool_slug=slug,
                            tool_title=title,
                        )
                        saved_to_account = True
                        user_info = {'id': user.id, 'name': user.name, 'email': user.email}
                    except Exception as user_err:
                        current_app.logger.warning(f"Lỗi khi lưu file TXT vào tài khoản: {user_err}")

                return jsonify({
                    'status': 'success',
                    'success': True,
                    'message': f"Đã xử lý {title} thành công!",
                    'download_url': f"/txt/download/{drive_file_id}/{download_name}",
                    'download_name': download_name,
                    'task_id': drive_file_id,
                    'data': result,
                    'saved_to_account': saved_to_account,
                    'user': user_info,
                })
        except ValueError as ve:
            return jsonify({'status': 'error', 'success': False, 'message': str(ve)}), 400
        except Exception as e:
            return jsonify({'status': 'error', 'success': False, 'message': f"Lỗi xử lý {title}: {str(e)}"}), 500

    api_func.__name__ = f"api_txt_{slug.replace('-', '_')}"
    return api_func


@txt_bp.route('/txt/download/<task_id>/<path:filename>', methods=['GET'])
def download_txt_result(task_id, filename):
    """Stream file kết quả từ Google Drive (task_id là drive_file_id)."""
    safe_filename = os.path.basename(filename)
    file_bytes = get_drive_storage().download_bytes(task_id)
    if file_bytes is None:
        return jsonify({'status': 'error', 'message': 'File không tồn tại hoặc đã hết hạn.'}), 404
    return build_download_response(file_bytes, safe_filename, 'text/plain; charset=utf-8')


for slug, title, desc, icon, _ in TXT_TOOLS:
    view_fn = make_txt_view_func(slug)
    txt_bp.add_url_rule(f'/{slug}', view_func=view_fn, methods=['GET'])
    txt_bp.add_url_rule(f'/{slug}.html', view_func=view_fn, methods=['GET'])

    api_fn = make_txt_api_func(slug, title)
    txt_bp.add_url_rule(f'/txt/api/{slug}', view_func=api_fn, methods=['POST'])
