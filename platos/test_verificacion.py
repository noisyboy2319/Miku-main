"""Pruebas de la verificación de platos: aprobación del ADMIN y vuelta a revisión al editar."""
import io
import shutil
import tempfile
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from restaurantes.models import Establecimiento
from usuarios.models import Usuario

from .models import Plato

MEDIA_TMP = tempfile.mkdtemp()
PW = "MikuTest123!"


def _usuario(username, rol):
    return Usuario.objects.create_user(username=username, email=f"{username}@example.com", password=PW, rol=rol)


def _local(username="dueno", estado=Establecimiento.Estado.APROBADO):
    user = _usuario(username, Usuario.Rol.RESTAURANTE)
    est = Establecimiento.objects.create(
        propietario=user, nombre=f"Local de {username}", descripcion="Descripción",
        direccion="Jr. Cusco 123", telefono="966 123 456",
        correo_contacto=f"{username}@local.example", estado=estado,
    )
    return user, est


def _plato(est, estado=Plato.Estado.APROBADO, **cambios):
    campos = dict(
        establecimiento=est, nombre="Cuy Chactado", descripcion="Cuy crocante con papas",
        precio=Decimal("38"), categoria=Plato.Categoria.PLATO_DE_FONDO, disponible=True, estado=estado,
    )
    campos.update(cambios)
    return Plato.objects.create(**campos)


def _datos(**cambios):
    datos = {"nombre": "Cuy Chactado", "descripcion": "Cuy crocante con papas",
             "precio": "38.00", "categoria": "PLATO_DE_FONDO", "disponible": "on"}
    datos.update(cambios)
    return datos


def _png(nombre="nueva.png"):
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), (10, 120, 60)).save(buf, format="PNG")
    return SimpleUploadedFile(nombre, buf.getvalue(), content_type="image/png")


def _visible_en_catalogo(cliente, plato):
    return plato.nombre in cliente.get(reverse("catalogo:platos")).content.decode()


class PlatoNuevoRequiereAprobacionTests(TestCase):
    def setUp(self):
        self.user, self.est = _local()
        self.client.login(username="dueno", password=PW)

    def test_plato_registrado_queda_en_revision_y_no_sale_en_el_catalogo(self):
        resp = self.client.post(
            reverse("platos:registrar"),
            {"nombre": "Mondongo Especial", "descripcion": "Sopa", "precio": "14.00", "categoria": "ENTRADA"},
            follow=True,
        )
        plato = Plato.objects.get(nombre="Mondongo Especial")
        self.assertEqual(plato.estado, Plato.Estado.PENDIENTE)
        self.assertTrue(plato.disponible)
        self.assertContains(resp, "Quedó en revisión")
        self.assertContains(resp, "En revisión")
        self.client.logout()
        self.assertFalse(_visible_en_catalogo(self.client, plato))
        self.assertEqual(self.client.get(reverse("catalogo:detalle_plato", args=[plato.pk])).status_code, 404)

    def test_el_formulario_avisa_de_la_verificacion(self):
        resp = self.client.get(reverse("platos:registrar"))
        self.assertContains(resp, "En revisión")
        plato = _plato(self.est)
        resp = self.client.get(reverse("platos:editar", args=[plato.pk]))
        self.assertContains(resp, "volverá a")
        self.assertContains(resp, "revisión")

    def test_la_lista_del_restaurante_muestra_el_estado_de_verificacion(self):
        _plato(self.est, nombre="Aprobado A", estado=Plato.Estado.APROBADO)
        _plato(self.est, nombre="Pendiente B", estado=Plato.Estado.PENDIENTE)
        rech = _plato(self.est, nombre="Rechazado C", estado=Plato.Estado.RECHAZADO, motivo_rechazo="La foto no corresponde.")
        resp = self.client.get(reverse("platos:lista"))
        self.assertContains(resp, "Aprobado")
        self.assertContains(resp, "En revisión")
        self.assertContains(resp, "Rechazado")
        self.assertContains(resp, "La foto no corresponde.")
        self.assertTrue(rech.motivo_rechazo)


