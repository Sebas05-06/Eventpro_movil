import re
from datetime import date

# Letras, números, espacios y signos comunes; rechaza símbolos como < > { } $ % & * = + | ^ ~
PATRON_TEXTO = re.compile(r"^[A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ\s.,;:()\-¿?¡!#/]+$")
PATRON_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def requerido(valor, nombre: str) -> str | None:
    if valor is None or str(valor).strip() == "":
        return f"{nombre} es obligatorio."
    return None


def texto(valor, nombre: str, minimo: int, maximo: int) -> str | None:
    error = requerido(valor, nombre)
    if error:
        return error
    valor = str(valor).strip()
    if len(valor) < minimo:
        return f"{nombre} debe tener al menos {minimo} caracteres."
    if len(valor) > maximo:
        return f"{nombre} no puede superar {maximo} caracteres."
    if not PATRON_TEXTO.match(valor):
        return f"{nombre} contiene caracteres no permitidos."
    return None


def entero_positivo(valor, nombre: str) -> str | None:
    error = requerido(valor, nombre)
    if error:
        return error
    if not str(valor).strip().isdigit() or int(valor) < 1:
        return f"{nombre} debe ser un número entero mayor que cero."
    return None


def decimal_positivo(valor, nombre: str) -> str | None:
    error = requerido(valor, nombre)
    if error:
        return error
    try:
        if float(str(valor).replace(",", ".")) < 0:
            return f"{nombre} no puede ser negativo."
    except ValueError:
        return f"{nombre} debe ser un número."
    return None


def correo(valor, nombre: str = "El correo") -> str | None:
    error = requerido(valor, nombre)
    if error:
        return error
    if not PATRON_EMAIL.match(str(valor).strip()):
        return f"{nombre} no es válido."
    return None


def fecha(valor: date | None, nombre: str) -> str | None:
    if valor is None:
        return f"Selecciona {nombre.lower()}."
    return None


def rango_fechas(inicio: date | None, fin: date | None) -> str | None:
    if inicio and fin and fin < inicio:
        return "La fecha de fin no puede ser anterior a la de inicio."
    return None
