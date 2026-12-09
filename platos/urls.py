from django.urls import path

from . import views

app_name = "platos"

urlpatterns = [
    path("", views.lista_platos, name="lista"),
    path("registrar/", views.registrar_plato, name="registrar"),
    path("<int:pk>/editar/", views.editar_plato, name="editar"),
    path("<int:pk>/eliminar/", views.eliminar_plato, name="eliminar"),
    path("<int:pk>/toggle/", views.toggle_disponibilidad, name="toggle"),
]