class AdminVerificaPlatosTests(TestCase):
    def setUp(self):
        self.user, self.est = _local()
        _usuario("admin1", Usuario.Rol.ADMIN)
        self.plato = _plato(self.est, estado=Plato.Estado.PENDIENTE)

    def _admin(self):
        self.client.login(username="admin1", password=PW)

    def test_solo_el_admin_entra_a_la_revision(self):
        self.assertEqual(self.client.get(reverse("platos:revision")).status_code, 302)  # sin sesión
        self.client.login(username="dueno", password=PW)
        self.assertEqual(self.client.get(reverse("platos:revision")).status_code, 403)
        self.client.logout()
        _usuario("cli", Usuario.Rol.CLIENTE)
        self.client.login(username="cli", password=PW)
        self.assertEqual(self.client.get(reverse("platos:revision")).status_code, 403)

    def test_la_revision_muestra_por_defecto_los_pendientes_y_los_conteos(self):
        _plato(self.est, nombre="Ya aprobado", estado=Plato.Estado.APROBADO)
        self._admin()
        resp = self.client.get(reverse("platos:revision"))
        self.assertContains(resp, self.plato.nombre)
        self.assertNotContains(resp, "Ya aprobado")
        self.assertContains(resp, "Aprobar")
        self.assertContains(resp, 'name="motivo"')

    def test_filtro_por_estado_y_estado_invalido(self):
        _plato(self.est, nombre="Ya aprobado", estado=Plato.Estado.APROBADO)
        self._admin()
        self.assertContains(self.client.get(reverse("platos:revision") + "?estado=APROBADO"), "Ya aprobado")
        todos = self.client.get(reverse("platos:revision") + "?estado=LOQUESEA")
        self.assertContains(todos, "Ya aprobado")
        self.assertContains(todos, self.plato.nombre)

    def test_aprobar_publica_el_plato(self):
        self._admin()
        self.client.post(reverse("platos:aprobar", args=[self.plato.pk]))
        self.plato.refresh_from_db()
        self.assertEqual(self.plato.estado, Plato.Estado.APROBADO)
        self.client.logout()
        self.assertTrue(_visible_en_catalogo(self.client, self.plato))

    def test_no_se_puede_aprobar_dos_veces(self):
        self._admin()
        self.client.post(reverse("platos:aprobar", args=[self.plato.pk]))
        resp = self.client.post(reverse("platos:aprobar", args=[self.plato.pk]), follow=True)
        self.assertContains(resp, "Solo se pueden aprobar platos que están en revisión")

    def test_rechazar_sin_motivo_no_cambia_nada(self):
        self._admin()
        resp = self.client.post(reverse("platos:rechazar", args=[self.plato.pk]), follow=True)
        self.assertContains(resp, "escribe el motivo")
        self.plato.refresh_from_db()
        self.assertEqual(self.plato.estado, Plato.Estado.PENDIENTE)

    def test_rechazar_con_motivo_lo_oculta_y_el_dueno_lo_ve(self):
        self._admin()
        self.client.post(reverse("platos:rechazar", args=[self.plato.pk]), {"motivo": "La foto no corresponde al plato."})
        self.plato.refresh_from_db()
        self.assertEqual(self.plato.estado, Plato.Estado.RECHAZADO)
        self.assertEqual(self.plato.motivo_rechazo, "La foto no corresponde al plato.")
        self.client.logout()
        self.assertFalse(_visible_en_catalogo(self.client, self.plato))
        self.client.login(username="dueno", password=PW)
        self.assertContains(self.client.get(reverse("platos:lista")), "La foto no corresponde al plato.")

    def test_retirar_un_plato_aprobado_lo_saca_del_catalogo(self):
        aprobado = _plato(self.est, nombre="Plato Retirable", estado=Plato.Estado.APROBADO)
        self.assertTrue(_visible_en_catalogo(self.client, aprobado))
        self._admin()
        self.client.post(reverse("platos:devolver", args=[aprobado.pk]))
        aprobado.refresh_from_db()
        self.assertEqual(aprobado.estado, Plato.Estado.PENDIENTE)
        self.client.logout()
        self.assertFalse(_visible_en_catalogo(self.client, aprobado))

    def test_solo_se_retira_un_plato_aprobado(self):
        self._admin()
        resp = self.client.post(reverse("platos:devolver", args=[self.plato.pk]), follow=True)
        self.assertContains(resp, "Solo se puede devolver a revisión un plato APROBADO")

    def test_acciones_de_verificacion_solo_por_post_y_solo_admin(self):
        self._admin()
        for nombre in ("aprobar", "rechazar", "devolver"):
            self.assertEqual(self.client.get(reverse(f"platos:{nombre}", args=[self.plato.pk])).status_code, 405)
        self.client.logout()
        self.client.login(username="dueno", password=PW)
        resp = self.client.post(reverse("platos:aprobar", args=[self.plato.pk]))
        self.assertEqual(resp.status_code, 403)
        self.plato.refresh_from_db()
        self.assertEqual(self.plato.estado, Plato.Estado.PENDIENTE)

    def test_el_panel_muestra_cuantos_platos_estan_en_revision(self):
        self._admin()
        resp = self.client.get(reverse("restaurantes:panel_administracion"))
        self.assertContains(resp, "Platos en revisión")
        self.assertContains(resp, reverse("platos:revision"))

    def test_la_barra_del_admin_tiene_revisar_platos(self):
        self._admin()
        self.assertContains(self.client.get("/"), ">Revisar platos<")

    def test_plato_aprobado_de_un_local_no_aprobado_no_se_publica(self):
        user2, est2 = _local("otro", estado=Establecimiento.Estado.PENDIENTE)
        plato = _plato(est2, nombre="Plato de local pendiente")
        self.assertFalse(_visible_en_catalogo(self.client, plato))


