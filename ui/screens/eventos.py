import asyncio
from datetime import date

import flet as ft

import validators
from models import ESTADOS_EVENTO, TIPOS_EVENTO, Evento
from services import eventos_service, recintos_service
from services.api_client import ApiError
from ui.components import (
    ICONOS, CampoFecha, Paginador, PantallaBase, a_fecha, aviso, aviso_visual, campo_entero,
    campo_texto, confirmar, dropdown, etiqueta_estado, fecha_corta, seguro, texto_errores, validar,
)


class FormularioEvento:
    """Diálogo de creación/edición de eventos. abrir() devuelve True si se guardó."""

    def __init__(self, app, evento: Evento | None = None):
        self.app, self.page, self.evento = app, app.page, evento
        self.futuro = None

    async def abrir(self) -> bool:
        # El Dropdown de recintos se llena con los datos reales de la API
        pagina = await seguro(self.page, recintos_service.listar(1, 50))
        opciones = [("0", "Sin recinto")] + [(str(r.id), r.nombre) for r in (pagina.items if pagina else [])]
        ev = self.evento

        self.titulo = campo_texto("Título", value=ev.titulo if ev else "", max_length=150)
        self.tipo = dropdown("Tipo", [(t, t.capitalize()) for t in TIPOS_EVENTO], ev.tipo if ev else None)
        self.estado = dropdown("Estado", [(s, s.capitalize()) for s in ESTADOS_EVENTO], ev.estado if ev else "planificado")
        self.cliente = campo_entero("ID del cliente", value=str(ev.cliente_id) if ev and ev.cliente_id else "")
        self.asistentes = campo_entero("Asistentes", value=str(ev.asistentes) if ev else "")
        self.inicio = CampoFecha(self.page, "Fecha de inicio", a_fecha(ev.fecha_inicio) if ev else None)
        self.fin = CampoFecha(self.page, "Fecha de fin", a_fecha(ev.fecha_fin) if ev else None)
        self.recinto = dropdown("Recinto", opciones, str(ev.recintos[0]["id"]) if ev and ev.recintos else "0")
        self.error = ft.Text(color=ft.Colors.RED, visible=False)
        self.progreso = ft.ProgressRing(visible=False, width=20, height=20)
        self.boton = ft.FilledButton("Guardar", on_click=self._guardar)

        self.dialogo = ft.AlertDialog(
            modal=True,
            title=ft.Text("Editar evento" if ev else "Nuevo evento"),
            content=ft.Container(width=360, content=ft.Column([
                self.titulo, self.tipo, self.estado, self.cliente, self.asistentes,
                self.inicio.control, self.fin.control, self.recinto,
                aviso_visual("Un recinto no puede estar en dos eventos no cancelados con fechas que se crucen."),
                self.error,
            ], scroll=ft.ScrollMode.AUTO, spacing=12, tight=True)),
            actions=[ft.TextButton("Cancelar", on_click=self._cancelar), self.progreso, self.boton],
        )
        self.futuro = asyncio.get_running_loop().create_future()
        self.page.show_dialog(self.dialogo)
        return await self.futuro

    def _cancelar(self, e):
        self.page.pop_dialog()
        self.futuro.set_result(False)

    def _validar(self) -> bool:
        resultados = [
            validar(self.titulo, validators.texto(self.titulo.value, "El título", 3, 150)),
            validar(self.tipo, validators.requerido(self.tipo.value, "El tipo")),
            validar(self.estado, validators.requerido(self.estado.value, "El estado")),
            validar(self.cliente, validators.entero_positivo(self.cliente.value, "El cliente")),
            validar(self.asistentes, validators.entero_positivo(self.asistentes.value, "Los asistentes")),
            validar(self.inicio.campo, validators.fecha(self.inicio.valor, "La fecha de inicio")),
            validar(self.fin.campo, validators.fecha(self.fin.valor, "La fecha de fin")
                    or validators.rango_fechas(self.inicio.valor, self.fin.valor)),
        ]
        return all(resultados)

    async def _guardar(self, e):
        self.error.visible = False
        if not self._validar():
            self.dialogo.update()
            return
        accion = "actualizar" if self.evento else "crear"
        if not await confirmar(self.page, "Confirmar", f"¿Deseas {accion} este evento?"):
            return
        datos = {
            "titulo": self.titulo.value.strip(), "tipo": self.tipo.value, "estado": self.estado.value,
            "cliente_id": int(self.cliente.value), "asistentes": int(self.asistentes.value),
            "fecha_inicio": f"{self.inicio.valor:%Y-%m-%d} 08:00:00",
            "fecha_fin": f"{self.fin.valor:%Y-%m-%d} 18:00:00",
            "recintos": [] if self.recinto.value in (None, "0") else [int(self.recinto.value)],
        }
        self.boton.disabled, self.progreso.visible = True, True
        self.dialogo.update()
        try:
            if self.evento:
                await eventos_service.actualizar(self.evento.id, datos)
            else:
                await eventos_service.crear(datos)
        except ApiError as err:
            # Los 422 (por ejemplo cruce de fechas de un recinto) se muestran en el formulario
            self.error.value, self.error.visible = texto_errores(err), True
            self.boton.disabled, self.progreso.visible = False
            self.dialogo.update()
            return
        self.page.pop_dialog()
        aviso(self.page, "Evento guardado.")
        self.futuro.set_result(True)


