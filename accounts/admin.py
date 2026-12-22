from django.contrib import admin
from .models import AuditLog, Customer, Staff


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("id", "full_name", "phone", "email", "id_number", "nationality", "created_at")
    search_fields = ("full_name", "phone", "email", "id_number")
    list_filter = ("nationality", "gender")
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)
    list_per_page = 30


@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    list_display = ("id", "full_name", "position", "phone", "hired_date", "manager")
    search_fields = ("full_name", "phone", "user__username")
    list_filter = ("position",)
    ordering = ("id",)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("id", "changed_at", "table_name", "action", "row_id", "db_user")
    list_filter = ("table_name", "action")
    search_fields = ("table_name", "db_user", "row_id")
    readonly_fields = ("table_name", "row_id", "action", "old_data", "new_data", "db_user", "changed_at")
    ordering = ("-changed_at",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
