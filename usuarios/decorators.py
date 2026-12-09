from functools import wraps

from django.http import HttpResponseForbidden
from django.shortcuts import redirect


def rol_requerido(*roles):
    """Decorador de vista que restringe el acceso según el campo `rol` del usuario.

    Uso:
        @rol_requerido("ADMIN")
        def mi_vista(request): ...

        @rol_requerido("ADMIN", "RESTAURANTE")
        def otra_vista(request): ...

    Comportamiento (design.md § Correctness Properties 4):
    - No autenticado       → redirige a /login/?next=<ruta>.
    - Rol insuficiente     → HTTP 403 (Forbidden).
    - Rol autorizado       → ejecuta la vista normalmente.

    La comprobación se basa exclusivamente en el campo `rol` del modelo Usuario,
    independientemente de `is_staff` o `is_superuser`.
    """
    def decorador(vista):
        @wraps(vista)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect(f"/login/?next={request.path}")
            if request.user.rol not in roles:
                return HttpResponseForbidden()
            return vista(request, *args, **kwargs)
        return wrapper
    return decorador
