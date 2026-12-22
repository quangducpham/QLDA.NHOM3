from django.conf import settings
from django.db import models
 
 
class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Chờ xác nhận"
        CONFIRMED = "CONFIRMED", "Đã xác nhận"
        CHECKED_IN = "CHECKED_IN", "Đã nhận phòng"
        CHECKED_OUT = "CHECKED_OUT", "Đã trả phòng"
        CANCELLED = "CANCELLED", "Đã hủy"
 
    HOLDING_STATUSES = [Status.PENDING, Status.CONFIRMED, Status.CHECKED_IN]
 
    customer = models.ForeignKey("accounts.Customer", on_delete=models.PROTECT, related_name="bookings", verbose_name="Khách hàng")
    check_in = models.DateField("Ngày đến")
    check_out = models.DateField("Ngày đi")
    adults = models.PositiveSmallIntegerField("Người lớn", default=1)
    children = models.PositiveSmallIntegerField("Trẻ em", default=0)
    deposit = models.DecimalField("Tiền cọc", max_digits=12, decimal_places=0, default=0)
    status = models.CharField("Trạng thái", max_length=20, choices=Status.choices, default=Status.PENDING)
    note = models.TextField("Ghi chú", blank=True)
    created_at = models.DateTimeField("Tạo lúc", auto_now_add=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="created_bookings")
 
    class Meta:
        db_table = "booking"
        verbose_name = "Phiếu đặt phòng"
        verbose_name_plural = "Phiếu đặt phòng"
        ordering = ["-check_in", "-id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(check_out__gt=models.F("check_in")), name="ck_booking_dates"),
            models.CheckConstraint(condition=models.Q(adults__gte=1), name="ck_booking_adults"),
            models.CheckConstraint(condition=models.Q(deposit__gte=0), name="ck_booking_deposit"),
        ]
        indexes = [
            models.Index(fields=["check_in", "check_out"], name="idx_booking_dates"),
            models.Index(fields=["status", "check_in"], name="idx_booking_status"),
        ]
 
    @property
    def nights(self):
        return (self.check_out - self.check_in).days
 
    @property
    def room_total(self):
        return sum((line.price * self.nights for line in self.lines.all()), 0)
 
    @property
    def service_total(self):
        return sum((line.amount for line in self.service_lines.all()), 0)
 
    def __str__(self):
        return f"#{self.pk} {self.customer.full_name} ({self.check_in} → {self.check_out})"
 
 
class BookingRoom(models.Model):
    pk = models.CompositePrimaryKey("booking", "room")
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="lines")
    room = models.ForeignKey("rooms.Room", on_delete=models.PROTECT, related_name="booking_lines")
    price = models.DecimalField("Giá lúc đặt", max_digits=12, decimal_places=0, default=0)
 
    class Meta:
        db_table = "booking_room"
        verbose_name = "Phòng trong phiếu"
        verbose_name_plural = "Phòng trong phiếu"
 
    def __str__(self):
        return f"{self.booking_id} – {self.room.room_number}"
 
 
class BookingService(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="service_lines")
    service = models.ForeignKey("services.Service", on_delete=models.PROTECT, related_name="booking_lines")
    quantity = models.PositiveSmallIntegerField("Số lượng", default=1)
    unit_price = models.DecimalField("Đơn giá lúc dùng", max_digits=12, decimal_places=0, default=0)
    used_at = models.DateTimeField("Thời điểm dùng", auto_now_add=True)
 
    class Meta:
        db_table = "booking_service"
        verbose_name = "Dịch vụ phát sinh"
        verbose_name_plural = "Dịch vụ phát sinh"
        ordering = ["-used_at"]
 
    @property
    def amount(self):
        return self.quantity * self.unit_price
 
    def __str__(self):
        return f"{self.service.name} x{self.quantity}"

