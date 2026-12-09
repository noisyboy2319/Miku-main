"""
TC-06 — Pruebas automatizadas de la aplicación Platos (TC-P-01 … TC-P-21)
y verificación de las 8 Correctness Properties definidas en design.md.

Convenciones:
- override_settings(MEDIA_ROOT=tmpdir) aísla todos los archivos subidos del
  directorio media/ real del proyecto. Se genera un directorio por clase con
  tempfile.mkdtemp() dentro del setUp para que cada test arrange tenga su
  propio espacio limpio.
- Las imágenes de prueba se generan con Pillow (io.BytesIO) para que pasen la
  validación interna de Django/ImageField antes de llegar a clean_fotografia().
- Para Property 8 (archivos huérfanos) se usa captureOnCommitCallbacks()
  (disponible desde Django 4.0) para ejecutar los callbacks de on_commit()
  dentro del TestCase.
"""
import io
import tempfile
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, Client, override_settings
from PIL import Image

from restaurantes.models import Establecimiento
from usuarios.models import Usuario

from .models import Plato


# ---------------------------------------------------------------------------
# Generadores de imágenes reales con Pillow
# ---------------------------------------------------------------------------

def _imagen_pillow(fmt="JPEG", size=(10, 10), nombre="foto.jpg", content_type="image/jpeg"):
    """Genera un archivo de imagen real usando Pillow."""
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=(100, 100, 100))
    img.save(buf, format=fmt)
    buf.seek(0)
    return SimpleUploadedFile(nombre, buf.read(), content_type=content_type)


def _foto_jpeg(nombre="foto.jpg"):
    return _imagen_pillow("JPEG", nombre=nombre, content_type="image/jpeg")


def _foto_png(nombre="foto.png"):
    return _imagen_pillow("PNG", nombre=nombre, content_type="image/png")


def _foto_gif(nombre="foto.gif"):
    """GIF real (Pillow puede generarlo). Debe ser rechazado por el formulario."""
    return _imagen_pillow("GIF", nombre=nombre, content_type="image/gif")


def _foto_grande():
    """JPEG real cuyo tamaño supera 5 MB rellenando los datos después del header."""
    buf = io.BytesIO()
    img = Image.new("RGB", (10, 10), color=(200, 100, 50))
    img.save(buf, format="JPEG")
    jpeg_bytes = buf.getvalue()
    # Rellenar hasta superar 5 MB añadiendo bytes al final del buffer.
    padding = b"\x00" * (5 * 1024 * 1024 + 1 - len(jpeg_bytes))
    return SimpleUploadedFile("grande.jpg", jpeg_bytes + padding, content_type="image/jpeg")


# ---------------------------------------------------------------------------
# Helpers globales
# ---------------------------------------------------------------------------

LISTA_URL     = "/platos/"
REGISTRAR_URL = "/platos/registrar/"

DATOS_EST = {
    "nombre": "Las Flores",
    "descripcion": "Cocina típica.",
    "direccion": "Jr. Cusco 123",
    "telefono": "066-123456",
    "correo_contacto": "flores@miku.pe",
}

DATOS_PLATO = {
    "nombre": "Caldo de gallina",
    "descripcion": "Caldo tradicional ayacuchano.",
    "precio": "12.50",
    "categoria": "PLATO_DE_FONDO",
}


def _crear_usuario(username, rol, email=None):
    return Usuario.objects.create_user(
        username=username,
        email=email or f"{username}@miku.pe",
        password="MikuTest123!",
        rol=rol,
    )


def _crear_establecimiento(propietario, estado=None, **kwargs):
    """Crea un Establecimiento asociado a propietario.

    El argumento `estado` se trata por separado para evitar duplicarlo con
    los datos de `kwargs` (que pueden incluirlo o no).
    """
    if estado is None:
        estado = Establecimiento.Estado.PENDIENTE
    datos = {**DATOS_EST, **kwargs}
    return Establecimiento.objects.create(
        propietario=propietario,
        estado=estado,
        **datos,
    )


def _crear_plato(establecimiento, **kwargs):
    datos = {**DATOS_PLATO, **kwargs}
    return Plato.objects.create(establecimiento=establecimiento, **datos)


