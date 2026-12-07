from dataclasses import dataclass, field

# Valores que acepta la API (se usan en los Dropdown de tipo y estado)
TIPOS_EVENTO = ["congreso", "boda", "feria", "concierto", "otro"]
ESTADOS_EVENTO = ["planificado", "confirmado", "finalizado", "cancelado"]
ESTADOS_COTIZACION = ["pendiente", "en_revision", "respondida"]
MONTAJES = ["teatro", "escuela", "banquete"]


@dataclass
class Usuario:
    id: int
    nombre: str
    email: str
    rol: str

    @property
    def es_admin(self) -> bool:
        return self.rol in ("admin", "administrador")

    @classmethod
    def desde_dict(cls, d: dict) -> "Usuario":
        return cls(d["id"], d.get("nombre", ""), d.get("email", ""), d.get("rol", ""))


@dataclass
class Recinto:
    id: int
    nombre: str
    descripcion: str
    tarifa_hora: float
    tarifa_dia: float
    destacado: bool
    capacidades: list = field(default_factory=list)

    @classmethod
    def desde_dict(cls, d: dict) -> "Recinto":
        return cls(
            d["id"], d.get("nombre", ""), d.get("descripcion", ""),
            float(d.get("tarifa_hora") or 0), float(d.get("tarifa_dia") or 0),
            bool(d.get("destacado")), d.get("capacidades") or [],
        )


@dataclass
class Evento:
    id: int
    titulo: str
    tipo: str
    estado: str
    fecha_inicio: str
    fecha_fin: str
    asistentes: int
    cliente_id: int | None = None
    cliente_nombre: str = ""
    recintos: list = field(default_factory=list)  # lista de {id, nombre}

    @classmethod
    def desde_dict(cls, d: dict) -> "Evento":
        cliente = d.get("cliente") or {}
        recintos = [{"id": r["id"], "nombre": r.get("nombre", "")} for r in d.get("recintos") or []]
        return cls(
            d["id"], d.get("titulo", ""), d.get("tipo", ""), d.get("estado", ""),
            d.get("fecha_inicio", ""), d.get("fecha_fin", ""), int(d.get("asistentes") or 0),
            cliente.get("id"), cliente.get("nombre", ""), recintos,
        )


@dataclass
class Cotizacion:
    id: int
    nombre: str
    email: str
    tipo_evento: str | None
    mensaje: str
    estado: str
    creada_en: str

    @classmethod
    def desde_dict(cls, d: dict) -> "Cotizacion":
        return cls(
            d["id"], d.get("nombre", ""), d.get("email", ""), d.get("tipo_evento"),
            d.get("mensaje", ""), d.get("estado", ""), d.get("creada_en") or "",
        )


@dataclass
class Pagina:
    items: list
    actual: int = 1
    ultima: int = 1
    total: int = 0

    @classmethod
    def desde_dict(cls, datos: dict, modelo) -> "Pagina":
        meta = datos.get("meta") or {}
        items = [modelo.desde_dict(x) for x in datos.get("data", [])]
        return cls(items, meta.get("current_page", 1), meta.get("last_page", 1), meta.get("total", len(items)))
