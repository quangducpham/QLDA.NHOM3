import uuid
from datetime import date, timedelta
from urllib.parse import urlencode
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from accounts.models import Customer
from core.hotel import deposit_amount
from core.qr import deposit_qr_png
from core.utils import format_money
from rooms.models import Room, SeasonPrice
from services.models import Service
from .forms import BookingForm, DepositForm
from .models import Booking, BookingRoom, BookingService
 
 
def booking_price(room, check_in, check_out):
    nights = (check_out - check_in).days
    price = room.price_per_night
    for sp in SeasonPrice.objects.filter(category=room.category, start_date__lte=check_in, end_date__gte=check_in):
        price = (price * sp.multiplier).quantize(Decimal("1"))
        break
    return nights, price


DEPOSIT_SESSION_KEY = "booking_deposit_v1"


def _build_deposit_draft(room, ci, co, adults, children, payment_method):
    nights, price = booking_price(room, ci, co)
    room_total = nights * price
    return {
        "room_id": room.pk,
        "check_in": ci.isoformat(),
        "check_out": co.isoformat(),
        "adults": adults,
        "children": children,
        "payment_method": payment_method,
        "reference": f"COC-{uuid.uuid4().hex[:8].upper()}",
        "amount": str(int(deposit_amount(room_total))),
        "nights": nights,
        "price": str(price),
        "room_total": str(room_total),
        "confirmed": False,
    }


def _draft_matches(draft, room, ci, co, adults, children, payment_method):
    return (
        draft.get("room_id") == room.pk
        and draft.get("check_in") == ci.isoformat()
        and draft.get("check_out") == co.isoformat()
        and draft.get("adults") == adults
        and draft.get("children") == children
        and draft.get("payment_method") == payment_method
    )


def deposit_step(request):
    """Bước 1: chọn ngày, xem tiền cọc và xác nhận đã nộp cọc."""
    room = get_object_or_404(Room, pk=request.GET.get("room", request.POST.get("room_id", 0)))
    if room.status != Room.Status.AVAILABLE:
        messages.error(request, "Phòng này đã có khách đặt hoặc không sẵn sàng. Vui lòng chọn phòng khác.")
        return redirect("rooms:detail", pk=room.pk)

    today = date.today()
    initial = {
        "room_id": room.pk,
        "check_in": request.GET.get("check_in", today.isoformat()),
        "check_out": request.GET.get("check_out", (today + timedelta(days=1)).isoformat()),
        "adults": request.GET.get("adults", 1),
        "children": request.GET.get("children", 0),
        "payment_method": "TRANSFER",
    }
    old = request.session.get(DEPOSIT_SESSION_KEY)

    if request.method == "POST":
        form = DepositForm(request.POST)
        form.fields["room_id"].initial = room.pk
        if form.is_valid():
            data = form.cleaned_data
            draft = _build_deposit_draft(
                room, data["check_in"], data["check_out"],
                data["adults"], data["children"], data["payment_method"],
            )
            if old and _draft_matches(
                old, room, data["check_in"], data["check_out"],
                data["adults"], data["children"], data["payment_method"],
            ):
                draft["reference"] = old["reference"]
            draft["confirmed"] = True
            request.session[DEPOSIT_SESSION_KEY] = draft
            messages.success(request, f"Đã xác nhận cọc {format_money(int(draft['amount']))}đ. Bạn có thể điền thông tin khách hàng.")
            return redirect("bookings:create")
        draft = old if old and old.get("room_id") == room.pk else _build_deposit_draft(
            room, today, today + timedelta(days=1), 1, 0, "TRANSFER"
        )
    else:
        try:
            ci = date.fromisoformat(str(initial["check_in"]))
            co = date.fromisoformat(str(initial["check_out"]))
            adults, children = int(initial["adults"]), int(initial["children"])
            if co <= ci or adults < 1 or children < 0:
                raise ValueError
        except (TypeError, ValueError):
            ci, co, adults, children = today, today + timedelta(days=1), 1, 0
        initial.update(check_in=ci.isoformat(), check_out=co.isoformat(), adults=adults, children=children)
        form = DepositForm(initial=initial)
        draft = _build_deposit_draft(
            room, ci, co, adults, children, initial["payment_method"],
        )
        if old and _draft_matches(
            old, room, ci, co, adults, children, initial["payment_method"],
        ):
            draft["reference"] = old["reference"]
            draft["confirmed"] = old.get("confirmed", False)
            if draft["confirmed"]:
                return redirect("bookings:create")
        request.session[DEPOSIT_SESSION_KEY] = draft

    return render(request, "bookings/deposit.html", {
        "form": form,
        "room": room,
        "deposit": draft,
    })