# ---------------------------------------------------------------------------
# TC-P-01 a TC-P-08 — Registro de platos
# ---------------------------------------------------------------------------

class RegistroPlatoTest(TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.client = Client()
        self.restaurante = _crear_usuario("rest_r01", Usuario.Rol.RESTAURANTE)
        self.est = _crear_establecimiento(self.restaurante)
        self.client.login(username="rest_r01", password="MikuTest123!")

    # TC-P-01 ----------------------------------------------------------------
    def test_tcp01_registro_valido_con_foto(self):
        """TC-P-01: registro válido con foto JPEG → plato creado; redirige a /platos/."""
        with self.settings(MEDIA_ROOT=self.tmpdir):
            resp = self.client.post(
                REGISTRAR_URL, {**DATOS_PLATO, "fotografia": _foto_jpeg()},
            )
        self.assertRedirects(resp, LISTA_URL, fetch_redirect_response=False)
        plato = Plato.objects.get(establecimiento=self.est)
        self.assertTrue(bool(plato.fotografia))

    # TC-P-02 ----------------------------------------------------------------
    def test_tcp02_registro_valido_sin_foto(self):
        """TC-P-02: registro válido sin foto → plato creado sin fotografía."""
        resp = self.client.post(REGISTRAR_URL, DATOS_PLATO)
        self.assertRedirects(resp, LISTA_URL, fetch_redirect_response=False)
        plato = Plato.objects.get(establecimiento=self.est)
        self.assertFalse(bool(plato.fotografia))

    # TC-P-03 ----------------------------------------------------------------
    def test_tcp03_campos_vacios_no_crea(self):
        """TC-P-03: campos obligatorios vacíos → errores; plato no creado."""
        resp = self.client.post(REGISTRAR_URL, {})
        self.assertEqual(resp.status_code, 200)
        form = resp.context["form"]
        for campo in ("nombre", "descripcion", "precio", "categoria"):
            self.assertTrue(form.errors.get(campo), f"Falta error en '{campo}'")
        self.assertFalse(Plato.objects.filter(establecimiento=self.est).exists())

    # TC-P-04 ----------------------------------------------------------------
    def test_tcp04_precio_negativo_no_crea(self):
        """TC-P-04: precio negativo → error; plato no creado."""
        resp = self.client.post(REGISTRAR_URL, {**DATOS_PLATO, "precio": "-1.00"})
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.context["form"].errors.get("precio"))
        self.assertFalse(Plato.objects.filter(establecimiento=self.est).exists())

    # TC-P-05 ----------------------------------------------------------------
    def test_tcp05_precio_no_numerico_no_crea(self):
        """TC-P-05: precio no numérico → error; plato no creado."""
        resp = self.client.post(REGISTRAR_URL, {**DATOS_PLATO, "precio": "abc"})
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.context["form"].errors.get("precio"))
        self.assertFalse(Plato.objects.filter(establecimiento=self.est).exists())

    # TC-P-06 ----------------------------------------------------------------
    def test_tcp06_foto_formato_invalido_no_crea(self):
        """TC-P-06: fotografía GIF → error; plato no creado."""
        with self.settings(MEDIA_ROOT=self.tmpdir):
            resp = self.client.post(
                REGISTRAR_URL, {**DATOS_PLATO, "fotografia": _foto_gif()},
            )
        self.assertEqual(resp.status_code, 200)
        self.assertFormError(
            resp.context["form"], "fotografia", "Solo se permiten imágenes JPEG o PNG."
        )
        self.assertFalse(Plato.objects.filter(establecimiento=self.est).exists())

    # TC-P-07 ----------------------------------------------------------------
    def test_tcp07_foto_demasiado_grande_no_crea(self):
        """TC-P-07: foto > 5 MB → error; plato no creado."""
        with self.settings(MEDIA_ROOT=self.tmpdir):
            resp = self.client.post(
                REGISTRAR_URL, {**DATOS_PLATO, "fotografia": _foto_grande()},
            )
        self.assertEqual(resp.status_code, 200)
        self.assertFormError(
            resp.context["form"], "fotografia", "La fotografía no puede superar los 5 MB."
        )
        self.assertFalse(Plato.objects.filter(establecimiento=self.est).exists())

    # TC-P-08 ----------------------------------------------------------------
    def test_tcp08_sin_establecimiento_deniega_registro(self):
        """TC-P-08: RESTAURANTE sin establecimiento → denegado con mensaje."""
        sin_est = _crear_usuario("rest_r08", Usuario.Rol.RESTAURANTE, "r08@miku.pe")
        self.client.login(username="rest_r08", password="MikuTest123!")
        resp = self.client.get(REGISTRAR_URL)
        self.assertRedirects(
            resp, "/restaurantes/registro/", fetch_redirect_response=False
        )