class EventosScreen(PantallaBase):
    def __init__(self, app):
        super().__init__(app)
        self.buscar = campo_texto("Buscar por título", expand=True, on_submit=self._buscar)
        self.lista = ft.Column(spacing=6)
        self.paginador = Paginador(self.cargar_pagina)

    async def cargar(self):
        self.mostrar([
            ft.Row([ft.FilledButton("Nuevo evento", icon=ICONOS["agregar"], on_click=self._nuevo)]),
            ft.Row([self.buscar, ft.IconButton(ft.Icons.SEARCH, on_click=self._buscar)]),
            self.lista, self.paginador.control,
        ])
        await self.cargar_pagina(1)

    async def _buscar(self, e):
        await self.cargar_pagina(1)

    async def cargar_pagina(self, pagina: int):
        self.lista.controls = [ft.ProgressRing()]
        self.page.update()
        datos = await seguro(self.page, eventos_service.listar(pagina, 10, buscar=self.buscar.value))
        if datos is None:
            self.lista.controls = [ft.Text("No se pudieron cargar los eventos.")]
        else:
            self.lista.controls = [self._tarjeta(ev) for ev in datos.items] or [ft.Text("No hay eventos.")]
            self.paginador.actualizar(datos.actual, datos.ultima)
        self.page.update()

    def _tarjeta(self, ev: Evento) -> ft.Control:
        recintos = ", ".join(r["nombre"] for r in ev.recintos) or "Sin recinto"
        return ft.Card(content=ft.ListTile(
            title=ft.Text(ev.titulo),
            subtitle=ft.Text(f"{fecha_corta(ev.fecha_inicio)} - {fecha_corta(ev.fecha_fin)} · {ev.asistentes} asistentes\n{recintos}"),
            is_three_line=True,
            trailing=ft.Column([
                etiqueta_estado(ev.estado),
                ft.Row([
                    ft.IconButton(ICONOS["editar"], on_click=lambda e, x=ev: self.page.run_task(self._editar, x)),
                    ft.IconButton(ICONOS["eliminar"], on_click=lambda e, x=ev: self.page.run_task(self._eliminar, x)),
                ], spacing=0, tight=True),
            ], tight=True),
        ))

    async def _nuevo(self, e):
        if await FormularioEvento(self.app).abrir():
            await self.cargar_pagina(1)

    async def _editar(self, ev: Evento):
        if await FormularioEvento(self.app, ev).abrir():
            await self.cargar_pagina(self.paginador.pagina)

    async def _eliminar(self, ev: Evento):
        if not await confirmar(self.page, "Eliminar evento", f"¿Eliminar «{ev.titulo}»? Esta acción no se puede deshacer."):
            return
        if await seguro(self.page, eventos_service.eliminar(ev.id)) is not None:
            aviso(self.page, "Evento eliminado.")
            await self.cargar_pagina(1)
