import flet as ft

from models import Usuario
from services import auth_service
from services.api_client import ApiError, api
from ui.components import ICONOS, aviso, construir_temas, confirmar
from ui.screens.cotizaciones import CotizacionesScreen
from ui.screens.dashboard import DashboardScreen
from ui.screens.eventos import EventosScreen
from ui.screens.historial import HistorialScreen
from ui.screens.login import LoginScreen
from ui.screens.recintos import RecintosScreen
from ui.screens.ubicaciones import UbicacionesScreen

# Menú por rol: (clave, texto, clase de pantalla)
MENU_ADMIN = [
    ("dashboard", "Dashboard", DashboardScreen), ("eventos", "Eventos", EventosScreen),
    ("recintos", "Recintos", RecintosScreen), ("historial", "Historial", HistorialScreen),
    ("cotizaciones", "Cotizaciones", CotizacionesScreen), ("ubicaciones", "Ubicaciones", UbicacionesScreen),
]
MENU_CLIENTE = [
    ("dashboard", "Dashboard", DashboardScreen), ("recintos", "Recintos", RecintosScreen),
    ("cotizaciones", "Mis cotizaciones", CotizacionesScreen), ("ubicaciones", "Ubicaciones", UbicacionesScreen),
]


class App:
    def __init__(self, page: ft.Page):
        self.page = page
        self.usuario: Usuario | None = None
        self.menu: list = []
        self.prefs = ft.SharedPreferences()
        page.services.append(self.prefs)

    # --- sesión ---
    async def arrancar(self):
        claro, oscuro = construir_temas()
        self.page.theme, self.page.dark_theme = claro, oscuro
        self.page.theme_mode = ft.ThemeMode.DARK if await self.prefs.get("tema") == "oscuro" else ft.ThemeMode.LIGHT
        token = await self.prefs.get("token")
        if token:
            api.token = token
            try:
                self.usuario = await auth_service.usuario_actual()
                await self.entrar_a_la_app()
                return
            except ApiError:
                api.token = None
                await self.prefs.remove("token")
        self.mostrar_login()

    async def iniciar_sesion(self, email: str, password: str):
        token, usuario = await auth_service.iniciar_sesion(email, password)
        await self.prefs.set("token", token)  # el token queda guardado en el dispositivo
        self.usuario = usuario
        await self.entrar_a_la_app()

    async def cerrar_sesion(self, e=None):
        if not await confirmar(self.page, "Cerrar sesión", "¿Deseas cerrar la sesión?"):
            return
        try:
            await auth_service.cerrar_sesion()  # revoca el token en la API
        except ApiError:
            pass
        await self.prefs.remove("token")
        api.token = None
        self.usuario = None
        self.mostrar_login()

    # --- navegación ---
    def mostrar_login(self):
        self.page.appbar = None
        self.page.drawer = None
        self.page.clean()
        self.page.add(LoginScreen(self).vista)
        self.page.update()

    async def entrar_a_la_app(self):
        self.menu = MENU_ADMIN if self.usuario.es_admin else MENU_CLIENTE
        self.page.drawer = ft.NavigationDrawer(
            on_change=self._cambio_menu, selected_index=0,
            controls=[
                ft.Container(padding=16, content=ft.Column([
                    ft.Text(self.usuario.nombre, weight=ft.FontWeight.BOLD),
                    ft.Text(f"{self.usuario.email} · {self.usuario.rol}", size=12),
                ])),
                ft.Divider(),
            ] + [
                ft.NavigationDrawerDestination(label=texto, icon=ICONOS[clave]) for clave, texto, _ in self.menu
            ] + [ft.Divider(), ft.NavigationDrawerDestination(label="Cerrar sesión", icon=ICONOS["salir"])],
        )
        self.titulo = ft.Text("Dashboard")
        self.page.appbar = ft.AppBar(
            leading=ft.IconButton(ft.Icons.MENU, on_click=lambda e: self.page.show_drawer()),
            title=self.titulo,
            actions=[ft.IconButton(self._icono_tema(), on_click=self._cambiar_tema)],
        )
        await self.ir(0)

    def _icono_tema(self):
        return ft.Icons.LIGHT_MODE if self.page.theme_mode == ft.ThemeMode.DARK else ft.Icons.DARK_MODE

    async def _cambiar_tema(self, e):
        oscuro = self.page.theme_mode != ft.ThemeMode.DARK
        self.page.theme_mode = ft.ThemeMode.DARK if oscuro else ft.ThemeMode.LIGHT
        await self.prefs.set("tema", "oscuro" if oscuro else "claro")
        e.control.icon = self._icono_tema()
        self.page.update()

    async def _cambio_menu(self, e):
        indice = e.control.selected_index
        await self.page.close_drawer()
        if indice >= len(self.menu):
            await self.cerrar_sesion()
            return
        await self.ir(indice)

    async def ir(self, indice: int):
        _, texto, clase = self.menu[indice]
        self.titulo.value = texto
        pantalla = clase(self)
        self.page.clean()
        self.page.add(pantalla.vista)
        self.page.update()
        await pantalla.cargar()


async def main(page: ft.Page):
    page.title = "EventPro"
    page.padding = 0
    await App(page).arrancar()


if __name__ == "__main__":
    ft.run(main)
