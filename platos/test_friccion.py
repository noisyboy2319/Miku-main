"""Pruebas de las correcciones de la matriz de fricción (Lab. 10): HU-07, HU-08 y HU-09."""
import io
import shutil
import tempfile
from decimal import Decimal

from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from restaurantes.models import Establecimiento
from usuarios.models import Usuario

from .models import Plato
from .templatetags.formato import decimal_punto, soles

MEDIA_TMP = tempfile.mkdtemp()


def _foto(nombre="foto.png"):
    buf = io.BytesIO()
    Image.new("RGB", (10, 10), (120, 60, 30)).save(buf, format="PNG")
    return SimpleUploadedFile(nombre, buf.getvalue(), content_type="image/png")


def _restaurante(username="dueno", estado=Establecimiento.Estado.APROBADO):
    user = Usuario.objects.create_user(
        username=username, email=f"{username}@example.com",
        password="MikuTest123!", rol=Usuario.Rol.RESTAURANTE,
    )
    est = Establecimiento.objects.create(
        propietario=user, nombre=f"Local de {username}", descripcion="Descripción",
        direccion="Jr. Cusco 123", telefono="966 123 456",
        correo_contacto=f"{username}@local.example", estado=estado,
    )
    return user, est


def _plato(est, **cambios):
    campos = dict(
        establecimiento=est, nombre="Puca Picante", descripcion="Plato tradicional",
        precio=Decimal("12"), categoria=Plato.Categoria.PLATO_DE_FONDO, disponible=True,
        estado=Plato.Estado.APROBADO,
    )
    campos.update(cambios)
    return Plato.objects.create(**campos)


def _datos(**cambios):
    datos = {"nombre": "Puca Picante", "descripcion": "Plato tradicional",
             "precio": "12.50", "categoria": "PLATO_DE_FONDO"}
    datos.update(cambios)
    return datos


class FormatoPrecioTests(TestCase):
    """HU-08 — el mismo precio se ve igual en todas las pantallas."""

    def test_filtro_soles(self):
        self.assertEqual(soles(Decimal("12")), "S/ 12.00")
        self.assertEqual(soles(Decimal("12.5")), "S/ 12.50")
        self.assertEqual(soles(None), "")
        self.assertEqual(soles("abc"), "")
        self.assertEqual(decimal_punto(Decimal("7")), "7.00")

    def test_precio_uniforme_en_lista_formulario_y_catalogo(self):
        user, est = _restaurante()
        plato = _plato(est, precio=Decimal("12"))
        self.client.login(username="dueno", password="MikuTest123!")
        lista = self.client.get(reverse("platos:lista"))
        self.assertContains(lista, "S/ 12.00")
        self.assertNotContains(lista, "12,00")
        edicion = self.client.get(reverse("platos:editar", args=[plato.pk]))
        self.assertContains(edicion, 'value="12.00"')
        self.assertNotContains(edicion, "12,00")
        self.client.logout()
        detalle = self.client.get(reverse("catalogo:detalle_plato", args=[plato.pk]))
        self.assertContains(detalle, "S/ 12.00")
        self.assertNotContains(detalle, "12,00")


class FormularioPlatoAyudasTests(TestCase):
    """HU-07 — el formulario indica formatos, límite y que la foto es opcional."""

    def setUp(self):
        _restaurante()
        self.client.login(username="dueno", password="MikuTest123!")

    def test_registro_indica_formatos_limite_y_opcional(self):
        resp = self.client.get(reverse("platos:registrar"))
        self.assertContains(resp, "Fotografía (opcional)")
        self.assertContains(resp, "JPEG o PNG, máximo 5 MB")
        self.assertContains(resp, "Usa punto para los decimales")

    def test_registro_no_muestra_disponibilidad_y_el_plato_nace_disponible(self):
        resp = self.client.get(reverse("platos:registrar"))
        self.assertNotContains(resp, 'name="disponible"')
        self.client.post(reverse("platos:registrar"), _datos())
        self.assertTrue(Plato.objects.get(nombre="Puca Picante").disponible)


