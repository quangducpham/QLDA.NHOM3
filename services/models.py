from django.db import models


class Service(models.Model):
    name = models.CharField("Tên dịch vụ", max_length=100, unique=True)
    group_name = models.CharField("Nhóm", max_length=50, default="Khác")
    price = models.DecimalField("Đơn giá", max_digits=12, decimal_places=0, default=0)
    is_active = models.BooleanField("Đang bán", default=True)

    class Meta:
        db_table = "service"
        verbose_name = "Dịch vụ"
        verbose_name_plural = "Dịch vụ"
        ordering = ["group_name", "id"]

    def __str__(self):
        from core.utils import format_money
        return f"{self.name} - {format_money(self.price)}đ"
