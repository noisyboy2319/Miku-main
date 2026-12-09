# Tecnología

## Stack
- **Backend**: Python con Django (plantillas del lado del servidor).
- **Base de datos**: SQLite (local).
- **Interfaz**: HTML, CSS y Bootstrap.
- **Control de versiones**: Git.
- **Entorno**: ejecución local en Windows.

## Comandos (Django estándar)
| Tarea | Comando |
|-------|---------|
| Crear entorno virtual | `python -m venv venv` |
| Activar entorno (PowerShell) | `.\venv\Scripts\Activate.ps1` |
| Instalar dependencias | `pip install -r requirements.txt` |
| Crear migraciones | `python manage.py makemigrations` |
| Aplicar migraciones | `python manage.py migrate` |
| Crear superusuario | `python manage.py createsuperuser` |
| Ejecutar servidor de desarrollo | `python manage.py runserver` |
| Ejecutar pruebas | `python manage.py test` |

Estos son los comandos canónicos de Django. Usarlos una vez inicializado el
proyecto y confirmarlos frente a la estructura real.

## Notas para el asistente de IA
- Los comandos y rutas deben ser compatibles con PowerShell en Windows.
- Preferir el flujo estándar de Django antes que añadir dependencias externas.
- Antes de incorporar una librería nueva, confirmar que es necesaria para una
  funcionalidad especificada en R1.
