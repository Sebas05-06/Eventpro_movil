import flet as ft

from models import ESTADOS_EVENTO, TIPOS_EVENTO, Evento
from services import eventos_service
from ui.components import (
    ICONOS, CampoFecha, Paginador, PantallaBase, aviso, campo_texto, confirmar, dropdown,
    etiqueta_estado, fecha_corta, seguro, validar,
)
from ui.screens.eventos import FormularioEvento
import validators


class HistorialScreen(PantallaBase):
    def __init__(self, app):
        super().__init__(app)
        self.items: list[Evento] = []
        self.buscar = campo_texto("Título", expand=True)
        self.estado = dropdown("Estado", [("", "Todos")] + [(s, s.capitalize()) for s in ESTADOS_EVENTO], "")
        self.tipo = dropdown("Tipo", [("", "Todos")] + [(t, t.capitalize()) for t in TIPOS_EVENTO], "")
        self.desde = CampoFecha(self.page, "Desde")
        self.hasta = CampoFecha(self.page, "Hasta")
        self.por_pagina = dropdown("Filas", [("5", "5"), ("10", "10"), ("20", "20")], "10", width=110)
        self.por_pagina.on_select = self._filtrar
        self.paginador = Paginador(self.cargar_pagina)
        self.orden_col, self.orden_asc = None, True
        self.tabla = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Título"), on_sort=self._ordenar),
                ft.DataColumn(ft.Text("Tipo")),
                ft.DataColumn(ft.Text("Estado")),
                ft.DataColumn(ft.Text("Inicio"), on_sort=self._ordenar),
                ft.DataColumn(ft.Text("Asist."), numeric=True, on_sort=self._ordenar),
                ft.DataColumn(ft.Text("Acciones")),
            ],
            rows=[],
        )

    async def cargar(self):
        self.mostrar([
            ft.ExpansionTile(
                title=ft.Text("Filtros"), expanded=True,
                controls=[ft.Column([
                    self.buscar, self.estado, self.tipo, self.desde.control, self.hasta.control,
                    ft.Row([
                        ft.FilledButton("Filtrar", icon=ft.Icons.FILTER_ALT, on_click=self._filtrar),
                        ft.TextButton("Limpiar", on_click=self._limpiar),
                        self.por_pagina,
                    ]),
                ], spacing=10)],
            ),
            ft.Row([self.tabla], scroll=ft.ScrollMode.AUTO),
            self.paginador.control,
        ])
        await self.cargar_pagina(1)

    async def _filtrar(self, e):
        error = validators.rango_fechas(self.desde.valor, self.hasta.valor)
        if validar(self.hasta.campo, error) is False:
            self.page.update()
            return
        await self.cargar_pagina(1)

    async def _limpiar(self, e):
        self.buscar.value, self.estado.value, self.tipo.value = "", "", ""
        self.desde.poner(None)
        self.hasta.poner(None)
        await self.cargar_pagina(1)

    async def cargar_pagina(self, pagina: int):
        self.tabla.rows = []
        self.paginador.control.visible = False
        self.page.update()
        self.cuerpo.controls.insert(2, ft.ProgressRing())
        self.page.update()
        datos = await seguro(self.page, eventos_service.listar(
            pagina, int(self.por_pagina.value),
            buscar=self.buscar.value.strip(), estado=self.estado.value, tipo=self.tipo.value,
            desde=f"{self.desde.valor:%Y-%m-%d}" if self.desde.valor else None,
            hasta=f"{self.hasta.valor:%Y-%m-%d}" if self.hasta.valor else None,
        ))
        self.cuerpo.controls = [c for c in self.cuerpo.controls if not isinstance(c, ft.ProgressRing)]
        self.paginador.control.visible = True
        if datos is not None:
            self.items = datos.items
            self.paginador.actualizar(datos.actual, datos.ultima)
            self._pintar()
        self.page.update()

    def _ordenar(self, e):
        # Se ordena la página que se está viendo
        self.orden_col, self.orden_asc = e.column_index, e.ascending
        self.tabla.sort_column_index, self.tabla.sort_ascending = e.column_index, e.ascending
        self._pintar()
        self.page.update()

    def _pintar(self):
        claves = {0: lambda ev: ev.titulo.lower(), 3: lambda ev: ev.fecha_inicio, 4: lambda ev: ev.asistentes}
        items = list(self.items)
        if self.orden_col in claves:
            items.sort(key=claves[self.orden_col], reverse=not self.orden_asc)
        self.tabla.rows = [
            ft.DataRow(cells=[
                ft.DataCell(ft.Text(ev.titulo)),
                ft.DataCell(ft.Text(ev.tipo)),
                ft.DataCell(etiqueta_estado(ev.estado)),
                ft.DataCell(ft.Text(fecha_corta(ev.fecha_inicio))),
                ft.DataCell(ft.Text(str(ev.asistentes))),
                ft.DataCell(ft.Row([
                    ft.IconButton(ICONOS["editar"], on_click=lambda e, x=ev: self.page.run_task(self._editar, x)),
                    ft.IconButton(ICONOS["eliminar"], on_click=lambda e, x=ev: self.page.run_task(self._eliminar, x)),
                ], spacing=0)),
            ])
            for ev in items
        ]

    async def _editar(self, ev: Evento):
        if await FormularioEvento(self.app, ev).abrir():
            await self.cargar_pagina(self.paginador.pagina)

    async def _eliminar(self, ev: Evento):
        if not await confirmar(self.page, "Eliminar evento", f"¿Eliminar «{ev.titulo}»?"):
            return
        if await seguro(self.page, eventos_service.eliminar(ev.id)) is not None:
            aviso(self.page, "Evento eliminado.")
            await self.cargar_pagina(1)
