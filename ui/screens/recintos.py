import asyncio

import flet as ft

import validators
from models import MONTAJES, Recinto
from services import recintos_service
from services.api_client import ApiError
from ui.components import (
    ICONOS, Paginador, PantallaBase, aviso, campo_decimal, campo_entero, campo_texto, confirmar,
    dropdown, seguro, texto_errores, validar,
)


class FormularioRecinto:
    def __init__(self, app, recinto: Recinto | None = None):
        self.app, self.page, self.recinto = app, app.page, recinto

    async def abrir(self) -> bool:
        r = self.recinto
        cap = r.capacidades[0] if r and r.capacidades else {}
        self.nombre = campo_texto("Nombre", value=r.nombre if r else "", max_length=100)
        self.descripcion = campo_texto("Descripción", value=r.descripcion if r else "", max_length=255, multiline=True)
        self.hora = campo_decimal("Tarifa por hora", value=str(r.tarifa_hora) if r else "")
        self.dia = campo_decimal("Tarifa por día", value=str(r.tarifa_dia) if r else "")
        self.destacado = ft.Switch(label="Destacado", value=r.destacado if r else False)
        self.montaje = dropdown("Montaje", [(m, m.capitalize()) for m in MONTAJES], cap.get("montaje"))
        self.personas = campo_entero("Personas (opcional)", value=str(cap.get("personas", "")))
        self.error = ft.Text(color=ft.Colors.RED, visible=False)
        self.progreso = ft.ProgressRing(visible=False, width=20, height=20)
        self.boton = ft.FilledButton("Guardar", on_click=self._guardar)
        self.dialogo = ft.AlertDialog(
            modal=True, title=ft.Text("Editar recinto" if r else "Nuevo recinto"),
            content=ft.Container(width=360, content=ft.Column(
                [self.nombre, self.descripcion, self.hora, self.dia, self.destacado, self.montaje, self.personas, self.error],
                scroll=ft.ScrollMode.AUTO, spacing=12, tight=True)),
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
            validar(self.nombre, validators.texto(self.nombre.value, "El nombre", 3, 100)),
            validar(self.descripcion, validators.texto(self.descripcion.value, "La descripción", 5, 255)),
            validar(self.hora, validators.decimal_positivo(self.hora.value, "La tarifa por hora")),
            validar(self.dia, validators.decimal_positivo(self.dia.value, "La tarifa por día")),
            # Si hay personas debe haber montaje, y al revés
            validar(self.personas, validators.entero_positivo(self.personas.value, "Las personas")
                    if self.montaje.value else None),
        ]
        resultados.append(validar(self.montaje, "Elige el montaje." if self.personas.value and not self.montaje.value else None))
        return all(resultados)

    async def _guardar(self, e):
        self.error.visible = False
        if not self._validar():
            self.dialogo.update()
            return
        accion = "actualizar" if self.recinto else "crear"
        if not await confirmar(self.page, "Confirmar", f"¿Deseas {accion} este recinto?"):
            return
        datos = {
            "nombre": self.nombre.value.strip(), "descripcion": self.descripcion.value.strip(),
            "tarifa_hora": float(self.hora.value), "tarifa_dia": float(self.dia.value),
            "destacado": self.destacado.value,
            "capacidades": [{"montaje": self.montaje.value, "personas": int(self.personas.value)}]
            if self.montaje.value and self.personas.value else [],
        }
        self.boton.disabled, self.progreso.visible = True, True
        self.dialogo.update()
        try:
            if self.recinto:
                await recintos_service.actualizar(self.recinto.id, datos)
            else:
                await recintos_service.crear(datos)
        except ApiError as err:
            self.error.value, self.error.visible = texto_errores(err), True
            self.boton.disabled, self.progreso.visible = False, False
            self.dialogo.update()
            return
        self.page.pop_dialog()
        aviso(self.page, "Recinto guardado.")
        self.futuro.set_result(True)


class RecintosScreen(PantallaBase):
    def __init__(self, app):
        super().__init__(app)
        self.es_admin = app.usuario.es_admin
        self.buscar = campo_texto("Buscar recinto", expand=True, on_submit=self._buscar)
        self.lista = ft.Column(spacing=6)
        self.paginador = Paginador(self.cargar_pagina)

    async def cargar(self):
        cabecera = [ft.Row([self.buscar, ft.IconButton(ft.Icons.SEARCH, on_click=self._buscar)])]
        if self.es_admin:
            cabecera.insert(0, ft.Row([ft.FilledButton("Nuevo recinto", icon=ICONOS["agregar"], on_click=self._nuevo)]))
        self.mostrar(cabecera + [self.lista, self.paginador.control])
        await self.cargar_pagina(1)

    async def _buscar(self, e):
        await self.cargar_pagina(1)

    async def cargar_pagina(self, pagina: int):
        self.lista.controls = [ft.ProgressRing()]
        self.page.update()
        datos = await seguro(self.page, recintos_service.listar(pagina, 10, buscar=self.buscar.value))
        if datos is None:
            self.lista.controls = [ft.Text("No se pudieron cargar los recintos.")]
        else:
            self.lista.controls = [self._tarjeta(r) for r in datos.items] or [ft.Text("No hay recintos.")]
            self.paginador.actualizar(datos.actual, datos.ultima)
        self.page.update()

    def _tarjeta(self, r: Recinto) -> ft.Control:
        capacidades = " · ".join(f"{c['montaje']}: {c['personas']}" for c in r.capacidades) or "Sin capacidades"
        acciones = []
        if self.es_admin:
            acciones = [
                ft.IconButton(ICONOS["editar"], on_click=lambda e, x=r: self.page.run_task(self._editar, x)),
                ft.IconButton(ICONOS["eliminar"], on_click=lambda e, x=r: self.page.run_task(self._eliminar, x)),
            ]
        return ft.Card(content=ft.ListTile(
            leading=ft.Icon(ft.Icons.STAR if r.destacado else ICONOS["recintos"]),
            title=ft.Text(r.nombre),
            subtitle=ft.Text(f"{r.descripcion}\nHora: ${r.tarifa_hora:,.0f} · Día: ${r.tarifa_dia:,.0f}\n{capacidades}"),
            is_three_line=True,
            trailing=ft.Row(acciones, spacing=0, tight=True) if acciones else None,
        ))

    async def _nuevo(self, e):
        if await FormularioRecinto(self.app).abrir():
            await self.cargar_pagina(1)

    async def _editar(self, r: Recinto):
        if await FormularioRecinto(self.app, r).abrir():
            await self.cargar_pagina(self.paginador.pagina)

    async def _eliminar(self, r: Recinto):
        if not await confirmar(self.page, "Eliminar recinto", f"¿Eliminar «{r.nombre}»?"):
            return
        if await seguro(self.page, recintos_service.eliminar(r.id)) is not None:
            aviso(self.page, "Recinto eliminado.")
            await self.cargar_pagina(1)
