from django.apps import AppConfig
from django.db.models.signals import post_migrate
 
 
def create_groups(sender, **kwargs):
    from django.contrib.auth.models import Group, Permission
    from django.contrib.contenttypes.models import ContentType
 
    mapping = {
        "KhachHang": [],
        "LeTan": ["bookings", "billing", "accounts"],
        "BuongPhong": ["rooms"],
        "QuanLy": None,  # None = tất cả quyền
    }
    for group_name, apps in mapping.items():
        group, _ = Group.objects.get_or_create(name=group_name)
        if apps is None:
            group.permissions.set(Permission.objects.all())
        else:
            perms = Permission.objects.filter(content_type__app_label__in=apps)
            group.permissions.set(perms)
 
 
class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"
    verbose_name = "Tài khoản & khách hàng"
 
    def ready(self):
        post_migrate.connect(create_groups, sender=self)

