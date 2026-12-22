from django.urls import path
from . import views
 
app_name = "bookings"
urlpatterns = [
    path("deposit/", views.deposit_step, name="deposit"),
    path("deposit-qr/", views.deposit_qr, name="deposit_qr"),
    path("new/", views.create_booking, name="create"),
    path("my/", views.my_bookings, name="my_bookings"),
    path("<int:pk>/", views.booking_detail, name="detail"),
    path("<int:pk>/cancel/", views.cancel_booking, name="cancel"),
    path("reception/", views.reception_list, name="reception"),
    path("reception/new/", views.reception_create, name="reception_create"),
    path("reception/<int:pk>/hide/", views.reception_hide, name="reception_hide"),
    path("reception/<int:pk>/unhide/", views.reception_unhide, name="reception_unhide"),
    path("reception/<int:pk>/<str:status>/", views.change_status, name="change_status"),
]