# ---------------------------------------------------------------------------
# TC-P-09, TC-P-10 — Consulta de platos
# ---------------------------------------------------------------------------

class ConsultaPlatosTest(TestCase):

    def setUp(self):
        self.client = Client()
        self.restaurante = _crear_usuario("rest_c09", Usuario.Rol.RESTAURANTE)
        self.est = _crear_establecimiento(self.restaurante)
        self.client.login(username="rest_c09", password="MikuTest123!")

    # TC-P-09 ----------------------------------------------------------------
    def test_tcp09_lista_muestra_solo_platos_propios(self):
        """TC-P-09: lista devuelve solo platos del establecimiento del usuario."""
        plato = _crear_plato(self.est)
        otro = _crear_usuario("rest_c09b", Usuario.Rol.RESTAURANTE, "c09b@miku.pe")
        est2 = _crear_establecimiento(otro, nombre="Otro", correo_contacto="b@miku.pe")
        _crear_plato(est2, nombre="Plato ajeno")

        resp = self.client.get(LISTA_URL)
        self.assertEqual(resp.status_code, 200)
        platos = resp.context["platos"]
        self.assertIn(plato, platos)
        self.assertFalse(platos.filter(establecimiento=est2).exists())

    # TC-P-10 ----------------------------------------------------------------
    def test_tcp10_lista_vacia_sin_errores(self):
        """TC-P-10: sin platos → 200 con mensaje de lista vacía."""
        resp = self.client.get(LISTA_URL)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Añade el primero")


# ---------------------------------------------------------------------------
# TC-P-11 a TC-P-14 — Edición de platos
# ---------------------------------------------------------------------------

