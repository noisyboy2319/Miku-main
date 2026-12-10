"""Pruebas de la verificación de locales: vuelta a revisión al editar y retiro por el ADMIN."""
import io
import shutil
import tempfile
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from platos.models import Plato
from usuarios.models import Usuario

from .models import Establecimiento

MEDIA_TMP = tempfile.mkdtemp()
PW = "MikuTest123!"


def _usuario(username, rol):
    return Usuario.objects.create_user(username=username, email=f"{username}@example.com", password=PW, rol=rol)


def _local(username="dueno", estado=Establecimiento.Estado.APROBADO):
    return Establecimiento.objects.create(
        propietario=_usuario(username, Usuario.Rol.RESTAURANTE), nombre="Sazón Ayacuchano",
        descripcion="Cocina tradicional de Ayacucho.", direccion="Jr. Cusco 123, Ayacucho",
        telefono="966 123 456", correo_contacto="sazon@local.example", estado=estado,
    )


def _datos(**cambios):
    datos = {"nombre": "Sazón Ayacuchano", "descripcion": "Cocina tradicional de Ayacucho.",
             "direccion": "Jr. Cusco 123, Ayacucho", "telefono": "966 123 456",
             "correo_contacto": "sazon@local.example"}
    datos.update(cambios)
    return datos


def _png(nombre="foto.png"):
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), (200, 80, 20)).save(buf, format="PNG")
    return SimpleUploadedFile(nombre, buf.getvalue(), content_type="image/png")


def _local_en_catalogo(cliente, nombre="Sazón Ayacuchano"):
    return nombre in cliente.get(reverse("catalogo:restaurantes")).content.decode()


@override_settings(MEDIA_ROOT=MEDIA_TMP)
class EditarLocalVuelveARevisionTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TMP, ignore_errors=True)

    def setUp(self):
        self.local = _local()
        self.plato = Plato.objects.create(
            establecimiento=self.local, nombre="Plato Publicado", descripcion="Rico",
            precio=Decimal("12"), categoria="ENTRADA", estado=Plato.Estado.APROBADO,
        )
        self.client.login(username="dueno", password=PW)

    def _editar(self, **cambios):
        return self.client.post(reverse("restaurantes:editar"), _datos(**cambios), follow=True)

    def _estado(self):
        self.local.refresh_from_db()
        return self.local.estado

    def test_cada_dato_verificable_devuelve_el_local_a_revision(self):
        cambios = {
            "nombre": {"nombre": "Sazón Nuevo"},
            "descripcion": {"descripcion": "Ahora también parrillas."},
            "direccion": {"direccion": "Av. Mariscal Cáceres 456"},
            "telefono": {"telefono": "977 654 321"},
            "correo": {"correo_contacto": "nuevo@local.example"},
        }
        for nombre, datos in cambios.items():
            with self.subTest(campo=nombre):
                self.local.refresh_from_db()
                self.local.estado = Establecimiento.Estado.APROBADO
                self.local.save()
                self._editar(**datos)
                self.assertEqual(self._estado(), Establecimiento.Estado.PENDIENTE)
                # restaura los datos para la siguiente comprobación
                Establecimiento.objects.filter(pk=self.local.pk).update(
                    nombre="Sazón Ayacuchano", descripcion="Cocina tradicional de Ayacucho.",
                    direccion="Jr. Cusco 123, Ayacucho", telefono="966 123 456",
                    correo_contacto="sazon@local.example",
                )

    def test_cambiar_la_foto_devuelve_el_local_a_revision(self):
        self._editar(fotografia=_png())
        self.assertEqual(self._estado(), Establecimiento.Estado.PENDIENTE)

    def test_al_volver_a_revision_se_oculta_el_local_y_sus_platos(self):
        self.assertTrue(_local_en_catalogo(self.client))
        resp = self._editar(descripcion="Ahora también parrillas.")
        self.assertContains(resp, "volvió a revisión")
        self.assertContains(resp, "pendiente de revisión")
        self.client.logout()
        self.assertFalse(_local_en_catalogo(self.client))
        self.assertEqual(self.client.get(reverse("catalogo:detalle_restaurante", args=[self.local.pk])).status_code, 404)
        self.assertNotIn("Plato Publicado", self.client.get(reverse("catalogo:platos")).content.decode())

    def test_guardar_sin_cambios_conserva_la_aprobacion(self):
        resp = self._editar()
        self.assertContains(resp, "han sido actualizados")
        self.assertEqual(self._estado(), Establecimiento.Estado.APROBADO)
        self.client.logout()
        self.assertTrue(_local_en_catalogo(self.client))

    def test_un_local_rechazado_que_corrige_vuelve_a_revision_sin_el_motivo_viejo(self):
        self.local.estado = Establecimiento.Estado.RECHAZADO
        self.local.motivo_rechazo = "Falta el número de la dirección."
        self.local.save()
        self._editar(direccion="Jr. Cusco 123, Ayacucho, frente a la plaza")
        self.local.refresh_from_db()
        self.assertEqual(self.local.estado, Establecimiento.Estado.PENDIENTE)
        self.assertEqual(self.local.motivo_rechazo, "")

    def test_un_local_pendiente_que_se_edita_sigue_pendiente(self):
        self.local.estado = Establecimiento.Estado.PENDIENTE
        self.local.save()
        resp = self._editar(nombre="Sazón Nuevo")
        self.assertEqual(self._estado(), Establecimiento.Estado.PENDIENTE)
        self.assertNotContains(resp, "volvió a revisión")

    def test_la_pantalla_de_edicion_avisa_de_la_nueva_revision(self):
        resp = self.client.get(reverse("restaurantes:editar"))
        self.assertContains(resp, "volverá a")
        self.assertContains(resp, "revisión")


