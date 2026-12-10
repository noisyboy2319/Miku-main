from django.urls import path

from . import views

app_name = "restaurantes"

urlpatterns = [
    # TB-05 — rutas del propietario RESTAURANTE
    path("registro/", views.registro_establecimiento, name="registro"),
    path("mi-establecimiento/", views.mi_establecimiento, name="mi_establecimiento"),
    path("mi-establecimiento/editar/", views.editar_establecimiento, name="editar"),
    # Rutas del ADMIN
    path("administracion/", views.panel_administracion, name="panel_administracion"),
    path("administracion/establecimientos/", views.lista_establecimientos, name="lista_establecimientos"),
    path("pendientes/", views.lista_pendientes, name="pendientes"),
    path("<int:pk>/aprobar/", views.aprobar_establecimiento, name="aprobar"),
    path("<int:pk>/rechazar/", views.rechazar_establecimiento, name="rechazar"),
    path("<int:pk>/devolver/", views.devolver_a_revision, name="devolver"),
]
