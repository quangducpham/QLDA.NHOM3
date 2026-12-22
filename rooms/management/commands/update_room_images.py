"""Gán ảnh phòng thực tế cho mọi phòng (chạy sau khi đã seed_data)."""
from django.core.management.base import BaseCommand
from django.db import transaction
from rooms.models import Room, RoomImage
 
 
GALLERY = {
    "Superior": ["room-superior.jpg", "room-view.jpg", "room-family.jpg"],
    "Deluxe": ["room-deluxe.jpg", "room-view.jpg", "room-suite.jpg"],
    "Executive Deluxe": ["room-executive.jpg", "room-suite.jpg", "room-view.jpg"],
    "Suite": ["room-suite.jpg", "room-view.jpg", "room-executive.jpg"],
    "Family": ["room-family.jpg", "room-view.jpg", "room-deluxe.jpg"],
    "City View": ["room-view.jpg", "room-superior.jpg", "room-suite.jpg"],
}
CAPTIONS = ["Không gian phòng", "Tầm nhìn", "Nội thất & tiện nghi"]
 
 
class Command(BaseCommand):
    help = "Cập nhật ảnh đại diện + thư viện ảnh cho tất cả phòng"
 
    @transaction.atomic
    def handle(self, *args, **opts):
        RoomImage.objects.all().delete()
        count = 0
        for room in Room.objects.select_related("category"):
            images = GALLERY.get(room.category.name, GALLERY["Superior"])
            for seq, filename in enumerate(images, 1):
                RoomImage.objects.create(
                    room=room,
                    seq=seq,
                    url=f"/static/images/{filename}",
                    caption=f"Phòng {room.room_number} – {CAPTIONS[seq - 1].lower()}",
                )
            count += 1
        self.stdout.write(self.style.SUCCESS(f"Đã gán ảnh cho {count} phòng ({count * 3} ảnh)."))
