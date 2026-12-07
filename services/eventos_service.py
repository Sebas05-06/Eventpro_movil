from models import Evento, Pagina
from services.api_client import api


async def listar(pagina: int = 1, por_pagina: int = 10, **filtros) -> Pagina:
    params = {"page": pagina, "por_pagina": por_pagina, **filtros}
    return Pagina.desde_dict(await api.request("GET", "/eventos", params=params), Evento)


async def crear(datos: dict) -> Evento:
    return Evento.desde_dict((await api.request("POST", "/eventos", cuerpo=datos))["data"])


async def actualizar(evento_id: int, datos: dict) -> Evento:
    return Evento.desde_dict((await api.request("PUT", f"/eventos/{evento_id}", cuerpo=datos))["data"])


async def eliminar(evento_id: int) -> None:
    await api.request("DELETE", f"/eventos/{evento_id}")
