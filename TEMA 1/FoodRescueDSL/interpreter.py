"""Intérprete recursivo sobre AST para FoodRescueDSL (sin Lark ni eval)."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from ast_nodes import (
    Comparacion,
    Literal,
    NodoExpresion,
    OperacionLogica,
    Regla,
    Variable,
    formatear_valor,
)

_OPERADORES_IGUALDAD: dict[str, Callable[[Any, Any], bool]] = {
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
}

_OPERADORES_ORDEN: dict[str, Callable[[Any, Any], bool]] = {
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
}


class ErrorEjecucionDSL(Exception):
    """Error semántico o de ejecución al evaluar una regla sobre un lote."""

    def __init__(
        self,
        mensaje: str,
        linea: int | None = None,
        columna: int | None = None,
    ) -> None:
        self.mensaje = mensaje
        self.linea = linea
        self.columna = columna
        super().__init__(self.__str__())

    def __str__(self) -> str:
        if self.linea is not None and self.columna is not None:
            return f"Error de ejecución en línea {self.linea}, columna {self.columna}: {self.mensaje}"
        if self.linea is not None:
            return f"Error de ejecución en línea {self.linea}: {self.mensaje}"
        return f"Error de ejecución: {self.mensaje}"


class ErrorVariableDesconocida(ErrorEjecucionDSL):
    """Se lanza cuando la regla referencia una variable ausente en el lote."""

    def __init__(
        self,
        nombre_variable: str,
        disponibles: Sequence[str],
        linea: int | None = None,
        columna: int | None = None,
    ) -> None:
        self.nombre_variable = nombre_variable
        lista = ", ".join(sorted(disponibles))
        super().__init__(
            f"La variable '{nombre_variable}' no existe en el contexto del lote. "
            f"Variables disponibles: {lista}.",
            linea=linea,
            columna=columna,
        )


class ErrorTipoIncompatible(ErrorEjecucionDSL):
    """Se lanza cuando se operan valores con tipos incompatibles."""

    def __init__(
        self,
        mensaje: str,
        linea: int | None = None,
        columna: int | None = None,
    ) -> None:
        super().__init__(mensaje, linea=linea, columna=columna)


@dataclass(frozen=True)
class AlertaRescate:
    """Resultado auditable cuando una regla se activa para un lote de alimentos."""

    regla_numero: int
    accion: str
    valores_detonantes: dict[str, Any]
    criterios: tuple[str, ...]
    linea_regla: int | None = None

    @property
    def justificacion(self) -> str:
        detalle = " y ".join(self.criterios) if self.criterios else "condición verdadera"
        return f"Regla #{self.regla_numero}: {detalle}"


@dataclass(frozen=True)
class DiagnosticoEjecucion:
    """Anomalía semántica capturada sin interrumpir el procesamiento del inventario."""

    regla_numero: int
    mensaje: str
    linea_regla: int | None = None


def _tipo_valor(valor: Any) -> str:
    """Clasifica un valor Python distinguiendo bool de int/float."""
    if type(valor) is bool:
        return "booleano"
    if type(valor) in (int, float):
        return "numero"
    if type(valor) is str:
        return "texto"
    return type(valor).__name__


def _formatear_criterio_comparacion(
    nodo: Comparacion, val_izq: Any, val_der: Any
) -> tuple[str, dict[str, Any]]:
    vars_usadas: dict[str, Any] = {}
    if isinstance(nodo.izquierda, Variable):
        vars_usadas[nodo.izquierda.nombre] = val_izq
    if isinstance(nodo.derecha, Variable):
        vars_usadas[nodo.derecha.nombre] = val_der

    if isinstance(nodo.izquierda, Variable) and isinstance(nodo.derecha, Literal):
        texto = (
            f"{nodo.izquierda.nombre}={formatear_valor(val_izq)} "
            f"({nodo.operador} {formatear_valor(val_der)})"
        )
    else:
        izq_txt = (
            f"{nodo.izquierda.nombre}={formatear_valor(val_izq)}"
            if isinstance(nodo.izquierda, Variable)
            else formatear_valor(val_izq)
        )
        der_txt = (
            f"{nodo.derecha.nombre}={formatear_valor(val_der)}"
            if isinstance(nodo.derecha, Variable)
            else formatear_valor(val_der)
        )
        texto = f"{izq_txt} {nodo.operador} {der_txt}"
    return texto, vars_usadas


def _evaluar_comparacion(
    nodo: Comparacion,
    contexto: Mapping[str, Any],
    traza: list[tuple[str, dict[str, Any]]] | None,
) -> bool:
    val_izq = evaluar_nodo(nodo.izquierda, contexto)
    val_der = evaluar_nodo(nodo.derecha, contexto)

    tipo_izq = _tipo_valor(val_izq)
    tipo_der = _tipo_valor(val_der)
    if tipo_izq != tipo_der:
        raise ErrorTipoIncompatible(
            f"No se puede comparar {tipo_izq} ({formatear_valor(val_izq)}) "
            f"con {tipo_der} ({formatear_valor(val_der)}) usando '{nodo.operador}'.",
            linea=nodo.linea,
            columna=nodo.columna,
        )

    if nodo.operador in _OPERADORES_ORDEN:
        if tipo_izq != "numero":
            raise ErrorTipoIncompatible(
                f"El operador '{nodo.operador}' solo aplica a valores numéricos, "
                f"no a {tipo_izq}.",
                linea=nodo.linea,
                columna=nodo.columna,
            )
        resultado = _OPERADORES_ORDEN[nodo.operador](val_izq, val_der)
    elif nodo.operador in _OPERADORES_IGUALDAD:
        resultado = _OPERADORES_IGUALDAD[nodo.operador](val_izq, val_der)
    else:
        raise ErrorEjecucionDSL(
            f"Operador relacional no soportado: '{nodo.operador}'.",
            linea=nodo.linea,
            columna=nodo.columna,
        )

    if traza is not None:
        traza.append(_formatear_criterio_comparacion(nodo, val_izq, val_der))
    return resultado


def _verificar_booleano(valor: Any, nodo: NodoExpresion, operador: str) -> bool:
    if type(valor) is not bool:
        raise ErrorTipoIncompatible(
            f"El operador lógico '{operador}' requiere operandos booleanos, "
            f"pero recibió {_tipo_valor(valor)} ({formatear_valor(valor)}).",
            linea=getattr(nodo, "linea", None),
            columna=getattr(nodo, "columna", None),
        )
    return valor


def _evaluar_logica(
    nodo: OperacionLogica,
    contexto: Mapping[str, Any],
    traza: list[tuple[str, dict[str, Any]]] | None,
) -> bool:
    traza_izq: list[tuple[str, dict[str, Any]]] | None = [] if traza is not None else None
    val_izq = _verificar_booleano(
        evaluar_nodo(nodo.izquierda, contexto, traza_izq),
        nodo.izquierda,
        nodo.operador,
    )

    if nodo.operador == "Y":
        if not val_izq:
            return False
        traza_der: list[tuple[str, dict[str, Any]]] | None = (
            [] if traza is not None else None
        )
        val_der = _verificar_booleano(
            evaluar_nodo(nodo.derecha, contexto, traza_der),
            nodo.derecha,
            nodo.operador,
        )
        if val_der and traza is not None and traza_izq is not None and traza_der is not None:
            traza.extend(traza_izq)
            traza.extend(traza_der)
        return val_der

    if nodo.operador == "O":
        if val_izq:
            if traza is not None and traza_izq is not None:
                traza.extend(traza_izq)
            return True
        traza_der = [] if traza is not None else None
        val_der = _verificar_booleano(
            evaluar_nodo(nodo.derecha, contexto, traza_der),
            nodo.derecha,
            nodo.operador,
        )
        if val_der and traza is not None and traza_der is not None:
            traza.extend(traza_der)
        return val_der

    raise ErrorEjecucionDSL(
        f"Operador lógico no soportado: '{nodo.operador}'.",
        linea=nodo.linea,
        columna=nodo.columna,
    )


def evaluar_nodo(
    nodo: NodoExpresion,
    contexto: Mapping[str, Any],
    traza: list[tuple[str, dict[str, Any]]] | None = None,
) -> Any:
    """Evalúa recursivamente un nodo del AST contra el contexto de un lote."""
    if isinstance(nodo, Literal):
        if traza is not None and type(nodo.valor) is bool:
            traza.append((formatear_valor(nodo.valor), {}))
        return nodo.valor

    if isinstance(nodo, Variable):
        if nodo.nombre not in contexto:
            raise ErrorVariableDesconocida(
                nodo.nombre,
                list(contexto.keys()),
                linea=nodo.linea,
                columna=nodo.columna,
            )
        valor = contexto[nodo.nombre]
        if traza is not None:
            traza.append((f"{nodo.nombre}={formatear_valor(valor)}", {nodo.nombre: valor}))
        return valor

    if isinstance(nodo, Comparacion):
        return _evaluar_comparacion(nodo, contexto, traza)

    if isinstance(nodo, OperacionLogica):
        return _evaluar_logica(nodo, contexto, traza)

    raise ErrorEjecucionDSL(f"Tipo de nodo AST no soportado: {type(nodo).__name__}.")


def evaluar_regla(regla: Regla, contexto: Mapping[str, Any]) -> AlertaRescate | None:
    """Evalúa una regla individual; retorna AlertaRescate si se activa o None."""
    traza: list[tuple[str, dict[str, Any]]] = []
    resultado = evaluar_nodo(regla.condicion, contexto, traza)
    if type(resultado) is not bool:
        raise ErrorTipoIncompatible(
            f"La condición de la Regla #{regla.numero} debe evaluar a booleano, "
            f"pero produjo {_tipo_valor(resultado)} ({formatear_valor(resultado)}).",
            linea=regla.linea,
        )
    if not resultado:
        return None

    criterios = tuple(criterio for criterio, _ in traza)
    valores_detonantes: dict[str, Any] = {}
    for _, vars_criterio in traza:
        valores_detonantes.update(vars_criterio)

    return AlertaRescate(
        regla_numero=regla.numero,
        accion=regla.accion,
        valores_detonantes=valores_detonantes,
        criterios=criterios,
        linea_regla=regla.linea,
    )


def evaluar_lote(
    reglas: Sequence[Regla], contexto: Mapping[str, Any]
) -> list[AlertaRescate]:
    """Evalúa todas las reglas sobre un lote y devuelve las alertas activadas."""
    alertas: list[AlertaRescate] = []
    for regla in reglas:
        alerta = evaluar_regla(regla, contexto)
        if alerta is not None:
            alertas.append(alerta)
    return alertas


def evaluar_lote_con_diagnosticos(
    reglas: Sequence[Regla], contexto: Mapping[str, Any]
) -> tuple[list[AlertaRescate], list[DiagnosticoEjecucion]]:
    """Evalúa todas las reglas sobre un lote capturando errores semánticos sin abortar."""
    alertas: list[AlertaRescate] = []
    diagnosticos: list[DiagnosticoEjecucion] = []
    for regla in reglas:
        try:
            alerta = evaluar_regla(regla, contexto)
        except ErrorEjecucionDSL as exc:
            diagnosticos.append(
                DiagnosticoEjecucion(
                    regla_numero=regla.numero,
                    mensaje=str(exc),
                    linea_regla=regla.linea,
                )
            )
            continue
        if alerta is not None:
            alertas.append(alerta)
    return alertas, diagnosticos
