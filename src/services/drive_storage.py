"""
======================================================================
GOOGLE DRIVE STORAGE INTEGRATION CHO TOOLHUB - DRIVE_STORAGE.PY
Quản lý lưu trữ file PDF, Hình ảnh, TXT và file người dùng trên Google Drive.
======================================================================
"""

import os
import io
import json
import threading
from pathlib import Path
from typing import Optional, Tuple
from dotenv import load_dotenv

from google.oauth2.credentials import Credentials
from google.oauth2.service_account import Credentials as ServiceAccountCredentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload, MediaIoBaseUpload, MediaIoBaseDownload
from googleapiclient.errors import HttpError

# Project root & .env
_HERE = Path(__file__).resolve().parent.parent.parent
load_dotenv(_HERE / ".env")

def _resolve_config_path(env_key: str, default_rel: str) -> Path:
    val = os.getenv(env_key) or default_rel
    p = Path(val)
    return p if p.is_absolute() else (_HERE / p)


SCOPES = ["https://www.googleapis.com/auth/drive"]
ROOT_FOLDER_ID = os.getenv("GOOGLE_DRIVE_ROOT_FOLDER_ID", "").strip()

CREDENTIALS_FILE = _resolve_config_path("GOOGLE_DRIVE_CREDENTIALS_FILE", "config/credentials.json")
TOKEN_FILE = _resolve_config_path("GOOGLE_DRIVE_TOKEN_FILE", "config/token.json")

SERVICE_ACCOUNT_FILES = [
    _HERE / "config" / "service_account.json",
]

MIME_FOLDER = "application/vnd.google-apps.folder"
MIME_MAP = {
    "pdf": "application/pdf",
    "doc": "application/msword",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "txt": "text/plain",
    "csv": "text/csv",
    "html": "text/html",
    "zip": "application/zip",
    "json": "application/json",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
    "gif": "image/gif",
    "svg": "image/svg+xml",
}


