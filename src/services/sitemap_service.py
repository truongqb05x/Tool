"""
=========================================================
SITEMAP & SEO SERVICE - SITEMAP_SERVICE.PY
Xây dựng sitemap.xml động chuẩn Google / Bing Webmaster:
- Tự động lấy tất cả các danh mục và công cụ hoạt động từ Database
- Thiết lập priority, changefreq và lastmod tối ưu hóa công cụ tìm kiếm
- Cung cấp robots.txt chuẩn SEO cho máy chủ tìm kiếm thu thập dữ liệu
=========================================================
"""

from datetime import datetime
from typing import List, Dict, Any
from ..database import db_session, ToolConfig


# Danh sách các trang tĩnh cơ bản và danh mục cố định
STATIC_PAGES = [
    {"path": "/", "changefreq": "daily", "priority": "1.0", "title": "Trang Chủ - ToolHub"},
    {"path": "/pdf", "changefreq": "daily", "priority": "0.9", "title": "Tất Cả Công Cụ PDF"},
    {"path": "/anh", "changefreq": "daily", "priority": "0.9", "title": "Chỉnh Sửa Hình Ảnh"},
    {"path": "/developer", "changefreq": "weekly", "priority": "0.8", "title": "Công Cụ Lập Trình"},
    {"path": "/text", "changefreq": "weekly", "priority": "0.8", "title": "Xử Lý Văn Bản"},
    {"path": "/txt", "changefreq": "weekly", "priority": "0.8", "title": "Công Cụ Tệp TXT"},
    {"path": "/tien-ich", "changefreq": "weekly", "priority": "0.7", "title": "Tiện Ích & QR Code"},
    {"path": "/trogiup", "changefreq": "monthly", "priority": "0.5", "title": "Trung Tâm Trợ Giúp & FAQ"},
    {"path": "/dieukhoan", "changefreq": "monthly", "priority": "0.3", "title": "Điều Khoản & Chính Sách Bảo Mật"}
]

# Danh sách URL chi tiết các công cụ nếu DB chưa có
FALLBACK_TOOL_URLS = [
    # PDF Tools
    "/pdf/nen-pdf", "/pdf/gop-pdf", "/pdf/tach-pdf", "/pdf/xoay-pdf",
    "/pdf/them-so-trang-pdf", "/pdf/them-watermark-pdf", "/pdf/pdf-sang-word",
    "/pdf/word-sang-pdf", "/pdf/pdf-sang-excel", "/pdf/excel-sang-pdf",
    "/pdf/pdf-sang-powerpoint", "/pdf/powerpoint-sang-pdf", "/pdf/pdf-sang-anh",
    "/pdf/anh-sang-pdf", "/pdf/xoa-trang-pdf", "/pdf/sap-xep-trang-pdf",
    "/pdf/trich-xuat-trang-pdf", "/pdf/chinh-sua-pdf", "/pdf/bao-ve-pdf",
    "/pdf/mo-khoa-pdf", "/pdf/ky-pdf", "/pdf/so-sanh-pdf", "/pdf/ocr-pdf", "/pdf/doc-thong-tin-pdf",

    # Image Tools
    "/anh/nen-anh", "/anh/thay-doi-kich-thuoc", "/anh/cat-anh",
    "/anh/chuyen-sang-jpg", "/anh/chuyen-tu-jpg", "/anh/chinh-sua-anh",
    "/anh/nang-cap-anh", "/anh/xoa-phong", "/anh/dong-dau-anh",
    "/anh/tao-anh-che", "/anh/xoay-anh", "/anh/html-sang-anh", "/anh/lam-mo-mat",

    # TXT & Văn bản
    "/txt/gop-file-txt", "/txt/tach-file-txt", "/txt/nen-file-txt",
    "/txt/txt-sang-pdf", "/txt/pdf-sang-txt", "/van-ban/dem-tu",
    "/van-ban/dem-ky-tu", "/van-ban/dem-dong", "/van-ban/dem-cau",

    # Developer & Tiện ích
    "/developer/json-formatter", "/developer/base64-encode",
    "/developer/url-codec", "/developer/uuid-generator",
    "/tien-ich/tao-ma-qr"
]


