"""Pruebas de las correcciones de la matriz de fricción (Lab. 10): HU-04, HU-05 y HU-06."""
from django.test import TestCase
from django.urls import reverse

from usuarios.models import Usuario

from .forms import RegistroEstablecimientoForm, normalizar_telefono
from .models import Establecimiento


def _usuario(username, rol):
    return Usuario.objects.create_user(
        username=username, email=f"{username}@example.com",
        password="MikuTest123!", rol=rol,
    )


def _datos(**cambios):
    datos = {
        "nombre": "Sazón Ayacuchano", "descripcion": "Cocina tradicional de Ayacucho.",
        "direccion": "Jr. Cusco 123, Ayacucho", "telefono": "966 123 456",
        "correo_contacto": "contacto@sazon.example",
    }
    datos.update(cambios)
    return datos


def _local(propietario, **cambios):
    campos = dict(
        propietario=propietario, nombre="Local ajeno", descripcion="Descripción de prueba",
        direccion="Av. Mariscal Cáceres 456", telefono="955 111 222",
        correo_contacto="ajeno@local.example", estado=Establecimiento.Estado.PENDIENTE,
    )
    campos.update(cambios)
    return Establecimiento.objects.create(**campos)


class ValidacionRegistroLocalTests(TestCase):
    """HU-04 — Registro de establecimiento: datos de contacto reales."""

    def setUp(self):
        self.dueno = _usuario("dueno", Usuario.Rol.RESTAURANTE)

    def _form(self, **cambios):
        return RegistroEstablecimientoForm(_datos(**cambios), usuario=self.dueno)

    def test_telefonos_inventados_se_rechazan(self):
        for falso in ("123456789", "999999999", "987654321", "000000000"):
            with self.subTest(telefono=falso):
                self.assertIn("telefono", self._form(telefono=falso).errors)

    def test_telefonos_con_formato_invalido_se_rechazan(self):
        for malo in ("12345", "abcdefghi", "866123456", "9661234567"):
            with self.subTest(telefono=malo):
                self.assertIn("telefono", self._form(telefono=malo).errors)

    def test_celular_valido_se_acepta_y_se_guarda_ordenado(self):
        for escrito in ("966123456", "966-123-456", "+51 966 123 456"):
            with self.subTest(telefono=escrito):
                form = self._form(telefono=escrito)
                self.assertTrue(form.is_valid(), form.errors)
                self.assertEqual(form.cleaned_data["telefono"], "966 123 456")

    def test_fijo_de_ayacucho_se_acepta(self):
        form = self._form(telefono="066-312345")
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["telefono"], "066 312345")

    def test_normalizar_telefono_quita_prefijo_y_separadores(self):
        self.assertEqual(normalizar_telefono("+51 (966) 123-456"), "966123456")

    def test_direccion_sin_numeracion_se_rechaza(self):
        form = self._form(direccion="Av. Mariscal Cáceres")
        self.assertIn("direccion", form.errors)
        self.assertIn("Falta el número", form.errors["direccion"][0])

    def test_direccion_con_numero_o_sn_se_acepta(self):
        for valida in ("Jr. Cusco 123", "Av. Mariscal Cáceres S/N", "Portal Constitución 7, Plaza"):
            with self.subTest(direccion=valida):
                self.assertNotIn("direccion", self._form(direccion=valida).errors)

    def test_direccion_demasiado_corta_se_rechaza(self):
        self.assertIn("direccion", self._form(direccion="Jr 1").errors)

    def test_correo_de_otro_local_se_rechaza(self):
        _local(_usuario("otro", Usuario.Rol.RESTAURANTE), correo_contacto="Mismo@Local.example")
        form = self._form(correo_contacto="mismo@local.example")
        self.assertIn("correo_contacto", form.errors)

    def test_telefono_de_otro_local_se_rechaza(self):
        _local(_usuario("otro", Usuario.Rol.RESTAURANTE), telefono="966 123 456")
        self.assertIn("telefono", self._form(telefono="966123456").errors)

    def test_pantalla_de_registro_muestra_ayudas_y_aviso_de_pendiente(self):
        self.client.login(username="dueno", password="MikuTest123!")
        resp = self.client.get(reverse("restaurantes:registro"))
        self.assertContains(resp, "Celular de 9 dígitos")
        self.assertContains(resp, "Si no tiene número, escribe S/N")
        self.assertContains(resp, "quedará en estado")
        self.assertContains(resp, "Pendiente")

    def test_registro_valido_queda_pendiente_y_se_explica(self):
        self.client.login(username="dueno", password="MikuTest123!")
        resp = self.client.post(reverse("restaurantes:registro"), _datos(), follow=True)
        local = Establecimiento.objects.get(propietario=self.dueno)
        self.assertEqual(local.estado, Establecimiento.Estado.PENDIENTE)
        self.assertEqual(local.telefono, "966 123 456")
        self.assertContains(resp, "pendiente de aprobación")
        self.assertContains(resp, "pendiente de revisión")
        self.assertContains(resp, "Todavía no aparece en el catálogo")

    def test_registro_con_telefono_falso_no_crea_el_local(self):
        self.client.login(username="dueno", password="MikuTest123!")
        resp = self.client.post(
            reverse("restaurantes:registro"), _datos(telefono="123456789")
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "parece inventado")
        self.assertFalse(Establecimiento.objects.filter(propietario=self.dueno).exists())


