"""Nodos inmutables del Árbol de Sintaxis Abstracta (AST) de FoodRescueDSL."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TypeAlias


@dataclass(frozen=True)
class Literal:
    """Representa un valor constante literal en el DSL."""

    valor: int | float | str | bool
    linea: int | None = None
    columna: int | None = None


@dataclass(frozen=True)
class Variable:
    """Representa una referencia a un atributo del lote de alimentos."""

    nombre: str
    linea: int | None = None
    columna: int | None = None


@dataclass(frozen=True)
class Comparacion:
    """Representa una operación relacional binaria entre dos expresiones."""

    izquierda: NodoExpresion
    operador: str
    derecha: NodoExpresion
    linea: int | None = None
    columna: int | None = None


@dataclass(frozen=True)
class OperacionLogica:
    """Representa una operación lógica binaria (Y / O)."""

    operador: str
    izquierda: NodoExpresion
    derecha: NodoExpresion
    linea: int | None = None
    columna: int | None = None


NodoExpresion: TypeAlias = Literal | Variable | Comparacion | OperacionLogica


@dataclass(frozen=True)
class Regla:
    """Representa una regla declarativa SI <condicion> ENTONCES ACCION <texto>."""

    numero: int
    condicion: NodoExpresion
    accion: str
    linea: int | None = None


def formatear_valor(valor: object) -> str:
    """Convierte un valor nativo de Python a su representación legible en el DSL."""
    if type(valor) is bool:
        return "VERDADERO" if valor else "FALSO"
    if isinstance(valor, str):
        return f'"{valor}"'
    return str(valor)


def formatear_ast(nodo: Regla | NodoExpresion, nivel: int = 0) -> str:
    """Genera una representación jerárquica indentada del AST."""
    prefijo = "  " * nivel
    if isinstance(nodo, Regla):
        cuerpo = formatear_ast(nodo.condicion, nivel + 1)
        return f'{prefijo}Regla #{nodo.numero} -> ACCION "{nodo.accion}"\n{cuerpo}'
    if isinstance(nodo, OperacionLogica):
        izq = formatear_ast(nodo.izquierda, nivel + 1)
        der = formatear_ast(nodo.derecha, nivel + 1)
        return f"{prefijo}OperacionLogica({nodo.operador})\n{izq}\n{der}"
    if isinstance(nodo, Comparacion):
        izq = formatear_ast(nodo.izquierda, nivel + 1)
        der = formatear_ast(nodo.derecha, nivel + 1)
        return f"{prefijo}Comparacion({nodo.operador})\n{izq}\n{der}"
    if isinstance(nodo, Variable):
        return f"{prefijo}Variable({nodo.nombre})"
    if isinstance(nodo, Literal):
        return f"{prefijo}Literal({formatear_valor(nodo.valor)})"
    raise TypeError(f"Nodo AST desconocido: {type(nodo).__name__}")
