from datetime import date, timedelta
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from bookings.models import Booking
from .models import Amenity, Room, RoomCategory, RoomImage, RoomType, SeasonPrice
 
 
def list_rooms(request):
    qs = Room.objects.select_related("category", "room_type").prefetch_related("images", "amenities")
    categories = RoomCategory.objects.all()
    types = RoomType.objects.all()
    amenities = Amenity.objects.all()
    category_id = request.GET.get("category", "").strip()
    type_id = request.GET.get("type", "").strip()
    max_price = request.GET.get("max_price", "").strip()
    check_in = request.GET.get("check_in", "").strip()
    check_out = request.GET.get("check_out", "").strip()

    if category_id.isdigit():
        qs = qs.filter(category_id=category_id)
    if type_id.isdigit():
        qs = qs.filter(room_type_id=type_id)
    if max_price.replace(".", "", 1).isdigit():
        qs = qs.filter(price_per_night__lte=int(max_price))

    # Phòng vẫn hiện trong danh sách; chỉ đánh dấu là đã có khách đặt
    # nếu khoảng ngày chọn bị trùng với phiếu còn hiệu lực.
    date_range_ok = False
    occupied_ids = set()
    if check_in and check_out:
        try:
            ci = date.fromisoformat(check_in)
            co = date.fromisoformat(check_out)
            if co > ci:
                date_range_ok = True
                occupied_ids = set(
                    Booking.objects.filter(
                        status__in=Booking.HOLDING_STATUSES,
                        check_in__lt=co,
                        check_out__gt=ci,
                    ).filter(lines__isnull=False).values_list("lines__room_id", flat=True)
                )
        except ValueError:
            pass

    rooms = list(qs)
    for room in rooms:
        room.is_date_taken = bool(date_range_ok and room.pk in occupied_ids)
        room.can_book = (not room.is_date_taken) and room.status == Room.Status.AVAILABLE

    return render(request, "rooms/list.html", {
        "rooms": rooms, "categories": categories, "types": types, "amenities": amenities,
        "category_id": category_id, "type_id": type_id, "max_price": max_price,
        "check_in": check_in, "check_out": check_out, "date_range_ok": date_range_ok,
        "today": date.today().isoformat(), "tomorrow": (date.today() + timedelta(days=1)).isoformat(),
    })


def room_detail(request, pk):
    room = get_object_or_404(Room.objects.select_related("category", "room_type").prefetch_related("images", "amenities"), pk=pk)
    today = date.today()
    tomorrow = today + timedelta(days=1)
    check_in_raw = request.GET.get("check_in") or today.isoformat()
    check_out_raw = request.GET.get("check_out") or tomorrow.isoformat()
    images = [img.url for img in room.images.order_by("seq")]
    if not images:
        images = [room.main_image or "/static/images/room-deluxe.jpg"]
    related = Room.objects.filter(category=room.category).exclude(pk=room.pk).select_related("room_type", "category").prefetch_related("images")[:4]

    date_range_ok = False
    is_date_taken = False
    try:
        ci = date.fromisoformat(check_in_raw)
        co = date.fromisoformat(check_out_raw)
        if co > ci:
            date_range_ok = True
            is_date_taken = Booking.objects.filter(
                status__in=Booking.HOLDING_STATUSES,
                check_in__lt=co,
                check_out__gt=ci,
                lines__room=room,
            ).exists()
    except ValueError:
        pass

    can_book = (not is_date_taken) and room.status == Room.Status.AVAILABLE
    return render(request, "rooms/detail.html", {
        "room": room,
        "room_images": images,
        "related": related,
        "check_in": check_in_raw,
        "check_out": check_out_raw,
        "date_range_ok": date_range_ok,
        "is_date_taken": is_date_taken,
        "can_book": can_book,
    })


def housekeeping(request):
    if not request.user.is_authenticated:
        return render(request, "rooms/housekeeping.html", {"rooms": Room.objects.none(), "denied": True})
    allowed = request.user.is_superuser or request.user.groups.filter(name__in=["BuongPhong", "QuanLy"]).exists()
    if not allowed:
        return render(request, "rooms/housekeeping.html", {"rooms": Room.objects.none(), "denied": True})

    status_filter = request.GET.get("status", "TODO")
    base = Room.objects.select_related("category", "room_type").order_by("status", "room_number")
    if status_filter == "TODO":
        rooms = base.filter(status__in=[Room.Status.CLEANING, Room.Status.MAINTENANCE])
    elif status_filter in [Room.Status.CLEANING, Room.Status.MAINTENANCE, Room.Status.AVAILABLE, Room.Status.OCCUPIED, Room.Status.BOOKED]:
        rooms = base.filter(status=status_filter)
    elif status_filter == "ALL":
        rooms = base
    else:
        status_filter = "TODO"
        rooms = base.filter(status__in=[Room.Status.CLEANING, Room.Status.MAINTENANCE])

    counts = {
        "cleaning": Room.objects.filter(status=Room.Status.CLEANING).count(),
        "maintenance": Room.objects.filter(status=Room.Status.MAINTENANCE).count(),
        "available": Room.objects.filter(status=Room.Status.AVAILABLE).count(),
        "occupied": Room.objects.filter(status=Room.Status.OCCUPIED).count(),
        "booked": Room.objects.filter(status=Room.Status.BOOKED).count(),
    }
    return render(request, "rooms/housekeeping.html", {
        "rooms": rooms,
        "denied": False,
        "status_filter": status_filter,
        "counts": counts,
        "cleaning_count": counts["cleaning"],
        "maintenance_count": counts["maintenance"],
    })
 
 
def update_housekeeping(request, pk):
    if not request.user.is_authenticated:
        return redirect("accounts:login")
    allowed = request.user.is_superuser or request.user.groups.filter(name__in=["BuongPhong", "QuanLy"]).exists()
    if not allowed:
        return render(request, "rooms/housekeeping.html", {"rooms": Room.objects.none(), "denied": True})
    room = get_object_or_404(Room, pk=pk)
    if request.method == "POST":
        status = request.POST.get("status")
        allowed_statuses = [Room.Status.AVAILABLE, Room.Status.CLEANING, Room.Status.MAINTENANCE]
        if status in allowed_statuses:
            room.status = status
            room.save(update_fields=["status"])
            from django.contrib import messages
            messages.success(request, f"Đã cập nhật phòng {room.room_number} thành {room.get_status_display()}.")
        else:
            from django.contrib import messages
            messages.error(request, "Trạng thái không hợp lệ.")
    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url and next_url.startswith("/"):
        return redirect(next_url)
    return redirect("rooms:housekeeping")


def test_price(request):
    room = get_object_or_404(Room, pk=request.GET.get("room", 0))
    check_in = date.fromisoformat(request.GET.get("check_in"))
    nights = int(request.GET.get("nights", 1))
    price = room.price_per_night
    for sp in SeasonPrice.objects.filter(category=room.category, start_date__lte=check_in, end_date__gte=check_in):
        price = (price * sp.multiplier).quantize(price.__class__("1"))
        break
    from django.http import JsonResponse
    return JsonResponse({"price": int(price), "total": int(price * nights), "nights": nights})
