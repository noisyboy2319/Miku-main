"""Pruebas de las correcciones de la matriz de fricción (Lab. 10): HU-01, HU-02 y HU-03.

Cada prueba indica el hallazgo de la matriz que verifica.
"""
from django.test import TestCase
from django.urls import reverse

from .models import Usuario


def _usuario(username, rol):
    return Usuario.objects.create_user(
        username=username, email=f"{username}@example.com",
        password="MikuTest123!", rol=rol,
    )


class RegistroFriccionTests(TestCase):
    """HU-01 — Registro de usuarios."""

    def test_rol_no_viene_preseleccionado_en_cliente(self):
        resp = self.client.get(reverse("usuarios:registro"))
        self.assertContains(resp, "Selecciona el tipo de cuenta")
        self.assertNotContains(resp, 'value="CLIENTE" selected')
        self.assertNotContains(resp, 'value="RESTAURANTE" selected')

    def test_se_explica_que_cambia_entre_cliente_y_restaurante(self):
        resp = self.client.get(reverse("usuarios:registro"))
        self.assertContains(resp, "busca restaurantes y platos")
        self.assertContains(resp, "registra tu local")

    def test_registro_sin_elegir_rol_se_rechaza(self):
        resp = self.client.post(reverse("usuarios:registro"), {
            "username": "sinrol", "email": "sinrol@example.com",
            "password": "ClaveSegura#2026", "password2": "ClaveSegura#2026", "rol": "",
        })
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "El rol es obligatorio.")
        self.assertFalse(Usuario.objects.filter(username="sinrol").exists())

    def test_requisitos_de_contrasena_visibles_antes_de_enviar(self):
        resp = self.client.get(reverse("usuarios:registro"))
        self.assertContains(resp, "Tu contraseña debe cumplir")
        self.assertContains(resp, "al menos 8 caracteres")

    def test_formulario_invalido_muestra_resumen_y_error_de_duplicado(self):
        _usuario("repetido", Usuario.Rol.CLIENTE)
        resp = self.client.post(reverse("usuarios:registro"), {
            "username": "repetido", "email": "repetido@example.com",
            "password": "ClaveSegura#2026", "password2": "ClaveSegura#2026",
            "rol": "CLIENTE",
        })
        self.assertContains(resp, "Revisa los campos marcados en rojo")
        self.assertContains(resp, "El nombre de usuario ya está en uso.")
        self.assertContains(resp, "El correo ya está registrado.")

    def test_registro_tiene_opcion_mostrar_contrasena(self):
        resp = self.client.get(reverse("usuarios:registro"))
        self.assertContains(resp, "Mostrar contraseña")

    def test_registro_valido_sigue_funcionando(self):
        resp = self.client.post(reverse("usuarios:registro"), {
            "username": "dueno", "email": "dueno@example.com",
            "password": "ClaveSegura#2026", "password2": "ClaveSegura#2026",
            "rol": "RESTAURANTE",
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(Usuario.objects.get(username="dueno").rol, Usuario.Rol.RESTAURANTE)

    def test_registro_publico_sigue_sin_permitir_admin(self):
        resp = self.client.post(reverse("usuarios:registro"), {
            "username": "intruso", "email": "intruso@example.com",
            "password": "ClaveSegura#2026", "password2": "ClaveSegura#2026", "rol": "ADMIN",
        })
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Usuario.objects.filter(username="intruso").exists())


class LoginFriccionTests(TestCase):
    """HU-02 — Inicio y cierre de sesión."""

    def test_login_aclara_que_se_usa_el_nombre_de_usuario(self):
        resp = self.client.get(reverse("usuarios:login"))
        self.assertContains(resp, "no tu correo")

    def test_login_tiene_opcion_mostrar_contrasena(self):
        resp = self.client.get(reverse("usuarios:login"))
        self.assertContains(resp, "Mostrar contraseña")

    def test_login_ofrece_recuperar_la_contrasena(self):
        # Antes solo avisaba que no existía; ahora lleva a la recuperación (R-F05).
        resp = self.client.get(reverse("usuarios:login"))
        self.assertContains(resp, "¿Olvidaste tu contraseña?")
        self.assertContains(resp, reverse("usuarios:recuperar"))

    def test_login_con_datos_incorrectos_muestra_mensaje_claro(self):
        _usuario("ana", Usuario.Rol.CLIENTE)
        resp = self.client.post(reverse("usuarios:login"), {"username": "ana", "password": "mala"})
        self.assertContains(resp, "Credenciales inválidas.")
        self.assertContains(resp, "Revisa que tu nombre de usuario")


class NavegacionPorRolTests(TestCase):
    """HU-03 — Acceso por roles."""

    def _ver_inicio(self, username, rol):
        _usuario(username, rol)
        self.client.login(username=username, password="MikuTest123!")
        return self.client.get("/")

    def test_restaurante_ve_mi_local_y_mis_platos_en_la_barra_superior(self):
        resp = self._ver_inicio("rest1", Usuario.Rol.RESTAURANTE)
        self.assertContains(resp, ">Mi local<")
        self.assertContains(resp, ">Mis platos<")
        self.assertNotContains(resp, ">Pendientes<")

    def test_admin_ve_panel_y_pendientes_en_la_barra_superior(self):
        resp = self._ver_inicio("adm1", Usuario.Rol.ADMIN)
        self.assertContains(resp, ">Panel ADMIN<")
        self.assertContains(resp, ">Pendientes<")
        self.assertNotContains(resp, ">Mis platos<")

    def test_cliente_no_ve_opciones_de_gestion(self):
        resp = self._ver_inicio("cli1", Usuario.Rol.CLIENTE)
        for texto in (">Mi local<", ">Mis platos<", ">Panel ADMIN<", ">Pendientes<"):
            self.assertNotContains(resp, texto)

    def test_acceso_no_autorizado_muestra_pantalla_explicativa(self):
        _usuario("cli2", Usuario.Rol.CLIENTE)
        self.client.login(username="cli2", password="MikuTest123!")
        resp = self.client.get(reverse("platos:lista"))
        self.assertEqual(resp.status_code, 403)
        self.assertContains(resp, "Acceso no permitido", status_code=403)
        self.assertContains(resp, "Cliente", status_code=403)

    def test_visitante_sin_sesion_va_al_login(self):
        resp = self.client.get(reverse("platos:lista"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login/", resp["Location"])
