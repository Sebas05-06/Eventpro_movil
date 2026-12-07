from models import Usuario
from services.api_client import api


async def iniciar_sesion(email: str, password: str) -> tuple[str, Usuario]:
    datos = await api.login(email, password)
    return datos["token"], Usuario.desde_dict(datos["usuario"])


async def usuario_actual() -> Usuario:
    datos = await api.request("GET", "/me")
    return Usuario.desde_dict(datos.get("data", datos))


async def cerrar_sesion() -> None:
    await api.logout()
