"""
=========================================================
DATABASE MODELS - MODELS.PY
Định nghĩa các thực thể CSDL bằng SQLAlchemy ORM.
Khi cần thêm bảng hoặc cột mới, chỉ cần khai báo thêm tại đây!
=========================================================
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import declarative_base, relationship, backref
from werkzeug.security import generate_password_hash, check_password_hash

# Lớp cơ sở cho toàn bộ Model ORM
Base = declarative_base()


def format_size(size_bytes: int) -> str:
    """Định dạng dung lượng bytes sang chuỗi hiển thị dễ đọc (B, KB, MB, GB)."""
    if not size_bytes or size_bytes < 0:
        return "0 B"
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{(size_bytes / 1024):.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{(size_bytes / (1024 * 1024)):.2f} MB"
    else:
        return f"{(size_bytes / (1024 * 1024 * 1024)):.2f} GB"


class User(Base):
    """
    Bảng người dùng (users):
    Lưu trữ tài khoản xác thực bằng email, mật khẩu đã mã hóa và trạng thái đăng nhập.
    """
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), default='user', nullable=False)  # 'admin' hoặc 'user'
    is_active = Column(Boolean, default=True, nullable=False)
    last_login_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Quan hệ 1-N với danh sách file của người dùng
    files = relationship('UserFile', back_populates='user', cascade='all, delete-orphan', lazy=True)

    def set_password(self, password: str):
        """Băm mật khẩu an toàn sử dụng Werkzeug PBKDF2/SHA256."""
        if not password or len(password) < 6:
            raise ValueError("Mật khẩu phải có tối thiểu 6 ký tự.")
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Kiểm tra mật khẩu nhập vào khớp với bản băm hay không."""
        if not self.password_hash or not password:
            return False
        return check_password_hash(self.password_hash, password)

    def to_dict(self) -> dict:
        """Chuyển đổi thành từ điển dữ liệu an toàn để trả về client (ẩn password_hash)."""
        display_name = self.email.split('@')[0] if self.email else 'User'
        return {
            'id': self.id,
            'email': self.email,
            'name': display_name.capitalize(),
            'role': self.role or 'user',
            'is_admin': (self.role == 'admin'),
            'is_active': self.is_active,
            'last_login_at': (self.last_login_at.isoformat() + 'Z') if self.last_login_at else None,
            'created_at': (self.created_at.isoformat() + 'Z') if self.created_at else None
        }

    def __repr__(self):
        return f"<User id={self.id} email='{self.email}'>"


class UserFile(Base):
    """
    Bảng tệp tin người dùng (user_files):
    Lưu trữ các file đã xử lý thành công qua các công cụ của ToolHub dành cho người dùng đã đăng nhập.
    """
    __tablename__ = 'user_files'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    original_name = Column(String(255), nullable=False)       # Tên file gốc người dùng tải lên
    file_name = Column(String(255), nullable=False)           # Tên file kết quả (kèm đuôi _nen.pdf, v.v.)
    file_path = Column(String(500), nullable=False)           # Đường dẫn lưu trữ vật lý trên server
    file_size = Column(Integer, default=0, nullable=False)    # Dung lượng file đã xử lý (bytes)
    file_type = Column(String(50), default='pdf')             # Loại file: pdf, png, jpg, docx, ...
    tool_slug = Column(String(100), default='nen-pdf')        # Mã công cụ (nen-pdf, gop-pdf, ...)
    tool_title = Column(String(100), default='Nén PDF')       # Tiêu đề công cụ
    meta_info = Column(Text, nullable=True)                   # JSON lưu chi tiết: original_size, saved_percent, level, ...
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship('User', back_populates='files')

    def to_dict(self) -> dict:
        """Chuyển đổi dữ liệu sang định dạng JSON trả về cho frontend."""
        import json
        meta = {}
        if self.meta_info:
            try:
                meta = json.loads(self.meta_info)
            except Exception:
                meta = {}

        return {
            'id': self.id,
            'user_id': self.user_id,
            'original_name': self.original_name,
            'file_name': self.file_name,
            'file_size': self.file_size,
            'file_size_formatted': format_size(self.file_size),
            'file_type': (self.file_type or 'pdf').lower(),
            'tool_slug': self.tool_slug,
            'tool_title': self.tool_title,
            'meta': meta,
            'download_url': f"/api/user/files/{self.id}/download",
            'created_at': (self.created_at.isoformat() + 'Z') if self.created_at else None
        }

    def __repr__(self):
        return f"<UserFile id={self.id} user_id={self.user_id} file_name='{self.file_name}'>"


