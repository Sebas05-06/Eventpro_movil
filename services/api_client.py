import httpx

from config import API_BASE_URL, DEVICE_NAME, TIMEOUT


class ApiError(Exception):
    """Error de la API o de conexión; los 422 traen el detalle por campo."""

    def __init__(self, mensaje: str, estado: int = 0, errores: dict | None = None):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.estado = estado
        self.errores = errores or {}


class ApiClient:
    """Único punto que habla HTTP: URL base, cabeceras y token."""

    def __init__(self):
        self.token: str | None = None
        self._http = httpx.AsyncClient(base_url=API_BASE_URL, timeout=TIMEOUT)

    def _cabeceras(self) -> dict:
        cabeceras = {"Accept": "application/json"}
        if self.token:
            cabeceras["Authorization"] = f"Bearer {self.token}"
        return cabeceras

    async def request(self, metodo: str, ruta: str, params: dict | None = None, cuerpo: dict | None = None) -> dict:
        # Se descartan los filtros vacíos para no enviar parámetros en blanco
        params = {k: v for k, v in (params or {}).items() if v not in (None, "")}
        try:
            r = await self._http.request(metodo, ruta, params=params, json=cuerpo, headers=self._cabeceras())
        except httpx.HTTPError:
            raise ApiError("No se pudo conectar con el servidor.")
        if r.status_code == 204:
            return {}
        try:
            datos = r.json()
        except ValueError:
            datos = {}
        if r.is_success:
            return datos
        raise ApiError(datos.get("message", "No se pudo completar la solicitud."), r.status_code, datos.get("errors"))

    async def login(self, email: str, password: str) -> dict:
        datos = await self.request("POST", "/login", cuerpo={"email": email, "password": password, "device_name": DEVICE_NAME})
        self.token = datos["token"]
        return datos

    async def logout(self) -> None:
        try:
            await self.request("POST", "/logout")
        finally:
            self.token = None


# Instancia compartida por todos los servicios
api = ApiClient()