class EdicionPlatosTest(TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.client = Client()
        self.restaurante = _crear_usuario("rest_e11", Usuario.Rol.RESTAURANTE)
        self.est = _crear_establecimiento(self.restaurante)
        self.plato = _crear_plato(self.est)
        self.client.login(username="rest_e11", password="MikuTest123!")

    def _url_editar(self, pk=None):
        return f"/platos/{pk or self.plato.pk}/editar/"

    # TC-P-11 ----------------------------------------------------------------
    def test_tcp11_edicion_valida_actualiza_datos(self):
        """TC-P-11: edición válida → datos actualizados; redirige a /platos/."""
        resp = self.client.post(
            self._url_editar(),
            {**DATOS_PLATO, "nombre": "Nombre nuevo"},
        )
        self.assertRedirects(resp, LISTA_URL, fetch_redirect_response=False)
        self.plato.refresh_from_db()
        self.assertEqual(self.plato.nombre, "Nombre nuevo")

    # TC-P-12 ----------------------------------------------------------------
    def test_tcp12_edicion_campos_vacios_no_actualiza(self):
        """TC-P-12: campos obligatorios vacíos → errores; plato no actualizado."""
        nombre_original = self.plato.nombre
        resp = self.client.post(self._url_editar(), {})
        self.assertEqual(resp.status_code, 200)
        for campo in ("nombre", "descripcion", "precio", "categoria"):
            self.assertTrue(resp.context["form"].errors.get(campo))
        self.plato.refresh_from_db()
        self.assertEqual(self.plato.nombre, nombre_original)

    # TC-P-13 ----------------------------------------------------------------
    def test_tcp13_edicion_precio_negativo_no_actualiza(self):
        """TC-P-13: precio negativo en edición → error; plato no actualizado."""
        self.plato.refresh_from_db()
        precio_original = self.plato.precio          # Decimal desde la BD
        resp = self.client.post(
            self._url_editar(), {**DATOS_PLATO, "precio": "-5.00"}
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.context["form"].errors.get("precio"))
        self.plato.refresh_from_db()
        self.assertEqual(self.plato.precio, precio_original)   # Decimal == Decimal

    # TC-P-14 ----------------------------------------------------------------
    def test_tcp14_edicion_plato_ajeno_403(self):
        """TC-P-14: editar plato de otro restaurante → 403."""
        otro = _crear_usuario("rest_e14b", Usuario.Rol.RESTAURANTE, "e14b@miku.pe")
        est2 = _crear_establecimiento(otro, nombre="Otro", correo_contacto="e14b@miku.pe")
        plato_ajeno = _crear_plato(est2, nombre="Ajeno")
        resp = self.client.post(self._url_editar(plato_ajeno.pk), DATOS_PLATO)
        self.assertEqual(resp.status_code, 403)


# ---------------------------------------------------------------------------
# TC-P-15, TC-P-16 — Eliminación de platos
# ---------------------------------------------------------------------------

class EliminacionPlatosTest(TestCase):

    def setUp(self):
        self.client = Client()
        self.restaurante = _crear_usuario("rest_d15", Usuario.Rol.RESTAURANTE)
        self.est = _crear_establecimiento(self.restaurante)
        self.plato = _crear_plato(self.est)
        self.client.login(username="rest_d15", password="MikuTest123!")

    def _url_eliminar(self, pk=None):
        return f"/platos/{pk or self.plato.pk}/eliminar/"

    # TC-P-15 ----------------------------------------------------------------
    def test_tcp15_eliminar_plato_propio(self):
        """TC-P-15: eliminar plato propio → plato borrado; redirige a /platos/."""
        resp = self.client.post(self._url_eliminar())
        self.assertRedirects(resp, LISTA_URL, fetch_redirect_response=False)
        self.assertFalse(Plato.objects.filter(pk=self.plato.pk).exists())

    # TC-P-16 ----------------------------------------------------------------
    def test_tcp16_eliminar_plato_ajeno_403(self):
        """TC-P-16: eliminar plato ajeno → 403; plato intacto."""
        otro = _crear_usuario("rest_d16b", Usuario.Rol.RESTAURANTE, "d16b@miku.pe")
        est2 = _crear_establecimiento(otro, nombre="Otro2", correo_contacto="d16b@miku.pe")
        plato_ajeno = _crear_plato(est2, nombre="Plato ajeno 2")
        resp = self.client.post(self._url_eliminar(plato_ajeno.pk))
        self.assertEqual(resp.status_code, 403)
        self.assertTrue(Plato.objects.filter(pk=plato_ajeno.pk).exists())


# ---------------------------------------------------------------------------
# TC-P-17, TC-P-18 — Disponibilidad
# ---------------------------------------------------------------------------

class DisponibilidadTest(TestCase):

    def setUp(self):
        self.client = Client()
        self.restaurante = _crear_usuario("rest_t17", Usuario.Rol.RESTAURANTE)
        self.est = _crear_establecimiento(self.restaurante)
        self.plato = _crear_plato(self.est)
        self.client.login(username="rest_t17", password="MikuTest123!")

    def _url_toggle(self, pk=None):
        return f"/platos/{pk or self.plato.pk}/toggle/"

    # TC-P-17 ----------------------------------------------------------------
    def test_tcp17_toggle_disponibilidad_propio(self):
        """TC-P-17: toggle propio → campo invertido."""
        disponible_inicial = self.plato.disponible
        self.client.post(self._url_toggle())
        self.plato.refresh_from_db()
        self.assertEqual(self.plato.disponible, not disponible_inicial)

    # TC-P-18 ----------------------------------------------------------------
    def test_tcp18_toggle_plato_ajeno_403(self):
        """TC-P-18: toggle plato ajeno → 403."""
        otro = _crear_usuario("rest_t18b", Usuario.Rol.RESTAURANTE, "t18b@miku.pe")
        est2 = _crear_establecimiento(otro, nombre="Otro3", correo_contacto="t18b@miku.pe")
        plato_ajeno = _crear_plato(est2, nombre="Ajeno toggle")
        resp = self.client.post(self._url_toggle(plato_ajeno.pk))
        self.assertEqual(resp.status_code, 403)


# ---------------------------------------------------------------------------
# TC-P-19, TC-P-20 — Control de acceso por rol
# ---------------------------------------------------------------------------

class ControlAccesoTest(TestCase):

    def setUp(self):
        self.client = Client()
        self.restaurante = _crear_usuario("rest_ac", Usuario.Rol.RESTAURANTE)
        self.est = _crear_establecimiento(self.restaurante)
        self.plato = _crear_plato(self.est)
        self.cliente = _crear_usuario("cli_ac", Usuario.Rol.CLIENTE, "cli_ac@miku.pe")
        self.admin = _crear_usuario("adm_ac", Usuario.Rol.ADMIN, "adm_ac@miku.pe")

    # TC-P-19 ----------------------------------------------------------------
    def test_tcp19_cliente_no_accede_a_gestion(self):
        """TC-P-19: CLIENTE → 403 en todas las rutas de gestión."""
        self.client.login(username="cli_ac", password="MikuTest123!")
        pk = self.plato.pk
        for url in (
            LISTA_URL,
            REGISTRAR_URL,
            f"/platos/{pk}/editar/",
            f"/platos/{pk}/eliminar/",
        ):
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 403, f"Esperado 403 en {url}")

    # TC-P-20 ----------------------------------------------------------------
    def test_tcp20_anonimo_redirige_a_login(self):
        """TC-P-20: usuario no autenticado → redirige a /login/."""
        pk = self.plato.pk
        for url in (
            LISTA_URL,
            REGISTRAR_URL,
            f"/platos/{pk}/editar/",
            f"/platos/{pk}/eliminar/",
        ):
            resp = self.client.get(url)
            self.assertRedirects(
                resp,
                f"/login/?next={url}",
                fetch_redirect_response=False,
                msg_prefix=f"URL: {url}",
            )


