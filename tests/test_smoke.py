from datetime import date, timedelta
from decimal import Decimal
 
import pytest
from django.test import Client
from django.urls import reverse
 
from accounts.models import Customer
from billing.models import Invoice
from bookings.models import Booking, BookingRoom
from rooms.models import Room, RoomCategory, RoomType
from services.models import Service
 
 
@pytest.mark.django_db
def test_trang_chu_va_api_doc():
    client = Client()
    assert client.get(reverse("rooms:list")).status_code == 200
    assert client.get("/api/schema/").status_code == 200
 
 
@pytest.mark.django_db
def test_tinh_tien_hoa_don():
    cat = RoomCategory.objects.create(name="Test")
    rtype = RoomType.objects.create(name="Test type", capacity=2)
    room = Room.objects.create(room_number="TEST01", floor=1, price_per_night=1_000_000, category=cat, room_type=rtype)
    customer = Customer.objects.create(full_name="Khách test", phone="0900000000", id_number="TEST001")
    booking = Booking.objects.create(customer=customer, check_in=date.today(), check_out=date.today() + timedelta(days=2), deposit=300_000)
    BookingRoom.objects.create(booking=booking, room=room, price=room.price_per_night)
    Service.objects.create(name="Dịch vụ test", price=100_000)
    invoice = Invoice(booking=booking, room_total=2_000_000, service_total=0, deposit_paid=300_000)
    invoice.calculate()
    assert invoice.vat_amount == Decimal("200000")
    assert invoice.total == Decimal("1900000")
