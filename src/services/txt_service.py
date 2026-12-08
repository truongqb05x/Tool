"""
=========================================================
DỊCH VỤ XỬ LÝ FILE TXT - TXT_SERVICE.PY
Xử lý thực tế 18 công cụ TXT: gộp, tách, nén ZIP, chuyển đổi PDF/DOCX/HTML/CSV,
mã hóa/giải mã AES (Fernet), chuẩn hóa bảng mã (UTF-8, BOM, ANSI) và đổi tên hàng loạt.
=========================================================
"""

import os
import csv
import io
import base64
import zipfile
import hashlib
import fitz  # PyMuPDF
from bs4 import BeautifulSoup
from docx import Document
import chardet
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


def _format_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def _decode_bytes(raw: bytes, preferred_encoding: str = None) -> str:
    """Giải mã bytes văn bản an toàn với chardet và chuỗi fallback."""
    if preferred_encoding:
        try:
            return raw.decode(preferred_encoding)
        except Exception:
            pass

    for enc in ('utf-8-sig', 'utf-8'):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass

    detected = chardet.detect(raw) or {}
    det_enc = detected.get('encoding')
    if det_enc:
        try:
            return raw.decode(det_enc)
        except Exception:
            pass

    for enc in ('cp1258', 'cp1252', 'latin-1'):
        try:
            return raw.decode(enc, errors='replace')
        except Exception:
            pass

    return raw.decode('utf-8', errors='replace')


def _read_text_from_file(path: str, preferred_encoding: str = None) -> str:
    with open(path, 'rb') as f:
        return _decode_bytes(f.read(), preferred_encoding=preferred_encoding)


def _apply_line_ending(text: str, line_ending: str) -> str:
    if line_ending == 'crlf':
        return text.replace('\r\n', '\n').replace('\n', '\r\n')
    if line_ending == 'lf':
        return text.replace('\r\n', '\n')
    return text


def _derive_fernet_key(password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100_000,
    )
    return base64.urlsafe_b64encode(kdf.derive(password.encode('utf-8')))


def _write_text_pdf(text: str, output_path: str) -> None:
    """Tạo file PDF hỗ trợ Unicode tiếng Việt bằng PyMuPDF Story."""
    escaped = (
        text.replace('&', '&amp;')
        .replace('<', '&lt;')
        .replace('>', '&gt;')
    )
    paragraphs = ''.join(
        f'<p style="margin:0 0 6px 0;">{line if line else "&nbsp;"}</p>'
        for line in escaped.splitlines()
    )
    html = f"""
    <html>
      <body style="font-family: sans-serif; font-size: 11pt; line-height: 1.5; color: #111;">
        {paragraphs or '<p></p>'}
      </body>
    </html>
    """
    story = fitz.Story(html=html)
    writer = fitz.DocumentWriter(output_path)
    mediabox = fitz.paper_rect("a4")
    where = mediabox + (48, 48, -48, -48)
    more = True
    while more:
        dev = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(dev, None)
        writer.end_page()
    writer.close()