def deposit_qr(request):
    """QR cọc theo draft trong session (chưa cần lưu database)."""
    draft = request.session.get(DEPOSIT_SESSION_KEY)
    if not draft:
        return HttpResponse(status=404)
    return HttpResponse(
        deposit_qr_png(draft["reference"], draft["amount"]),
        content_type="image/png",
    )


@transaction.atomic
def create_booking(request):
    draft = request.session.get(DEPOSIT_SESSION_KEY)
    if not draft or not draft.get("confirmed"):
        messages.error(request, "Vui lòng nộp cọc trước khi đặt phòng.")
        return redirect("bookings:deposit")
    try:
        room = get_object_or_404(Room, pk=draft["room_id"])
        ci = date.fromisoformat(draft["check_in"])
        co = date.fromisoformat(draft["check_out"])
        adults, children = int(draft["adults"]), int(draft["children"])
        amount = int(draft["amount"])
    except (KeyError, TypeError, ValueError):
        request.session.pop(DEPOSIT_SESSION_KEY, None)
        messages.error(request, "Phiên nộp cọc không hợp lệ. Vui lòng làm lại từ đầu.")
        return redirect("bookings:deposit")
    if room.status != Room.Status.AVAILABLE:
        messages.error(request, "Phòng này đã có khách đặt hoặc không sẵn sàng. Vui lòng chọn phòng khác.")
        return redirect("rooms:detail", pk=room.pk)
    initial = {
        "room_id": room.pk,
        "check_in": ci.isoformat(),
        "check_out": co.isoformat(),
        "adults": adults,
        "children": children,
    }
    if request.user.is_authenticated:
        customer = Customer.objects.filter(user=request.user).first()
        if customer:
            initial.update(full_name=customer.full_name, phone=customer.phone, id_number=customer.id_number, email=customer.email)
 
    if request.method == "POST":
        form = BookingForm(request.POST)
        form.fields["room_id"].initial = room.pk
        if form.is_valid():
            if co <= ci:
                form.add_error("check_out", "Ngày đi phải sau ngày đến.")
            else:
                conflict = BookingRoom.objects.filter(
                    room=room,
                    booking__status__in=Booking.HOLDING_STATUSES,
                    booking__check_in__lt=co,
                    booking__check_out__gt=ci,
                ).exists()
                if conflict:
                    messages.error(request, "Phòng này đã được đặt trong khoảng ngày bạn chọn. Vui lòng chọn ngày khác.")
                elif adults + children > room.capacity:
                    form.add_error("adults", f"Phòng chỉ chứa tối đa {room.capacity} người.")
                else:
                    customer, _ = Customer.objects.get_or_create(
                        id_number=form.cleaned_data["id_number"],
                        defaults={
                            "full_name": form.cleaned_data["full_name"],
                            "phone": form.cleaned_data["phone"],
                            "email": form.cleaned_data["email"].strip().lower(),
                            "user": request.user if request.user.is_authenticated and not hasattr(request.user, "staff_profile") else None,
                        },
                    )
                    nights, price = booking_price(room, ci, co)
                    note = form.cleaned_data["note"].strip()
                    deposit_note = "Đã nộp cọc {}đ ({} · mã {})".format(
                        format_money(amount),
                        draft.get("payment_method", "TRANSFER"),
                        draft["reference"],
                    )
                    booking = Booking.objects.create(
                        customer=customer, check_in=ci, check_out=co,
                        adults=adults, children=children,
                        deposit=amount,
                        note=f"{deposit_note} · {note}" if note else deposit_note,
                        created_by=request.user if request.user.is_authenticated else None,
                    )
                    BookingRoom.objects.create(booking=booking, room=room, price=price)
                    service_ids = request.POST.getlist("services")
                    for sid in service_ids:
                        service = Service.objects.filter(pk=sid, is_active=True).first()
                        if service:
                            BookingService.objects.create(booking=booking, service=service, quantity=1, unit_price=service.price)
                    room.status = Room.Status.BOOKED
                    room.save(update_fields=["status"])
                    request.session.pop(DEPOSIT_SESSION_KEY, None)
                    messages.success(request, f"Đặt phòng thành công! Mã phiếu #{booking.pk}. Chúng tôi sẽ xác nhận sớm.")
                    return redirect("bookings:detail", pk=booking.pk)
    else:
        form = BookingForm(initial=initial)
    return render(request, "bookings/create.html", {
        "form": form, "room": room, "services": Service.objects.filter(is_active=True),
        "deposit": draft,
        "nights": int(draft.get("nights", 1)),
        "room_total": int(draft.get("room_total", 0)),
    })
 
 
