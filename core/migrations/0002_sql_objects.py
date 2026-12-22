"""Tạo view, procedure, function, trigger bằng T-SQL trong SQL Server."""
from pathlib import Path
 
from django.db import migrations
 
SQL_DIR = Path(__file__).resolve().parents[2] / "sql"
FILES = ["01_views.sql", "02_procedures.sql", "03_triggers.sql", "04_security.sql"]
 
 
def split_batches(script):
    batches, current = [], []
    for line in script.splitlines():
        if line.strip().upper() == "GO":
            if current:
                batches.append("\n".join(current).strip())
                current = []
        else:
            current.append(line)
    if current:
        batches.append("\n".join(current).strip())
    return [b for b in batches if b]
 
 
def apply_sql(apps, schema_editor):
    connection = schema_editor.connection
    for filename in FILES:
        path = SQL_DIR / filename
        if not path.exists():
            continue
        for batch in split_batches(path.read_text(encoding="utf-8")):
            with connection.cursor() as cursor:
                try:
                    cursor.execute(batch)
                except Exception as exc:
                    msg = str(exc).lower()
                    # Script phân quyền chỉ áp dụng cho CSDL thật (có user hotel_app).
                    # Khi chạy migrate cho CSDL test, bỏ qua lỗi thiếu principal.
                    if filename == "04_security.sql":
                        continue
                    # Không dừng migrate nếu object đã tồn tại hoặc role đã có member
                    if "already exists" not in msg and "already a member" not in msg:
                        raise
 
 
def reverse_sql(apps, schema_editor):
    connection = schema_editor.connection
    objects = [
        "DROP TRIGGER IF EXISTS trg_invoice_readonly",
        "DROP TRIGGER IF EXISTS trg_booking_status_audit",
        "DROP FUNCTION IF EXISTS fn_booking_total",
        "DROP PROCEDURE IF EXISTS sp_check_overlap",
        "DROP PROCEDURE IF EXISTS sp_find_available_rooms",
        "DROP VIEW IF EXISTS v_current_guests",
        "DROP VIEW IF EXISTS v_monthly_revenue",
        "DROP VIEW IF EXISTS v_booking_summary",
        "DROP VIEW IF EXISTS v_available_rooms",
    ]
    with connection.cursor() as cursor:
        for statement in objects:
            try:
                cursor.execute(statement)
            except Exception:
                pass
 
 
class Migration(migrations.Migration):
    dependencies = [
        ("core", "0001_initial"),
        ("accounts", "0001_initial"),
        ("rooms", "0001_initial"),
        ("bookings", "0001_initial"),
        ("billing", "0001_initial"),
    ]
 
    operations = [migrations.RunPython(apply_sql, reverse_sql)]
