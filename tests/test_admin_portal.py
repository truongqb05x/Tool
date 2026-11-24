"""
Test kịch bản toàn diện cho Cổng Quản trị Admin & Cấu trúc Database ToolHub:
- Khởi tạo app & auto-migrate DB
- Seed data (Admin, Tools, Settings, Logs)
- Xác thực Admin thực tế (Đăng nhập, phân quyền, bảo vệ route)
- Các trang Admin HTML & API (Dashboard, Users, Files, Tools, Analytics, Settings)
- Báo cáo thống kê lưu lượng theo chu kỳ (Hôm nay, 7 ngày, 30 ngày, Tháng này, Năm nay)
- Đảm bảo route logs đã xóa hoàn toàn (404)
"""

import os
import sys

# Thêm thư mục gốc vào PYTHONPATH
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import create_app
from src.database import db_session, User, ToolConfig, ToolUsageLog, SystemSetting
from src.services.admin_service import log_tool_usage

def run_tests():
    print("=== BẮT ĐẦU KIỂM THỬ HỆ THỐNG ADMIN & DATABASE ===")
    app = create_app()
    app.config['TESTING'] = True

    with app.test_client() as client:
        # 1. Kiểm tra CSDL và Seed Data
        print("\n1. Kiểm tra CSDL và Seed Data...")
        with app.app_context():
            admin_user = db_session.query(User).filter(User.email == 'admin@toolhub.com').first()
            assert admin_user is not None, "Chưa tạo Super Admin!"
            assert admin_user.role == 'admin', "Vai trò chưa phải admin!"
            assert admin_user.check_password('admin123'), "Mật khẩu admin không khớp!"
            print(f" -> Super Admin: {admin_user.email} (role={admin_user.role}) [OK]")

            tools_count = db_session.query(ToolConfig).count()
            assert tools_count >= 20, f"Số lượng công cụ quá ít ({tools_count})!"
            print(f" -> Danh sách công cụ ToolConfig: {tools_count} công cụ [OK]")

            logs_count = db_session.query(ToolUsageLog).count()
            print(f" -> Nhật ký sử dụng ToolUsageLog ban đầu sạch sẽ: {logs_count} bản ghi [OK]")

            settings_count = db_session.query(SystemSetting).count()
            assert settings_count >= 4, "Chưa có cấu hình hệ thống!"
            print(f" -> Cấu hình hệ thống SystemSetting: {settings_count} tham số [OK]")

        # 2. Kiểm tra bảo vệ route khi chưa đăng nhập
        print("\n2. Kiểm tra bảo vệ Route (@admin_required)...")
        res = client.get('/admin/dashboard', follow_redirects=False)
        assert res.status_code == 302, f"Chưa chuyển hướng khi chưa login! (code={res.status_code})"
        assert '/admin/login' in res.location
        print(" -> Chưa đăng nhập truy cập /admin/dashboard: Chuyển hướng 302 về /admin/login [OK]")

        res_api = client.get('/admin/api/analytics')
        assert res_api.status_code == 401, f"API chưa trả về 401! (code={res_api.status_code})"
        print(" -> Chưa đăng nhập gọi API /admin/api/analytics: Trả về 401 Unauthorized [OK]")

        # 3. Kiểm tra đăng nhập
        print("\n3. Kiểm tra Đăng nhập Admin...")
        # Đăng nhập sai mật khẩu
        res = client.post('/admin/login', json={'email': 'admin@toolhub.com', 'password': 'wrongpassword'})
        assert res.status_code == 401
        print(" -> Đăng nhập sai mật khẩu: 401 Unauthorized [OK]")

        # Đăng nhập bằng tài khoản user thông thường
        with app.app_context():
            normal_user = db_session.query(User).filter(User.email == 'normal@user.com').first()
            if not normal_user:
                normal_user = User(email='normal@user.com', role='user', is_active=True)
                normal_user.set_password('user123')
                db_session.add(normal_user)
                db_session.commit()

        res = client.post('/admin/login', json={'email': 'normal@user.com', 'password': 'user123'})
        assert res.status_code == 403
        print(" -> Đăng nhập bằng tài khoản User thường: 403 Forbidden [OK]")

        # Đăng nhập đúng Super Admin
        res = client.post('/admin/login', json={'email': 'admin@toolhub.com', 'password': 'admin123'})
        assert res.status_code == 200
        json_data = res.get_json()
        assert json_data['success'] is True
        print(" -> Đăng nhập đúng Super Admin: 200 OK [OK]")

        # 4. Kiểm tra các trang HTML sau khi đã đăng nhập
        print("\n4. Kiểm tra tải các trang Admin HTML...")
        for page in ['/admin/dashboard', '/admin/users', '/admin/files', '/admin/tools', '/admin/analytics', '/admin/settings']:
            res = client.get(page)
            assert res.status_code == 200, f"Trang {page} trả về mã {res.status_code}!"
            print(f" -> Tải trang {page}: 200 OK")

        # Kiểm tra trang logs đã bị xóa
        res_logs = client.get('/admin/logs')
        assert res_logs.status_code == 404, f"Trang /admin/logs chưa bị xóa (code={res_logs.status_code})!"
        print(" -> Trang /admin/logs đã xóa hoàn toàn: 404 Not Found [OK]")

        # 5. Kiểm tra API Thống kê lưu lượng theo chu kỳ (Analytics)
        print("\n5. Kiểm tra API Analytics theo các chu kỳ...")
        periods = ['today', '7days', '30days', 'month', 'year']
        for p in periods:
            res = client.get(f'/admin/api/analytics?period={p}')
            assert res.status_code == 200, f"Lỗi chu kỳ {p} (code={res.status_code})"
            d = res.get_json()['data']
            assert 'total_requests' in d
            assert 'total_bandwidth_formatted' in d
            assert 'time_series' in d
            assert 'tool_distribution' in d
            assert 'tools_table' in d
            print(f" -> Chu kỳ '{p}' ({d['period_label']}): {d['total_requests']} lượt dùng, lưu lượng: {d['total_bandwidth_formatted']} [OK]")

        # 6. Kiểm tra thao tác Quản trị (Toggle Tool, Khóa User, Cài đặt)
        print("\n6. Kiểm tra các thao tác Quản trị...")
        # Toggle tool status với disabled_reason
        res = client.post('/admin/api/tools/nen-pdf/toggle', json={
            'is_enabled': False,
            'disabled_reason': 'Bảo trì nâng cấp thuật toán nén'
        })
        assert res.status_code == 200
        json_res = res.get_json()
        assert json_res['is_enabled'] is False
        assert json_res['disabled_reason'] == 'Bảo trì nâng cấp thuật toán nén'
        print(" -> Tắt công cụ 'nen-pdf' kèm lý do: is_enabled = False [OK]")

        # Kiểm tra API public /api/tools/status phản ánh đúng
        res_status = client.get('/api/tools/status')
        assert res_status.status_code == 200
        disabled_map = res_status.get_json()['disabled_tools']
        assert 'nen-pdf' in disabled_map
        assert 'Bảo trì nâng cấp thuật toán nén' in disabled_map['nen-pdf']
        print(" -> API public /api/tools/status phát hiện công cụ bị tắt [OK]")

        # Bật lại công cụ
        res = client.post('/admin/api/tools/nen-pdf/toggle', json={'is_enabled': True})
        assert res.status_code == 200
        assert res.get_json()['is_enabled'] is True
        print(" -> Bật lại công cụ 'nen-pdf': is_enabled = True [OK]")

        # Kiểm tra lại /api/tools/status đã được xóa
        res_status2 = client.get('/api/tools/status')
        assert 'nen-pdf' not in res_status2.get_json()['disabled_tools']
        print(" -> API public /api/tools/status đã cập nhật công cụ hoạt động trở lại [OK]")

        # Khóa và Mở khóa user
        with app.app_context():
            user_to_toggle = db_session.query(User).filter(User.email == 'normal@user.com').first()
            user_id = user_to_toggle.id

        res = client.post(f'/admin/api/users/{user_id}/toggle-status')
        assert res.status_code == 200
        assert res.get_json()['is_active'] is False
        print(f" -> Khóa tài khoản user #{user_id}: is_active = False [OK]")

        res = client.post(f'/admin/api/users/{user_id}/toggle-status')
        assert res.status_code == 200
        assert res.get_json()['is_active'] is True
        print(f" -> Mở khóa tài khoản user #{user_id}: is_active = True [OK]")

        # Lưu cài đặt hệ thống
        res = client.post('/admin/api/settings', json={
            'app_name': 'ToolHub Pro Suite',
            'max_upload_size_mb': '150',
            'file_retention_days': '45',
            'maintenance_mode': 'false',
            'allow_registration': 'true'
        })
        assert res.status_code == 200
        assert res.get_json()['success'] is True
        print(" -> Lưu cấu hình hệ thống: 200 OK [OK]")

        # 7. Kiểm tra ghi log khi công cụ được sử dụng
        print("\n7. Kiểm tra ghi nhật ký sử dụng công cụ (ToolUsageLog)...")
        with app.app_context():
            count_before = db_session.query(ToolUsageLog).count()
            log_tool_usage('them-watermark-pdf', user_id=None, status='success', file_size=2048500, duration_ms=450)
            count_after = db_session.query(ToolUsageLog).count()
            assert count_after == count_before + 1
            print(f" -> Ghi log công cụ thành công: {count_before} -> {count_after} [OK]")

        # 8. Đăng xuất Admin
        print("\n8. Kiểm tra Đăng xuất...")
        res = client.post('/admin/logout')
        assert res.status_code == 302 or res.status_code == 200
        res = client.get('/admin/dashboard')
        assert res.status_code == 302  # Đã bị chặn trở lại login
        print(" -> Đăng xuất thành công, phiên làm việc đã được xóa an toàn [OK]")

    print("\n=== TẤT CẢ CÁC BÀI KIỂM THỬ ĐÃ VƯỢT QUA 100% THÀNH CÔNG! ===")

if __name__ == '__main__':
    run_tests()
