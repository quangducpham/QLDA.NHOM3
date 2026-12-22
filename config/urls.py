from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.http import HttpResponse
from django.views.generic import RedirectView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

admin.site.site_header = "QDP Boutique Hotel - Quản trị"
admin.site.site_title = "QDP Admin"
admin.site.index_title = "Bảng điều khiển quản lý"

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="rooms:list", permanent=False), name="home"),
    path("health", lambda request: HttpResponse("ok"), name="health"),
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("rooms/", include("rooms.urls")),
    path("bookings/", include("bookings.urls")),
    path("services/", include("services.urls")),
    path("billing/", include("billing.urls")),
    path("reports/", include("reports.urls")),
    path("api/", include("api.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="api-docs"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
