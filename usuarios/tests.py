from django.test import TestCase, Client

from usuarios.models import Usuario


# ---------------------------------------------------------------------------
# T04 — Panel administrativo
# ---------------------------------------------------------------------------

class AdminAccesoTest(TestCase):
    """T04 — Control de acceso al panel admin vía is_staff (independiente de `rol`).

    Verifica la Correctness Property 6: el acceso al panel admin depende de
    is_staff/is_superuser, no del campo `rol`. Un usuario con is_staff=False no
    accede sin importar su rol (ni siquiera ADMIN); un superusuario sí accede.
    """

    def setUp(self):
        self.client = Client()

    def test_usuario_no_staff_no_accede_al_admin(self):
        """Un CLIENTE (is_staff=False) no recibe acceso a /admin/."""
        Usuario.objects.create_user(
            username="cliente1",
            email="cliente1@example.com",
            password="MikuTest123!",
            rol=Usuario.Rol.CLIENTE,
        )
        self.client.login(username="cliente1", password="MikuTest123!")
        resp = self.client.get("/admin/")
        self.assertNotEqual(resp.status_code, 200)

    def test_usuario_rol_admin_sin_staff_tampoco_accede(self):
        """Tener rol ADMIN sin is_staff no abre el panel admin (rol != acceso)."""
        Usuario.objects.create_user(
            username="admincuenta",
            email="admincuenta@example.com",
            password="MikuTest123!",
            rol=Usuario.Rol.ADMIN,
        )
        self.client.login(username="admincuenta", password="MikuTest123!")
        resp = self.client.get("/admin/")
        self.assertNotEqual(resp.status_code, 200)

    def test_superusuario_accede_al_admin(self):
        """Un superusuario (is_staff/is_superuser) sí accede a /admin/."""
        Usuario.objects.create_superuser(
            username="admin1",
            email="admin1@example.com",
            password="MikuTest123!",
        )
        self.client.login(username="admin1", password="MikuTest123!")
        resp = self.client.get("/admin/")
        self.assertEqual(resp.status_code, 200)


# ---------------------------------------------------------------------------
# T05 — Registro de usuarios  (TC-01 … TC-10)
# ---------------------------------------------------------------------------

REGISTRO_URL = "/registro/"

# Datos base válidos reutilizados en varios tests.
DATOS_VALIDOS_CLIENTE = {
    "username": "nuevocliente",
    "email": "nuevocliente@example.com",
    "password": "MikuTest123!",
    "password2": "MikuTest123!",
    "rol": "CLIENTE",
}

DATOS_VALIDOS_RESTAURANTE = {
    "username": "nuevorestaurante",
    "email": "nuevorestaurante@example.com",
    "password": "MikuTest123!",
    "password2": "MikuTest123!",
    "rol": "RESTAURANTE",
}


