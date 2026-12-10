import os
from pathlib import Path
from urllib.parse import quote_plus
from dotenv import load_dotenv

# Thư mục gốc của toàn bộ dự án (thư mục cha của src/)
BASE_DIR = Path(__file__).resolve().parent.parent

# Nạp biến môi trường từ file .env
load_dotenv(BASE_DIR / '.env')


def build_database_uri() -> str:
    """Xây dựng chuỗi kết nối SQLAlchemy từ biến môi trường (.env)."""
    explicit_uri = os.environ.get('DATABASE_URI')
    if explicit_uri:
        return explicit_uri

    db_host = os.environ.get('DB_HOST')
    db_user = os.environ.get('DB_USER')
    db_password = os.environ.get('DB_PASSWORD', '')
    db_name = os.environ.get('DB_NAME')
    db_port = os.environ.get('DB_PORT', '3306')
    db_charset = os.environ.get('DB_CHARSET', 'utf8mb4')

    if db_host and db_user and db_name:
        return (
            f"mysql+pymysql://{quote_plus(db_user)}:{quote_plus(db_password)}"
            f"@{db_host}:{db_port}/{db_name}?charset={db_charset}"
        )

    db_dir = os.path.join(BASE_DIR, 'src', 'database')
    return f"sqlite:///{os.path.join(db_dir, 'toolhub.db')}"


class Config:
    """Cấu hình chung cho toàn bộ ứng dụng ToolHub Flask."""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'toolhub-dev-secret-key-2025-secure')

    # Cấu hình tải tệp tin và lưu trữ tạm
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # Giới hạn tối đa 50MB cho mỗi tệp

    # Danh sách định dạng tệp tin hợp lệ theo từng phân hệ
    ALLOWED_EXTENSIONS = {
        'pdf': {'pdf'},
        'image': {'png', 'jpg', 'jpeg', 'gif', 'webp'},
        'office': {'docx', 'doc', 'xlsx', 'xls', 'pptx', 'ppt'}
    }

    # Cấu hình Cơ sở dữ liệu (ưu tiên MySQL từ .env, fallback SQLite)
    DATABASE_DIR = os.path.join(BASE_DIR, 'src', 'database')
    DATABASE_URI = build_database_uri()

    # Tự động reload khi template thay đổi
    TEMPLATES_AUTO_RELOAD = True
