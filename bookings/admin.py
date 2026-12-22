from django.contrib import admin
from .models import Booking, BookingRoom, BookingService


class BookingRoomInline(admin.TabularInline):
    model = BookingRoom
    extra = 0
    autocomplete_fields = ("room",)


class BookingServiceInline(admin.TabularInline):
    model = BookingService
    extra = 0
    readonly_fields = ("used_at",)
    autocomplete_fields = ("service",)


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "customer", "check_in", "check_out", "status", "deposit", "created_at")
    list_filter = ("status", "check_in", "check_out")
    search_fields = ("customer__full_name", "customer__phone", "id")
    readonly_fields = ("created_at", "room_total", "service_total")
    date_hierarchy = "check_in"
    ordering = ("-created_at",)
    list_per_page = 30
    inlines = [BookingRoomInline, BookingServiceInline]
    fieldsets = (
        ("Khách hàng", {"fields": ("customer", "created_by")}),
        ("Lưu trú", {"fields": ("check_in", "check_out", "adults", "children", "status")}),
        ("Thanh toán / Ghi chú", {"fields": ("deposit", "note")}),
        ("Tổng hợp", {"fields": ("room_total", "service_total", "created_at")}),
    )


@admin.register(BookingService)
class BookingServiceAdmin(admin.ModelAdmin):
    list_display = ("id", "booking", "service", "quantity", "unit_price", "used_at")
    list_filter = ("service",)
    search_fields = ("booking__customer__full_name", "service__name")
    readonly_fields = ("used_at",)
