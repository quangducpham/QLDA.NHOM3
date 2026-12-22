from django.db.models import Q
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from accounts.models import Customer
from billing.models import Invoice
from bookings.models import Booking
from rooms.models import Amenity, Room, RoomCategory, RoomType
from services.models import Service
from .serializers import (AmenitySerializer, BookingSerializer, CustomerSerializer,
                          InvoiceSerializer, RoomCategorySerializer, RoomSerializer,
                          RoomTypeSerializer, ServiceSerializer)
 
 
class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
 
 
class RoomCategoryViewSet(viewsets.ModelViewSet):
    queryset = RoomCategory.objects.all()
    serializer_class = RoomCategorySerializer
 
 
class RoomTypeViewSet(viewsets.ModelViewSet):
    queryset = RoomType.objects.all()
    serializer_class = RoomTypeSerializer
 
 
class AmenityViewSet(viewsets.ModelViewSet):
    queryset = Amenity.objects.all()
    serializer_class = AmenitySerializer
 
 
class RoomViewSet(viewsets.ModelViewSet):
    queryset = Room.objects.all()
    serializer_class = RoomSerializer
 
    @action(detail=False, methods=["get"])
    def available(self, request):
        check_in = request.query_params.get("check_in")
        check_out = request.query_params.get("check_out")
        qs = Room.objects.filter(status=Room.Status.AVAILABLE)
        if check_in and check_out:
            occupied = Room.objects.filter(
                booking_lines__booking__status__in=["PENDING", "CONFIRMED", "CHECKED_IN"],
                booking_lines__booking__check_in__lt=check_out,
                booking_lines__booking__check_out__gt=check_in,
            ).values_list("id", flat=True)
            qs = qs.exclude(id__in=occupied)
        return Response(RoomSerializer(qs, many=True).data)
 
 
class ServiceViewSet(viewsets.ModelViewSet):
    queryset = Service.objects.all()
    serializer_class = ServiceSerializer
 
 
class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer
 
 
class InvoiceViewSet(viewsets.ModelViewSet):
    queryset = Invoice.objects.all()
    serializer_class = InvoiceSerializer
