import json
from datetime import date
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db.models import Count, DecimalField, Sum, Value
from django.db.models.functions import Coalesce, TruncMonth
from django.shortcuts import render

from accounts.models import AuditLog
from billing.models import Invoice
from bookings.models import Booking, BookingRoom, BookingService
from rooms.models import Room


def _money_sum(field_name):
    return Coalesce(Sum(field_name), Value(Decimal("0")), output_field=DecimalField(max_digits=14, decimal_places=0))


@login_required
def dashboard(request):
    allowed = request.user.is_superuser or request.user.groups.filter(name="QuanLy").exists()
    if not allowed:
        return render(request, "reports/dashboard.html", {"denied": True})

    today = date.today()
    month_start = today.replace(day=1)

    # Doanh thu theo tháng (cho biểu đồ)
    revenue = list(
        Invoice.objects.annotate(month=TruncMonth("paid_at"))
        .values("month")
        .annotate(total=_money_sum("total"), count=Count("id"))
        .order_by("month")
    )
    labels = [item["month"].strftime("%m/%Y") for item in revenue if item["month"]]
    values = [int(item["total"] or 0) for item in revenue if item["month"]]

    # Tổng quan
    total_rooms = Room.objects.count()
    occupied = Room.objects.filter(status=Room.Status.OCCUPIED).count()
    available_rooms = Room.objects.filter(status=Room.Status.AVAILABLE).count()
    pending = Booking.objects.filter(status=Booking.Status.PENDING).count()

    month_invoices = Invoice.objects.filter(paid_at__date__gte=month_start)
    month_totals = month_invoices.aggregate(
        total=_money_sum("total"),
        room=_money_sum("room_total"),
        service=_money_sum("service_total"),
        vat=_money_sum("vat_amount"),
        deposit=_money_sum("deposit_paid"),
        count=Count("id"),
    )
    month_revenue = month_totals["total"] or Decimal("0")

    # Doanh thu theo phương thức thanh toán
    by_method = list(
        Invoice.objects.values("payment_method")
        .annotate(total=_money_sum("total"), count=Count("id"))
        .order_by("-total")
    )
    method_labels = {k: v for k, v in Invoice.PaymentMethod.choices}
    for row in by_method:
        row["label"] = method_labels.get(row["payment_method"], row["payment_method"])

    # Doanh thu phòng theo hạng phòng (tính theo số đêm thực tế của từng phiếu đã có hóa đơn)
    room_by_category_map = {}
    room_lines = (
        BookingRoom.objects.filter(booking__invoice__isnull=False)
        .select_related("room__category", "booking")
    )
    for line in room_lines:
        name = line.room.category.name if line.room and line.room.category_id else "(Khác)"
        nights = max((line.booking.check_out - line.booking.check_in).days, 1)
        row = room_by_category_map.setdefault(name, {"room__category__name": name, "revenue": Decimal("0"), "bookings": set()})
        row["revenue"] += (line.price or Decimal("0")) * nights
        row["bookings"].add(line.booking_id)
    room_by_category = sorted(
        ({"room__category__name": v["room__category__name"], "revenue": v["revenue"], "bookings": len(v["bookings"])} for v in room_by_category_map.values()),
        key=lambda x: x["revenue"],
        reverse=True,
    )

    # Doanh thu dịch vụ (chi tiết từng dịch vụ)
    service_map = {}
    service_lines = (
        BookingService.objects.filter(booking__invoice__isnull=False)
        .select_related("service")
    )
    for line in service_lines:
        name = line.service.name if line.service_id else "(Dịch vụ)"
        group = line.service.group_name if line.service_id else ""
        row = service_map.setdefault(name, {"service__name": name, "service__group_name": group, "quantity": 0, "revenue": Decimal("0")})
        row["quantity"] += line.quantity or 0
        row["revenue"] += (line.unit_price or Decimal("0")) * (line.quantity or 0)
    service_revenue = sorted(service_map.values(), key=lambda x: x["revenue"], reverse=True)

    # Chi tiết hóa đơn gần đây
    recent_invoices = list(
        Invoice.objects.select_related("booking__customer")
        .order_by("-paid_at")[:10]
    )

    # Chi tiết theo tháng (bảng)
    month_rows = [
        {
            "month": item["month"].strftime("%m/%Y") if item["month"] else "",
            "total": item["total"] or Decimal("0"),
            "count": item["count"] or 0,
        }
        for item in revenue
        if item["month"]
    ]

    total_revenue = Invoice.objects.aggregate(v=_money_sum("total"))["v"] or Decimal("0")
    total_room = Invoice.objects.aggregate(v=_money_sum("room_total"))["v"] or Decimal("0")
    total_service = Invoice.objects.aggregate(v=_money_sum("service_total"))["v"] or Decimal("0")
    total_vat = Invoice.objects.aggregate(v=_money_sum("vat_amount"))["v"] or Decimal("0")

    return render(request, "reports/dashboard.html", {
        "chart_labels": json.dumps(labels, ensure_ascii=False),
        "chart_values": json.dumps(values),
        "total_rooms": total_rooms,
        "occupied": occupied,
        "available_rooms": available_rooms,
        "occupancy": round(occupied / total_rooms * 100, 1) if total_rooms else 0,
        "month_revenue": month_revenue,
        "month_room": month_totals["room"] or Decimal("0"),
        "month_service": month_totals["service"] or Decimal("0"),
        "month_vat": month_totals["vat"] or Decimal("0"),
        "month_deposit": month_totals["deposit"] or Decimal("0"),
        "month_count": month_totals["count"] or 0,
        "pending": pending,
        "by_method": by_method,
        "room_by_category": room_by_category,
        "service_revenue": service_revenue,
        "recent_invoices": recent_invoices,
        "month_rows": month_rows,
        "total_revenue": total_revenue,
        "total_room": total_room,
        "total_service": total_service,
        "total_vat": total_vat,
        "invoice_count": Invoice.objects.count(),
        "logs": AuditLog.objects.order_by("-changed_at")[:20],
    })
