from models import Pagina, Recinto
from services.api_client import api


async def listar(pagina: int = 1, por_pagina: int = 10, **filtros) -> Pagina:
    params = {"page": pagina, "por_pagina": por_pagina, **filtros}
    return Pagina.desde_dict(await api.request("GET", "/recintos", params=params), Recinto)


async def crear(datos: dict) -> Recinto:
    return Recinto.desde_dict((await api.request("POST", "/recintos", cuerpo=datos))["data"])


async def actualizar(recinto_id: int, datos: dict) -> Recinto:
    return Recinto.desde_dict((await api.request("PUT", f"/recintos/{recinto_id}", cuerpo=datos))["data"])


async def eliminar(recinto_id: int) -> None:
    await api.request("DELETE", f"/recintos/{recinto_id}")
