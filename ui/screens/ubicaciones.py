import flet as ft

from services import ubicaciones_service
from ui.components import ICONOS, PantallaBase, cargando, dropdown, seguro


def _nombre(d: dict) -> str:
    return d.get("name") or d.get("nombre") or ""


class UbicacionesScreen(PantallaBase):
    """Datos de la API pública API Colombia, servidos por /departamentos."""

    def __init__(self, app):
        super().__init__(app)
        self.departamento = dropdown("Departamento", [])
        self.departamento.on_select = self._elegir
        self.lista = ft.Column(spacing=0)

    async def cargar(self):
        self.mostrar_carga()
        departamentos = await seguro(self.page, ubicaciones_service.departamentos())
        if departamentos is None:
            self.mostrar([ft.Text("No se pudieron cargar los departamentos.")])
            return
        self.departamento.options = [
            ft.DropdownOption(key=str(d["id"]), text=_nombre(d)) for d in sorted(departamentos, key=_nombre)
        ]
        self.mostrar([
            ft.Text("Departamentos y ciudades de Colombia", size=18, weight=ft.FontWeight.BOLD),
            self.departamento, self.lista,
        ])

    async def _elegir(self, e):
        self.lista.controls = [cargando()]
        self.page.update()
        ciudades = await seguro(self.page, ubicaciones_service.ciudades(int(self.departamento.value)))
        nombres = sorted(_nombre(c) for c in (ciudades or []))
        self.lista.controls = [
            ft.ListTile(leading=ft.Icon(ICONOS["ubicaciones"]), title=ft.Text(n), dense=True) for n in nombres
        ] or [ft.Text("Sin ciudades para mostrar.")]
        self.page.update()