class RegistroTest(TestCase):
    """T05 — Pruebas del formulario y vista de registro (TC-01 … TC-10)."""

    def setUp(self):
        self.client = Client()

    # --- TC-01: registro válido con rol CLIENTE ----------------------------

    def test_tc01_registro_valido_cliente(self):
        """TC-01: registro válido con rol CLIENTE crea cuenta y redirige a /login/."""
        resp = self.client.post(REGISTRO_URL, DATOS_VALIDOS_CLIENTE)
        self.assertRedirects(
            resp, "/login/", fetch_redirect_response=False
        )
        self.assertTrue(
            Usuario.objects.filter(username="nuevocliente", rol=Usuario.Rol.CLIENTE).exists()
        )

    # --- TC-02: registro válido con rol RESTAURANTE ------------------------

    def test_tc02_registro_valido_restaurante(self):
        """TC-02: registro válido con rol RESTAURANTE crea cuenta y redirige a /login/."""
        resp = self.client.post(REGISTRO_URL, DATOS_VALIDOS_RESTAURANTE)
        self.assertRedirects(
            resp, "/login/", fetch_redirect_response=False
        )
        self.assertTrue(
            Usuario.objects.filter(
                username="nuevorestaurante", rol=Usuario.Rol.RESTAURANTE
            ).exists()
        )

    # --- TC-03: username duplicado -----------------------------------------

    def test_tc03_username_duplicado(self):
        """TC-03: username ya registrado devuelve error; no se crea nueva cuenta."""
        Usuario.objects.create_user(
            username="nuevocliente",
            email="otro@example.com",
            password="MikuTest123!",
        )
        resp = self.client.post(REGISTRO_URL, DATOS_VALIDOS_CLIENTE)
        self.assertEqual(resp.status_code, 200)
        self.assertFormError(resp.context["form"], "username", "El nombre de usuario ya está en uso.")
        self.assertEqual(Usuario.objects.filter(username="nuevocliente").count(), 1)

    # --- TC-04: correo duplicado -------------------------------------------

    def test_tc04_correo_duplicado(self):
        """TC-04: correo ya registrado devuelve error; no se crea nueva cuenta."""
        Usuario.objects.create_user(
            username="otrousuario",
            email="nuevocliente@example.com",
            password="MikuTest123!",
        )
        resp = self.client.post(REGISTRO_URL, DATOS_VALIDOS_CLIENTE)
        self.assertEqual(resp.status_code, 200)
        self.assertFormError(resp.context["form"], "email", "El correo ya está registrado.")
        self.assertEqual(
            Usuario.objects.filter(email="nuevocliente@example.com").count(), 1
        )

    # --- TC-05: correo con formato inválido --------------------------------

    def test_tc05_correo_invalido(self):
        """TC-05: correo con formato inválido devuelve error; no se crea cuenta."""
        datos = {**DATOS_VALIDOS_CLIENTE, "email": "no-es-un-correo"}
        resp = self.client.post(REGISTRO_URL, datos)
        self.assertEqual(resp.status_code, 200)
        self.assertFormError(resp.context["form"], "email", "Ingrese un correo válido.")
        self.assertFalse(Usuario.objects.filter(username="nuevocliente").exists())

    # --- TC-06: contraseñas que no coinciden -------------------------------

    def test_tc06_passwords_no_coinciden(self):
        """TC-06: contraseñas distintas devuelven error; no se crea cuenta."""
        datos = {**DATOS_VALIDOS_CLIENTE, "password2": "OtraClave999!"}
        resp = self.client.post(REGISTRO_URL, datos)
        self.assertEqual(resp.status_code, 200)
        self.assertFormError(resp.context["form"], "password2", "Las contraseñas no coinciden.")
        self.assertFalse(Usuario.objects.filter(username="nuevocliente").exists())

    # --- TC-07: contraseña menor a 8 caracteres ----------------------------

    def test_tc07_password_corta(self):
        """TC-07: contraseña < 8 caracteres devuelve error; no se crea cuenta."""
        datos = {**DATOS_VALIDOS_CLIENTE, "password": "Ab1!", "password2": "Ab1!"}
        resp = self.client.post(REGISTRO_URL, datos)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.context["form"].errors.get("password"))
        self.assertFalse(Usuario.objects.filter(username="nuevocliente").exists())

    # --- TC-08: contraseña demasiado común / completamente numérica --------

    def test_tc08_password_comun(self):
        """TC-08a: contraseña común ('password') devuelve error; no se crea cuenta."""
        datos = {**DATOS_VALIDOS_CLIENTE, "password": "password", "password2": "password"}
        resp = self.client.post(REGISTRO_URL, datos)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.context["form"].errors.get("password"))
        self.assertFalse(Usuario.objects.filter(username="nuevocliente").exists())

    def test_tc08_password_numerica(self):
        """TC-08b: contraseña completamente numérica devuelve error; no se crea cuenta."""
        datos = {**DATOS_VALIDOS_CLIENTE, "password": "12345678", "password2": "12345678"}
        resp = self.client.post(REGISTRO_URL, datos)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.context["form"].errors.get("password"))
        self.assertFalse(Usuario.objects.filter(username="nuevocliente").exists())

    # --- TC-09: intento de registro con rol ADMIN --------------------------

    def test_tc09_registro_rol_admin_rechazado(self):
        """TC-09: intentar registrarse con rol ADMIN es rechazado; no se crea cuenta."""
        datos = {**DATOS_VALIDOS_CLIENTE, "rol": "ADMIN"}
        resp = self.client.post(REGISTRO_URL, datos)
        self.assertEqual(resp.status_code, 200)
        self.assertFormError(resp.context["form"], "rol", "No es posible registrarse con ese rol.")
        self.assertFalse(Usuario.objects.filter(username="nuevocliente").exists())

    # --- TC-10: campos obligatorios vacíos ---------------------------------

    def test_tc10_campos_vacios(self):
        """TC-10: envío con todos los campos vacíos muestra errores; no se crea cuenta."""
        resp = self.client.post(REGISTRO_URL, {})
        self.assertEqual(resp.status_code, 200)
        form = resp.context["form"]
        for campo in ("username", "email", "password", "password2"):
            self.assertTrue(form.errors.get(campo), f"Se esperaba error en campo '{campo}'")
        self.assertEqual(Usuario.objects.count(), 0)


