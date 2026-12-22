from django.conf import settings
from django.db import models


class Customer(models.Model):
    class Gender(models.TextChoices):
        MALE = "M", "Nam"
        FEMALE = "F", "Nữ"
        OTHER = "O", "Khác"

    full_name = models.CharField("Họ tên", max_length=100)
    gender = models.CharField("Giới tính", max_length=1, choices=Gender.choices, default=Gender.MALE)
    nationality = models.CharField("Quốc tịch", max_length=50, default="Việt Nam")
    phone = models.CharField("Số điện thoại", max_length=15)
    email = models.EmailField("Email", blank=True)
    address = models.CharField("Địa chỉ", max_length=255, blank=True)
    id_number = models.CharField("CCCD/Hộ chiếu", max_length=20, unique=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="customer_profile", verbose_name="Tài khoản"
    )
    created_at = models.DateTimeField("Tạo lúc", auto_now_add=True)

    class Meta:
        db_table = "customer"
        verbose_name = "Khách hàng"
        verbose_name_plural = "Khách hàng"
        ordering = ["-id"]

    def __str__(self):
        return f"{self.full_name} ({self.phone})"


class Staff(models.Model):
    class Position(models.TextChoices):
        MANAGER = "MANAGER", "Quản lý"
        RECEPTIONIST = "RECEPTIONIST", "Lễ tân"
        HOUSEKEEPER = "HOUSEKEEPER", "Buồng phòng"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="staff_profile")
    full_name = models.CharField("Họ tên", max_length=100)
    position = models.CharField("Chức vụ", max_length=30, choices=Position.choices)
    manager = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="subordinates", verbose_name="Quản lý trực tiếp"
    )
    hired_date = models.DateField("Ngày vào làm")
    phone = models.CharField("Số điện thoại", max_length=15, blank=True)

    class Meta:
        db_table = "staff"
        verbose_name = "Nhân viên"
        verbose_name_plural = "Nhân viên"
        ordering = ["id"]

    def __str__(self):
        return f"{self.full_name} - {self.get_position_display()}"


class AuditLog(models.Model):
    table_name = models.CharField(max_length=50)
    row_id = models.BigIntegerField()
    action = models.CharField(max_length=20)
    old_data = models.TextField(blank=True, null=True)
    new_data = models.TextField(blank=True, null=True)
    db_user = models.CharField(max_length=100, blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "audit_log"
        verbose_name = "Nhật ký thao tác"
        verbose_name_plural = "Nhật ký thao tác"
        ordering = ["-changed_at"]

    def __str__(self):
        return f"{self.table_name}#{self.row_id} {self.action}"