@login_required
def my_bookings(request):
    customer = Customer.objects.filter(user=request.user).first()
    bookings = Booking.objects.filter(customer=customer).select_related("customer").prefetch_related("lines__room__category", "service_lines").order_by("-created_at") if customer else Booking.objects.none()
    pending_count = bookings.filter(status=Booking.Status.PENDING).count() if customer else 0
    active_count = bookings.filter(status__in=[Booking.Status.CONFIRMED, Booking.Status.CHECKED_IN]).count() if customer else 0
    done_count = bookings.filter(status__in=[Booking.Status.CHECKED_OUT, Booking.Status.CANCELLED]).count() if customer else 0
    return render(request, "bookings/my_bookings.html", {"bookings": bookings, "customer": customer, "pending_count": pending_count, "active_count": active_count, "done_count": done_count})
 
 
@login_required
def booking_detail(request, pk):
    booking = get_object_or_404(Booking.objects.select_related("customer").prefetch_related("lines__room", "service_lines", "invoice"), pk=pk)
    is_owner = Customer.objects.filter(user=request.user, pk=booking.customer_id).exists()
    is_staff = request.user.is_superuser or request.user.groups.filter(name__in=["LeTan", "QuanLy"]).exists()
    if not (is_owner or is_staff):
        messages.error(request, "Bạn không có quyền xem phiếu này.")
        return redirect("rooms:list")
    return render(request, "bookings/detail.html", {"booking": booking})
 
 