class DriveStorage:
    """Singleton wrapper quanh Google Drive API v3 cho ToolHub."""

    _instance: Optional["DriveStorage"] = None
    _lock = threading.Lock()

    def __init__(self):
        self._service = None
        self._auth_type = None
        self._account_email = None
        self._folder_cache: dict = {}

    @classmethod
    def get_service_account_path(cls) -> Optional[Path]:
        """Tìm file Service Account JSON từ .env hoặc thư mục config/."""
        env_sa = (
            os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE")
            or os.getenv("GOOGLE_DRIVE_KEY_FILE")
            or os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        )
        if env_sa:
            p = Path(env_sa)
            if not p.is_absolute():
                p = _HERE / p
            if p.exists():
                return p

        for sa_path in SERVICE_ACCOUNT_FILES:
            if sa_path.exists():
                return sa_path

        config_dir = _HERE / "config"
        if config_dir.exists():
            for f in config_dir.glob("*service_account*.json"):
                return f
        return None

    @classmethod
    def drive_enabled(cls) -> bool:
        """Kiểm tra xem Drive integration đã được cấu hình hay chưa."""
        if cls.get_service_account_path() is not None or os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON"):
            return True
        return TOKEN_FILE.exists() or bool(os.getenv("GOOGLE_DRIVE_TOKEN_JSON") or os.getenv("DRIVE_TOKEN_JSON"))

    @classmethod
    def get_instance(cls) -> "DriveStorage":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def authenticate(self) -> bool:
        """Xác thực với Google Drive (ưu tiên Service Account hoặc OAuth2 Token)."""
        creds = None
        auth_mode = os.getenv("DRIVE_AUTH_MODE", "auto").lower()

        if auth_mode == "service_account":
            creds = self._load_service_account()

        if not creds and auth_mode != "service_account_only":
            env_token = os.getenv("GOOGLE_DRIVE_TOKEN_JSON") or os.getenv("DRIVE_TOKEN_JSON")
            if env_token:
                try:
                    creds = Credentials.from_authorized_user_info(json.loads(env_token), SCOPES)
                    self._auth_type = "oauth2"
                except Exception as e:
                    print(f"[Drive] Không thể nạp token từ biến môi trường: {e}")

            if not creds and TOKEN_FILE.exists():
                try:
                    creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
                    self._auth_type = "oauth2"
                except Exception as e:
                    print(f"[Drive] Không thể nạp token.json: {e}")

            if creds and not creds.valid:
                if creds.expired and creds.refresh_token:
                    try:
                        creds.refresh(Request())
                        TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
                        TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
                    except Exception as e:
                        print(f"[Drive] Refresh OAuth token thất bại: {e}")
                        creds = None
                else:
                    creds = None

        if not creds and auth_mode != "oauth2":
            creds = self._load_service_account()

        if not creds:
            if not CREDENTIALS_FILE.exists():
                print(f"[Drive] Không tìm thấy Service Account hoặc credentials.json tại: {CREDENTIALS_FILE}")
                return False
            try:
                flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), SCOPES)
                creds = flow.run_local_server(port=0)
                self._auth_type = "oauth2"
                TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
                TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
            except Exception as fe:
                print(f"[Drive] Không thể xác thực OAuth2: {fe}")
                return False

        try:
            self._service = build("drive", "v3", credentials=creds)
            return True
        except Exception as e:
            print(f"[Drive] Lỗi khởi tạo Drive service: {e}")
            return False

    def _load_service_account(self):
        sa_json_env = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
        if sa_json_env:
            try:
                sa_info = json.loads(sa_json_env)
                creds = ServiceAccountCredentials.from_service_account_info(sa_info, scopes=SCOPES)
                self._auth_type = "service_account"
                self._account_email = sa_info.get("client_email")
                return creds
            except Exception as e:
                print(f"[Drive] Lỗi nạp Service Account từ biến môi trường: {e}")

        sa_path = self.get_service_account_path()
        if sa_path:
            try:
                creds = ServiceAccountCredentials.from_service_account_file(str(sa_path), scopes=SCOPES)
                self._auth_type = "service_account"
                with open(sa_path, "r", encoding="utf-8") as f:
                    self._account_email = json.load(f).get("client_email")
                return creds
            except Exception as e:
                print(f"[Drive] Lỗi nạp Service Account từ {sa_path}: {e}")
        return None

    @property
    def service(self):
        if self._service is None:
            self.authenticate()
        return self._service

    @property
    def auth_type(self) -> Optional[str]:
        return self._auth_type

    @property
    def account_email(self) -> Optional[str]:
        return self._account_email

    def is_ready(self) -> bool:
        return self._service is not None or self.drive_enabled()

    def get_or_create_folder(self, name: str, parent_id: str = ROOT_FOLDER_ID) -> str:
        """Tìm hoặc tạo mới folder trên Google Drive."""
        cache_key = f"{parent_id}/{name}"
        if cache_key in self._folder_cache:
            return self._folder_cache[cache_key]

        try:
            safe_name = name.replace("'", "\\'")
            query = (
                f"name='{safe_name}' and mimeType='{MIME_FOLDER}' "
                f"and '{parent_id}' in parents and trashed=false"
            )
            resp = self.service.files().list(
                q=query,
                spaces="drive",
                fields="files(id, name)",
                pageSize=1,
                supportsAllDrives=True,
                includeItemsFromAllDrives=True,
            ).execute()
            files = resp.get("files", [])
            if files:
                folder_id = files[0]["id"]
                self._folder_cache[cache_key] = folder_id
                return folder_id
        except HttpError as e:
            print(f"[Drive] Lỗi tìm folder '{name}': {e}")

        meta = {
            "name": name,
            "mimeType": MIME_FOLDER,
            "parents": [parent_id],
        }
        folder = self.service.files().create(
            body=meta,
            fields="id",
            supportsAllDrives=True,
        ).execute()
        folder_id = folder["id"]
        self._folder_cache[cache_key] = folder_id
        return folder_id

    def get_category_folder_id(self, category: str) -> str:
        """Lấy hoặc tạo thư mục theo phân hệ (pdf, images, txt, ...) trong ROOT_FOLDER_ID."""
        return self.get_or_create_folder(category, ROOT_FOLDER_ID)

    def get_user_folder_id(self, user_id: str, category: Optional[str] = None) -> str:
        """Lấy hoặc tạo thư mục lưu trữ cho người dùng: users/{user_id}/[category]."""
        users_root = self.get_or_create_folder("users", ROOT_FOLDER_ID)
        user_dir = self.get_or_create_folder(str(user_id), users_root)
        if category:
            return self.get_or_create_folder(category, user_dir)
        return user_dir

    def _make_public(self, file_id: str):
        try:
            self.service.permissions().create(
                fileId=file_id,
                body={"type": "anyone", "role": "reader"},
                supportsAllDrives=True,
            ).execute()
        except HttpError as e:
            print(f"[Drive] Không thể đặt quyền công khai cho {file_id}: {e}")

    def upload_file(
        self,
        local_path: str,
        drive_folder_id: str = ROOT_FOLDER_ID,
        filename: Optional[str] = None,
        mime_type: Optional[str] = None,
        make_public: bool = True,
    ) -> Tuple[str, str]:
        """Upload file từ đường dẫn local lên Google Drive. Trả về (file_id, url)."""
        path = Path(local_path)
        filename = filename or path.name
        ext = path.suffix.lstrip(".").lower()
        mime_type = mime_type or MIME_MAP.get(ext, "application/octet-stream")

        file_meta = {"name": filename, "parents": [drive_folder_id]}
        media = MediaFileUpload(str(path), mimetype=mime_type, resumable=True)

        result = self.service.files().create(
            body=file_meta,
            media_body=media,
            fields="id",
            supportsAllDrives=True,
        ).execute()
        file_id = result["id"]

        if make_public:
            self._make_public(file_id)

        url = f"https://drive.google.com/uc?id={file_id}&export=download"
        return file_id, url

    def upload_bytes(
        self,
        data: bytes,
        filename: str,
        drive_folder_id: str = ROOT_FOLDER_ID,
        mime_type: Optional[str] = None,
        make_public: bool = True,
    ) -> Tuple[str, str]:
        """Upload dữ liệu bytes lên Google Drive. Trả về (file_id, url)."""
        ext = Path(filename).suffix.lstrip(".").lower()
        mime_type = mime_type or MIME_MAP.get(ext, "application/octet-stream")

        file_meta = {"name": filename, "parents": [drive_folder_id]}
        media = MediaIoBaseUpload(io.BytesIO(data), mimetype=mime_type, resumable=True)

        result = self.service.files().create(
            body=file_meta,
            media_body=media,
            fields="id",
            supportsAllDrives=True,
        ).execute()
        file_id = result["id"]

        if make_public:
            self._make_public(file_id)

        url = f"https://drive.google.com/uc?id={file_id}&export=download"
        return file_id, url

    def delete_file(self, file_id: str) -> bool:
        """Xóa file hoặc folder trên Drive theo file_id."""
        try:
            self.service.files().delete(fileId=file_id, supportsAllDrives=True).execute()
            keys_to_del = [k for k, v in self._folder_cache.items() if v == file_id]
            for k in keys_to_del:
                del self._folder_cache[k]
            return True
        except HttpError as e:
            if hasattr(e, "resp") and getattr(e.resp, "status", None) == 404:
                return True
            print(f"[Drive] Không thể xóa file/folder {file_id}: {e}")
            return False

    def find_file(self, name: str, parent_id: str = ROOT_FOLDER_ID) -> Optional[str]:
        """Tìm file theo tên trong folder, trả về file_id hoặc None."""
        try:
            safe_name = name.replace("'", "\\'")
            query = f"name='{safe_name}' and '{parent_id}' in parents and trashed=false"
            resp = self.service.files().list(
                q=query,
                spaces="drive",
                fields="files(id)",
                pageSize=1,
                supportsAllDrives=True,
                includeItemsFromAllDrives=True,
            ).execute()
            files = resp.get("files", [])
            return files[0]["id"] if files else None
        except Exception:
            return None

    def download_bytes(self, file_id: str) -> Optional[bytes]:
        """Tải nội dung file từ Google Drive về bộ nhớ (BytesIO) để stream cho người dùng."""
        if not file_id:
            return None
        try:
            req = self.service.files().get_media(fileId=file_id, supportsAllDrives=True)
            buf = io.BytesIO()
            downloader = MediaIoBaseDownload(buf, req)
            done = False
            while not done:
                _, done = downloader.next_chunk()
            return buf.getvalue()
        except HttpError as e:
            if hasattr(e, "resp") and getattr(e.resp, "status", None) == 404:
                return None
            print(f"[Drive] Lỗi tải file {file_id}: {e}")
            return None
        except Exception as e:
            print(f"[Drive] Lỗi tải file {file_id}: {e}")
            return None


