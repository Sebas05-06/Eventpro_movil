import flet as ft

import validators
from services.api_client import ApiError
from ui.components import COLOR_PRIMARIO, campo_texto, texto_errores, validar


class LoginScreen:
    def __init__(self, app):
        self.app = app
        self.email = campo_texto("Correo", keyboard_type=ft.KeyboardType.EMAIL)
        self.clave = campo_texto("Contraseña", password=True, can_reveal_password=True, on_submit=self._entrar)
        self.error = ft.Text(color=ft.Colors.RED, visible=False)
        self.progreso = ft.ProgressRing(visible=False, width=24, height=24)
        self.boton = ft.FilledButton("Iniciar sesión", icon=ft.Icons.LOGIN, on_click=self._entrar)
        self.vista = ft.Container(
            expand=True, alignment=ft.Alignment.CENTER, padding=24,
            content=ft.Column(
                [
                    ft.Icon(ft.Icons.EVENT_AVAILABLE, size=64, color=COLOR_PRIMARIO),
                    ft.Text("EventPro", size=30, weight=ft.FontWeight.BOLD),
                    ft.Text("Inicia sesión para continuar"),
                    self.email, self.clave, self.error,
                    ft.Row([self.boton, self.progreso], alignment=ft.MainAxisAlignment.CENTER),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=14, width=360, scroll=ft.ScrollMode.AUTO,
            ),
        )

    async def _entrar(self, e):
        ok_correo = validar(self.email, validators.correo(self.email.value))
        ok_clave = validar(self.clave, validators.requerido(self.clave.value, "La contraseña"))
        self.error.visible = False
        if not (ok_correo and ok_clave):
            self.vista.update()
            return
        self.boton.disabled, self.progreso.visible = True, True
        self.vista.update()
        try:
            await self.app.iniciar_sesion(self.email.value.strip(), self.clave.value)
        except ApiError as err:
            self.error.value, self.error.visible = texto_errores(err), True
            self.boton.disabled, self.progreso.visible = False, False
            self.vista.update()
