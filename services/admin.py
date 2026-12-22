from django.contrib import admin
from .models import Service


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "group_name", "price", "is_active")
    list_filter = ("group_name", "is_active")
    search_fields = ("name",)
    list_editable = ("price", "is_active")
    ordering = ("group_name", "name")