# ---------------------------------------------------------------------------
# TC-P-21 — Filtro ORM visibilidad pública
# ---------------------------------------------------------------------------

class FiltroPublicoTest(TestCase):

    def setUp(self):
        self.r_aprobado  = _crear_usuario("rest_pub1", Usuario.Rol.RESTAURANTE)
        self.r_pendiente = _crear_usuario("rest_pub2", Usuario.Rol.RESTAURANTE, "pub2@miku.pe")
        self.r_rechazado = _crear_usuario("rest_pub3", Usuario.Rol.RESTAURANTE, "pub3@miku.pe")

        self.est_aprobado  = _crear_establecimiento(
            self.r_aprobado, estado=Establecimiento.Estado.APROBADO,
        )
        self.est_pendiente = _crear_establecimiento(
            self.r_pendiente, nombre="Pendiente", correo_contacto="pub2@miku.pe",
        )
        self.est_rechazado = _crear_establecimiento(
            self.r_rechazado,
            estado=Establecimiento.Estado.RECHAZADO,
            nombre="Rechazado", correo_contacto="pub3@miku.pe",
        )
        self.plato_ok      = _crear_plato(self.est_aprobado, nombre="Visible")
        self.plato_no_disp = _crear_plato(
            self.est_aprobado, nombre="No disponible", disponible=False
        )
        self.plato_pend = _crear_plato(self.est_pendiente, nombre="En pendiente")
        self.plato_rech = _crear_plato(self.est_rechazado, nombre="En rechazado")

    # TC-P-21 ----------------------------------------------------------------
    def test_tcp21_filtro_orm_solo_aprobados_disponibles(self):
        """TC-P-21: filtro ORM excluye platos no disponibles y de est. no APROBADOS."""
        publicos = Plato.objects.filter(
            disponible=True,
            establecimiento__estado=Establecimiento.Estado.APROBADO,
        )
        self.assertIn(self.plato_ok, publicos)
        self.assertNotIn(self.plato_no_disp, publicos)
        self.assertNotIn(self.plato_pend, publicos)
        self.assertNotIn(self.plato_rech, publicos)


# ---------------------------------------------------------------------------
# Property 1 — Propiedad del plato (aislamiento)
# ---------------------------------------------------------------------------

