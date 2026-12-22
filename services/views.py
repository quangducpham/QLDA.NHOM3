from django.contrib import messages
from django.contrib.auth.decorators import permission_required
from django.shortcuts import get_object_or_404, redirect, render
from bookings.models import Booking, BookingService
from .forms import AddServiceForm
from .models import Service


def service_list(request):
    return render(request, "services/list.html", {"services": Service.objects.filter(is_active=True)})


@permission_required("bookings.change_booking", raise_exception=True)
def add_to_booking(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id)
    if booking.status != Booking.Status.CHECKED_IN:
        messages.error(request, "Chỉ có thể ghi dịch vụ cho phiếu đã nhận phòng.")
        return redirect("bookings:detail", pk=booking.pk)
    if request.method == "POST":
        form = AddServiceForm(request.POST)
        if form.is_valid():
            service = form.cleaned_data["service"]
            BookingService.objects.create(
                booking=booking, service=service,
                quantity=form.cleaned_data["quantity"],
                unit_price=service.price,
            )
            messages.success(request, f"Đã ghi dịch vụ {service.name} cho phiếu #{booking.pk}.")
            return redirect("bookings:detail", pk=booking.pk)
    else:
        form = AddServiceForm()
    return render(request, "services/add_to_booking.html", {"booking": booking, "form": form, "services": Service.objects.filter(is_active=True)})
