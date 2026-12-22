from django.db import models
from django.core.validators import MinValueValidator


class RoomCategory(models.Model):
    name = models.CharField("Tên hạng phòng", max_length=50, unique=True)
    description = models.TextField("Mô tả", blank=True)
    sort_order = models.PositiveSmallIntegerField("Thứ tự", default=0)

    class Meta:
        db_table = "room_category"
        verbose_name = "Hạng phòng"
        verbose_name_plural = "Hạng phòng"
        ordering = ["sort_order", "id"]

    def __str__(self):
        return self.name


class RoomType(models.Model):
    name = models.CharField("Tên loại phòng", max_length=50, unique=True)
    capacity = models.PositiveSmallIntegerField("Sức chứa", default=2)

    class Meta:
        db_table = "room_type"
        verbose_name = "Loại phòng"
        verbose_name_plural = "Loại phòng"
        ordering = ["id"]

    def __str__(self):
        return self.name


class Amenity(models.Model):
    name = models.CharField("Tiện nghi", max_length=60, unique=True)
    icon = models.CharField("Icon", max_length=10, default="✓")

    class Meta:
        db_table = "amenity"
        verbose_name = "Tiện nghi"
        verbose_name_plural = "Tiện nghi"
        ordering = ["name"]

    def __str__(self):
        return f"{self.icon} {self.name}"


class Room(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Trống"
        BOOKED = "BOOKED", "Đã đặt"
        OCCUPIED = "OCCUPIED", "Đang ở"
        CLEANING = "CLEANING", "Chờ dọn"
        MAINTENANCE = "MAINTENANCE", "Bảo trì"

    room_number = models.CharField("Số phòng", max_length=10, unique=True)
    floor = models.PositiveSmallIntegerField("Tầng")
    category = models.ForeignKey(RoomCategory, on_delete=models.PROTECT, related_name="rooms", verbose_name="Hạng phòng")
    room_type = models.ForeignKey(RoomType, on_delete=models.PROTECT, related_name="rooms", verbose_name="Loại phòng")
    price_per_night = models.DecimalField("Giá/đêm", max_digits=12, decimal_places=0, validators=[MinValueValidator(0)])
    status = models.CharField("Trạng thái", max_length=20, choices=Status.choices, default=Status.AVAILABLE)
    description = models.TextField("Mô tả", blank=True)
    amenities = models.ManyToManyField(Amenity, through="RoomAmenity", blank=True, related_name="rooms")

    class Meta:
        db_table = "room"
        verbose_name = "Phòng"
        verbose_name_plural = "Phòng"
        ordering = ["room_number"]

    @property
    def main_image(self):
        img = self.images.order_by("seq").first()
        return img.url if img else None

    @property
    def capacity(self):
        return self.room_type.capacity

    @property
    def area_m2(self):
        return getattr(self, "_area_m2", None)

    @property
    def bed_info(self):
        return getattr(self, "_bed_info", "")

    def __str__(self):
        return f"Phòng {self.room_number} - {self.category.name}"


class RoomImage(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="images")
    url = models.CharField("Đường dẫn/URL ảnh", max_length=500)
    caption = models.CharField("Chú thích", max_length=100, blank=True)
    seq = models.PositiveSmallIntegerField("Thứ tự", default=0)

    class Meta:
        db_table = "room_image"
        ordering = ["room", "seq", "id"]
        verbose_name = "Ảnh phòng"
        verbose_name_plural = "Ảnh phòng"

    def __str__(self):
        return f"Ảnh {self.room.room_number} ({self.seq})"


class RoomAmenity(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE)
    amenity = models.ForeignKey(Amenity, on_delete=models.CASCADE)

    class Meta:
        db_table = "room_amenity"
        unique_together = ("room", "amenity")
        verbose_name = "Tiện nghi phòng"
        verbose_name_plural = "Tiện nghi phòng"


class SeasonPrice(models.Model):
    name = models.CharField("Tên mùa", max_length=80)
    category = models.ForeignKey(RoomCategory, on_delete=models.CASCADE, related_name="season_prices", verbose_name="Hạng phòng")
    start_date = models.DateField("Từ ngày")
    end_date = models.DateField("Đến ngày")
    multiplier = models.DecimalField("Hệ số", max_digits=4, decimal_places=2, default=1)

    class Meta:
        db_table = "season_price"
        verbose_name = "Giá theo mùa"
        verbose_name_plural = "Giá theo mùa"

    def __str__(self):
        return f"{self.name} ({self.category.name})"
