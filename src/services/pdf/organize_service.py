"""
=========================================================
DỊCH VỤ TỔ CHỨC VÀ BIÊN TẬP TRANG PDF - ORGANIZE_SERVICE.PY
Xoay, xóa, sắp xếp, trích xuất, đánh số trang và đóng dấu bản quyền
=========================================================
"""


import os
import fitz
from .utils import format_size


def rotate_pdf(input_path: str, output_path: str, angle: int = 90) -> dict:
    """Xoay hướng các trang trong PDF (90, 180, 270 độ)."""
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Không tìm thấy file nguồn: {input_path}")

    orig_size = os.path.getsize(input_path)
    if orig_size == 0:
        raise ValueError("File PDF rỗng (0 bytes).")

    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    angle = int(angle) % 360
    doc = fitz.open(input_path)
    if doc.is_encrypted:
        doc.close()
        raise ValueError("File PDF đang được cài mật khẩu bảo vệ. Vui lòng mở khóa trước khi xoay.")

    for page in doc:
        page.set_rotation((page.rotation + angle) % 360)

    doc.save(output_path, garbage=3, deflate=True)
    doc.close()

    result_size = os.path.getsize(output_path)
    return {
        'status': 'success',
        'angle': angle,
        'result_size': result_size,
        'result_size_formatted': format_size(result_size),
        'output_path': output_path
    }


def delete_pages(input_path: str, output_path: str, pages_to_remove: list[int]) -> dict:
    """
    Xóa bỏ các trang không mong muốn khỏi file PDF:
    :param input_path: Đường dẫn file nguồn
    :param output_path: Đường dẫn file kết quả
    :param pages_to_remove: Danh sách các số trang cần xóa (1-based index)
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Không tìm thấy file nguồn: {input_path}")

    orig_size = os.path.getsize(input_path)
    if orig_size == 0:
        raise ValueError("File PDF rỗng (0 bytes).")

    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    doc = fitz.open(input_path)
    if doc.is_encrypted:
        doc.close()
        raise ValueError("File PDF đang được cài mật khẩu bảo vệ. Vui lòng mở khóa trước khi xóa trang.")

    total_pages = len(doc)
    if total_pages == 0:
        doc.close()
        raise ValueError("File PDF không có trang nào.")

    # Lọc danh sách các trang hợp lệ và chuyển sang 0-based index
    valid_remove_indices = set()
    for p in pages_to_remove:
        try:
            page_num = int(p)
            if 1 <= page_num <= total_pages:
                valid_remove_indices.add(page_num - 1)
        except (ValueError, TypeError):
            continue

    if not valid_remove_indices:
        doc.close()
        raise ValueError("Vui lòng chỉ định ít nhất 1 trang hợp lệ cần xóa.")

    if len(valid_remove_indices) >= total_pages:
        doc.close()
        raise ValueError("Không thể xóa toàn bộ các trang của tài liệu. File PDF phải giữ lại ít nhất 1 trang.")

    # Xóa từ trang có chỉ số lớn nhất về nhỏ nhất để không làm sai lệch index
    for idx in sorted(valid_remove_indices, reverse=True):
        doc.delete_page(idx)

    doc.save(output_path, garbage=3, deflate=True)
    doc.close()

    result_size = os.path.getsize(output_path)
    return {
        'status': 'success',
        'removed_count': len(valid_remove_indices),
        'remaining_pages': total_pages - len(valid_remove_indices),
        'total_original_pages': total_pages,
        'result_size': result_size,
        'result_size_formatted': format_size(result_size),
        'output_path': output_path
    }


def reorder_pages(input_path: str, output_path: str, new_order: list) -> dict:
    """
    Sắp xếp lại thứ tự các trang trong tài liệu PDF theo danh sách chỉ định.
    :param input_path: Đường dẫn file PDF nguồn
    :param output_path: Đường dẫn lưu file PDF sau sắp xếp
    :param new_order: Danh sách số trang mới (1-based index) hoặc danh sách dict [{'page': 3, 'rotation': 0}, ...]
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Không tìm thấy file nguồn: {input_path}")

    orig_size = os.path.getsize(input_path)
    if orig_size == 0:
        raise ValueError("File PDF rỗng (0 bytes).")

    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    doc = fitz.open(input_path)
    if doc.is_encrypted:
        doc.close()
        raise ValueError("File PDF đang được cài mật khẩu bảo vệ. Vui lòng mở khóa trước khi sắp xếp trang.")

    total_pages = len(doc)
    if total_pages == 0:
        doc.close()
        raise ValueError("File PDF không có trang nào.")

    if not new_order or not isinstance(new_order, (list, tuple)):
        doc.close()
        raise ValueError("Danh sách thứ tự trang mới không hợp lệ hoặc đang để trống.")

    new_doc = fitz.open()
    processed_pages = []

    for item in new_order:
        page_num = None
        rotate_angle = 0

        if isinstance(item, dict):
            page_num = item.get('page')
            rotate_angle = item.get('rotation', 0)
        else:
            page_num = item

        try:
            page_num = int(page_num)
        except (ValueError, TypeError):
            continue

        if 1 <= page_num <= total_pages:
            new_doc.insert_pdf(doc, from_page=page_num - 1, to_page=page_num - 1)
            if rotate_angle:
                try:
                    angle = int(rotate_angle) % 360
                    if angle != 0:
                        last_page = new_doc[-1]
                        last_page.set_rotation((last_page.rotation + angle) % 360)
                except Exception:
                    pass
            processed_pages.append(page_num)

    doc.close()

    if len(new_doc) == 0:
        new_doc.close()
        raise ValueError("Không có trang hợp lệ nào được đưa vào file kết quả.")

    new_doc.save(output_path, garbage=3, deflate=True)
    new_doc.close()

    result_size = os.path.getsize(output_path)
    return {
        'status': 'success',
        'total_pages': len(processed_pages),
        'original_total_pages': total_pages,
        'new_order': processed_pages,
        'result_size': result_size,
        'result_size_formatted': format_size(result_size),
        'output_path': output_path
    }