def get_all_sitemap_urls(base_url: str = "") -> List[Dict[str, Any]]:
    """
    Thu thập toàn bộ URL của hệ thống:
    - Các trang chính
    - Các công cụ đang bật từ bảng ToolConfig trong CSDL
    - Các URL công cụ fallback đầy đủ
    """
    clean_base = base_url.rstrip("/") if base_url else ""
    today_str = datetime.utcnow().strftime("%Y-%m-%d")
    urls_map = {}

    # 1. Thêm các trang tĩnh
    for p in STATIC_PAGES:
        full_loc = f"{clean_base}{p['path']}"
        urls_map[full_loc] = {
            "loc": full_loc,
            "path": p["path"],
            "title": p["title"],
            "lastmod": today_str,
            "changefreq": p["changefreq"],
            "priority": p["priority"]
        }

    # 2. Lấy các công cụ từ CSDL SQLite
    session = db_session()
    try:
        tools = session.query(ToolConfig).all()
        for t in tools:
            # Chỉ index các công cụ đang được bật
            if not t.is_enabled:
                continue

            route = t.route_url or f"/{t.category}/{t.slug}"
            full_loc = f"{clean_base}{route}"
            prio = "0.9" if t.slug in ("nen-pdf", "gop-pdf", "pdf-sang-word", "nen-anh") else "0.8"
            lastmod = t.updated_at.strftime("%Y-%m-%d") if t.updated_at else today_str

            urls_map[full_loc] = {
                "loc": full_loc,
                "path": route,
                "title": f"{t.title} - ToolHub",
                "lastmod": lastmod,
                "changefreq": "weekly",
                "priority": prio
            }
    except Exception as e:
        print(f"[Sitemap Service Warning] Lỗi đọc công cụ từ DB: {e}")

    # 3. Bổ sung các công cụ fallback nếu chưa có trong DB
    for route in FALLBACK_TOOL_URLS:
        full_loc = f"{clean_base}{route}"
        if full_loc not in urls_map:
            prio = "0.9" if "nen" in route or "word" in route else "0.8"
            title_slug = route.split("/")[-1].replace("-", " ").capitalize()
            urls_map[full_loc] = {
                "loc": full_loc,
                "path": route,
                "title": f"{title_slug} - ToolHub",
                "lastmod": today_str,
                "changefreq": "weekly",
                "priority": prio
            }

    return list(urls_map.values())


def generate_sitemap_xml(base_url: str = "") -> str:
    """
    Tạo nội dung XML chuẩn sitemap.org version 0.9 để Google / Bing index.
    """
    urls = get_all_sitemap_urls(base_url)

    xml_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'
        ' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"'
        ' xsi:schemaLocation="http://www.sitemaps.org/schemas/sitemap/0.9'
        ' http://www.sitemaps.org/schemas/sitemap/0.9/sitemap.xsd">'
    ]

    for item in urls:
        xml_lines.append("  <url>")
        xml_lines.append(f"    <loc>{item['loc']}</loc>")
        xml_lines.append(f"    <lastmod>{item['lastmod']}</lastmod>")
        xml_lines.append(f"    <changefreq>{item['changefreq']}</changefreq>")
        xml_lines.append(f"    <priority>{item['priority']}</priority>")
        xml_lines.append("  </url>")

    xml_lines.append("</urlset>")
    return "\n".join(xml_lines)


def generate_robots_txt(base_url: str = "") -> str:
    """
    Tạo nội dung robots.txt cho máy chủ tìm kiếm:
    - Cho phép lập chỉ mục các trang công cụ công khai
    - Chặn khu vực Admin và API riêng tư
    - Trỏ tới sitemap.xml
    """
    clean_base = base_url.rstrip("/") if base_url else ""
    sitemap_url = f"{clean_base}/sitemap.xml" if clean_base else "/sitemap.xml"

    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin/",
        "Disallow: /api/",
        "Disallow: /uploads/",
        "",
        f"Sitemap: {sitemap_url}"
    ]
    return "\n".join(lines)