# ---------------------------------------------------------------------------
# T06 — Inicio de sesión  (TC-11, TC-12)
# ---------------------------------------------------------------------------

LOGIN_URL = "/login/"


class LoginTest(TestCase):
    """T06 — Pruebas de inicio de sesión (TC-11, TC-12)."""

    def setUp(self):
        self.client = Client()
        self.usuario = Usuario.objects.create_user(
            username="usuariologin",
            email="login@example.com",
            password="MikuTest123!",
            rol=Usuario.Rol.CLIENTE,
        )

    # --- TC-11: login con credenciales válidas -----------------------------

    def test_tc11_login_valido(self):
        """TC-11: credenciales válidas → sesión autenticada, redirige a /."""
        resp = self.client.post(
            LOGIN_URL,
            {"username": "usuariologin", "password": "MikuTest123!"},
        )
        # LoginView redirige a LOGIN_REDIRECT_URL ("/") tras autenticar.
        self.assertRedirects(resp, "/", fetch_redirect_response=False)
        # La sesión contiene el ID del usuario autenticado.
        self.assertIn("_auth_user_id", self.client.session)

    def test_login_admin_redirige_al_panel_de_miku(self):
        """El rol ADMIN entra al panel MIKU, no al Django Admin interno."""
        Usuario.objects.create_user(
            username="adminlogin",
            email="adminlogin@example.com",
            password="MikuTest123!",
            rol=Usuario.Rol.ADMIN,
        )
        resp = self.client.post(
            LOGIN_URL,
            {"username": "adminlogin", "password": "MikuTest123!"},
        )
        self.assertRedirects(
            resp, "/restaurantes/administracion/", fetch_redirect_response=False
        )

    # --- TC-12: login con credenciales inválidas ---------------------------

    def test_tc12_login_invalido(self):
        """TC-12: credenciales inválidas → no autentica, muestra error."""
        resp = self.client.post(
            LOGIN_URL,
            {"username": "usuariologin", "password": "ClaveIncorrecta!"},
        )
        self.assertEqual(resp.status_code, 200)
        # No se inicia sesión.
        self.assertNotIn("_auth_user_id", self.client.session)
        # El formulario muestra el error personalizado.
        self.assertContains(resp, "Credenciales inválidas.")


# ---------------------------------------------------------------------------
# T07 — Cierre de sesión  (TC-13 + pruebas de POST-only y usuario anónimo)
# ---------------------------------------------------------------------------

LOGOUT_URL = "/logout/"


class LogoutTest(TestCase):
    """T07 — Pruebas de cierre de sesión (TC-13 y restricciones de acceso)."""

    def setUp(self):
        self.client = Client()
        self.usuario = Usuario.objects.create_user(
            username="usuariologout",
            email="logout@example.com",
            password="MikuTest123!",
            rol=Usuario.Rol.CLIENTE,
        )

    # --- TC-13: logout de usuario autenticado ------------------------------

    def test_tc13_logout_cierra_sesion(self):
        """TC-13: POST autenticado → sesión cerrada, redirige a /login/."""
        self.client.login(username="usuariologout", password="MikuTest123!")
        self.assertIn("_auth_user_id", self.client.session)

        resp = self.client.post(LOGOUT_URL)

        self.assertRedirects(resp, "/login/", fetch_redirect_response=False)
        self.assertNotIn("_auth_user_id", self.client.session)

    # --- GET devuelve 405 --------------------------------------------------

    def test_logout_get_devuelve_405(self):
        """GET a /logout/ devuelve 405 (solo POST permitido, anti-CSRF)."""
        self.client.login(username="usuariologout", password="MikuTest123!")
        resp = self.client.get(LOGOUT_URL)
        self.assertEqual(resp.status_code, 405)

    # --- Usuario anónimo redirigido a login --------------------------------

    def test_logout_anonimo_redirige_a_login(self):
        """POST anónimo a /logout/ no cierra ninguna sesión: redirige a /login/."""
        resp = self.client.post(LOGOUT_URL)
        # login_required redirige al usuario no autenticado a /login/.
        self.assertRedirects(
            resp, "/login/?next=/logout/", fetch_redirect_response=False
        )
        self.assertNotIn("_auth_user_id", self.client.session)


