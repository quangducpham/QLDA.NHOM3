from rest_framework import serializers
from accounts.models import Customer
from billing.models import Invoice
from bookings.models import Booking, BookingRoom
from rooms.models import Amenity, Room, RoomCategory, RoomType
from services.models import Service
 
 
class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ["id", "full_name", "phone", "email", "nationality", "address", "id_number"]
 
 
class RoomCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = RoomCategory
        fields = "__all__"
 
 
class RoomTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = RoomType
        fields = "__all__"
 
 
class AmenitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Amenity
        fields = "__all__"
 
 
class RoomSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    type_name = serializers.CharField(source="room_type.name", read_only=True)
 
    class Meta:
        model = Room
        fields = ["id", "room_number", "floor", "price_per_night", "status", "category_name", "type_name", "description"]
 
 
class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = "__all__"
 
 
class BookingRoomSerializer(serializers.ModelSerializer):
    room_number = serializers.CharField(source="room.room_number", read_only=True)
 
    class Meta:
        model = BookingRoom
        fields = ["room", "room_number", "price"]
 
 
class BookingSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source="customer.full_name", read_only=True)
    lines = BookingRoomSerializer(many=True, read_only=True)
 
    class Meta:
        model = Booking
        fields = ["id", "customer", "customer_name", "check_in", "check_out", "adults", "children", "deposit", "status", "note", "created_at", "lines"]
 
 
class InvoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Invoice
        fields = "__all__"