def get_drive_storage() -> DriveStorage:
    """Trả về singleton DriveStorage."""
    return DriveStorage.get_instance()


def extract_drive_file_id(file_path: Optional[str]) -> Optional[str]:
    """Trích xuất Google Drive file_id từ chuỗi lưu trữ dạng gdrive://<file_id>."""
    if not file_path:
        return None
    if file_path.startswith("gdrive://"):
        return file_path[len("gdrive://"):].strip() or None
    return None


def store_result_to_drive(
    local_path: str,
    category: str,
    download_name: str,
    user_id=None,
    make_public: bool = False,
) -> str:
    """
    Upload tệp kết quả từ đường dẫn tạm lên Google Drive và xóa ngay tệp trên host.
    Trả về drive_file_id.
    """
    drive = get_drive_storage()
    if user_id:
        folder_id = drive.get_user_folder_id(str(user_id), category)
    else:
        folder_id = drive.get_category_folder_id(category)

    file_id, _ = drive.upload_file(
        local_path=local_path,
        drive_folder_id=folder_id,
        filename=download_name,
        make_public=make_public,
    )

    try:
        if local_path and os.path.exists(local_path):
            os.remove(local_path)
    except OSError:
        pass

    return file_id


def finalize_tool_result(
    local_output_path: str,
    category: str,
    download_name: str,
    download_prefix: str,
    original_name: str,
    file_type: str,
    file_size: int,
    tool_slug: str,
    tool_title: str,
    meta_dict: dict = None,
    temp_paths: list = None,
) -> dict:
    """
    Upload kết quả xử lý lên Google Drive, xóa toàn bộ file tạm trên host,
    lưu lịch sử vào bảng user_files (dạng gdrive://<id>) nếu người dùng đã đăng nhập.
    """
    from flask import request, session
    from .user_service import get_user_by_id
    from .user_file_service import save_user_file

    user_id = session.get("user_id")
    if not user_id:
        auth_id = request.headers.get("X-User-Id") or request.form.get("user_id")
        if auth_id and str(auth_id).isdigit():
            user_id = int(auth_id)
    if not user_id:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token_val = auth_header.split(" ", 1)[1].strip()
            if token_val.isdigit():
                user_id = int(token_val)

    user = get_user_by_id(user_id) if user_id else None
    active_user_id = user.id if (user and user.is_active) else None

    drive_file_id = store_result_to_drive(
        local_path=local_output_path,
        category=category,
        download_name=download_name,
        user_id=active_user_id,
    )

    for p in (temp_paths or []):
        try:
            if p and os.path.exists(p):
                os.remove(p)
        except OSError:
            pass

    saved_in_account = False
    user_file_id = None
    user_info = None
    download_url = f"{download_prefix}/{drive_file_id}/{download_name}"

    if active_user_id:
        user_file = save_user_file(
            user_id=active_user_id,
            original_name=original_name,
            file_name=download_name,
            file_path=f"gdrive://{drive_file_id}",
            file_size=file_size,
            file_type=file_type,
            tool_slug=tool_slug,
            tool_title=tool_title,
            meta_dict=meta_dict,
        )
        saved_in_account = True
        user_file_id = user_file.id
        user_info = {"id": user.id, "name": user.name, "email": user.email}

    return {
        "drive_file_id": drive_file_id,
        "download_url": download_url,
        "saved_in_account": saved_in_account,
        "user_file_id": user_file_id,
        "user_info": user_info,
    }


def build_download_response(file_bytes: bytes, filename: str, mimetype: str = "application/octet-stream"):
    """Trả về Flask Response tải file trực tiếp từ bytes, tương thích mọi WSGI server."""
    from urllib.parse import quote
    from flask import Response

    safe_name = os.path.basename(filename or "download")
    ascii_name = safe_name.encode("ascii", "ignore").decode("ascii").strip() or "download"
    ascii_name = ascii_name.replace('"', "").replace("\r", "").replace("\n", "")
    utf8_name = quote(safe_name, safe="")
    headers = {
        "Content-Disposition": f'attachment; filename="{ascii_name}"; filename*=UTF-8\'\'{utf8_name}',
        "Content-Length": str(len(file_bytes)),
        "Cache-Control": "no-store",
    }
    return Response(file_bytes, status=200, mimetype=mimetype, headers=headers)
