from django.urls import include, path
from rest_framework.routers import DefaultRouter
from . import views
 
router = DefaultRouter()
router.register("customers", views.CustomerViewSet)
router.register("categories", views.RoomCategoryViewSet)
router.register("room-types", views.RoomTypeViewSet)
router.register("amenities", views.AmenityViewSet)
router.register("rooms", views.RoomViewSet)
router.register("services", views.ServiceViewSet)
router.register("bookings", views.BookingViewSet)
router.register("invoices", views.InvoiceViewSet)
 
urlpatterns = [path("", include(router.urls))]
