from django.urls import path

from . import views

app_name = "catalogo"

urlpatterns = [
    path("", views.lista_restaurantes, name="restaurantes"),
    path("restaurantes/<int:pk>/", views.detalle_restaurante, name="detalle_restaurante"),
    path("platos/", views.lista_platos, name="platos"),
    path("platos/<int:pk>/", views.detalle_plato, name="detalle_plato"),
]
