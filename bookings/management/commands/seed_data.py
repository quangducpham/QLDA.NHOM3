"""Sinh dữ liệu mẫu có tiếng Việt: khách, phòng, dịch vụ, phiếu, hóa đơn."""
import random
from datetime import date, datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP
 
from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.db import transaction
from faker import Faker
 
from accounts.models import Customer, Staff
from billing.models import Invoice
from bookings.models import Booking, BookingRoom, BookingService
from rooms.models import Amenity, Room, RoomAmenity, RoomCategory, RoomImage, RoomType, SeasonPrice
from services.models import Service
 
fake = Faker("vi_VN")
 
 
class Command(BaseCommand):
    help = "Sinh dữ liệu mẫu cho demo (có thể chạy nhiều lần, không trùng dữ liệu)"
 
    def add_arguments(self, parser):
        parser.add_argument("--customers", type=int, default=200)
        parser.add_argument("--bookings", type=int, default=300)
 
    @transaction.atomic
    def handle(self, *args, **opts):
        Faker.seed(2026)
        random.seed(2026)
        self.stdout.write("Đang sinh dữ liệu mẫu...")
        categories = self.catalog()
        customers = self.make_customers(opts["customers"])
        self.make_bookings(customers, categories, opts["bookings"])
        self.stdout.write(self.style.SUCCESS("Hoàn tất sinh dữ liệu mẫu."))
 
    def catalog(self):
        categories = {}
        for name, desc, price_base, capacity, count in [
            ("Superior", "Phòng 28m², View thành phố", 1200000, 2, 40),
            ("Deluxe", "Phòng 32m², ban công, hướng sông", 1800000, 3, 50),
            ("Executive Deluxe", "Phòng 45m², phòng khách riêng", 2600000, 4, 30),
            ("Suite", "Phòng 55m², phòng khách và phòng ngủ riêng", 3200000, 4, 20),
            ("Family", "Phòng gia đình 38m², 2 giường đôi", 2200000, 5, 20),
            ("City View", "Phòng 30m², cửa sổ toàn cảnh thành phố", 2000000, 2, 20),
        ]:
            cat, _ = RoomCategory.objects.get_or_create(name=name, defaults={"description": desc, "sort_order": len(categories)})
            rtype, _ = RoomType.objects.get_or_create(name="Phòng đôi" if capacity <= 3 else "Phòng gia đình", defaults={"capacity": capacity})
            categories[cat.name] = (cat, rtype, price_base, capacity)
            for i in range(1, count + 1):
                floor = (i - 1) // 10 + 2
                prefix = {
                    "Superior": "S", "Deluxe": "D", "Executive Deluxe": "E",
                    "Suite": "SU", "Family": "FA", "City View": "VW",
                }[name]
                number = f"{prefix}{floor:02d}{((i-1)%10)+1:02d}"
                room, created = Room.objects.get_or_create(
                    room_number=number,
                    defaults={"floor": floor, "price_per_night": price_base + random.randint(0, 5) * 50000,
                              "category": cat, "room_type": rtype, "status": Room.Status.AVAILABLE,
                              "description": f"{desc}. Nội thất hiện đại, giường King, wifi miễn phí, máy điều hòa, minibar."},
                )
                if created:
                    gallery = {
                        "Superior": ["room-superior.jpg", "room-view.jpg", "room-family.jpg"],
                        "Deluxe": ["room-deluxe.jpg", "room-view.jpg", "room-suite.jpg"],
                        "Executive Deluxe": ["room-executive.jpg", "room-suite.jpg", "room-view.jpg"],
                        "Suite": ["room-suite.jpg", "room-view.jpg", "room-executive.jpg"],
                        "Family": ["room-family.jpg", "room-view.jpg", "room-deluxe.jpg"],
                        "City View": ["room-view.jpg", "room-superior.jpg", "room-suite.jpg"],
                    }[name]
                    captions = ["Không gian phòng", "Tầm nhìn", "Nội thất & tiện nghi"]
                    for seq, img in enumerate(gallery, 1):
                        RoomImage.objects.create(room=room, seq=seq, url=f"/static/images/{img}", caption=captions[seq - 1])
        for name, icon in [("Wifi miễn phí", "📶"), ("Điều hòa", "❄️"), ("Tivi 55 inch", "📺"), ("Minibar", "🍹"),
                           ("Bồn tắm", "🛁"), ("Ban công", "🌇"), ("Máy cà phê", "☕"), ("Két sắt", "🔐"),
                           ("Giường King", "🛏️"), ("Dịch vụ phòng 24h", "🔔"), ("Xe đưa đón", "🚗"), ("Hồ bơi", "🏊")]:
            Amenity.objects.get_or_create(name=name, defaults={"icon": icon})
        amenities = list(Amenity.objects.all())
        for room in Room.objects.all():
            for amenity in random.sample(amenities, min(6, len(amenities))):
                RoomAmenity.objects.get_or_create(room=room, amenity=amenity)
        for name, mult, start, end in [
            ("Tết Dương lịch", "1.30", date(2026, 12, 30), date(2027, 1, 2)),
            ("Tết Âm lịch", "1.40", date(2027, 2, 5), date(2027, 2, 10)),
            ("Mùa hè", "1.15", date(2027, 6, 1), date(2027, 8, 31)),
            ("Cuối tuần", "1.10", date(2026, 1, 1), date(2027, 12, 31)),
        ]:
            SeasonPrice.objects.get_or_create(name=name, defaults={"category_id": 1, "start_date": start, "end_date": end, "multiplier": mult})
        services = [
            ("Ăn sáng buffet", "Ăn uống", 180000), ("Đưa đón sân bay", "Vận chuyển", 350000),
            ("Giặt ủi theo bộ", "Giặt ủi", 80000), ("Massage 60 phút", "Spa", 450000),
            ("Gọi món phòng", "Ăn uống", 220000), ("Thuê xe tự lái/ngày", "Vận chuyển", 700000),
        ]
        for name, group, price in services:
            Service.objects.get_or_create(name=name, defaults={"group_name": group, "price": price})
        return categories
 
    def make_customers(self, n):
        result = []
        for i in range(n):
            id_number = fake.numerify("############")
            customer, _ = Customer.objects.get_or_create(
                id_number=id_number,
                defaults={"full_name": fake.name(), "gender": random.choice("MF"), "phone": fake.numerify("09########"),
                          "email": f"khach{i+1}@example.com", "address": fake.address(), "nationality": "Việt Nam"},
            )
            result.append(customer)
        self.stdout.write(f"  ✓ {len(result)} khách hàng")
        return result
 
    def make_bookings(self, customers, categories, n):
        rooms = list(Room.objects.all())
        services = list(Service.objects.filter(is_active=True))
        today = date.today()
        created = 0
        for i in range(n):
            room = random.choice(rooms)
            check_in = today - timedelta(days=random.randint(60, 400))
            nights = random.randint(1, 4)
            check_out = check_in + timedelta(days=nights)
            customer = random.choice(customers)
            price = room.price_per_night
            dep = int(price * nights * Decimal("0.3"))
            status = random.choices(
                [Booking.Status.PENDING, Booking.Status.CONFIRMED, Booking.Status.CHECKED_IN, Booking.Status.CHECKED_OUT, Booking.Status.CANCELLED],
                weights=[1, 2, 1, 5, 1],
            )[0]
            booking, was_created = Booking.objects.get_or_create(
                customer=customer, check_in=check_in, check_out=check_out,
                defaults={"adults": random.randint(1, 2), "children": random.randint(0, 1),
                          "deposit": dep, "status": status, "note": random.choice(["", "", "Cần giường phụ", "Check-in sớm", "Không hút thuốc"])},
            )
            if not was_created:
                continue
            BookingRoom.objects.create(booking=booking, room=room, price=price)
            if status in [Booking.Status.CHECKED_IN, Booking.Status.CHECKED_OUT]:
                for service in random.sample(services, random.randint(0, 2)):
                    BookingService.objects.create(booking=booking, service=service, quantity=random.randint(1, 2), unit_price=service.price)
            if status == Booking.Status.CHECKED_OUT:
                room_total = price * nights
                service_total = sum(s.amount for s in booking.service_lines.all())
                invoice = Invoice(booking=booking, room_total=room_total, service_total=service_total, deposit_paid=booking.deposit,
                                  payment_method=random.choice([Invoice.PaymentMethod.CASH, Invoice.PaymentMethod.TRANSFER]))
                invoice.calculate()
                invoice.save()
            created += 1
        self.stdout.write(f"  ✓ {created} phiếu đặt phòng, {BookingService.objects.count()} dòng dịch vụ, {Invoice.objects.count()} hóa đơn")
