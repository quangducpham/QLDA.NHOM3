from django.urls import path
from . import views
 
app_name = "billing"
urlpatterns = [
    path("checkout/<int:pk>/", views.checkout, name="checkout"),
    path("invoice/<int:pk>/pdf/", views.invoice_pdf, name="invoice_pdf"),
    path("transfer-qr/<int:pk>/", views.transfer_qr, name="transfer_qr"),
]
