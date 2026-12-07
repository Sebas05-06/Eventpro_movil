import asyncio
from datetime import date, datetime

import flet as ft

from services.api_client import ApiError

# Paleta única de la app
COLOR_PRIMARIO = "#4F46E5"
COLOR_SECUNDARIO = "#0D9488"
COLOR_ALERTA = "#D97706"
COLOR_ERROR = "#DC2626"
PALETA_GRAFICOS = ["#4F46E5", "#0D9488", "#D97706", "#DC2626", "#7C3AED", "#0284C7"]

# Íconos consistentes por módulo
ICONOS = {
    "dashboard": ft.Icons.DASHBOARD,
    "eventos": ft.Icons.EVENT,
    "recintos": ft.Icons.APARTMENT,
    "historial": ft.Icons.HISTORY,
    "cotizaciones": ft.Icons.REQUEST_QUOTE,
    "ubicaciones": ft.Icons.PUBLIC,
    "editar": ft.Icons.EDIT,
    "eliminar": ft.Icons.DELETE,
    "agregar": ft.Icons.ADD,
    "salir": ft.Icons.LOGOUT,
}


def construir_temas() -> tuple[ft.Theme, ft.Theme]:
    claro = ft.Theme(color_scheme_seed=COLOR_PRIMARIO, use_material3=True)
    oscuro = ft.Theme(color_scheme_seed=COLOR_PRIMARIO, use_material3=True)
    return claro, oscuro


