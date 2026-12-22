from django.urls import path
from . import views

app_name = "services"
urlpatterns = [
    path("", views.service_list, name="list"),
    path("booking/<int:booking_id>/add/", views.add_to_booking, name="add_to_booking"),
]
