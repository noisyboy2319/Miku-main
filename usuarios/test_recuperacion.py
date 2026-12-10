"""Pruebas de la recuperación de contraseña por correo."""
import re

from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Usuario

CLAVE_NUEVA = "NuevaClave#2027"


def _usuario(username="ana", rol=Usuario.Rol.CLIENTE, **extra):
    return Usuario.objects.create_user(
        username=username, email=f"{username}@example.com",
        password="ClaveVieja#2026", rol=rol, **extra,
    )


def _enlace_del_correo():
    cuerpo = mail.outbox[-1].body
    return re.search(r"https?://[^/\s]+(/[^\s]+)", cuerpo).group(1)


class SolicitudRecuperacionTests(TestCase):
    def test_la_pantalla_de_solicitud_se_muestra(self):
        resp = self.client.get(reverse("usuarios:recuperar"))
        self.assertContains(resp, "Recuperar mi cuenta")
        self.assertContains(resp, "vence en 1 hora")

    def test_correo_existente_envia_un_mensaje_con_enlace_y_usuario(self):
        _usuario("ana")
        resp = self.client.post(reverse("usuarios:recuperar"), {"email": "ana@example.com"})
        self.assertRedirects(resp, reverse("usuarios:recuperar_enviado"))
        self.assertEqual(len(mail.outbox), 1)
        mensaje = mail.outbox[0]
        self.assertEqual(mensaje.to, ["ana@example.com"])
        self.assertIn("MIKU", mensaje.subject)
        self.assertIn("/recuperar/", mensaje.body)
        self.assertIn("ana", mensaje.body)
        self.assertIn("1 hora", mensaje.body)

    def test_correo_desconocido_responde_igual_y_no_envia_nada(self):
        resp = self.client.post(reverse("usuarios:recuperar"), {"email": "nadie@example.com"})
        self.assertRedirects(resp, reverse("usuarios:recuperar_enviado"))
        self.assertEqual(len(mail.outbox), 0)

    def test_el_correo_no_distingue_mayusculas(self):
        _usuario("ana")
        self.client.post(reverse("usuarios:recuperar"), {"email": "ANA@Example.com"})
        self.assertEqual(len(mail.outbox), 1)

    def test_cuenta_inactiva_no_recibe_correo(self):
        _usuario("inactiva", is_active=False)
        self.client.post(reverse("usuarios:recuperar"), {"email": "inactiva@example.com"})
        self.assertEqual(len(mail.outbox), 0)

    def test_correo_con_formato_invalido_muestra_error(self):
        resp = self.client.post(reverse("usuarios:recuperar"), {"email": "no-es-correo"})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Revisa el correo ingresado")

    def test_pantalla_enviada_no_revela_si_el_correo_existe(self):
        resp = self.client.get(reverse("usuarios:recuperar_enviado"))
        self.assertContains(resp, "Si existe una cuenta con ese correo")

    def test_funciona_para_los_tres_roles(self):
        for rol in (Usuario.Rol.CLIENTE, Usuario.Rol.RESTAURANTE, Usuario.Rol.ADMIN):
            with self.subTest(rol=rol):
                mail.outbox.clear()
                _usuario(f"u_{rol.lower()}", rol)
                self.client.post(reverse("usuarios:recuperar"), {"email": f"u_{rol.lower()}@example.com"})
                self.assertEqual(len(mail.outbox), 1)

    def test_el_enlace_dura_una_hora(self):
        from django.conf import settings
        self.assertEqual(settings.PASSWORD_RESET_TIMEOUT, 3600)


class CambioDePasswordTests(TestCase):
    def setUp(self):
        self.usuario = _usuario("ana")
        self.client.post(reverse("usuarios:recuperar"), {"email": "ana@example.com"})
        self.enlace = _enlace_del_correo()

    def _cambiar(self, p1=CLAVE_NUEVA, p2=None):
        resp = self.client.get(self.enlace, follow=True)  # Django guarda el token en sesión y redirige
        url_formulario = resp.redirect_chain[-1][0] if resp.redirect_chain else self.enlace
        return self.client.post(url_formulario, {"new_password1": p1, "new_password2": p2 or p1})

    def test_el_enlace_muestra_el_formulario_con_requisitos(self):
        resp = self.client.get(self.enlace, follow=True)
        self.assertContains(resp, "Crea tu nueva contraseña")
        self.assertContains(resp, "al menos 8 caracteres")
        self.assertContains(resp, "Mostrar contraseña")

    def test_cambio_correcto_permite_entrar_con_la_nueva_y_no_con_la_vieja(self):
        resp = self._cambiar()
        self.assertRedirects(resp, reverse("usuarios:recuperar_completo"))
        self.assertTrue(self.client.login(username="ana", password=CLAVE_NUEVA))
        self.client.logout()
        self.assertFalse(self.client.login(username="ana", password="ClaveVieja#2026"))

    def test_contrasena_debil_se_rechaza_y_no_cambia(self):
        resp = self._cambiar("12345678")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "No se pudo cambiar la contraseña")
        self.assertTrue(self.client.login(username="ana", password="ClaveVieja#2026"))

    def test_contrasenas_distintas_se_rechazan(self):
        resp = self._cambiar(CLAVE_NUEVA, "OtraClave#2027")
        self.assertContains(resp, "No se pudo cambiar la contraseña")
        self.assertTrue(self.client.login(username="ana", password="ClaveVieja#2026"))

    def test_el_enlace_no_se_puede_usar_dos_veces(self):
        self._cambiar()
        self.client.logout()
        resp = self.client.get(self.enlace, follow=True)
        self.assertContains(resp, "Enlace no válido")

    def test_enlace_vencido_se_rechaza(self):
        with override_settings(PASSWORD_RESET_TIMEOUT=-1):
            resp = self.client.get(self.enlace, follow=True)
        self.assertContains(resp, "Enlace no válido")
        self.assertContains(resp, "Pedir un enlace nuevo")

    def test_enlace_con_token_falso_se_rechaza(self):
        falso = re.sub(r"/[^/]+/$", "/abc-123456789/", self.enlace)
        resp = self.client.get(falso, follow=True)
        self.assertContains(resp, "Enlace no válido")

    def test_pantalla_final_lleva_al_login(self):
        resp = self.client.get(reverse("usuarios:recuperar_completo"))
        self.assertContains(resp, "Contraseña actualizada")
        self.assertContains(resp, reverse("usuarios:login"))

    def test_cambiar_la_contrasena_no_cambia_el_rol(self):
        self._cambiar()
        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.rol, Usuario.Rol.CLIENTE)
