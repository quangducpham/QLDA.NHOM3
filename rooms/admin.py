from django.contrib import admin
from .models import Amenity, Room, RoomAmenity, RoomCategory, RoomImage, RoomType, SeasonPrice


@admin.register(RoomCategory)
class RoomCategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "sort_order")
    list_editable = ("sort_order",)
    search_fields = ("name",)
    ordering = ("sort_order", "id")


@admin.register(RoomType)
class RoomTypeAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "capacity")
    search_fields = ("name",)
    ordering = ("id",)


@admin.register(Amenity)
class AmenityAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "icon")
    search_fields = ("name",)
    ordering = ("name",)


class RoomImageInline(admin.TabularInline):
    model = RoomImage
    extra = 1
    fields = ("seq", "url", "caption")


class RoomAmenityInline(admin.TabularInline):
    model = RoomAmenity
    extra = 1
    autocomplete_fields = ("amenity",)


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ("room_number", "floor", "category", "room_type", "price_per_night", "status")
    list_filter = ("status", "category", "room_type", "floor")
    search_fields = ("room_number",)
    list_editable = ("status", "price_per_night")
    ordering = ("room_number",)
    list_per_page = 30
    inlines = [RoomImageInline, RoomAmenityInline]
    fieldsets = (
        ("Thông tin phòng", {"fields": ("room_number", "floor", "category", "room_type", "status")}),
        ("Giá & mô tả", {"fields": ("price_per_night", "description")}),
    )


@admin.register(SeasonPrice)
class SeasonPriceAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "start_date", "end_date", "multiplier")
    list_filter = ("category",)
    search_fields = ("name",)
    ordering = ("-start_date",)
