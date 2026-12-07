import asyncio

import flet as ft

import validators
from models import ESTADOS_COTIZACION, TIPOS_EVENTO, Cotizacion
from services import cotizaciones_service
from services.api_client import ApiError
from ui.components import (
    COLOR_ALERTA, ICONOS, Paginador, PantallaBase, aviso, aviso_visual, campo_texto, confirmar,
    dropdown, etiqueta_estado, fecha_corta, seguro, texto_errores, validar,
)


class FormularioCotizacion:
    def __init__(self, app, cotizacion: Cotizacion | None = None):
        self.app, self.page, self.cotizacion = app, app.page, cotizacion

    async def abrir(self) -> bool:
        c = self.cotizacion
        self.nombre = campo_texto("Nombre", value=c.nombre if c else self.app.usuario.nombre, max_length=100)
        self.email = campo_texto("Correo", value=c.email if c else self.app.usuario.email, keyboard_type=ft.KeyboardType.EMAIL)
        self.tipo = dropdown("Tipo de evento", [(t, t.capitalize()) for t in TIPOS_EVENTO], c.tipo_evento if c else "otro")
        self.mensaje = campo_texto("Mensaje", value=c.mensaje if c else "", multiline=True, min_lines=3, max_lines=5, max_length=2000)
        self.estado = dropdown("Estado", [(s, s.replace("_", " ").capitalize()) for s in ESTADOS_COTIZACION], c.estado if c else None)
        self.error = ft.Text(color=ft.Colors.RED, visible=False)
        self.progreso = ft.ProgressRing(visible=False, width=20, height=20)
        self.boton = ft.FilledButton("Guardar", on_click=self._guardar)
        campos = [self.nombre, self.email, self.tipo, self.mensaje]
        # Solo el administrador cambia el estado, y solo al editar
        if c and self.app.usuario.es_admin:
            campos.append(self.estado)
        self.dialogo = ft.AlertDialog(
            modal=True, title=ft.Text("Editar cotización" if c else "Nueva cotización"),
            content=ft.Container(width=360, content=ft.Column(campos + [self.error], scroll=ft.ScrollMode.AUTO, spacing=12, tight=True)),
            actions=[ft.TextButton("Cancelar", on_click=self._cancelar), self.progreso, self.boton],
        )
        self.futuro = asyncio.get_running_loop().create_future()
        self.page.show_dialog(self.dialogo)
        return await self.futuro

    def _cancelar(self, e):
        self.page.pop_dialog()
        self.futuro.set_result(False)

    def _validar(self) -> bool:
        return all([
            validar(self.nombre, validators.texto(self.nombre.value, "El nombre", 2, 100)),
            validar(self.email, validators.correo(self.email.value)),
            validar(self.mensaje, validators.texto(self.mensaje.value, "El mensaje", 10, 2000)),
        ])

    async def _guardar(self, e):
        self.error.visible = False
        if not self._validar():
            self.dialogo.update()
            return
        accion = "actualizar" if self.cotizacion else "enviar"
        if not await confirmar(self.page, "Confirmar", f"¿Deseas {accion} esta cotización?"):
            return
        datos = {
            "nombre": self.nombre.value.strip(), "email": self.email.value.strip(),
            "tipo_evento": self.tipo.value, "mensaje": self.mensaje.value.strip(),
        }
        if self.cotizacion and self.app.usuario.es_admin:
            datos["estado"] = self.estado.value
        self.boton.disabled, self.progreso.visible = True, True
        self.dialogo.update()
        try:
            if self.cotizacion:
                await cotizaciones_service.actualizar(self.cotizacion.id, datos)
            else:
                await cotizaciones_service.crear(datos)
        except ApiError as err:
            self.error.value, self.error.visible = texto_errores(err), True
            self.boton.disabled, self.progreso.visible = False
            self.dialogo.update()
            return
        self.page.pop_dialog()
        aviso(self.page, "Cotización guardada.")
        self.futuro.set_result(True)


class CotizacionesScreen(PantallaBase):
    def __init__(self, app):
        super().__init__(app)
        self.es_admin = app.usuario.es_admin
        self.estado = dropdown("Filtrar por estado", [("", "Todos")] + [(s, s.replace("_", " ").capitalize()) for s in ESTADOS_COTIZACION], "")
        self.estado.on_select = self._filtrar
        self.lista = ft.Column(spacing=6)
        self.paginador = Paginador(self.cargar_pagina)

    async def cargar(self):
        controles = [ft.FilledButton("Nueva cotización", icon=ICONOS["agregar"], on_click=self._nueva)]
        if not self.es_admin:
            # Regla de negocio: el cliente solo modifica las cotizaciones pendientes
            controles.append(aviso_visual("Solo puedes editar o eliminar cotizaciones en estado pendiente."))
        controles += [self.estado, self.lista, self.paginador.control]
        self.mostrar(controles)
        await self.cargar_pagina(1)

    async def _filtrar(self, e):
        await self.cargar_pagina(1)

    async def cargar_pagina(self, pagina: int):
        self.lista.controls = [ft.ProgressRing()]
        self.page.update()
        datos = await seguro(self.page, cotizaciones_service.listar(pagina, 10, estado=self.estado.value))
        if datos is None:
            self.lista.controls = [ft.Text("No se pudieron cargar las cotizaciones.")]
        else:
            self.lista.controls = [self._tarjeta(c) for c in datos.items] or [ft.Text("No hay cotizaciones.")]
            self.paginador.actualizar(datos.actual, datos.ultima)
        self.page.update()

    def _tarjeta(self, c: Cotizacion) -> ft.Control:
        editable = self.es_admin or c.estado == "pendiente"
        if editable:
            acciones = ft.Row([
                ft.IconButton(ICONOS["editar"], on_click=lambda e, x=c: self.page.run_task(self._editar, x)),
                ft.IconButton(ICONOS["eliminar"], on_click=lambda e, x=c: self.page.run_task(self._eliminar, x)),
            ], spacing=0, tight=True)
        else:
            acciones = ft.Icon(ft.Icons.LOCK, color=COLOR_ALERTA, tooltip="Ya no se puede modificar")
        return ft.Card(content=ft.ListTile(
            title=ft.Text(f"{(c.tipo_evento or 'sin tipo').capitalize()} · {c.nombre}"),
            subtitle=ft.Text(f"{fecha_corta(c.creada_en)}\n{c.mensaje}", max_lines=3),
            is_three_line=True,
            trailing=ft.Column([etiqueta_estado(c.estado), acciones], tight=True),
        ))

    async def _nueva(self, e):
        if await FormularioCotizacion(self.app).abrir():
            await self.cargar_pagina(1)

    async def _editar(self, c: Cotizacion):
        if await FormularioCotizacion(self.app, c).abrir():
            await self.cargar_pagina(self.paginador.pagina)

    async def _eliminar(self, c: Cotizacion):
        if not await confirmar(self.page, "Eliminar cotización", "¿Eliminar esta cotización?"):
            return
        if await seguro(self.page, cotizaciones_service.eliminar(c.id)) is not None:
            aviso(self.page, "Cotización eliminada.")
            await self.cargar_pagina(1)
