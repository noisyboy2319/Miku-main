from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("usuarios.urls")),
    path("restaurantes/", include("restaurantes.urls")),
    path("platos/", include("platos.urls")),
    path("catalogo/", include("catalogo.urls")),
]

# Servicio de archivos multimedia en desarrollo (solo DEBUG=True).
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
