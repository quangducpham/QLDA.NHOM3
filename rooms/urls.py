from django.urls import path
from . import views
 
app_name = "rooms"
urlpatterns = [
    path("", views.list_rooms, name="list"),
    path("<int:pk>/", views.room_detail, name="detail"),
    path("housekeeping/", views.housekeeping, name="housekeeping"),
    path("housekeeping/<int:pk>/update/", views.update_housekeeping, name="housekeeping_update"),
    path("api/price/", views.test_price, name="api_price"),
]
