from services.api_client import api


async def obtener_resumen() -> dict:
    datos = await api.request("GET", "/resumen")
    return datos.get("data", {})