class EdicionLocalTests(TestCase):
    """HU-05 — Edición de establecimiento."""

    def setUp(self):
        self.dueno = _usuario("dueno", Usuario.Rol.RESTAURANTE)
        self.local = _local(
            self.dueno, nombre="Mi Local", telefono="966 123 456",
            correo_contacto="mio@local.example",
            estado=Establecimiento.Estado.APROBADO,
        )
        self.client.login(username="dueno", password="MikuTest123!")

    def _post(self, **cambios):
        datos = _datos(nombre="Mi Local", correo_contacto="mio@local.example")
        datos.update(cambios)
        return self.client.post(reverse("restaurantes:editar"), datos, follow=True)

    def test_la_pantalla_indica_el_formato_del_telefono(self):
        resp = self.client.get(reverse("restaurantes:editar"))
        self.assertContains(resp, "Celular de 9 dígitos")

    def test_guardar_cambios_muestra_aviso_de_nueva_revision(self):
        # Cambio de regla (verificación): editar datos del local lo devuelve a revisión.
        resp = self._post(telefono="977 654 321")
        self.assertContains(resp, "volvió a revisión")
        self.local.refresh_from_db()
        self.assertEqual(self.local.telefono, "977 654 321")
        self.assertEqual(self.local.estado, Establecimiento.Estado.PENDIENTE)

    def test_conservar_los_propios_datos_no_se_toma_como_duplicado(self):
        self.local.telefono, self.local.direccion = "966 123 456", "Jr. Cusco 123, Ayacucho"
        self.local.descripcion = "Cocina tradicional de Ayacucho."
        self.local.save()
        resp = self._post()
        self.assertContains(resp, "han sido actualizados")
        self.local.refresh_from_db()
        self.assertEqual(self.local.estado, Establecimiento.Estado.APROBADO)

    def test_telefono_invalido_al_editar_no_se_guarda(self):
        resp = self._post(telefono="123456789")
        self.assertContains(resp, "parece inventado")
        self.local.refresh_from_db()
        self.assertEqual(self.local.telefono, "966 123 456")


class RechazoConMotivoTests(TestCase):
    """HU-06 — Aprobación y rechazo de establecimientos."""

    def setUp(self):
        self.admin = _usuario("admin1", Usuario.Rol.ADMIN)
        self.dueno = _usuario("dueno", Usuario.Rol.RESTAURANTE)
        self.local = _local(self.dueno, nombre="Local en revisión")
        self.client.login(username="admin1", password="MikuTest123!")

    def _rechazar(self, motivo=None):
        datos = {} if motivo is None else {"motivo": motivo}
        return self.client.post(reverse("restaurantes:rechazar", args=[self.local.pk]), datos, follow=True)

    def test_la_cola_de_pendientes_tiene_botones_y_campo_de_motivo(self):
        resp = self.client.get(reverse("restaurantes:pendientes"))
        self.assertContains(resp, "Aprobar")
        self.assertContains(resp, "Confirmar rechazo")
        self.assertContains(resp, 'name="motivo"')

    def test_rechazar_sin_motivo_no_cambia_el_estado(self):
        resp = self._rechazar()
        self.assertContains(resp, "escribe el motivo")
        self.local.refresh_from_db()
        self.assertEqual(self.local.estado, Establecimiento.Estado.PENDIENTE)

    def test_rechazar_con_motivo_demasiado_corto_no_cambia_el_estado(self):
        self._rechazar("corto")
        self.local.refresh_from_db()
        self.assertEqual(self.local.estado, Establecimiento.Estado.PENDIENTE)

    def test_rechazar_con_motivo_guarda_estado_y_motivo(self):
        self._rechazar("Corrige la dirección: falta el número del local.")
        self.local.refresh_from_db()
        self.assertEqual(self.local.estado, Establecimiento.Estado.RECHAZADO)
        self.assertEqual(self.local.motivo_rechazo, "Corrige la dirección: falta el número del local.")

    def test_el_propietario_ve_el_motivo_del_rechazo(self):
        self._rechazar("El teléfono de contacto no responde.")
        self.client.logout()
        self.client.login(username="dueno", password="MikuTest123!")
        resp = self.client.get(reverse("restaurantes:mi_establecimiento"))
        self.assertContains(resp, "rechazado")
        self.assertContains(resp, "El teléfono de contacto no responde.")

    def test_el_admin_ve_el_motivo_en_la_lista_de_establecimientos(self):
        self._rechazar("Falta información de contacto válida.")
        resp = self.client.get(reverse("restaurantes:lista_establecimientos") + "?estado=RECHAZADO")
        self.assertContains(resp, "Falta información de contacto válida.")

    def test_aprobar_no_exige_motivo_y_el_dueno_lo_ve_publicado(self):
        self.client.post(reverse("restaurantes:aprobar", args=[self.local.pk]))
        self.local.refresh_from_db()
        self.assertEqual(self.local.estado, Establecimiento.Estado.APROBADO)
        self.client.logout()
        self.client.login(username="dueno", password="MikuTest123!")
        resp = self.client.get(reverse("restaurantes:mi_establecimiento"))
        self.assertContains(resp, "Ver mi perfil público")

    def test_un_restaurante_no_puede_rechazar(self):
        self.client.logout()
        self.client.login(username="dueno", password="MikuTest123!")
        resp = self.client.post(
            reverse("restaurantes:rechazar", args=[self.local.pk]), {"motivo": "Intento no permitido."}
        )
        self.assertEqual(resp.status_code, 403)
        self.local.refresh_from_db()
        self.assertEqual(self.local.estado, Establecimiento.Estado.PENDIENTE)