def extract_pages(input_path: str, output_path: str, page_numbers: list[int], extract_mode: str = 'merged') -> dict:
    """
    Trích xuất một hoặc nhiều trang cụ thể ra file PDF độc lập mới hoặc file nén ZIP.
    :param input_path: Đường dẫn file PDF nguồn
    :param output_path: Đường dẫn lưu file kết quả (.pdf hoặc .zip)
    :param page_numbers: Danh sách các số trang cần trích xuất (1-based index)
    :param extract_mode: 'merged' (gộp vào 1 file PDF mới) hoặc 'separate' (tách mỗi trang 1 file nén vào .zip)
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Không tìm thấy file nguồn: {input_path}")

    orig_size = os.path.getsize(input_path)
    if orig_size == 0:
        raise ValueError("File PDF rỗng (0 bytes).")

    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    doc = fitz.open(input_path)
    if doc.is_encrypted:
        doc.close()
        raise ValueError("File PDF đang được cài mật khẩu bảo vệ. Vui lòng mở khóa trước khi trích xuất trang.")

    total_pages = len(doc)
    if total_pages == 0:
        doc.close()
        raise ValueError("File PDF không có trang nào.")

    # Lọc danh sách trang hợp lệ và loại bỏ trùng lặp giữ nguyên thứ tự
    valid_pages = []
    seen = set()
    for p in page_numbers:
        try:
            p_int = int(p)
            if 1 <= p_int <= total_pages and p_int not in seen:
                valid_pages.append(p_int)
                seen.add(p_int)
        except (ValueError, TypeError):
            continue

    if not valid_pages:
        doc.close()
        raise ValueError("Vui lòng chỉ định ít nhất 1 trang hợp lệ cần trích xuất.")

    if extract_mode == 'separate':
        import zipfile
        # Xuất từng trang thành file PDF riêng và nén vào file zip
        with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for p_num in valid_pages:
                single_doc = fitz.open()
                single_doc.insert_pdf(doc, from_page=p_num - 1, to_page=p_num - 1)
                single_bytes = single_doc.tobytes(garbage=3, deflate=True)
                single_doc.close()
                zip_file.writestr(f"trang_{p_num}.pdf", single_bytes)

        doc.close()
        result_size = os.path.getsize(output_path)
        return {
            'status': 'success',
            'extract_mode': 'separate',
            'extracted_count': len(valid_pages),
            'extracted_pages': valid_pages,
            'total_original_pages': total_pages,
            'is_zip': True,
            'result_size': result_size,
            'result_size_formatted': format_size(result_size),
            'output_path': output_path
        }
    else:
        # Gộp tất cả các trang trích xuất vào 1 file PDF mới
        new_doc = fitz.open()
        for p_num in valid_pages:
            new_doc.insert_pdf(doc, from_page=p_num - 1, to_page=p_num - 1)

        doc.close()
        new_doc.save(output_path, garbage=3, deflate=True)
        new_doc.close()

        result_size = os.path.getsize(output_path)
        return {
            'status': 'success',
            'extract_mode': 'merged',
            'extracted_count': len(valid_pages),
            'extracted_pages': valid_pages,
            'total_original_pages': total_pages,
            'is_zip': False,
            'result_size': result_size,
            'result_size_formatted': format_size(result_size),
            'output_path': output_path
        }


def edit_pdf(
    input_path: str,
    output_path: str,
    text: str = "",
    edit_type: str = "text",
    position: str = "bottom",
    font_size: float = 14,
    color_hex: str = "#e74c3c",
    page_scope: str = "all",
    annotations: list = None
) -> dict:
    """
    Thêm văn bản, ghi chú, tiêu đề trang hoặc nhãn trạng thái vào file PDF bằng PyMuPDF.
    :param input_path: Đường dẫn file PDF nguồn
    :param output_path: Đường dẫn lưu file kết quả
    :param text: Nội dung văn bản chèn vào
    :param edit_type: 'text' (chèn văn bản/ghi chú), 'header_footer' (tiêu đề/chân trang), 'stamp' (đóng dấu nhãn)
    :param position: 'top', 'center', 'bottom'
    :param font_size: Cỡ chữ (mặc định 14)
    :param color_hex: Mã màu HEX (mặc định #e74c3c)
    :param page_scope: 'all' (tất cả các trang), 'first' (trang đầu), 'last' (trang cuối)
    :param annotations: Danh sách tùy chỉnh nâng cao (nếu có)
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Không tìm thấy file nguồn: {input_path}")

    orig_size = os.path.getsize(input_path)
    if orig_size == 0:
        raise ValueError("File PDF rỗng (0 bytes).")

    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    doc = fitz.open(input_path)
    if doc.is_encrypted:
        doc.close()
        raise ValueError("File PDF đang được cài mật khẩu bảo vệ. Vui lòng mở khóa trước khi chỉnh sửa.")

    total_pages = len(doc)
    if total_pages == 0:
        doc.close()
        raise ValueError("File PDF không có trang nào.")

    # Parse color tuple
    c_hex = color_hex.lstrip('#')
    if len(c_hex) == 6:
        r = int(c_hex[0:2], 16) / 255.0
        g = int(c_hex[2:4], 16) / 255.0
        b = int(c_hex[4:6], 16) / 255.0
        color_tuple = (r, g, b)
    else:
        color_tuple = (0.9, 0.2, 0.2)

    font_size = float(font_size) if font_size else 14.0

    # Xác định các trang cần chỉnh sửa
    target_pages = []
    if page_scope == 'first':
        target_pages = [0]
    elif page_scope == 'last':
        target_pages = [total_pages - 1]
    else:
        target_pages = list(range(total_pages))

    insert_content = str(text).strip() if text else "Nội dung ghi chú PDF"

    for idx in target_pages:
        page = doc[idx]
        w = page.rect.width
        h = page.rect.height

        if edit_type == 'stamp':
            # Vẽ hộp viền nhãn phong cách Stamp (như APPROVED, DRAFT, BẢO MẬT)
            stamp_w = min(220.0, w - 40)
            stamp_h = 44.0
            margin_right = 30.0
            margin_top = 40.0
            rect = fitz.Rect(w - stamp_w - margin_right, margin_top, w - margin_right, margin_top + stamp_h)
            page.draw_rect(rect, color=color_tuple, width=2.0, fill=(1, 1, 1), fill_opacity=0.85)
            page.insert_textbox(
                rect,
                insert_content.upper(),
                fontsize=min(font_size, 16),
                fontname="helv",
                color=color_tuple,
                align=fitz.TEXT_ALIGN_CENTER
            )
        elif edit_type == 'header_footer':
            # Tiêu đề ở đầu và ghi chú ở chân trang
            margin = 36.0
            header_rect = fitz.Rect(margin, margin - 15, w - margin, margin + 15)
            page.insert_textbox(
                header_rect,
                insert_content,
                fontsize=font_size,
                fontname="helv",
                color=color_tuple,
                align=fitz.TEXT_ALIGN_CENTER
            )
        else:
            # Chèn văn bản / ghi chú theo vị trí top, center, bottom
            margin = 36.0
            if position == 'top':
                rect = fitz.Rect(margin, margin, w - margin, margin + 50)
            elif position == 'center':
                rect = fitz.Rect(margin, (h - 60) / 2, w - margin, (h + 60) / 2)
            else:
                rect = fitz.Rect(margin, h - margin - 40, w - margin, h - margin)

            page.insert_textbox(
                rect,
                insert_content,
                fontsize=font_size,
                fontname="helv",
                color=color_tuple,
                align=fitz.TEXT_ALIGN_CENTER if position == 'center' else fitz.TEXT_ALIGN_LEFT
            )

    doc.save(output_path, garbage=3, deflate=True)
    doc.close()

    result_size = os.path.getsize(output_path)
    return {
        'status': 'success',
        'edited_pages': len(target_pages),
        'total_pages': total_pages,
        'edit_type': edit_type,
        'result_size': result_size,
        'result_size_formatted': format_size(result_size),
        'output_path': output_path
    }


def add_page_numbers(
    input_path: str,
    output_path: str,
    position: str = 'bottom-center',
    format_type: str = 'page_only',
    from_page: int = 1,
    start_number: int = 1,
    font_size: float = 11,
    margin: float = 36,
    font_family: str = 'Arial',
    is_bold: bool = False,
    is_italic: bool = False,
    is_underline: bool = False,
    color_hex: str = '#000000'
) -> dict:
    """
    Đánh số thứ tự các trang trong tài liệu PDF bằng PyMuPDF với đầy đủ tùy chọn định dạng văn bản.
    :param input_path: Đường dẫn file PDF nguồn
    :param output_path: Đường dẫn lưu file kết quả
    :param position: Vị trí chèn (top-left, top-center, top-right, middle-left, middle-center, middle-right, bottom-left, bottom-center, bottom-right)
    :param format_type: Kiểu định dạng ('page_only': 1, 'page_total': 1/10, 'text_page_total': Trang 1/10, 'text_page_only': Trang 1)
    :param from_page: Đánh số từ trang nào (1-based index, mặc định 1)
    :param start_number: Bắt đầu đếm từ số mấy (mặc định 1)
    :param font_size: Kích thước font chữ (pt)
    :param margin: Khoảng cách từ lề giấy (pt)
    :param font_family: Font chữ ('Arial' / 'Times New Roman' / 'Courier')
    :param is_bold: In đậm
    :param is_italic: In nghiêng
    :param is_underline: Gạch chân
    :param color_hex: Mã màu HEX (mặc định #000000)
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Không tìm thấy file nguồn: {input_path}")

    orig_size = os.path.getsize(input_path)
    if orig_size == 0:
        raise ValueError("File PDF rỗng (0 bytes).")

    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    doc = fitz.open(input_path)
    if doc.is_encrypted:
        doc.close()
        raise ValueError("File PDF đang được cài mật khẩu bảo vệ. Vui lòng mở khóa trước khi đánh số trang.")

    total_pages = len(doc)
    if total_pages == 0:
        doc.close()
        raise ValueError("File PDF không có trang nào.")

    from_page = max(1, min(int(from_page), total_pages))
    start_number = int(start_number)
    font_size = float(font_size) if font_size else 11.0
    margin = float(margin) if margin else 36.0

    # Parse color tuple
    c_hex = str(color_hex).lstrip('#')
    if len(c_hex) == 6:
        try:
            r = int(c_hex[0:2], 16) / 255.0
            g = int(c_hex[2:4], 16) / 255.0
            b = int(c_hex[4:6], 16) / 255.0
            color_tuple = (r, g, b)
        except ValueError:
            color_tuple = (0.0, 0.0, 0.0)
    else:
        color_tuple = (0.0, 0.0, 0.0)

    # Xác định fontname PyMuPDF chuẩn
    font_family_clean = str(font_family).lower().strip()
    if 'times' in font_family_clean:
        if is_bold and is_italic:
            fontname = "times-bold-italic"
        elif is_bold:
            fontname = "times-bold"
        elif is_italic:
            fontname = "times-italic"
        else:
            fontname = "times-roman"
    elif 'courier' in font_family_clean:
        if is_bold and is_italic:
            fontname = "couri-bold-oblique"
        elif is_bold:
            fontname = "couri-bold"
        elif is_italic:
            fontname = "couri-oblique"
        else:
            fontname = "couri"
    else: # Mặc định Arial / Helvetica
        if is_bold and is_italic:
            fontname = "helv-bold-oblique"
        elif is_bold:
            fontname = "helv-bold"
        elif is_italic:
            fontname = "helv-oblique"
        else:
            fontname = "helv"

    for i in range(from_page - 1, total_pages):
        page = doc[i]
        curr_num = start_number + (i - (from_page - 1))

        if format_type == 'page_only':
            num_text = f"{curr_num}"
        elif format_type == 'text_page_total':
            num_text = f"Trang {curr_num} / {total_pages}"
        elif format_type == 'text_page_only':
            num_text = f"Trang {curr_num}"
        else: # 'page_total' / 'num_total'
            num_text = f"{curr_num} / {total_pages}"

        rect = page.rect
        w = rect.width
        h = rect.height

        try:
            text_len = fitz.get_text_length(num_text, fontname=fontname, fontsize=font_size)
        except Exception:
            text_len = fitz.get_text_length(num_text, fontname="helv", fontsize=font_size)
            fontname = "helv"

        # Tính toán tọa độ hiển thị (x, y) - y là baseline của văn bản
        pos = str(position).lower().strip()
        if pos == 'top-left':
            x = margin
            y = margin + font_size
        elif pos == 'top-center':
            x = (w - text_len) / 2
            y = margin + font_size
        elif pos == 'top-right':
            x = w - margin - text_len
            y = margin + font_size
        elif pos == 'middle-left':
            x = margin
            y = (h + font_size) / 2
        elif pos == 'middle-center':
            x = (w - text_len) / 2
            y = (h + font_size) / 2
        elif pos == 'middle-right':
            x = w - margin - text_len
            y = (h + font_size) / 2
        elif pos == 'bottom-left':
            x = margin
            y = h - margin
        elif pos == 'bottom-right':
            x = w - margin - text_len
            y = h - margin
        else: # 'bottom-center' mặc định
            x = (w - text_len) / 2
            y = h - margin

        # Chèn văn bản
        page.insert_text(
            fitz.Point(x, y),
            num_text,
            fontname=fontname,
            fontsize=font_size,
            color=color_tuple
        )

        # Nếu có gạch chân, vẽ đường kẻ gạch chân dưới văn bản
        if is_underline:
            underline_y = y + 2.0
            page.draw_line(
                fitz.Point(x, underline_y),
                fitz.Point(x + text_len, underline_y),
                color=color_tuple,
                width=max(0.75, font_size * 0.07)
            )

    doc.save(output_path, garbage=3, deflate=True)
    doc.close()

    result_size = os.path.getsize(output_path)
    return {
        'status': 'success',
        'total_pages': total_pages,
        'from_page': from_page,
        'position': position,
        'format_type': format_type,
        'start_number': start_number,
        'font_size': font_size,
        'margin': margin,
        'result_size': result_size,
        'result_size_formatted': format_size(result_size),
        'output_path': output_path
    }

    doc.save(output_path, garbage=3, deflate=True)
    doc.close()

    result_size = os.path.getsize(output_path)
    return {
        'status': 'success',
        'total_pages': total_pages,
        'from_page': from_page,
        'position': position,
        'format_type': format_type,
        'result_size': result_size,
        'result_size_formatted': format_size(result_size),
        'output_path': output_path
    }


def add_watermark(
    input_path: str,
    output_path: str,
    watermark_type: str = 'text',
    watermark_text: str = 'BẢN QUYỀN',
    watermark_image_path: str = None,
    position: str = 'middle-center',
    is_mosaic: bool = False,
    rotation: int = 45,
    opacity: float = 0.25,
    from_page: int = 1,
    to_page: int = None,
    layer: str = 'over',
    color_hex: str = '#888888',
    font_family: str = 'Arial',
    font_size: float = 36,
    is_bold: bool = False,
    is_italic: bool = False,
    is_underline: bool = False
) -> dict:
    """
    Chèn hình mờ watermark dạng chữ (Text) hoặc logo hình ảnh (Image) vào các trang PDF bằng PyMuPDF.
    :param input_path: Đường dẫn file PDF nguồn
    :param output_path: Đường dẫn lưu file kết quả
    :param watermark_type: 'text' hoặc 'image'
    :param watermark_text: Nội dung chữ cần đóng dấu bản quyền
    :param watermark_image_path: Đường dẫn file hình ảnh watermark (nếu type='image')
    :param position: Vị trí chèn (top-left, top-center, top-right, middle-left, middle-center, middle-right, bottom-left, bottom-center, bottom-right)
    :param is_mosaic: Chèn lặp lại toàn trang theo dạng gạch hoa văn (Mosaic)
    :param rotation: Góc xoay (0, 45, 90, 180, 270...)
    :param opacity: Độ mờ trong suốt (0.05 đến 1.0)
    :param from_page: Bắt đầu từ trang mấy (1-based index)
    :param to_page: Đến trang mấy (1-based index, None = trang cuối)
    :param layer: 'over' (trên nội dung PDF) hoặc 'below' (dưới nội dung PDF)
    :param color_hex: Mã màu HEX của chữ
    :param font_family: Font chữ ('Arial', 'Times New Roman', 'Courier')
    :param font_size: Cỡ chữ watermark
    :param is_bold: In đậm
    :param is_italic: In nghiêng
    :param is_underline: Gạch chân
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Không tìm thấy file nguồn: {input_path}")

    orig_size = os.path.getsize(input_path)
    if orig_size == 0:
        raise ValueError("File PDF rỗng (0 bytes).")

    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    doc = fitz.open(input_path)
    if doc.is_encrypted:
        doc.close()
        raise ValueError("File PDF đang được cài mật khẩu bảo vệ. Vui lòng mở khóa trước khi chèn watermark.")

    total_pages = len(doc)
    if total_pages == 0:
        doc.close()
        raise ValueError("File PDF không có trang nào.")

    # Xử lý phạm vi trang áp dụng
    from_p = max(1, min(int(from_page or 1), total_pages))
    to_p = total_pages if not to_page else max(from_p, min(int(to_page), total_pages))

    rotation = int(rotation or 0) % 360
    opacity = max(0.05, min(float(opacity or 0.25), 1.0))
    is_overlay = (str(layer).lower() != 'below')

    # Xử lý màu sắc
    c_hex = str(color_hex).lstrip('#')
    if len(c_hex) == 6:
        try:
            r = int(c_hex[0:2], 16) / 255.0
            g = int(c_hex[2:4], 16) / 255.0
            b = int(c_hex[4:6], 16) / 255.0
            color_tuple = (r, g, b)
        except ValueError:
            color_tuple = (0.5, 0.5, 0.5)
    else:
        color_tuple = (0.5, 0.5, 0.5)

    # Xử lý fontname
    font_fam_clean = str(font_family).lower().strip()
    if 'times' in font_fam_clean:
        if is_bold and is_italic:
            fontname = "times-bold-italic"
        elif is_bold:
            fontname = "times-bold"
        elif is_italic:
            fontname = "times-italic"
        else:
            fontname = "times-roman"
    elif 'courier' in font_fam_clean:
        if is_bold and is_italic:
            fontname = "couri-bold-oblique"
        elif is_bold:
            fontname = "couri-bold"
        elif is_italic:
            fontname = "couri-oblique"
        else:
            fontname = "couri"
    else:
        if is_bold and is_italic:
            fontname = "helv-bold-oblique"
        elif is_bold:
            fontname = "helv-bold"
        elif is_italic:
            fontname = "helv-oblique"
        else:
            fontname = "helv"

    font_size = float(font_size or 36)

    # Nếu watermark là hình ảnh, chuẩn bị ảnh có độ trong suốt bằng Pillow
    prepared_image_bytes = None
    if watermark_type == 'image' and watermark_image_path and os.path.exists(watermark_image_path):
        import io
        from PIL import Image
        try:
            pil_img = Image.open(watermark_image_path).convert("RGBA")
            if opacity < 1.0:
                r_ch, g_ch, b_ch, a_ch = pil_img.split()
                a_ch = a_ch.point(lambda p: int(p * opacity))
                pil_img.putalpha(a_ch)
            buf = io.BytesIO()
            pil_img.save(buf, format="PNG")
            prepared_image_bytes = buf.getvalue()
        except Exception:
            prepared_image_bytes = None

    # Tọa độ neo (fractional x, y) cho 9 vị trí:
    pos_coords = {
        'top-left': (0.2, 0.15),
        'top-center': (0.5, 0.15),
        'top-right': (0.8, 0.15),
        'middle-left': (0.2, 0.5),
        'middle-center': (0.5, 0.5),
        'middle-right': (0.8, 0.5),
        'bottom-left': (0.2, 0.85),
        'bottom-center': (0.5, 0.85),
        'bottom-right': (0.8, 0.85)
    }

    # Danh sách các điểm chèn (Center points)
    def get_target_centers(w, h):
        if is_mosaic:
            # Lưới 3x3 phủ đều trang
            pts = []
            for row in [0.2, 0.5, 0.8]:
                for col in [0.2, 0.5, 0.8]:
                    pts.append(fitz.Point(w * col, h * row))
            return pts
        else:
            fx, fy = pos_coords.get(position, (0.5, 0.5))
            return [fitz.Point(w * fx, h * fy)]

    # Tiến hành chèn watermark vào từng trang
    for page_idx in range(from_p - 1, to_p):
        page = doc[page_idx]
        w = page.rect.width
        h = page.rect.height
        centers = get_target_centers(w, h)

        if watermark_type == 'image' and prepared_image_bytes:
            # Chèn ảnh watermark
            # Kích thước ảnh watermark
            img_w = min(180.0, w * 0.35)
            img_h = img_w * 0.75

            for center in centers:
                rect = fitz.Rect(
                    center.x - img_w / 2,
                    center.y - img_h / 2,
                    center.x + img_w / 2,
                    center.y + img_h / 2
                )
                page.insert_image(
                    rect,
                    stream=prepared_image_bytes,
                    keep_proportion=True,
                    overlay=is_overlay,
                    rotate=rotation
                )
        else:
            # Chèn chữ watermark
            text_str = str(watermark_text).strip() or 'BẢN QUYỀN'
            try:
                text_len = fitz.get_text_length(text_str, fontname=fontname, fontsize=font_size)
            except Exception:
                fontname = "helv"
                text_len = fitz.get_text_length(text_str, fontname=fontname, fontsize=font_size)

            for center in centers:
                start_pt = fitz.Point(center.x - text_len / 2, center.y + font_size / 3)

                if rotation != 0:
                    morph = (center, fitz.Matrix(-rotation))
                    page.insert_text(
                        start_pt,
                        text_str,
                        fontname=fontname,
                        fontsize=font_size,
                        color=color_tuple,
                        morph=morph,
                        fill_opacity=opacity,
                        overlay=is_overlay
                    )
                else:
                    page.insert_text(
                        start_pt,
                        text_str,
                        fontname=fontname,
                        fontsize=font_size,
                        color=color_tuple,
                        fill_opacity=opacity,
                        overlay=is_overlay
                    )

                if is_underline:
                    underline_y = start_pt.y + 3.0
                    p_start = fitz.Point(start_pt.x, underline_y)
                    p_end = fitz.Point(start_pt.x + text_len, underline_y)
                    if rotation != 0:
                        mat = fitz.Matrix(-rotation)
                        # Biến đổi theo tâm xoay center
                        p_start = (p_start - center) * mat + center
                        p_end = (p_end - center) * mat + center
                    page.draw_line(p_start, p_end, color=color_tuple, width=max(1.0, font_size * 0.05), overlay=is_overlay)

    doc.save(output_path, garbage=3, deflate=True)
    doc.close()

    result_size = os.path.getsize(output_path)
    return {
        'status': 'success',
        'watermark_type': watermark_type,
        'watermark_text': watermark_text,
        'total_pages': total_pages,
        'applied_pages': (to_p - from_p + 1),
        'position': position,
        'is_mosaic': is_mosaic,
        'rotation': rotation,
        'opacity': opacity,
        'layer': layer,
        'result_size': result_size,
        'result_size_formatted': format_size(result_size),
        'output_path': output_path
    }