def process_txt_tool(
    slug: str,
    input_paths: list,
    output_dir: str,
    task_id: str,
    text_override: str = None,
    options: dict = None
) -> dict:
    """Thực thi xử lý công cụ TXT theo slug và trả về metadata + đường dẫn tải xuống."""
    options = options or {}
    os.makedirs(output_dir, exist_ok=True)

    def get_primary_text(preferred_enc: str = None) -> str:
        if text_override is not None and text_override != '' and len(input_paths) <= 1:
            return text_override
        if input_paths:
            return _read_text_from_file(input_paths[0], preferred_encoding=preferred_enc)
        return text_override or ''

    out_path = None
    download_name = f"{slug}-ket-qua.txt"
    extra_info = {}

    if slug == 'gop-file-txt':
        sep = options.get('separator', '\\n').replace('\\n', '\n')
        if len(input_paths) > 1:
            contents = [_read_text_from_file(p) for p in input_paths]
            merged = sep.join(contents)
        else:
            merged = get_primary_text()
        out_name = (options.get('output_name') or 'gop-file-ket-qua.txt').strip()
        if not out_name.lower().endswith('.txt'):
            out_name += '.txt'
        download_name = out_name
        out_path = os.path.join(output_dir, f"{task_id}_{download_name}")
        with open(out_path, 'w', encoding='utf-8', newline='') as f:
            f.write(merged)
        extra_info = {'file_count': max(1, len(input_paths))}

    elif slug == 'tach-file-txt':
        text = get_primary_text()
        lines = text.splitlines()
        mode = options.get('split_mode', 'lines')
        val = max(1, int(options.get('split_value') or 100))
        chunk_size = max(1, (len(lines) + val - 1) // val) if mode == 'parts' else val

        download_name = 'tach-file-txt.zip'
        out_path = os.path.join(output_dir, f"{task_id}_{download_name}")
        parts_count = 0
        with zipfile.ZipFile(out_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            if not lines:
                zf.writestr('phan_1.txt', '')
                parts_count = 1
            else:
                for idx in range(0, len(lines), chunk_size):
                    parts_count += 1
                    chunk = '\n'.join(lines[idx:idx + chunk_size])
                    zf.writestr(f'phan_{parts_count}.txt', chunk.encode('utf-8'))
        extra_info = {'parts_count': parts_count, 'total_lines': len(lines)}

    elif slug == 'nen-file-txt':
        out_name = (options.get('output_name') or 'nen-file-txt.zip').strip()
        if not out_name.lower().endswith('.zip'):
            out_name += '.zip'
        download_name = out_name
        out_path = os.path.join(output_dir, f"{task_id}_{download_name}")
        with zipfile.ZipFile(out_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            if input_paths:
                used_names = set()
                for idx, p in enumerate(input_paths, 1):
                    base = os.path.basename(p).split('_', 1)[-1] or f'file_{idx}.txt'
                    while base in used_names:
                        stem, ext = os.path.splitext(base)
                        base = f"{stem}_{idx}{ext}"
                    used_names.add(base)
                    zf.write(p, arcname=base)
            else:
                zf.writestr('van-ban.txt', (text_override or '').encode('utf-8'))
        extra_info = {'file_count': max(1, len(input_paths))}

    elif slug == 'txt-sang-pdf':
        text = get_primary_text()
        download_name = 'txt-sang-pdf.pdf'
        out_path = os.path.join(output_dir, f"{task_id}_{download_name}")
        _write_text_pdf(text, out_path)

    elif slug == 'pdf-sang-txt':
        if not input_paths:
            raise ValueError('Vui lòng tải lên tệp PDF để trích xuất văn bản.')
        doc = fitz.open(input_paths[0])
        pages_text = [page.get_text("text") for page in doc]
        page_count = len(doc)
        doc.close()
        extracted = '\n\n'.join(pages_text).strip()
        download_name = 'pdf-sang-txt.txt'
        out_path = os.path.join(output_dir, f"{task_id}_{download_name}")
        with open(out_path, 'w', encoding='utf-8') as f:
            f.write(extracted)
        extra_info = {'pages': page_count}

    elif slug == 'txt-sang-docx':
        text = get_primary_text()
        doc = Document()
        for line in text.splitlines():
            doc.add_paragraph(line)
        download_name = 'txt-sang-docx.docx'
        out_path = os.path.join(output_dir, f"{task_id}_{download_name}")
        doc.save(out_path)

    elif slug == 'docx-sang-txt':
        if not input_paths:
            raise ValueError('Vui lòng tải lên tệp Word (.docx) để trích xuất văn bản.')
        doc = Document(input_paths[0])
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.append('\t'.join(cell.text.strip() for cell in row.cells))
        extracted = '\n'.join(parts)
        download_name = 'docx-sang-txt.txt'
        out_path = os.path.join(output_dir, f"{task_id}_{download_name}")
        with open(out_path, 'w', encoding='utf-8') as f:
            f.write(extracted)

    elif slug == 'txt-sang-html':
        text = get_primary_text()
        mode = options.get('html_mode', 'p')
        escaped = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        if mode == 'pre':
            body = f'<pre style="font-family:monospace; white-space:pre-wrap;">{escaped}</pre>'
        else:
            body = '\n'.join(f'<p>{line if line else "&nbsp;"}</p>' for line in escaped.splitlines())
        html_doc = (
            '<!DOCTYPE html>\n<html lang="vi">\n<head>\n'
            '  <meta charset="UTF-8">\n  <title>TXT to HTML</title>\n'
            '</head>\n<body>\n' + body + '\n</body>\n</html>\n'
        )
        download_name = 'txt-sang-html.html'
        out_path = os.path.join(output_dir, f"{task_id}_{download_name}")
        with open(out_path, 'w', encoding='utf-8') as f:
            f.write(html_doc)

    elif slug == 'html-sang-txt':
        html_text = get_primary_text()
        soup = BeautifulSoup(html_text, 'html.parser')
        for tag in soup(['script', 'style']):
            tag.decompose()
        plain = soup.get_text(separator='\n')
        lines = [line.strip() for line in plain.splitlines()]
        cleaned = '\n'.join(line for line in lines if line)
        download_name = 'html-sang-txt.txt'
        out_path = os.path.join(output_dir, f"{task_id}_{download_name}")
        with open(out_path, 'w', encoding='utf-8') as f:
            f.write(cleaned)

    elif slug == 'txt-sang-csv':
        text = get_primary_text()
        delim = options.get('delimiter', ',')
        if delim == '\\t':
            delim = '\t'
        buf = io.StringIO()
        writer = csv.writer(buf, delimiter=delim, lineterminator='\n')
        for line in text.splitlines():
            cols = line.split('\t') if '\t' in line else line.split()
            writer.writerow(cols)
        download_name = 'txt-sang-csv.csv'
        out_path = os.path.join(output_dir, f"{task_id}_{download_name}")
        with open(out_path, 'w', encoding='utf-8-sig', newline='') as f:
            f.write(buf.getvalue())

    elif slug == 'csv-sang-txt':
        text = get_primary_text()
        delim = options.get('delimiter', ',')
        if delim == '\\t':
            delim = '\t'
        reader = csv.reader(io.StringIO(text), delimiter=delim)
        out_lines = ['\t'.join(row) for row in reader]
        download_name = 'csv-sang-txt.txt'
        out_path = os.path.join(output_dir, f"{task_id}_{download_name}")
        with open(out_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(out_lines))

    elif slug == 'ma-hoa-file-txt':
        password = (options.get('password') or '').strip()
        if not password:
            raise ValueError('Vui lòng nhập mật khẩu để mã hóa tệp TXT.')
        text = get_primary_text()
        salt = os.urandom(16)
        key = _derive_fernet_key(password, salt)
        token = Fernet(key).encrypt(text.encode('utf-8')).decode('ascii')
        payload = f"TOOLHUB_ENC_V1:{base64.urlsafe_b64encode(salt).decode('ascii')}:{token}"
        download_name = 'da-ma-hoa.txt'
        out_path = os.path.join(output_dir, f"{task_id}_{download_name}")
        with open(out_path, 'w', encoding='utf-8') as f:
            f.write(payload)

    elif slug == 'giai-ma-file-txt':
        password = (options.get('password') or '').strip()
        if not password:
            raise ValueError('Vui lòng nhập mật khẩu để giải mã tệp TXT.')
        payload = get_primary_text().strip()
        if not payload.startswith('TOOLHUB_ENC_V1:'):
            raise ValueError('Định dạng tệp không phải dữ liệu đã mã hóa bởi ToolHub.')
        parts = payload.split(':', 2)
        if len(parts) != 3:
            raise ValueError('Dữ liệu mã hóa bị hỏng hoặc không hợp lệ.')
        salt = base64.urlsafe_b64decode(parts[1].encode('ascii'))
        token = parts[2].encode('ascii')
        key = _derive_fernet_key(password, salt)
        try:
            plain = Fernet(key).decrypt(token).decode('utf-8')
        except InvalidToken:
            raise ValueError('Mật khẩu không chính xác hoặc dữ liệu đã bị thay đổi.')
        download_name = 'da-giai-ma.txt'
        out_path = os.path.join(output_dir, f"{task_id}_{download_name}")
        with open(out_path, 'w', encoding='utf-8') as f:
            f.write(plain)

    elif slug == 'sua-loi-encoding-txt':
        text = get_primary_text()
        text = _apply_line_ending(text, options.get('line_ending', 'keep'))
        download_name = 'da-sua-encoding-utf8.txt'
        out_path = os.path.join(output_dir, f"{task_id}_{download_name}")
        with open(out_path, 'w', encoding='utf-8', newline='') as f:
            f.write(text)

    elif slug == 'utf-8-sang-ansi':
        text = get_primary_text(preferred_enc='utf-8-sig')
        text = _apply_line_ending(text, options.get('line_ending', 'keep'))
        download_name = 'chuyen-sang-ansi.txt'
        out_path = os.path.join(output_dir, f"{task_id}_{download_name}")
        with open(out_path, 'w', encoding='cp1258', errors='replace', newline='') as f:
            f.write(text)

    elif slug == 'ansi-sang-utf-8':
        text = get_primary_text(preferred_enc='cp1258')
        text = _apply_line_ending(text, options.get('line_ending', 'keep'))
        download_name = 'chuyen-sang-utf8.txt'
        out_path = os.path.join(output_dir, f"{task_id}_{download_name}")
        with open(out_path, 'w', encoding='utf-8', newline='') as f:
            f.write(text)

    elif slug == 'utf-8-sang-utf-8-bom':
        text = get_primary_text()
        text = _apply_line_ending(text, options.get('line_ending', 'keep'))
        download_name = 'chuyen-sang-utf8-bom.txt'
        out_path = os.path.join(output_dir, f"{task_id}_{download_name}")
        with open(out_path, 'w', encoding='utf-8-sig', newline='') as f:
            f.write(text)

    elif slug == 'doi-ten-hang-loat-file-txt':
        prefix = options.get('prefix', 'tai-lieu-')
        suffix = options.get('suffix', '')
        start_idx = max(1, int(options.get('start_index') or 1))
        download_name = 'doi-ten-hang-loat-txt.zip'
        out_path = os.path.join(output_dir, f"{task_id}_{download_name}")
        count = 0
        with zipfile.ZipFile(out_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            if input_paths:
                for i, p in enumerate(input_paths):
                    ext = os.path.splitext(p)[1] or '.txt'
                    new_name = f"{prefix}{start_idx + i}{suffix}{ext}"
                    zf.write(p, arcname=new_name)
                    count += 1
            else:
                new_name = f"{prefix}{start_idx}{suffix}.txt"
                zf.writestr(new_name, (text_override or '').encode('utf-8'))
                count = 1
        extra_info = {'renamed_count': count}

    else:
        raise ValueError(f"Không hỗ trợ công cụ TXT: {slug}")

    result_size = os.path.getsize(out_path)
    return {
        'status': 'success',
        'download_name': download_name,
        'output_path': out_path,
        'result_size': result_size,
        'result_size_formatted': _format_size(result_size),
        **extra_info,
    }
