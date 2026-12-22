from decimal import Decimal, ROUND_HALF_UP
from django.conf import settings
from django.db import models


class Invoice(models.Model):
    class PaymentMethod(models.TextChoices):
        CASH = "CASH", "Tiền mặt"
        TRANSFER = "TRANSFER", "Chuyển khoản"
        CARD = "CARD", "Thẻ"

    booking = models.OneToOneField("bookings.Booking", on_delete=models.PROTECT, related_name="invoice", verbose_name="Phiếu đặt phòng")
    room_total = models.DecimalField("Tiền phòng", max_digits=14, decimal_places=0, default=0)
    service_total = models.DecimalField("Tiền dịch vụ", max_digits=14, decimal_places=0, default=0)
    vat_rate = models.DecimalField("Thuế suất (%)", max_digits=5, decimal_places=2, default=10)
    vat_amount = models.DecimalField("Tiền VAT", max_digits=14, decimal_places=0, default=0)
    deposit_paid = models.DecimalField("Đã cọc", max_digits=14, decimal_places=0, default=0)
    total = models.DecimalField("Phải trả", max_digits=14, decimal_places=0, default=0)
    payment_method = models.CharField("Phương thức", max_length=20, choices=PaymentMethod.choices, default=PaymentMethod.CASH)
    tax_company = models.CharField("Tên đơn vị", max_length=150, blank=True)
    tax_code = models.CharField("Mã số thuế", max_length=14, blank=True)
    tax_address = models.CharField("Địa chỉ xuất HĐ", max_length=255, blank=True)
    paid_at = models.DateTimeField("Thanh toán lúc", auto_now_add=True)
    staff = models.ForeignKey("accounts.Staff", null=True, blank=True, on_delete=models.SET_NULL, related_name="invoices")

    class Meta:
        db_table = "invoice"
        verbose_name = "Hóa đơn"
        verbose_name_plural = "Hóa đơn"
        ordering = ["-paid_at"]

    def calculate(self):
        base = self.room_total + self.service_total
        self.vat_amount = (base * self.vat_rate / Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        self.total = base + self.vat_amount - self.deposit_paid
        return self

    def __str__(self):
        from core.utils import format_money
        return f"HĐ#{self.pk} – {self.booking.customer.full_name} – {format_money(self.total)}đ"
