"""Analizador léxico y sintáctico de FoodRescueDSL usando Lark y Transformer."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from lark import Lark, Token, Transformer, v_args
from lark.exceptions import (
    LarkError,
    UnexpectedCharacters,
    UnexpectedEOF,
    UnexpectedToken,
)

from ast_nodes import (
    Comparacion,
    Literal,
    NodoExpresion,
    OperacionLogica,
    Regla,
    Variable,
)

_RUTA_GRAMATICA = Path(__file__).resolve().parent / "grammar.lark"

_NOMBRES_TOKENS: dict[str, str] = {
    "_SI": "SI",
    "_ENTONCES": "ENTONCES",
    "_ACCION": "ACCION",
    "_Y": "Y",
    "_O": "O",
    "BOOLEANO": "VERDADERO o FALSO",
    "OPERADOR": "operador (==, !=, <, <=, >, >=)",
    "NUMBER": "número",
    "STRING": "texto entre comillas",
    "IDENTIFICADOR": "variable en minúsculas",
    "LPAR": "'('",
    "RPAR": "')'",
    "$END": "fin de archivo",
}


class ErrorSintaxisDSL(Exception):
    """Error léxico o sintáctico al analizar reglas de FoodRescueDSL."""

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
            return f"Error de sintaxis en línea {self.linea}, columna {self.columna}: {self.mensaje}"
        if self.linea is not None:
            return f"Error de sintaxis en línea {self.linea}: {self.mensaje}"
        return f"Error de sintaxis: {self.mensaje}"


class ConstructorAST(Transformer):
    """Convierte el árbol de derivación de Lark en nodos AST desacoplados."""

    def start(self, reglas: list[Regla]) -> list[Regla]:
        return [replace(regla, numero=idx) for idx, regla in enumerate(reglas, start=1)]

    @v_args(meta=True)
    def regla(self, meta: object, children: list[object]) -> Regla:
        condicion, accion_token = children
        assert isinstance(condicion, (Literal, Variable, Comparacion, OperacionLogica))
        accion = str(accion_token)[1:-1]
        return Regla(
            numero=0,
            condicion=condicion,
            accion=accion,
            linea=getattr(meta, "line", None),
        )

    @v_args(meta=True)
    def op_o(self, meta: object, children: list[NodoExpresion]) -> OperacionLogica:
        izq, der = children
        return OperacionLogica(
            operador="O",
            izquierda=izq,
            derecha=der,
            linea=getattr(meta, "line", None),
            columna=getattr(meta, "column", None),
        )

    @v_args(meta=True)
    def op_y(self, meta: object, children: list[NodoExpresion]) -> OperacionLogica:
        izq, der = children
        return OperacionLogica(
            operador="Y",
            izquierda=izq,
            derecha=der,
            linea=getattr(meta, "line", None),
            columna=getattr(meta, "column", None),
        )

    @v_args(meta=True)
    def comparacion(self, meta: object, children: list[object]) -> Comparacion:
        izq, op_token, der = children
        return Comparacion(
            izquierda=izq,  # type: ignore[arg-type]
            operador=str(op_token),
            derecha=der,  # type: ignore[arg-type]
            linea=getattr(meta, "line", None),
            columna=getattr(meta, "column", None),
        )

    def literal_booleano(self, items: list[Token]) -> Literal:
        token = items[0]
        return Literal(
            valor=(str(token) == "VERDADERO"),
            linea=token.line,
            columna=token.column,
        )

    def literal_numero(self, items: list[Token]) -> Literal:
        token = items[0]
        texto = str(token)
        valor: int | float = float(texto) if "." in texto else int(texto)
        return Literal(valor=valor, linea=token.line, columna=token.column)

    def literal_cadena(self, items: list[Token]) -> Literal:
        token = items[0]
        return Literal(valor=str(token)[1:-1], linea=token.line, columna=token.column)

    def variable(self, items: list[Token]) -> Variable:
        token = items[0]
        return Variable(nombre=str(token), linea=token.line, columna=token.column)


_PARSER_LARK = Lark(
    _RUTA_GRAMATICA.read_text(encoding="utf-8"),
    parser="lalr",
    propagate_positions=True,
)
_TRANSFORMER = ConstructorAST()


def _formatear_esperados(esperados: set[str] | frozenset[str] | None) -> str:
    if not esperados:
        return ""
    legibles = sorted({_NOMBRES_TOKENS.get(tok, tok) for tok in esperados})
    return f" Se esperaba: {', '.join(legibles)}."


def _tiene_contenido_reglas(codigo: str) -> bool:
    for linea in codigo.splitlines():
        sin_comentario = linea.split("#", 1)[0].strip()
        if sin_comentario:
            return True
    return False


def parsear_reglas(codigo: str) -> list[Regla]:
    """Analiza texto fuente en FoodRescueDSL y devuelve la lista de reglas AST."""
    if not _tiene_contenido_reglas(codigo):
        raise ErrorSintaxisDSL(
            "No se encontraron reglas válidas (el código está vacío o solo contiene comentarios)."
        )

    try:
        arbol = _PARSER_LARK.parse(codigo)
        return _TRANSFORMER.transform(arbol)
    except UnexpectedCharacters as exc:
        esperados = _formatear_esperados(getattr(exc, "allowed", None))
        raise ErrorSintaxisDSL(
            f"Carácter o símbolo no reconocido '{exc.char}'.{esperados}",
            linea=exc.line,
            columna=exc.column,
        ) from exc
    except UnexpectedToken as exc:
        encontrado = "fin de archivo" if exc.token.type == "$END" else f"'{exc.token}'"
        esperados = _formatear_esperados(getattr(exc, "expected", None))
        raise ErrorSintaxisDSL(
            f"Token inesperado {encontrado}.{esperados}",
            linea=exc.line,
            columna=exc.column,
        ) from exc
    except UnexpectedEOF as exc:
        esperados = _formatear_esperados(getattr(exc, "expected", None))
        raise ErrorSintaxisDSL(
            f"Fin de archivo inesperado al analizar la regla.{esperados}",
            linea=getattr(exc, "line", None),
            columna=getattr(exc, "column", None),
        ) from exc
    except LarkError as exc:
        raise ErrorSintaxisDSL(str(exc)) from exc


def cargar_reglas_desde_archivo(ruta: str | Path) -> list[Regla]:
    """Lee un archivo .dsl en UTF-8 y devuelve su lista de reglas AST."""
    contenido = Path(ruta).read_text(encoding="utf-8")
    return parsear_reglas(contenido)
