from collections import Counter

import flet as ft
import flet_charts as fch

from services import cotizaciones_service, eventos_service, resumen_service
from ui.components import (
    COLOR_PRIMARIO, COLOR_SECUNDARIO, ICONOS, PALETA_GRAFICOS, PantallaBase,
    a_fecha, etiqueta_estado, fecha_corta, seguro, tarjeta_indicador,
)


def _por_mes(fechas: list) -> list[tuple[str, int]]:
    """Cuenta registros por mes (AAAA-MM), en orden cronológico."""
    meses = Counter(f.strftime("%Y-%m") for f in fechas if f)
    return sorted(meses.items())


def _ejes(etiquetas: list[str]) -> fch.ChartAxis:
    return fch.ChartAxis(labels=[
        fch.ChartAxisLabel(value=i, label=ft.Text(t[2:], size=10)) for i, t in enumerate(etiquetas)
    ])


def grafico_barras(datos: list[tuple[str, int]]) -> ft.Control:
    maximo = max((v for _, v in datos), default=1)
    return fch.BarChart(
        groups=[
            fch.BarChartGroup(x=i, rods=[fch.BarChartRod(from_y=0, to_y=v, width=18, color=COLOR_PRIMARIO, tooltip=str(v))])
            for i, (_, v) in enumerate(datos)
        ],
        bottom_axis=_ejes([m for m, _ in datos]),
        left_axis=fch.ChartAxis(label_size=30),
        min_y=0, max_y=maximo + 1, height=220,
    )


def grafico_linea(datos: list[tuple[str, int]]) -> ft.Control:
    maximo = max((v for _, v in datos), default=1)
    return fch.LineChart(
        data_series=[fch.LineChartData(
            points=[fch.LineChartDataPoint(i, v) for i, (_, v) in enumerate(datos)],
            curved=True, color=COLOR_SECUNDARIO, stroke_width=3,
        )],
        bottom_axis=_ejes([m for m, _ in datos]),
        left_axis=fch.ChartAxis(label_size=30),
        min_y=0, max_y=maximo + 1, min_x=0, max_x=max(len(datos) - 1, 1), height=220,
    )


def grafico_pastel(datos: dict[str, int]) -> ft.Control:
    secciones, leyenda = [], []
    for i, (nombre, valor) in enumerate(datos.items()):
        color = PALETA_GRAFICOS[i % len(PALETA_GRAFICOS)]
        secciones.append(fch.PieChartSection(value=valor, title=str(valor), color=color, radius=70,
                                             title_style=ft.TextStyle(color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD)))
        leyenda.append(ft.Row([ft.Container(width=12, height=12, bgcolor=color, border_radius=6), ft.Text(nombre)], spacing=6))
    return ft.Column([
        fch.PieChart(sections=secciones, sections_space=2, center_space_radius=30, height=200),
        ft.Row(leyenda, wrap=True, alignment=ft.MainAxisAlignment.CENTER),
    ])


def seccion(titulo: str, contenido: ft.Control) -> ft.Control:
    return ft.Card(content=ft.Container(
        padding=14, content=ft.Column([ft.Text(titulo, weight=ft.FontWeight.BOLD, size=16), contenido]),
    ))


class DashboardScreen(PantallaBase):
    async def cargar(self):
        self.mostrar_carga()
        resumen = await seguro(self.page, resumen_service.obtener_resumen())
        if resumen is None:
            self.mostrar([ft.Text("No se pudo cargar el resumen.")])
            return
        if self.app.usuario.es_admin:
            controles = await self._admin(resumen)
        else:
            controles = await self._cliente(resumen)
        self.mostrar(controles)

    async def _admin(self, r: dict) -> list[ft.Control]:
        tarjetas = ft.Row([
            tarjeta_indicador("Eventos", r.get("eventos_total", 0), ICONOS["eventos"]),
            tarjeta_indicador("Próximos", r.get("proximos_eventos", 0), ft.Icons.UPCOMING, COLOR_SECUNDARIO),
            tarjeta_indicador("Recintos", r.get("recintos_total", 0), ICONOS["recintos"]),
            tarjeta_indicador("Clientes", r.get("clientes_total", 0), ft.Icons.PEOPLE, COLOR_SECUNDARIO),
            tarjeta_indicador("Cotizaciones", r.get("cotizaciones_total", 0), ICONOS["cotizaciones"]),
            tarjeta_indicador("Pendientes", r.get("cotizaciones_pendientes", 0), ft.Icons.PENDING_ACTIONS, ft.Colors.AMBER),
        ], wrap=True)

        # Se leen hasta 3 páginas de 50 eventos para armar las series
        eventos = []
        for pagina in range(1, 4):
            datos = await seguro(self.page, eventos_service.listar(pagina, 50))
            if datos is None:
                break
            eventos += datos.items
            if pagina >= datos.ultima:
                break

        por_mes = _por_mes([a_fecha(ev.fecha_inicio) for ev in eventos])
        asistentes = Counter()
        for ev in eventos:
            f = a_fecha(ev.fecha_inicio)
            if f:
                asistentes[f.strftime("%Y-%m")] += ev.asistentes
        tendencia = sorted(asistentes.items())
        ultimos = sorted(eventos, key=lambda ev: ev.fecha_inicio, reverse=True)[:5]

        controles = [tarjetas, seccion("Distribución por estado", grafico_pastel(r.get("eventos_por_estado", {})))]
        if por_mes:
            controles += [
                seccion("Eventos por mes", grafico_barras(por_mes)),
                seccion("Tendencia de asistentes por mes", grafico_linea(tendencia)),
            ]
        controles.append(seccion("Últimos eventos", ft.Column([
            ft.ListTile(title=ft.Text(ev.titulo), subtitle=ft.Text(f"{fecha_corta(ev.fecha_inicio)} · {ev.tipo}"),
                        trailing=etiqueta_estado(ev.estado))
            for ev in ultimos
        ] or [ft.Text("Sin eventos.")])))
        return controles

    async def _cliente(self, r: dict) -> list[ft.Control]:
        tarjetas = ft.Row([
            tarjeta_indicador("Mis cotizaciones", r.get("cotizaciones_total", 0), ICONOS["cotizaciones"]),
            tarjeta_indicador("Pendientes", r.get("cotizaciones_pendientes", 0), ft.Icons.PENDING_ACTIONS, ft.Colors.AMBER),
        ], wrap=True)
        datos = await seguro(self.page, cotizaciones_service.listar(1, 50))
        items = datos.items if datos else []
        por_estado = dict(Counter(c.estado.replace("_", " ") for c in items))
        por_mes = _por_mes([a_fecha(c.creada_en) for c in items])
        controles = [tarjetas]
        if por_estado:
            controles.append(seccion("Cotizaciones por estado", grafico_pastel(por_estado)))
        if por_mes:
            controles += [
                seccion("Cotizaciones por mes", grafico_barras(por_mes)),
                seccion("Tendencia mensual", grafico_linea(por_mes)),
            ]
        controles.append(seccion("Últimas cotizaciones", ft.Column([
            ft.ListTile(title=ft.Text(c.tipo_evento or "Sin tipo"), subtitle=ft.Text(fecha_corta(c.creada_en)),
                        trailing=etiqueta_estado(c.estado))
            for c in items[:5]
        ] or [ft.Text("Aún no tienes cotizaciones.")])))
        return controles