@override_settings(MEDIA_ROOT=MEDIA_TMP)
class EditarPlatoVuelveARevisionTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TMP, ignore_errors=True)

    def setUp(self):
        self.user, self.est = _local()
        self.plato = _plato(self.est)
        self.client.login(username="dueno", password=PW)

    def _editar(self, **cambios):
        return self.client.post(reverse("platos:editar", args=[self.plato.pk]), _datos(**cambios), follow=True)

    def _estado(self):
        self.plato.refresh_from_db()
        return self.plato.estado

    def test_cambiar_el_nombre_lo_devuelve_a_revision_y_lo_oculta(self):
        resp = self._editar(nombre="Cuy Chactado Premium")
        self.assertEqual(self._estado(), Plato.Estado.PENDIENTE)
        self.assertContains(resp, "volvió a revisión")
        self.client.logout()
        self.assertFalse(_visible_en_catalogo(self.client, self.plato))

    def test_cambiar_la_descripcion_lo_devuelve_a_revision(self):
        self._editar(descripcion="Ahora con ají amarillo")
        self.assertEqual(self._estado(), Plato.Estado.PENDIENTE)

    def test_subir_una_foto_nueva_lo_devuelve_a_revision(self):
        self._editar(fotografia=_png())
        self.assertEqual(self._estado(), Plato.Estado.PENDIENTE)

    def test_quitar_la_foto_lo_devuelve_a_revision(self):
        self.plato.fotografia.save("antes.png", _png("antes.png"), save=True)
        self._editar(quitar_fotografia="on")
        self.assertEqual(self._estado(), Plato.Estado.PENDIENTE)

    def test_cambiar_solo_precio_o_categoria_no_pide_revision(self):
        resp = self._editar(precio="40.00", categoria="ENTRADA")
        self.assertEqual(self._estado(), Plato.Estado.APROBADO)
        self.assertNotContains(resp, "volvió a revisión")
        self.client.logout()
        self.assertTrue(_visible_en_catalogo(self.client, self.plato))

    def test_guardar_sin_cambios_conserva_la_aprobacion(self):
        self._editar()
        self.assertEqual(self._estado(), Plato.Estado.APROBADO)

    def test_marcar_agotado_no_cambia_la_verificacion(self):
        self.client.post(reverse("platos:toggle", args=[self.plato.pk]))
        self.plato.refresh_from_db()
        self.assertEqual(self.plato.estado, Plato.Estado.APROBADO)
        self.assertFalse(self.plato.disponible)

    def test_un_plato_rechazado_que_se_corrige_vuelve_a_revision_sin_el_motivo_viejo(self):
        self.plato.estado = Plato.Estado.RECHAZADO
        self.plato.motivo_rechazo = "La foto no corresponde."
        self.plato.save()
        self._editar(descripcion="Descripción corregida")
        self.plato.refresh_from_db()
        self.assertEqual(self.plato.estado, Plato.Estado.PENDIENTE)
        self.assertEqual(self.plato.motivo_rechazo, "")

    def test_un_plato_en_revision_que_se_edita_sigue_en_revision_sin_aviso_extra(self):
        self.plato.estado = Plato.Estado.PENDIENTE
        self.plato.save()
        resp = self._editar(nombre="Otro nombre")
        self.assertEqual(self._estado(), Plato.Estado.PENDIENTE)
        self.assertNotContains(resp, "volvió a revisión")

    def test_no_se_puede_editar_el_plato_de_otro_local(self):
        _otro, est2 = _local("otro")
        ajeno = _plato(est2, nombre="Ajeno")
        resp = self.client.post(reverse("platos:editar", args=[ajeno.pk]), _datos(nombre="Hackeado"))
        self.assertEqual(resp.status_code, 403)
        ajeno.refresh_from_db()
        self.assertEqual((ajeno.nombre, ajeno.estado), ("Ajeno", Plato.Estado.APROBADO))
