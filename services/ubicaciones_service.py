from services.api_client import api


async def departamentos() -> list[dict]:
    datos = await api.request("GET", "/departamentos")
    return datos.get("data", datos if isinstance(datos, list) else [])


async def ciudades(departamento_id: int) -> list[dict]:
    datos = await api.request("GET", f"/departamentos/{departamento_id}/ciudades")
    return datos.get("data", datos if isinstance(datos, list) else [])
