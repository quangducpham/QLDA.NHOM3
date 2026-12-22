from django.contrib import admin
from .models import Invoice


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ("id", "booking", "room_total", "service_total", "vat_amount", "total", "payment_method", "paid_at")
    list_filter = ("payment_method", "paid_at")
    search_fields = ("booking__customer__full_name", "booking__id", "tax_code")
    readonly_fields = ("paid_at", "room_total", "service_total", "vat_amount", "total", "deposit_paid")
    date_hierarchy = "paid_at"
    ordering = ("-paid_at",)
