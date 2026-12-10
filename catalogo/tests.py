from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from platos.models import Plato
from restaurantes.models import Establecimiento
from usuarios.models import Usuario


class CatalogoPublicoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.propietario = Usuario.objects.create_user(
            username="local_aprobado",
            email="local@example.com",
            password="TestMiku123!",
            rol=Usuario.Rol.RESTAURANTE,
        )
        cls.local = Establecimiento.objects.create(
            propietario=cls.propietario,
            nombre="Sazón Ayacuchano",
            descripcion="Comida tradicional de Ayacucho",
            direccion="Jr. Lima 123, Huamanga",
            telefono="966123456",
            correo_contacto="contacto@sazon.example",
            estado=Establecimiento.Estado.APROBADO,
        )

        propietario_pendiente = Usuario.objects.create_user(
            username="local_pendiente",
            email="pendiente@example.com",
            password="TestMiku123!",
            rol=Usuario.Rol.RESTAURANTE,
        )
        cls.local_pendiente = Establecimiento.objects.create(
            propietario=propietario_pendiente,
            nombre="Local Pendiente",
            descripcion="No debe publicarse",
            direccion="Otra dirección",
            telefono="900000001",
            correo_contacto="pendiente@local.example",
            estado=Establecimiento.Estado.PENDIENTE,
        )

        propietario_rechazado = Usuario.objects.create_user(
            username="local_rechazado",
            email="rechazado@example.com",
            password="TestMiku123!",
            rol=Usuario.Rol.RESTAURANTE,
        )
        cls.local_rechazado = Establecimiento.objects.create(
            propietario=propietario_rechazado,
            nombre="Local Rechazado",
            descripcion="Tampoco debe publicarse",
            direccion="Otra dirección 2",
            telefono="900000002",
            correo_contacto="rechazado@local.example",
            estado=Establecimiento.Estado.RECHAZADO,
        )

        cls.plato = Plato.objects.create(
            establecimiento=cls.local,
            nombre="Puca Picante",
            descripcion="Preparación tradicional ayacuchana",
            precio=Decimal("18.00"),
            categoria=Plato.Categoria.PLATO_DE_FONDO,
            disponible=True,
            estado=Plato.Estado.APROBADO,
        )
        cls.plato_no_disponible = Plato.objects.create(
            establecimiento=cls.local,
            nombre="Chicha de molle",
            descripcion="Bebida local",
            precio=Decimal("7.00"),
            categoria=Plato.Categoria.BEBIDA,
            disponible=False,
            estado=Plato.Estado.APROBADO,
        )
        cls.plato_local_pendiente = Plato.objects.create(
            establecimiento=cls.local_pendiente,
            nombre="Plato de local pendiente",
            descripcion="No publicar",
            precio=Decimal("10.00"),
            categoria=Plato.Categoria.ENTRADA,
            disponible=True,
            estado=Plato.Estado.APROBADO,
        )

    def test_catalogo_restaurantes_es_publico_para_visitante(self):
        response = self.client.get(reverse("catalogo:restaurantes"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sazón Ayacuchano")

    def test_catalogo_no_muestra_locales_pendientes_ni_rechazados(self):
        response = self.client.get(reverse("catalogo:restaurantes"))
        self.assertContains(response, "Sazón Ayacuchano")
        self.assertNotContains(response, "Local Pendiente")
        self.assertNotContains(response, "Local Rechazado")

    def test_cliente_autenticado_puede_consultar_catalogo(self):
        cliente = Usuario.objects.create_user(
            username="cliente_catalogo",
            email="cliente@example.com",
            password="TestMiku123!",
            rol=Usuario.Rol.CLIENTE,
        )
        self.client.force_login(cliente)
        response = self.client.get(reverse("catalogo:restaurantes"))
        self.assertEqual(response.status_code, 200)

    def test_busqueda_de_restaurantes_por_nombre(self):
        response = self.client.get(reverse("catalogo:restaurantes"), {"q": "Sazón"})
        self.assertContains(response, "Sazón Ayacuchano")
        self.assertEqual(response.context["restaurantes"].paginator.count, 1)

    def test_detalle_de_restaurante_aprobado(self):
        response = self.client.get(
            reverse("catalogo:detalle_restaurante", args=[self.local.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sazón Ayacuchano")
        self.assertContains(response, "Jr. Lima 123, Huamanga")

    def test_detalle_de_restaurante_solo_muestra_platos_disponibles(self):
        response = self.client.get(
            reverse("catalogo:detalle_restaurante", args=[self.local.pk])
        )
        self.assertContains(response, "Puca Picante")
        self.assertNotContains(response, "Chicha de molle")

    def test_detalle_de_local_pendiente_devuelve_404(self):
        response = self.client.get(
            reverse("catalogo:detalle_restaurante", args=[self.local_pendiente.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_catalogo_platos_solo_muestra_disponibles_de_locales_aprobados(self):
        response = self.client.get(reverse("catalogo:platos"))
        self.assertContains(response, "Puca Picante")
        self.assertNotContains(response, "Chicha de molle")
        self.assertNotContains(response, "Plato de local pendiente")

    def test_busqueda_de_platos_por_nombre(self):
        response = self.client.get(reverse("catalogo:platos"), {"q": "Puca"})
        self.assertContains(response, "Puca Picante")
        self.assertEqual(response.context["platos"].paginator.count, 1)

    def test_busqueda_de_platos_por_nombre_de_restaurante(self):
        response = self.client.get(reverse("catalogo:platos"), {"q": "Sazón"})
        self.assertContains(response, "Puca Picante")
        self.assertEqual(response.context["platos"].paginator.count, 1)

    def test_filtro_por_categoria(self):
        response = self.client.get(
            reverse("catalogo:platos"),
            {"categoria": Plato.Categoria.PLATO_DE_FONDO},
        )
        self.assertContains(response, "Puca Picante")
        self.assertEqual(response.context["platos"].paginator.count, 1)

    def test_filtro_por_rango_de_precios(self):
        response = self.client.get(
            reverse("catalogo:platos"),
            {"precio_min": "15", "precio_max": "20"},
        )
        self.assertContains(response, "Puca Picante")
        self.assertEqual(response.context["platos"].paginator.count, 1)

    def test_filtro_de_precio_invalido_muestra_aviso_sin_error_servidor(self):
        response = self.client.get(
            reverse("catalogo:platos"),
            {"precio_min": "no-es-precio"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ingresa un precio válido")
        self.assertEqual(response.context["platos"].paginator.count, 1)

    def test_filtro_precio_con_mas_de_dos_decimales_muestra_aviso(self):
        response = self.client.get(
            reverse("catalogo:platos"),
            {"precio_min": "1.999"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "no puede superar S/ 9 999 999 999.99")

    def test_precio_minimo_mayor_que_maximo_muestra_aviso(self):
        response = self.client.get(
            reverse("catalogo:platos"),
            {"precio_min": "20", "precio_max": "10"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "El precio mínimo no puede ser mayor")

    def test_detalle_de_plato_disponible(self):
        response = self.client.get(
            reverse("catalogo:detalle_plato", args=[self.plato.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Puca Picante")
        self.assertContains(response, "S/ 18.00")

    def test_detalle_de_plato_no_disponible_devuelve_404(self):
        response = self.client.get(
            reverse("catalogo:detalle_plato", args=[self.plato_no_disponible.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_detalle_de_plato_de_local_no_aprobado_devuelve_404(self):
        response = self.client.get(
            reverse("catalogo:detalle_plato", args=[self.plato_local_pendiente.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_paginacion_de_restaurantes(self):
        for numero in range(10):
            propietario = Usuario.objects.create_user(
                username=f"restaurante_extra_{numero}",
                email=f"restaurante_extra_{numero}@example.com",
                password="TestMiku123!",
                rol=Usuario.Rol.RESTAURANTE,
            )
            Establecimiento.objects.create(
                propietario=propietario,
                nombre=f"Restaurante extra {numero}",
                descripcion="Descripción de prueba",
                direccion="Huamanga",
                telefono="900000000",
                correo_contacto=f"extra_{numero}@local.example",
                estado=Establecimiento.Estado.APROBADO,
            )
        response = self.client.get(reverse("catalogo:restaurantes"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["restaurantes"].object_list), 9)
        self.assertEqual(response.context["restaurantes"].paginator.num_pages, 2)


class FotografiaPublicaRestauranteTests(TestCase):
    def test_catalogo_muestra_placeholder_si_local_no_tiene_fotografia(self):
        propietario = Usuario.objects.create_user(
            username="local_sin_foto", email="sin_foto@example.com",
            password="TestMiku123!", rol=Usuario.Rol.RESTAURANTE,
        )
        Establecimiento.objects.create(
            propietario=propietario, nombre="Local Sin Foto",
            descripcion="Descripción de prueba", direccion="Huamanga",
            telefono="900000000", correo_contacto="sin-foto@local.example",
            estado=Establecimiento.Estado.APROBADO,
        )
        response = self.client.get(reverse("catalogo:restaurantes"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Fotografía no disponible")

    def test_catalogo_muestra_fotografia_del_establecimiento_aprobado(self):
        # Corrección: la prueba usaba self.local sin crearlo (no existía setUp).
        propietario = Usuario.objects.create_user(
            username="local_con_foto", email="con_foto@example.com",
            password="TestMiku123!", rol=Usuario.Rol.RESTAURANTE,
        )
        self.local = Establecimiento.objects.create(
            propietario=propietario, nombre="Sazón Ayacuchano",
            descripcion="Descripción de prueba", direccion="Jr. Cusco 123",
            telefono="966 123 456", correo_contacto="con-foto@local.example",
            estado=Establecimiento.Estado.APROBADO,
        )
        import base64
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.test import override_settings
        import tempfile

        imagen_dir = tempfile.TemporaryDirectory()
        try:
            with override_settings(MEDIA_ROOT=imagen_dir.name):
                png = base64.b64decode(
                    "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAFklEQVR4nGPUqNjCwMDAxMDAwMDAAAAPjgFYnAaHkgAAAABJRU5ErkJggg=="
                )
                self.local.fotografia.save(
                    "fachada-sazon.png",
                    SimpleUploadedFile("fachada-sazon.png", png, content_type="image/png"),
                    save=True,
                )
                response = self.client.get(reverse("catalogo:restaurantes"))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "/media/restaurantes/fachada-sazon.png")
        finally:
            imagen_dir.cleanup()