class Property1PropiedadTest(TestCase):

    def setUp(self):
        self.client = Client()
        self.r1 = _crear_usuario("prop1_r1", Usuario.Rol.RESTAURANTE)
        self.r2 = _crear_usuario("prop1_r2", Usuario.Rol.RESTAURANTE, "prop1r2@miku.pe")
        self.est1 = _crear_establecimiento(self.r1)
        self.est2 = _crear_establecimiento(
            self.r2, nombre="Dos", correo_contacto="prop1r2@miku.pe"
        )
        self.plato1 = _crear_plato(self.est1)
        self.plato2 = _crear_plato(self.est2, nombre="Plato R2")

    def test_lista_no_muestra_platos_ajenos(self):
        self.client.login(username="prop1_r1", password="MikuTest123!")
        resp = self.client.get(LISTA_URL)
        self.assertIn(self.plato1, resp.context["platos"])
        self.assertNotIn(self.plato2, resp.context["platos"])

    def test_editar_ajeno_403(self):
        self.client.login(username="prop1_r1", password="MikuTest123!")
        resp = self.client.post(f"/platos/{self.plato2.pk}/editar/", DATOS_PLATO)
        self.assertEqual(resp.status_code, 403)

    def test_eliminar_ajeno_403(self):
        self.client.login(username="prop1_r1", password="MikuTest123!")
        resp = self.client.post(f"/platos/{self.plato2.pk}/eliminar/")
        self.assertEqual(resp.status_code, 403)

    def test_toggle_ajeno_403(self):
        self.client.login(username="prop1_r1", password="MikuTest123!")
        resp = self.client.post(f"/platos/{self.plato2.pk}/toggle/")
        self.assertEqual(resp.status_code, 403)


# ---------------------------------------------------------------------------
# Property 2 — Precio no negativo
# ---------------------------------------------------------------------------

class Property2PrecioTest(TestCase):

    def setUp(self):
        self.client = Client()
        self.r = _crear_usuario("prop2_r", Usuario.Rol.RESTAURANTE)
        self.est = _crear_establecimiento(self.r)
        self.plato = _crear_plato(self.est)
        self.client.login(username="prop2_r", password="MikuTest123!")

    def test_precio_negativo_en_registro_rechazado(self):
        resp = self.client.post(REGISTRAR_URL, {**DATOS_PLATO, "precio": "-0.01"})
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.context["form"].errors.get("precio"))

    def test_precio_negativo_en_edicion_rechazado(self):
        resp = self.client.post(
            f"/platos/{self.plato.pk}/editar/", {**DATOS_PLATO, "precio": "-0.01"}
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.context["form"].errors.get("precio"))

    def test_precio_cero_aceptado(self):
        resp = self.client.post(REGISTRAR_URL, {**DATOS_PLATO, "precio": "0.00"})
        self.assertRedirects(resp, LISTA_URL, fetch_redirect_response=False)


# ---------------------------------------------------------------------------
# Property 3 — Fotografía válida (formato y tamaño)
# ---------------------------------------------------------------------------