@login_required
def cancel_booking(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    is_owner = Customer.objects.filter(user=request.user, pk=booking.customer_id).exists()
    is_staff = request.user.is_superuser or request.user.groups.filter(name__in=["LeTan", "QuanLy"]).exists()
    if not (is_owner or is_staff) or booking.status not in [Booking.Status.PENDING, Booking.Status.CONFIRMED]:
        messages.error(request, "Không thể hủy phiếu này.")
        return redirect("bookings:my_bookings")
    if request.method == "POST":
        booking.status = Booking.Status.CANCELLED
        booking.save(update_fields=["status"])
        for line in booking.lines.all():
            room = line.room
            room.status = Room.Status.AVAILABLE
            room.save(update_fields=["status"])
        messages.success(request, "Đã hủy đặt phòng.")
        return redirect("bookings:my_bookings")
    return render(request, "bookings/cancel.html", {"booking": booking})
 
 
HIDDEN_RECEPTION_KEY = "hidden_reception_bookings"


def _hidden_reception_ids(request):
    return [int(v) for v in request.session.get(HIDDEN_RECEPTION_KEY, []) if str(v).isdigit()]


def _reception_back_url(request):
    params = {}
    status = request.GET.get("status", "")
    if status in Booking.Status.values:
        params["status"] = status
    if request.GET.get("today") == "1":
        params["today"] = "1"
    if request.GET.get("show_hidden") == "1":
        params["show_hidden"] = "1"
    from django.urls import reverse
    url = reverse("bookings:reception")
    if params:
        url += "?" + urlencode(params)
    return redirect(url)


@permission_required("bookings.change_booking", raise_exception=True)
def reception_list(request):
    base = Booking.objects.select_related("customer").prefetch_related("lines__room").order_by("-created_at")
    status = request.GET.get("status", "")
    today = request.GET.get("today", "")
    show_hidden = request.GET.get("show_hidden") == "1"
    hidden_ids = _hidden_reception_ids(request)
    qs = base
    if status in Booking.Status.values:
        qs = qs.filter(status=status)
    if today == "1":
        qs = qs.filter(check_in=date.today(), status__in=[Booking.Status.PENDING, Booking.Status.CONFIRMED])
    if hidden_ids and not show_hidden:
        qs = qs.exclude(pk__in=hidden_ids)
    stats = {
        "pending": Booking.objects.filter(status=Booking.Status.PENDING).count(),
        "confirmed": Booking.objects.filter(status=Booking.Status.CONFIRMED).count(),
        "checked_in": Booking.objects.filter(status=Booking.Status.CHECKED_IN).count(),
        "today_checkin": Booking.objects.filter(check_in=date.today(), status__in=[Booking.Status.PENDING, Booking.Status.CONFIRMED]).count(),
    }
    return render(request, "bookings/reception.html", {
        "bookings": qs, "status": status, "today": today, "stats": stats,
        "hidden_ids": hidden_ids,
        "hidden_count": Booking.objects.filter(pk__in=hidden_ids, status=Booking.Status.CHECKED_OUT).count(),
        "show_hidden": show_hidden,
    })


@require_POST
@permission_required("bookings.change_booking", raise_exception=True)
def reception_hide(request, pk):
    """Chỉ ẩn khỏi danh sách lễ tân, không xóa dữ liệu."""
    booking = get_object_or_404(Booking, pk=pk)
    if booking.status != Booking.Status.CHECKED_OUT:
        messages.error(request, "Chỉ có thể ẩn phiếu đã trả phòng.")
        return _reception_back_url(request)
    hidden = _hidden_reception_ids(request)
    if pk not in hidden:
        hidden.append(pk)
    request.session[HIDDEN_RECEPTION_KEY] = hidden
    messages.success(request, f"Đã ẩn phiếu #{pk} khỏi danh sách lễ tân. Dữ liệu vẫn được giữ lại.")
    return _reception_back_url(request)


@require_POST
@permission_required("bookings.change_booking", raise_exception=True)
def reception_unhide(request, pk):
    hidden = [v for v in _hidden_reception_ids(request) if v != pk]
    if hidden:
        request.session[HIDDEN_RECEPTION_KEY] = hidden
    else:
        request.session.pop(HIDDEN_RECEPTION_KEY, None)
    messages.success(request, f"Đã khôi phục phiếu #{pk} vào danh sách.")
    return _reception_back_url(request)
 
 
@permission_required("bookings.add_booking", raise_exception=True)
@transaction.atomic
def reception_create(request):
    """Lễ tân nhập thông tin khách, chọn phòng và tạo phiếu đã xác nhận tại quầy."""
    rooms = Room.objects.filter(status=Room.Status.AVAILABLE).select_related("category", "room_type").order_by("room_number")
    services = Service.objects.filter(is_active=True)
    initial = {
        "room_id": request.GET.get("room", rooms.first().pk if rooms.exists() else 0),
        "check_in": request.GET.get("check_in", date.today().isoformat()),
        "check_out": request.GET.get("check_out", (date.today() + timedelta(days=1)).isoformat()),
        "adults": 1,
        "children": 0,
    }

    if request.method == "POST":
        form = BookingForm(request.POST)
        if form.is_valid():
            room = Room.objects.filter(pk=form.cleaned_data["room_id"]).first()
            ci, co = form.cleaned_data["check_in"], form.cleaned_data["check_out"]
            if room is None:
                form.add_error("room_id", "Vui lòng chọn phòng.")
            elif co <= ci:
                form.add_error("check_out", "Ngày đi phải sau ngày đến.")
            elif BookingRoom.objects.filter(
                room=room,
                booking__status__in=Booking.HOLDING_STATUSES,
                booking__check_in__lt=co,
                booking__check_out__gt=ci,
            ).exists():
                messages.error(request, "Phòng này đã được đặt trong khoảng ngày đã chọn.")
            elif form.cleaned_data["adults"] + form.cleaned_data["children"] > room.capacity:
                form.add_error("adults", f"Phòng chỉ chứa tối đa {room.capacity} người.")
            else:
                customer, _ = Customer.objects.get_or_create(
                    id_number=form.cleaned_data["id_number"],
                    defaults={
                        "full_name": form.cleaned_data["full_name"],
                        "phone": form.cleaned_data["phone"],
                        "email": form.cleaned_data["email"].strip().lower(),
                    },
                )
                nights, price = booking_price(room, ci, co)
                booking = Booking.objects.create(
                    customer=customer, check_in=ci, check_out=co,
                    adults=form.cleaned_data["adults"],
                    children=form.cleaned_data["children"],
                    deposit=int(nights * price * Decimal("0.3")),
                    note=form.cleaned_data["note"],
                    status=Booking.Status.CONFIRMED,
                    created_by=request.user,
                )
                BookingRoom.objects.create(booking=booking, room=room, price=price)
                for sid in request.POST.getlist("services"):
                    service = Service.objects.filter(pk=sid, is_active=True).first()
                    if service:
                        BookingService.objects.create(booking=booking, service=service, quantity=1, unit_price=service.price)
                room.status = Room.Status.BOOKED
                room.save(update_fields=["status"])
                messages.success(request, f"Đã tạo và xác nhận phiếu #{booking.pk} cho khách {customer.full_name}.")
                return redirect("bookings:detail", pk=booking.pk)
    else:
        form = BookingForm(initial=initial)

    return render(request, "bookings/reception_create.html", {
        "form": form, "rooms": rooms, "services": services,
    })


@permission_required("bookings.change_booking", raise_exception=True)
@transaction.atomic
def change_status(request, pk, status):
    booking = get_object_or_404(Booking, pk=pk)
    valid = {
        "confirm": (Booking.Status.PENDING, Booking.Status.CONFIRMED),
        "checkin": (Booking.Status.CONFIRMED, Booking.Status.CHECKED_IN),
        "checkout": (Booking.Status.CHECKED_IN, Booking.Status.CHECKED_OUT),
    }
    if status in valid and booking.status == valid[status][0]:
        booking.status = valid[status][1]
        booking.save(update_fields=["status"])
        for line in booking.lines.all():
            room = line.room
            room.status = {
                "confirm": Room.Status.BOOKED,
                "checkin": Room.Status.OCCUPIED,
                "checkout": Room.Status.CLEANING,
            }[status]
            room.save(update_fields=["status"])
        messages.success(request, f"Đã cập nhật phiếu #{booking.pk}.")
    else:
        messages.error(request, "Chuyển trạng thái không hợp lệ.")
    return redirect("bookings:reception")
