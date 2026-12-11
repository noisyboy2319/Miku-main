from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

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
# Render Free no tiene servidor de medios: se sirven desde Django si SERVE_MEDIA=1.
# Para producción real conviene un almacenamiento externo (S3, Cloudinary, etc.).
elif getattr(settings, "SERVE_MEDIA", False):
    urlpatterns += [
        re_path(
            r"^media/(?P<path>.*)$",
            serve,
            {"document_root": settings.MEDIA_ROOT},
        ),
    ]