class ToolConfig(Base):
    """
    Bảng cấu hình công cụ hệ thống (tool_configs):
    Quản lý danh sách các công cụ, phân loại và thông tin hiển thị.
    """
    __tablename__ = 'tool_configs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    title = Column(String(150), nullable=False)
    category = Column(String(50), default='pdf', nullable=False)  # pdf, image, developer, text
    description = Column(String(255), nullable=True)
    icon = Column(String(100), default='bi-tools')
    route_url = Column(String(150), nullable=True)
    is_enabled = Column(Boolean, default=True, nullable=False)
    disabled_reason = Column(String(255), nullable=True)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'slug': self.slug,
            'title': self.title,
            'category': self.category,
            'description': self.description or '',
            'icon': self.icon or 'bi-tools',
            'route_url': self.route_url or f"/{self.category}/{self.slug}",
            'is_enabled': self.is_enabled,
            'disabled_reason': self.disabled_reason or '',
            'sort_order': self.sort_order,
            'created_at': (self.created_at.isoformat() + 'Z') if self.created_at else None,
            'updated_at': (self.updated_at.isoformat() + 'Z') if self.updated_at else None
        }

    def __repr__(self):
        return f"<ToolConfig slug='{self.slug}' enabled={self.is_enabled}>"


class ToolUsageLog(Base):
    """
    Bảng nhật ký sử dụng công cụ & lưu lượng (tool_usage_logs):
    Ghi nhận mỗi lượt thực thi công cụ để phục vụ báo cáo, thống kê lưu lượng và lượt dùng theo chu kỳ.
    """
    __tablename__ = 'tool_usage_logs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    tool_slug = Column(String(100), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    status = Column(String(20), default='success', nullable=False)  # 'success', 'error'
    file_size = Column(Integer, default=0, nullable=False)          # Dung lượng dữ liệu xử lý (bytes)
    duration_ms = Column(Integer, default=0, nullable=False)        # Thời gian xử lý (mili giây)
    ip_address = Column(String(50), nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    user = relationship('User', backref=backref('usage_logs', lazy='dynamic'))

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'tool_slug': self.tool_slug,
            'user_id': self.user_id,
            'status': self.status,
            'file_size': self.file_size,
            'file_size_formatted': format_size(self.file_size),
            'duration_ms': self.duration_ms,
            'duration_sec': round(self.duration_ms / 1000.0, 2) if self.duration_ms else 0,
            'ip_address': self.ip_address,
            'created_at': (self.created_at.isoformat() + 'Z') if self.created_at else None
        }

    def __repr__(self):
        return f"<ToolUsageLog id={self.id} tool='{self.tool_slug}' status='{self.status}'>"


class SystemSetting(Base):
    """
    Bảng cấu hình hệ thống (system_settings):
    Lưu trữ cấu hình toàn cục: dung lượng upload, chế độ bảo trì, thời gian lưu file...
    """
    __tablename__ = 'system_settings'

    id = Column(Integer, primary_key=True, autoincrement=True)
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(Text, nullable=False)
    description = Column(String(255), nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'key': self.key,
            'value': self.value,
            'description': self.description,
            'updated_at': (self.updated_at.isoformat() + 'Z') if self.updated_at else None
        }

    def __repr__(self):
        return f"<SystemSetting key='{self.key}' value='{self.value}'>"


class Feedback(Base):
    """
    Bảng báo lỗi và góp ý từ người dùng (feedbacks):
    Lưu trữ các phản hồi về lỗi công cụ hoặc đề xuất tính năng mới.
    """
    __tablename__ = 'feedbacks'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    feedback_type = Column(String(30), default='bug', nullable=False)  # 'bug', 'suggestion', 'other'
    tool_name = Column(String(120), nullable=True)
    extra_info = Column(String(255), nullable=True)
    subject = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    contact_email = Column(String(255), nullable=True)
    page_url = Column(String(300), nullable=True)
    status = Column(String(30), default='new', nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    user = relationship('User', backref=backref('feedbacks', lazy='dynamic'))

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'user_id': self.user_id,
            'feedback_type': self.feedback_type,
            'tool_name': self.tool_name or '',
            'extra_info': self.extra_info or '',
            'subject': self.subject,
            'message': self.message,
            'contact_email': self.contact_email or '',
            'page_url': self.page_url or '',
            'status': self.status,
            'created_at': (self.created_at.isoformat() + 'Z') if self.created_at else None
        }

    def __repr__(self):
        return f"<Feedback id={self.id} type='{self.feedback_type}' status='{self.status}'>"