class Property3FotografiaTest(TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.client = Client()
        self.r = _crear_usuario("prop3_r", Usuario.Rol.RESTAURANTE)
        self.est = _crear_establecimiento(self.r)
        self.plato = _crear_plato(self.est)
        self.client.login(username="prop3_r", password="MikuTest123!")

    def test_formato_invalido_rechazado(self):
        with self.settings(MEDIA_ROOT=self.tmpdir):
            resp = self.client.post(
                REGISTRAR_URL, {**DATOS_PLATO, "fotografia": _foto_gif()}
            )
        self.assertEqual(resp.status_code, 200)
        self.assertFormError(
            resp.context["form"], "fotografia", "Solo se permiten imágenes JPEG o PNG."
        )

    def test_tamano_excedido_rechazado(self):
        with self.settings(MEDIA_ROOT=self.tmpdir):
            resp = self.client.post(
                REGISTRAR_URL, {**DATOS_PLATO, "fotografia": _foto_grande()}
            )
        self.assertEqual(resp.status_code, 200)
        self.assertFormError(
            resp.context["form"], "fotografia", "La fotografía no puede superar los 5 MB."
        )

    def test_png_aceptado(self):
        with self.settings(MEDIA_ROOT=self.tmpdir):
            resp = self.client.post(
                REGISTRAR_URL, {**DATOS_PLATO, "fotografia": _foto_png()}
            )
        self.assertRedirects(resp, LISTA_URL, fetch_redirect_response=False)


# ---------------------------------------------------------------------------
# Property 4 — Control de acceso por rol
# ---------------------------------------------------------------------------

class Property4AccesoTest(TestCase):

    def setUp(self):
        self.client = Client()
        self.r = _crear_usuario("prop4_r", Usuario.Rol.RESTAURANTE)
        self.est = _crear_establecimiento(self.r)
        self.plato = _crear_plato(self.est)
        self.cliente = _crear_usuario("prop4_c", Usuario.Rol.CLIENTE, "p4c@miku.pe")

    def test_cliente_403_en_lista(self):
        self.client.login(username="prop4_c", password="MikuTest123!")
        self.assertEqual(self.client.get(LISTA_URL).status_code, 403)

    def test_anonimo_redirige_a_login(self):
        resp = self.client.get(LISTA_URL)
        self.assertRedirects(
            resp, "/login/?next=/platos/", fetch_redirect_response=False
        )


# ---------------------------------------------------------------------------
# Property 5 — Plato siempre tiene establecimiento
# ---------------------------------------------------------------------------

class Property5PlatoConEstablecimientoTest(TestCase):

    def setUp(self):
        self.client = Client()
        self.r = _crear_usuario("prop5_r", Usuario.Rol.RESTAURANTE)
        self.client.login(username="prop5_r", password="MikuTest123!")

    def test_sin_establecimiento_deniega_registro(self):
        resp = self.client.get(REGISTRAR_URL)
        self.assertRedirects(
            resp, "/restaurantes/registro/", fetch_redirect_response=False
        )
        self.assertFalse(Plato.objects.exists())


# ---------------------------------------------------------------------------
# Property 6 — Gestión independiente del estado del establecimiento
# ---------------------------------------------------------------------------

class Property6IndependenciaEstadoTest(TestCase):

    def setUp(self):
        self.client = Client()
        self.r = _crear_usuario("prop6_r", Usuario.Rol.RESTAURANTE)
        self.est = _crear_establecimiento(
            self.r, estado=Establecimiento.Estado.PENDIENTE
        )
        self.client.login(username="prop6_r", password="MikuTest123!")

    def test_registro_con_establecimiento_pendiente(self):
        resp = self.client.post(REGISTRAR_URL, DATOS_PLATO)
        self.assertRedirects(resp, LISTA_URL, fetch_redirect_response=False)
        self.assertTrue(Plato.objects.filter(establecimiento=self.est).exists())

    def test_consulta_con_establecimiento_pendiente(self):
        _crear_plato(self.est)
        resp = self.client.get(LISTA_URL)
        self.assertEqual(resp.status_code, 200)


# ---------------------------------------------------------------------------
# Property 7 — Visibilidad pública solo de platos disponibles en APROBADOS
# ---------------------------------------------------------------------------

class Property7VisibilidadTest(TestCase):

    def setUp(self):
        self.r = _crear_usuario("prop7_r", Usuario.Rol.RESTAURANTE)
        self.est = _crear_establecimiento(
            self.r, estado=Establecimiento.Estado.APROBADO
        )
        self.plato_disp = _crear_plato(self.est, nombre="Disponible")
        self.plato_no   = _crear_plato(self.est, nombre="No disp", disponible=False)

        self.r2 = _crear_usuario("prop7_r2", Usuario.Rol.RESTAURANTE, "p7r2@miku.pe")
        self.est_pend = _crear_establecimiento(
            self.r2, nombre="Pend", correo_contacto="p7r2@miku.pe"
        )
        self.plato_pend = _crear_plato(self.est_pend, nombre="Pend plato")

    def test_filtro_excluye_no_disponibles_y_no_aprobados(self):
        publicos = Plato.objects.filter(
            disponible=True,
            establecimiento__estado=Establecimiento.Estado.APROBADO,
        )
        self.assertIn(self.plato_disp, publicos)
        self.assertNotIn(self.plato_no, publicos)
        self.assertNotIn(self.plato_pend, publicos)


# ---------------------------------------------------------------------------
# Property 8 — Sin archivos huérfanos (captureOnCommitCallbacks)
# ---------------------------------------------------------------------------

class Property8ArchivosSinHuerfanosTest(TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.client = Client()
        self.r = _crear_usuario("prop8_r", Usuario.Rol.RESTAURANTE)
        self.est = _crear_establecimiento(self.r)
        self.client.login(username="prop8_r", password="MikuTest123!")

    def test_foto_anterior_borrada_al_editar(self):
        """Al editar con foto nueva, la foto anterior se elimina del disco."""
        with self.settings(MEDIA_ROOT=self.tmpdir):
            self.client.post(
                REGISTRAR_URL,
                {**DATOS_PLATO, "fotografia": _foto_jpeg("original.jpg")},
            )
            plato = Plato.objects.get(establecimiento=self.est)
            ruta_original = plato.fotografia.name
            self.assertTrue(plato.fotografia.storage.exists(ruta_original))

            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(
                    f"/platos/{plato.pk}/editar/",
                    {**DATOS_PLATO, "fotografia": _foto_jpeg("nueva.jpg")},
                )

            self.assertFalse(
                plato.fotografia.storage.exists(ruta_original),
                "La foto anterior debería haberse eliminado del disco.",
            )

    def test_foto_borrada_al_eliminar_plato(self):
        """Al eliminar un plato, su foto se elimina del disco."""
        with self.settings(MEDIA_ROOT=self.tmpdir):
            self.client.post(
                REGISTRAR_URL,
                {**DATOS_PLATO, "fotografia": _foto_jpeg("eliminar.jpg")},
            )
            plato = Plato.objects.get(establecimiento=self.est)
            ruta = plato.fotografia.name
            self.assertTrue(plato.fotografia.storage.exists(ruta))

            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(f"/platos/{plato.pk}/eliminar/")

            self.assertFalse(
                plato.fotografia.storage.exists(ruta),
                "La foto del plato eliminado debería haberse borrado del disco.",
            )

    def test_foto_no_borrada_si_otra_la_usa(self):
        """Una foto no se borra si otro plato la referencia (fotografía compartida)."""
        from django.core.files.storage import default_storage
        from django.core.files.base import ContentFile

        with self.settings(MEDIA_ROOT=self.tmpdir):
            buf = io.BytesIO()
            Image.new("RGB", (10, 10)).save(buf, format="JPEG")
            ruta = default_storage.save(
                "platos/compartida.jpg",
                ContentFile(buf.getvalue()),
            )
            plato_a = Plato.objects.create(
                establecimiento=self.est,
                nombre="Plato A",
                descripcion="Desc",
                precio="5.00",
                categoria=Plato.Categoria.ENTRADA,
                fotografia=ruta,
            )
            otro = _crear_usuario("prop8_otro", Usuario.Rol.RESTAURANTE, "p8otro@miku.pe")
            est2 = _crear_establecimiento(
                otro, nombre="OtroEst", correo_contacto="p8otro@miku.pe"
            )
            Plato.objects.create(
                establecimiento=est2,
                nombre="Plato B",
                descripcion="Desc",
                precio="5.00",
                categoria=Plato.Categoria.ENTRADA,
                fotografia=ruta,
            )

            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(f"/platos/{plato_a.pk}/eliminar/")

            self.assertTrue(
                default_storage.exists(ruta),
                "La foto compartida no debería haberse eliminado.",
            )

    def test_toggle_no_toca_foto(self):
        """Toggle de disponibilidad no elimina la fotografía."""
        with self.settings(MEDIA_ROOT=self.tmpdir):
            self.client.post(
                REGISTRAR_URL,
                {**DATOS_PLATO, "fotografia": _foto_jpeg("toggle.jpg")},
            )
            plato = Plato.objects.get(establecimiento=self.est)
            ruta = plato.fotografia.name

            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(f"/platos/{plato.pk}/toggle/")

            self.assertTrue(
                plato.fotografia.storage.exists(ruta),
                "Toggle no debe eliminar la fotografía.",
            )

    def test_metodo_get_en_toggle_devuelve_405(self):
        """GET a /toggle/ devuelve 405, no modifica disponibilidad ni foto."""
        plato = _crear_plato(self.est, nombre="Para toggle GET")
        disponible_original = plato.disponible
        resp = self.client.get(f"/platos/{plato.pk}/toggle/")
        self.assertEqual(resp.status_code, 405)
        plato.refresh_from_db()
        self.assertEqual(plato.disponible, disponible_original)