# ---------------------------------------------------------------------------
# T08 — Protección de rutas por rol  (TC-14 … TC-17 + prueba positiva)
# ---------------------------------------------------------------------------

EJEMPLO_ADMIN_URL = "/ejemplo/admin/"
EJEMPLO_RESTAURANTE_URL = "/ejemplo/restaurante/"


class ProteccionRolTest(TestCase):
    """T08 — Pruebas del decorador rol_requerido (TC-14 … TC-17 + positiva)."""

    def setUp(self):
        self.client = Client()
        self.cliente = Usuario.objects.create_user(
            username="u_cliente",
            email="cliente@example.com",
            password="MikuTest123!",
            rol=Usuario.Rol.CLIENTE,
        )
        self.restaurante = Usuario.objects.create_user(
            username="u_restaurante",
            email="restaurante@example.com",
            password="MikuTest123!",
            rol=Usuario.Rol.RESTAURANTE,
        )
        # Rol ADMIN mediante campo `rol`, sin is_staff ni is_superuser.
        # Verifica que rol_requerido actúa sobre el campo del modelo, no sobre
        # los permisos de Django (Property 6 del diseño).
        self.admin_rol = Usuario.objects.create_user(
            username="u_admin_rol",
            email="adminrol@example.com",
            password="MikuTest123!",
            rol=Usuario.Rol.ADMIN,
        )

    # --- TC-14: sin autenticación → redirige a login ----------------------

    def test_tc14_sin_autenticacion_redirige_a_login(self):
        """TC-14: usuario no autenticado → redirige a /login/?next=<ruta>."""
        resp = self.client.get(EJEMPLO_ADMIN_URL)
        self.assertRedirects(
            resp,
            f"/login/?next={EJEMPLO_ADMIN_URL}",
            fetch_redirect_response=False,
        )

    # --- TC-15: CLIENTE a ruta de RESTAURANTE/ADMIN → 403 -----------------

    def test_tc15_cliente_a_ruta_admin_403(self):
        """TC-15a: CLIENTE accede a ruta de ADMIN → 403."""
        self.client.login(username="u_cliente", password="MikuTest123!")
        resp = self.client.get(EJEMPLO_ADMIN_URL)
        self.assertEqual(resp.status_code, 403)

    def test_tc15_cliente_a_ruta_restaurante_403(self):
        """TC-15b: CLIENTE accede a ruta de RESTAURANTE → 403."""
        self.client.login(username="u_cliente", password="MikuTest123!")
        resp = self.client.get(EJEMPLO_RESTAURANTE_URL)
        self.assertEqual(resp.status_code, 403)

    # --- TC-16: RESTAURANTE a ruta de ADMIN → 403 -------------------------

    def test_tc16_restaurante_a_ruta_admin_403(self):
        """TC-16: RESTAURANTE accede a ruta de ADMIN → 403."""
        self.client.login(username="u_restaurante", password="MikuTest123!")
        resp = self.client.get(EJEMPLO_ADMIN_URL)
        self.assertEqual(resp.status_code, 403)

    # --- TC-17: rol ADMIN a ruta restringida → 200 ------------------------

    def test_tc17_admin_rol_a_ruta_admin_200(self):
        """TC-17: usuario con rol=ADMIN accede a ruta de ADMIN → 200."""
        self.client.login(username="u_admin_rol", password="MikuTest123!")
        resp = self.client.get(EJEMPLO_ADMIN_URL)
        self.assertEqual(resp.status_code, 200)

    # --- Prueba positiva: RESTAURANTE a su propia ruta → 200 --------------

    def test_restaurante_a_ruta_restaurante_200(self):
        """Positiva: RESTAURANTE accede a /ejemplo/restaurante/ → 200."""
        self.client.login(username="u_restaurante", password="MikuTest123!")
        resp = self.client.get(EJEMPLO_RESTAURANTE_URL)
        self.assertEqual(resp.status_code, 200)
