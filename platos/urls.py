from django.urls import path

from . import views

app_name = "platos"

urlpatterns = [
    path("", views.lista_platos, name="lista"),
    path("registrar/", views.registrar_plato, name="registrar"),
    path("revision/", views.revision_platos, name="revision"),
    path("<int:pk>/aprobar/", views.aprobar_plato, name="aprobar"),
    path("<int:pk>/rechazar/", views.rechazar_plato, name="rechazar"),
    path("<int:pk>/devolver/", views.devolver_plato, name="devolver"),
    path("<int:pk>/editar/", views.editar_plato, name="editar"),
    path("<int:pk>/eliminar/", views.eliminar_plato, name="eliminar"),
    path("<int:pk>/toggle/", views.toggle_disponibilidad, name="toggle"),
]
