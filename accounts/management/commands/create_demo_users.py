"""Tạo 4 tài khoản demo theo đúng 4 vai trò + 1 superuser."""
from datetime import date
from django.contrib.auth.models import Group, Permission, User
from django.core.management.base import BaseCommand
from django.db import transaction
from accounts.models import Staff
 
 
class Command(BaseCommand):
    help = "Tạo tài khoản demo: admin, letan, buongphong, khach"
 
    @transaction.atomic
    def handle(self, *args, **opts):
        users = [
            ("admin", "Admin@2026!", "Nguyễn Văn Quản", "MANAGER", "QuanLy", True),
            ("letan", "Letan@2026!", "Trần Thị Lễ Tân", "RECEPTIONIST", "LeTan", False),
            ("buongphong", "Phong@2026!", "Lê Văn Buồng Phòng", "HOUSEKEEPER", "BuongPhong", False),
            ("khach", "Khach@2026!", "Phạm Thị Khách", None, "KhachHang", False),
        ]
        manager = None
        for username, password, name, position, group_name, is_super in users:
            user, created = User.objects.get_or_create(username=username, defaults={"email": f"{username}@hotel.demo", "is_staff": True if position else False, "is_superuser": is_super})
            if created:
                user.set_password(password)
                user.save()
            group, _ = Group.objects.get_or_create(name=group_name)
            user.groups.add(group)
            if position:
                staff, _ = Staff.objects.get_or_create(
                    user=user,
                    defaults={"full_name": name, "position": position, "manager": manager,
                              "hired_date": date(2024, 5, 1), "phone": "0987654321"},
                )
                if position == "MANAGER":
                    manager = staff
            self.stdout.write(f"  ✓ {username} / {password} ({group_name})")
 
        # Cấp quyền Django cho từng nhóm để vào đúng nghiệp vụ.
        perms_for = {
            "LeTan": [
                "bookings.add_booking", "bookings.change_booking", "bookings.view_booking",
                "accounts.add_customer", "accounts.change_customer", "accounts.view_customer",
                "billing.add_invoice", "billing.view_invoice",
                "bookings.add_bookingservice", "bookings.view_bookingservice",
            ],
            "BuongPhong": ["rooms.change_room", "rooms.view_room"],
            "QuanLy": None,  # full quyền
            "KhachHang": ["bookings.add_booking", "bookings.view_booking"],
        }
        for group_name, codenames in perms_for.items():
            group, _ = Group.objects.get_or_create(name=group_name)
            if codenames is None:
                qs = Permission.objects.all()
            else:
                by_app = {}
                for codename in codenames:
                    app_label, code = codename.split(".", 1)
                    by_app.setdefault(app_label, []).append(code)
                ids = []
                for app_label, codes in by_app.items():
                    ids.extend(
                        Permission.objects.filter(
                            content_type__app_label=app_label, codename__in=codes
                        ).values_list("id", flat=True)
                    )
                qs = Permission.objects.filter(id__in=ids)
            group.permissions.set(qs)
            self.stdout.write(f"  ✓ quyền cho nhóm {group_name}: {qs.count()} permission(s)")
 
        self.stdout.write(self.style.SUCCESS("Đã tạo tài khoản demo."))
