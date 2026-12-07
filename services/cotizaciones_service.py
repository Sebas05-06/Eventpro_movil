from models import Cotizacion, Pagina
from services.api_client import api


async def listar(pagina: int = 1, por_pagina: int = 10, **filtros) -> Pagina:
    params = {"page": pagina, "por_pagina": por_pagina, **filtros}
    return Pagina.desde_dict(await api.request("GET", "/cotizaciones", params=params), Cotizacion)


async def crear(datos: dict) -> Cotizacion:
    return Cotizacion.desde_dict((await api.request("POST", "/cotizaciones", cuerpo=datos))["data"])


async def actualizar(cotizacion_id: int, datos: dict) -> Cotizacion:
    return Cotizacion.desde_dict((await api.request("PUT", f"/cotizaciones/{cotizacion_id}", cuerpo=datos))["data"])


async def eliminar(cotizacion_id: int) -> None:
    await api.request("DELETE", f"/cotizaciones/{cotizacion_id}")