class DisponibilidadVisibleTests(TestCase):
    """HU-09 — control claro de disponibilidad."""

    def setUp(self):
        self.user, self.est = _restaurante()
        self.client.login(username="dueno", password="MikuTest123!")

    def test_lista_muestra_estado_y_accion_con_texto_claro(self):
        _plato(self.est, nombre="Plato A", disponible=True)
        _plato(self.est, nombre="Plato B", disponible=False)
        resp = self.client.get(reverse("platos:lista"))
        self.assertContains(resp, "Marcar como agotado")
        self.assertContains(resp, "Marcar como disponible")
        self.assertContains(resp, "Agotado (oculto en el catálogo)")
        self.assertNotContains(resp, ">Sí<")
        self.assertNotContains(resp, ">No<")

    def test_boton_cambia_la_disponibilidad(self):
        plato = _plato(self.est)
        self.client.post(reverse("platos:toggle", args=[plato.pk]))
        plato.refresh_from_db()
        self.assertFalse(plato.disponible)

    def test_plato_agotado_deja_de_verse_en_el_catalogo(self):
        plato = _plato(self.est, nombre="Cuy Chactado Especial")
        self.assertContains(self.client.get(reverse("catalogo:platos")), plato.nombre)
        # follow=True consume el mensaje flash «marcado como no disponible».
        self.client.post(reverse("platos:toggle", args=[plato.pk]), follow=True)
        resp = self.client.get(reverse("catalogo:platos"))
        self.assertNotContains(resp, plato.nombre)

    def test_formulario_de_edicion_tiene_campo_de_disponibilidad(self):
        plato = _plato(self.est, disponible=False)
        resp = self.client.get(reverse("platos:editar", args=[plato.pk]))
        self.assertContains(resp, 'name="disponible"')
        self.assertContains(resp, "Disponible hoy")

    def test_editar_puede_marcar_agotado_y_disponible(self):
        plato = _plato(self.est, disponible=True)
        self.client.post(reverse("platos:editar", args=[plato.pk]), _datos())  # sin marcar
        plato.refresh_from_db()
        self.assertFalse(plato.disponible)
        self.client.post(reverse("platos:editar", args=[plato.pk]), _datos(disponible="on"))
        plato.refresh_from_db()
        self.assertTrue(plato.disponible)

    def test_no_se_puede_cambiar_la_disponibilidad_de_un_plato_ajeno(self):
        _otro, est_otro = _restaurante("otro")
        ajeno = _plato(est_otro)
        resp = self.client.post(reverse("platos:toggle", args=[ajeno.pk]))
        self.assertEqual(resp.status_code, 403)
        self.assertContains(resp, "Acceso no permitido", status_code=403)
        ajeno.refresh_from_db()
        self.assertTrue(ajeno.disponible)


@override_settings(MEDIA_ROOT=MEDIA_TMP)
class FotoEdicionTests(TestCase):
    """HU-08 — cambiar o quitar la foto sin la casilla «Limpiar»."""

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TMP, ignore_errors=True)

    def setUp(self):
        self.user, self.est = _restaurante()
        self.client.login(username="dueno", password="MikuTest123!")
        self.plato = _plato(self.est)
        self.plato.fotografia.save("original.png", _foto("original.png"), save=True)

    def test_la_pantalla_no_muestra_la_ruta_del_archivo_ni_limpiar(self):
        resp = self.client.get(reverse("platos:editar", args=[self.plato.pk]))
        self.assertNotContains(resp, "Limpiar")
        self.assertNotContains(resp, "Clear")
        self.assertNotContains(resp, "Actualmente")
        self.assertContains(resp, "Foto actual")
        self.assertContains(resp, "Quitar la foto actual")

    def test_quitar_la_foto_vacia_el_campo_y_borra_el_archivo(self):
        ruta = self.plato.fotografia.name
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(
                reverse("platos:editar", args=[self.plato.pk]), _datos(quitar_fotografia="on", disponible="on")
            )
        self.plato.refresh_from_db()
        self.assertFalse(self.plato.fotografia)
        self.assertFalse(default_storage.exists(ruta))

    def test_subir_foto_nueva_reemplaza_la_anterior(self):
        ruta = self.plato.fotografia.name
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(
                reverse("platos:editar", args=[self.plato.pk]),
                _datos(fotografia=_foto("nueva.png"), disponible="on"),
            )
        self.plato.refresh_from_db()
        self.assertIn("nueva", self.plato.fotografia.name)
        self.assertFalse(default_storage.exists(ruta))

    def test_editar_sin_tocar_la_foto_la_conserva(self):
        self.client.post(reverse("platos:editar", args=[self.plato.pk]), _datos(disponible="on"))
        self.plato.refresh_from_db()
        self.assertIn("original", self.plato.fotografia.name)

    def test_plato_sin_foto_no_muestra_la_opcion_de_quitar(self):
        sin_foto = _plato(self.est, nombre="Sin foto")
        resp = self.client.get(reverse("platos:editar", args=[sin_foto.pk]))
        self.assertNotContains(resp, "Quitar la foto actual")

    def test_eliminar_pide_confirmacion(self):
        resp = self.client.get(reverse("platos:eliminar", args=[self.plato.pk]))
        self.assertContains(resp, "Confirmar eliminación")
        self.assertTrue(Plato.objects.filter(pk=self.plato.pk).exists())