def cargando(mensaje: str = "Cargando...") -> ft.Control:
    return ft.Container(
        content=ft.Column([ft.ProgressRing(), ft.Text(mensaje)], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        alignment=ft.Alignment.CENTER,
        padding=40,
    )


def aviso(page: ft.Page, mensaje: str, error: bool = False) -> None:
    page.show_dialog(ft.SnackBar(
        content=ft.Text(mensaje, color=ft.Colors.WHITE),
        bgcolor=COLOR_ERROR if error else COLOR_SECUNDARIO,
    ))


def texto_errores(e: ApiError) -> str:
    """Une los errores 422 por campo en un solo texto legible."""
    if e.errores:
        return "\n".join(m for lista in e.errores.values() for m in lista)
    return e.mensaje


async def seguro(page: ft.Page, corrutina):
    """Ejecuta una llamada a la API; si falla muestra el mensaje y devuelve None."""
    try:
        return await corrutina
    except ApiError as e:
        aviso(page, texto_errores(e), error=True)
        return None


async def confirmar(page: ft.Page, titulo: str, mensaje: str) -> bool:
    futuro = asyncio.get_running_loop().create_future()

    def responder(valor: bool):
        def _(e):
            page.pop_dialog()
            if not futuro.done():
                futuro.set_result(valor)
        return _

    page.show_dialog(ft.AlertDialog(
        modal=True,
        title=ft.Text(titulo),
        content=ft.Text(mensaje),
        actions=[
            ft.TextButton("Cancelar", on_click=responder(False)),
            ft.FilledButton("Confirmar", on_click=responder(True)),
        ],
    ))
    return await futuro


def fecha_corta(iso: str) -> str:
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00")).strftime("%d/%m/%Y")
    except ValueError:
        return iso or ""


def campo_texto(etiqueta: str, **kw) -> ft.TextField:
    return ft.TextField(label=etiqueta, border_radius=10, **kw)


def campo_entero(etiqueta: str, **kw) -> ft.TextField:
    # El filtro impide escribir letras; el validador cubre el pegado
    return ft.TextField(
        label=etiqueta, border_radius=10, keyboard_type=ft.KeyboardType.NUMBER,
        input_filter=ft.NumbersOnlyInputFilter(), **kw,
    )


def campo_decimal(etiqueta: str, **kw) -> ft.TextField:
    return ft.TextField(
        label=etiqueta, border_radius=10, keyboard_type=ft.KeyboardType.NUMBER,
        input_filter=ft.InputFilter(regex_string=r"^[0-9]*\.?[0-9]*$", allow=True), **kw,
    )


def dropdown(etiqueta: str, opciones: list[tuple[str, str]], valor: str | None = None, **kw) -> ft.Dropdown:
    """opciones: lista de (clave, texto)."""
    return ft.Dropdown(
        label=etiqueta, value=valor, border_radius=10,
        options=[ft.DropdownOption(key=str(k), text=t) for k, t in opciones], **kw,
    )


def validar(campo, mensaje: str | None) -> bool:
    """Muestra el error debajo del campo; devuelve True si es válido."""
    if isinstance(campo, ft.Dropdown):
        campo.error_text = mensaje
    else:
        campo.error = mensaje
    return mensaje is None


class CampoFecha:
    """TextField de solo lectura que abre un DatePicker."""

    def __init__(self, page: ft.Page, etiqueta: str, valor: date | None = None):
        self.page = page
        self.valor = valor
        self.campo = ft.TextField(
            label=etiqueta, read_only=True, border_radius=10, expand=True,
            value=valor.strftime("%d/%m/%Y") if valor else "",
            suffix_icon=ft.Icons.CALENDAR_MONTH, on_click=self._abrir,
        )
        self.control = ft.Row([self.campo])

    def _abrir(self, e):
        selector = ft.DatePicker(
            first_date=datetime(2020, 1, 1), last_date=datetime(2035, 12, 31),
            value=datetime.combine(self.valor, datetime.min.time()) if self.valor else None,
            on_change=self._elegida,
        )
        self.page.show_dialog(selector)

    def _elegida(self, e):
        self.poner(e.control.value.date())

    def poner(self, valor: date | None):
        self.valor = valor
        self.campo.value = valor.strftime("%d/%m/%Y") if valor else ""
        self.campo.error = None
        self.campo.update()


def tarjeta_indicador(titulo: str, valor, icono, color: str = COLOR_PRIMARIO) -> ft.Control:
    return ft.Card(content=ft.Container(
        padding=14, width=160,
        content=ft.Column([
            ft.Icon(icono, color=color),
            ft.Text(str(valor), size=28, weight=ft.FontWeight.BOLD),
            ft.Text(titulo, size=12),
        ], spacing=4),
    ))


def etiqueta_estado(estado: str) -> ft.Control:
    colores = {
        "confirmado": COLOR_SECUNDARIO, "respondida": COLOR_SECUNDARIO, "finalizado": ft.Colors.BLUE_GREY,
        "planificado": COLOR_PRIMARIO, "pendiente": COLOR_ALERTA, "en_revision": COLOR_ALERTA,
        "cancelado": COLOR_ERROR,
    }
    return ft.Container(
        content=ft.Text(estado.replace("_", " "), size=12, color=ft.Colors.WHITE),
        bgcolor=colores.get(estado, ft.Colors.GREY), border_radius=12,
        padding=ft.Padding.symmetric(horizontal=10, vertical=3),
    )


def tarjeta_registro(titulo: str, detalle: str, estado: str, acciones: list[ft.Control]) -> ft.Control:
    """Tarjeta de lista: título con estado, detalle y botones de acción abajo."""
    return ft.Card(content=ft.Container(padding=12, content=ft.Column([
        ft.Row([ft.Text(titulo, weight=ft.FontWeight.BOLD, expand=True), etiqueta_estado(estado)]),
        ft.Text(detalle, size=12),
        ft.Row(acciones, alignment=ft.MainAxisAlignment.END, spacing=0),
    ], spacing=6)))


def aviso_visual(texto: str, color: str = COLOR_ALERTA, icono=ft.Icons.INFO) -> ft.Control:
    return ft.Container(
        content=ft.Row([ft.Icon(icono, color=color), ft.Text(texto, expand=True)]),
        border=ft.Border.all(1, color), border_radius=10, padding=10,
    )


class Paginador:
    """Botones anterior/siguiente con el texto 'Página x de y'."""

    def __init__(self, al_cambiar):
        self.al_cambiar = al_cambiar  # corrutina que recibe el número de página
        self.pagina = 1
        self.ultima = 1
        self.texto = ft.Text("Página 1 de 1")
        self.anterior = ft.IconButton(ft.Icons.CHEVRON_LEFT, on_click=self._ir(-1))
        self.siguiente = ft.IconButton(ft.Icons.CHEVRON_RIGHT, on_click=self._ir(1))
        self.control = ft.Row([self.anterior, self.texto, self.siguiente], alignment=ft.MainAxisAlignment.CENTER)

    def _ir(self, delta: int):
        async def _(e):
            nueva = self.pagina + delta
            if 1 <= nueva <= self.ultima:
                await self.al_cambiar(nueva)
        return _

    def actualizar(self, pagina: int, ultima: int):
        self.pagina, self.ultima = pagina, max(ultima, 1)
        self.texto.value = f"Página {self.pagina} de {self.ultima}"
        self.anterior.disabled = self.pagina <= 1
        self.siguiente.disabled = self.pagina >= self.ultima


class PantallaBase:
    """Cada pantalla tiene una vista (control) y una corrutina cargar()."""

    def __init__(self, app):
        self.app = app
        self.page = app.page
        self.cuerpo = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=12)
        self.vista = ft.Container(content=self.cuerpo, padding=12, expand=True)

    def mostrar(self, controles: list[ft.Control]):
        self.cuerpo.controls = controles
        self.page.update()

    def mostrar_carga(self):
        self.mostrar([cargando()])

    async def cargar(self):
        raise NotImplementedError


def a_fecha(iso: str) -> date | None:
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00")).date()
    except ValueError:
        return None
