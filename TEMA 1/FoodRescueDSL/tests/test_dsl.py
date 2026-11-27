"""Suite de pruebas unitarias e integración para FoodRescueDSL."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest
from pydantic import ValidationError

from ast_nodes import Comparacion, Literal, OperacionLogica, Regla, Variable, formatear_ast
from interpreter import (
    DiagnosticoEjecucion,
    ErrorTipoIncompatible,
    ErrorVariableDesconocida,
    evaluar_lote,
    evaluar_lote_con_diagnosticos,
    evaluar_nodo,
    evaluar_regla,
)
from main import main
from models import LoteAlimento, cargar_lotes_desde_json
from parser import ErrorSintaxisDSL, cargar_reglas_desde_archivo, parsear_reglas

RAIZ = Path(__file__).resolve().parent.parent


def _lote_base(**cambios: object) -> dict[str, object]:
    datos: dict[str, object] = {
        "lote_id": "LOT-TEST",
        "alimento": "Leche",
        "categoria": "lacteos",
        "cantidad_kg": 25.0,
        "dias_para_vencer": 3,
        "dias_cobertura": 2.0,
        "requiere_frio": True,
        "temperatura_actual": 4.0,
        "empaque_integro": True,
    }
    datos.update(cambios)
    return datos


def test_parseo_regla_valida_y_nodos_ast() -> None:
    reglas = parsear_reglas(
        'SI dias_para_vencer <= 2 ENTONCES ACCION "Distribuir hoy"'
    )
    assert len(reglas) == 1
    regla = reglas[0]
    assert isinstance(regla, Regla)
    assert regla.numero == 1
    assert regla.accion == "Distribuir hoy"
    assert isinstance(regla.condicion, Comparacion)
    assert regla.condicion.operador == "<="
    assert regla.condicion.izquierda == Variable("dias_para_vencer", linea=1, columna=4)
    assert regla.condicion.derecha == Literal(2, linea=1, columna=24)
    assert "Regla #1" in formatear_ast(regla)


def test_precedencia_y_sobre_o() -> None:
    # A O B Y C debe agruparse como A O (B Y C)
    reglas = parsear_reglas(
        'SI empaque_integro == FALSO O requiere_frio == VERDADERO Y temperatura_actual > 6 '
        'ENTONCES ACCION "Alerta"'
    )
    condicion = reglas[0].condicion
    assert isinstance(condicion, OperacionLogica)
    assert condicion.operador == "O"
    assert isinstance(condicion.izquierda, Comparacion)
    assert isinstance(condicion.derecha, OperacionLogica)
    assert condicion.derecha.operador == "Y"

    # Si empaque_integro=FALSO (izquierda verdadera) pero requiere_frio=FALSO (derecha falsa),
    # A O (B Y C) es VERDADERO; si fuera (A O B) Y C daría FALSO.
    alerta = evaluar_regla(
        reglas[0],
        _lote_base(empaque_integro=False, requiere_frio=False, temperatura_actual=2.0),
    )
    assert alerta is not None


def test_precedencia_con_parentesis_ejemplo_documento() -> None:
    reglas = parsear_reglas(
        'SI requiere_frio == VERDADERO Y (temperatura_actual > 6 O dias_para_vencer <= 1) '
        'ENTONCES ACCION "Urgente"'
    )
    condicion = reglas[0].condicion
    assert isinstance(condicion, OperacionLogica)
    assert condicion.operador == "Y"
    assert isinstance(condicion.derecha, OperacionLogica)
    assert condicion.derecha.operador == "O"

    # Sin frío no se activa aunque venza hoy
    assert evaluar_regla(reglas[0], _lote_base(requiere_frio=False, dias_para_vencer=1)) is None
    # Con frío y temperatura alta sí se activa
    alerta = evaluar_regla(
        reglas[0], _lote_base(requiere_frio=True, temperatura_actual=9.2, dias_para_vencer=5)
    )
    assert alerta is not None
    assert alerta.valores_detonantes == {"requiere_frio": True, "temperatura_actual": 9.2}


def test_prioridad_booleanos_sobre_identificador() -> None:
    reglas = parsear_reglas(
        'SI requiere_frio == VERDADERO Y empaque_integro != FALSO '
        'ENTONCES ACCION "OK"'
    )
    condicion = reglas[0].condicion
    assert isinstance(condicion, OperacionLogica)
    assert isinstance(condicion.izquierda, Comparacion)
    assert isinstance(condicion.izquierda.derecha, Literal)
    assert condicion.izquierda.derecha.valor is True
    assert isinstance(condicion.derecha, Comparacion)
    assert isinstance(condicion.derecha.derecha, Literal)
    assert condicion.derecha.derecha.valor is False


def test_error_lexico_reporta_linea_y_columna() -> None:
    codigo = 'SI temperatura_actual > 6 @ ENTONCES ACCION "X"'
    with pytest.raises(ErrorSintaxisDSL) as exc_info:
        parsear_reglas(codigo)
    assert exc_info.value.linea == 1
    assert exc_info.value.columna == 27

    with pytest.raises(ErrorSintaxisDSL) as exc_mayus:
        parsear_reglas('SI TEMPERATURA > 6 ENTONCES ACCION "X"')
    assert exc_mayus.value.linea == 1


@pytest.mark.parametrize(
    "codigo",
    [
        'SI dias_para_vencer <= 2 ACCION "Falta entonces"',
        'SI (dias_para_vencer <= 2 ENTONCES ACCION "Parentesis abierto"',
        "# solo un comentario\n   \n",
    ],
)
def test_error_sintactico_y_archivo_vacio(codigo: str) -> None:
    with pytest.raises(ErrorSintaxisDSL):
        parsear_reglas(codigo)


def test_error_variable_desconocida() -> None:
    reglas = parsear_reglas('SI campo_inexistente == 1 ENTONCES ACCION "X"')
    with pytest.raises(ErrorVariableDesconocida) as exc_info:
        evaluar_regla(reglas[0], _lote_base())
    assert "campo_inexistente" in str(exc_info.value)


@pytest.mark.parametrize(
    "codigo",
    [
        'SI categoria > 5 ENTONCES ACCION "Texto vs numero"',
        'SI requiere_frio == 1 ENTONCES ACCION "Booleano vs entero"',
        'SI categoria >= "frutas" ENTONCES ACCION "Ordenamiento en texto"',
        'SI requiere_frio > FALSO ENTONCES ACCION "Ordenamiento en booleano"',
    ],
)
def test_error_tipos_incompatibles(codigo: str) -> None:
    reglas = parsear_reglas(codigo)
    with pytest.raises(ErrorTipoIncompatible):
        evaluar_regla(reglas[0], _lote_base())


def test_cortocircuito_logico_en_y_y_o() -> None:
    regla_y = parsear_reglas(
        'SI requiere_frio == FALSO Y variable_fantasma == 1 ENTONCES ACCION "Y"'
    )[0]
    # requiere_frio es True -> izquierda da False -> derecha no se evalúa
    assert evaluar_regla(regla_y, _lote_base(requiere_frio=True)) is None

    regla_o = parsear_reglas(
        'SI requiere_frio == VERDADERO O variable_fantasma == 1 ENTONCES ACCION "O"'
    )[0]
    # requiere_frio es True -> izquierda da True -> derecha no se evalúa
    alerta = evaluar_regla(regla_o, _lote_base(requiere_frio=True))
    assert alerta is not None
    assert alerta.valores_detonantes == {"requiere_frio": True}


def test_trazabilidad_solo_incluye_rama_ganadora() -> None:
    regla = parsear_reglas(
        'SI empaque_integro == FALSO O dias_para_vencer == 0 '
        'ENTONCES ACCION "[CUARENTENA] Aislar"'
    )[0]
    alerta = evaluar_regla(regla, _lote_base(empaque_integro=True, dias_para_vencer=0))
    assert alerta is not None
    assert alerta.regla_numero == 1
    assert alerta.valores_detonantes == {"dias_para_vencer": 0}
    assert "dias_para_vencer=0 (== 0)" in alerta.justificacion
    assert "empaque_integro" not in alerta.justificacion


def test_validacion_pydantic_lote_alimento() -> None:
    valido = LoteAlimento.model_validate(_lote_base())
    assert valido.lote_id == "LOT-TEST"

    with pytest.raises(ValidationError):
        LoteAlimento.model_validate(_lote_base(cantidad_kg=0))

    with pytest.raises(ValidationError):
        LoteAlimento.model_validate(_lote_base(dias_para_vencer=-1))

    with pytest.raises(ValidationError):
        LoteAlimento.model_validate(_lote_base(campo_extra="prohibido"))


def test_integracion_reglas_dataset_y_desacoplamiento() -> None:
    reglas = cargar_reglas_desde_archivo(RAIZ / "reglas_rescate.dsl")
    lotes = cargar_lotes_desde_json(RAIZ / "data" / "lotes_alimentos.json")

    assert len(reglas) == 6
    assert len(lotes) == 12
    assert sum(lote.cantidad_kg for lote in lotes) == pytest.approx(705.5)

    resultados = {lote.lote_id: evaluar_lote(reglas, lote.model_dump()) for lote in lotes}
    assert [a.regla_numero for a in resultados["LOT-002"]] == [2, 4]
    assert [a.regla_numero for a in resultados["LOT-003"]] == [2, 3, 4]
    assert [a.regla_numero for a in resultados["LOT-005"]] == []
    assert [a.regla_numero for a in resultados["LOT-007"]] == [5]
    assert [a.regla_numero for a in resultados["LOT-009"]] == [1]
    assert [a.regla_numero for a in resultados["LOT-012"]] == [1]

    # Simulación de demo en vivo: ampliar dias_para_vencer <= 2 a <= 4 en Regla 3 rescata LOT-005
    texto_modificado = (RAIZ / "reglas_rescate.dsl").read_text(encoding="utf-8").replace(
        "dias_para_vencer <= 2", "dias_para_vencer <= 4"
    )
    reglas_ampliadas = parsear_reglas(texto_modificado)
    lot_005 = next(l for l in lotes if l.lote_id == "LOT-005")
    alertas_005 = evaluar_lote(reglas_ampliadas, lot_005.model_dump())
    assert [a.regla_numero for a in alertas_005] == [3]

    # Verificación estática de desacoplamiento: sin lark, pydantic ni eval() en ast_nodes/interpreter
    for modulo in ("ast_nodes.py", "interpreter.py"):
        codigo = (RAIZ / modulo).read_text(encoding="utf-8")
        arbol = ast.parse(codigo)
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.Import):
                assert all(alias.name not in {"lark", "pydantic"} for alias in nodo.names)
            elif isinstance(nodo, ast.ImportFrom):
                assert nodo.module not in {"lark", "pydantic"}
            elif isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Name):
                assert nodo.func.id != "eval"
    assert evaluar_nodo(Literal(True), {}) is True


def test_evaluacion_tolerante_a_errores_semanticos_no_interrumpe() -> None:
    reglas = parsear_reglas(
        'SI dias_para_vencer <= 5 ENTONCES ACCION "[OK-1] Priorizar"\n'
        'SI humedad > 80 ENTONCES ACCION "[FALLA-VAR] Variable ausente"\n'
        'SI categoria > 5 ENTONCES ACCION "[FALLA-TIPO] Tipo incompatible"\n'
        'SI requiere_frio == VERDADERO ENTONCES ACCION "[OK-4] Refrigerar"\n'
    )
    alertas, diagnosticos = evaluar_lote_con_diagnosticos(reglas, _lote_base())

    assert [a.regla_numero for a in alertas] == [1, 4]
    assert len(diagnosticos) == 2
    assert all(isinstance(d, DiagnosticoEjecucion) for d in diagnosticos)
    assert [d.regla_numero for d in diagnosticos] == [2, 3]
    assert "humedad" in diagnosticos[0].mensaje
    assert "No se puede comparar" in diagnosticos[1].mensaje


def test_main_cli_continua_inventario_ante_anomalia_semantica(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    reglas_con_anomalia = parsear_reglas(
        'SI dias_para_vencer == 0 ENTONCES ACCION "[CUARENTENA] Vencido"\n'
        'SI humedad > 80 ENTONCES ACCION "[ANOMALA] Variable inexistente"\n'
    )
    monkeypatch.setattr(
        "main.cargar_reglas_desde_archivo", lambda _ruta: reglas_con_anomalia
    )

    codigo_salida = main(
        [
            "--reglas",
            str(RAIZ / "reglas_rescate.dsl"),
            "--datos",
            str(RAIZ / "data" / "lotes_alimentos.json"),
        ]
    )
    salida = capsys.readouterr().out

    assert codigo_salida == 0
    assert "Total evaluado:                12 lotes (705.5 kg)" in salida
    assert "=== DIAGNOSTICOS SEMANTICOS ===" in salida
    assert "[LOT-001] Regla #2:" in salida
    assert "humedad" in salida