class AdminRetiraLocalTests(TestCase):
    def setUp(self):
        self.local = _local()
        _usuario("admin1", Usuario.Rol.ADMIN)
        self.client.login(username="admin1", password=PW)

    def test_la_lista_ofrece_retirar_un_local_aprobado(self):
        resp = self.client.get(reverse("restaurantes:lista_establecimientos"))
        self.assertContains(resp, "Retirar y volver a revisar")

    def test_retirar_lo_deja_pendiente_y_lo_saca_del_catalogo(self):
        self.client.post(reverse("restaurantes:devolver", args=[self.local.pk]))
        self.local.refresh_from_db()
        self.assertEqual(self.local.estado, Establecimiento.Estado.PENDIENTE)
        self.client.logout()
        self.assertFalse(_local_en_catalogo(self.client))

    def test_solo_se_retira_un_local_aprobado(self):
        self.local.estado = Establecimiento.Estado.PENDIENTE
        self.local.save()
        resp = self.client.post(reverse("restaurantes:devolver", args=[self.local.pk]), follow=True)
        self.assertContains(resp, "Solo se puede devolver a revisión un establecimiento APROBADO")

    def test_get_no_cambia_nada_y_un_restaurante_no_puede(self):
        self.client.get(reverse("restaurantes:devolver", args=[self.local.pk]))
        self.local.refresh_from_db()
        self.assertEqual(self.local.estado, Establecimiento.Estado.APROBADO)
        self.client.logout()
        self.client.login(username="dueno", password=PW)
        resp = self.client.post(reverse("restaurantes:devolver", args=[self.local.pk]))
        self.assertEqual(resp.status_code, 403)

    def test_rechazar_desde_la_lista_de_restaurantes_pide_motivo_y_funciona(self):
        # Corrección: el botón de esta lista enviaba el rechazo sin motivo y siempre fallaba.
        self.local.estado = Establecimiento.Estado.PENDIENTE
        self.local.save()
        resp = self.client.get(reverse("restaurantes:lista_establecimientos") + "?estado=PENDIENTE")
        self.assertContains(resp, 'name="motivo"')
        self.assertContains(resp, "Confirmar rechazo")
        self.client.post(
            reverse("restaurantes:rechazar", args=[self.local.pk]),
            {"motivo": "Los datos de contacto no son reales."},
        )
        self.local.refresh_from_db()
        self.assertEqual(self.local.estado, Establecimiento.Estado.RECHAZADO)
        self.assertEqual(self.local.motivo_rechazo, "Los datos de contacto no son reales.")
