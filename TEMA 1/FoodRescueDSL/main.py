"""Punto de entrada CLI de FoodRescueDSL: carga reglas, valida lotes y genera el plan de rescate."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

from ast_nodes import formatear_ast
from interpreter import (
    AlertaRescate,
    DiagnosticoEjecucion,
    evaluar_lote_con_diagnosticos,
)
from models import LoteAlimento, cargar_lotes_desde_json
from parser import ErrorSintaxisDSL, cargar_reglas_desde_archivo


def _construir_parser_cli() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Motor de reglas FoodRescueDSL para rescate humanitario de alimentos."
    )
    parser.add_argument(
        "--reglas",
        default="reglas_rescate.dsl",
        help="Ruta al archivo de reglas DSL (por defecto: reglas_rescate.dsl).",
    )
    parser.add_argument(
        "--datos",
        default="data/lotes_alimentos.json",
        help="Ruta al archivo JSON de lotes donados (por defecto: data/lotes_alimentos.json).",
    )
    parser.add_argument(
        "--mostrar-ast",
        action="store_true",
        help="Imprime el Árbol de Sintaxis Abstracta (AST) generado para cada regla.",
    )
    return parser


def _imprimir_ast(reglas: list) -> None:
    print("=== ARBOL DE SINTAXIS ABSTRACTA (AST) ===")
    for regla in reglas:
        print(formatear_ast(regla))
        print()


def _imprimir_reporte(
    evaluaciones: list[tuple[LoteAlimento, list[AlertaRescate]]],
) -> None:
    ordenadas = sorted(
        evaluaciones,
        key=lambda item: (
            min((a.regla_numero for a in item[1]), default=9999),
            item[0].lote_id,
        ),
    )

    print("=== PLAN PRIORIZADO DE RESCATE ALIMENTARIO ===")
    for lote, alertas in ordenadas:
        frio_txt = "requiere frio" if lote.requiere_frio else "ambiente"
        empaque_txt = "integro" if lote.empaque_integro else "DANADO"
        print(
            f"\n[{lote.lote_id}] {lote.alimento} ({lote.categoria}) | "
            f"{lote.cantidad_kg:.1f} kg | vence en {lote.dias_para_vencer} d | "
            f"{lote.temperatura_actual:.1f} C ({frio_txt}) | empaque: {empaque_txt}"
        )
        if not alertas:
            print("  - [ESTANDAR] Sin alertas activas; mantener en almacenamiento regular.")
            continue
        for alerta in alertas:
            print(f"  - {alerta.accion}")
            print(f"    Justificacion: {alerta.justificacion}")

    total_lotes = len(evaluaciones)
    total_kg = sum(lote.cantidad_kg for lote, _ in evaluaciones)
    lotes_cuarentena = [
        lote
        for lote, alertas in evaluaciones
        if any("[CUARENTENA]" in a.accion for a in alertas)
    ]
    lotes_rescatados = [
        lote
        for lote, alertas in evaluaciones
        if alertas and not any("[CUARENTENA]" in a.accion for a in alertas)
    ]
    lotes_estandar = [lote for lote, alertas in evaluaciones if not alertas]
    lotes_frio_urgente = [
        lote
        for lote, alertas in evaluaciones
        if any("[URGENTE-FRIO]" in a.accion for a in alertas)
    ]
    lotes_entrega_hoy = [
        lote
        for lote, alertas in evaluaciones
        if any("[RESCATE-HOY]" in a.accion for a in alertas)
    ]

    print("\n=== RESUMEN DE IMPACTO HUMANITARIO ===")
    print(f"Total evaluado:                {total_lotes} lotes ({total_kg:.1f} kg)")
    print(
        f"Rescatados / priorizados:      {len(lotes_rescatados)} lotes "
        f"({sum(l.cantidad_kg for l in lotes_rescatados):.1f} kg)"
    )
    print(
        f"En cuarentena sanitaria:       {len(lotes_cuarentena)} lotes "
        f"({sum(l.cantidad_kg for l in lotes_cuarentena):.1f} kg)"
    )
    print(
        f"Almacenamiento estandar:       {len(lotes_estandar)} lotes "
        f"({sum(l.cantidad_kg for l in lotes_estandar):.1f} kg)"
    )
    print(
        f"Alerta urgente de frio:        {len(lotes_frio_urgente)} lotes "
        f"({sum(l.cantidad_kg for l in lotes_frio_urgente):.1f} kg)"
    )
    print(
        f"Despacho inmediato hoy:        {len(lotes_entrega_hoy)} lotes "
        f"({sum(l.cantidad_kg for l in lotes_entrega_hoy):.1f} kg)"
    )


def _imprimir_diagnosticos(
    diagnosticos: list[tuple[str, DiagnosticoEjecucion]],
) -> None:
    print("\n=== DIAGNOSTICOS SEMANTICOS ===")
    for lote_id, diag in diagnosticos:
        print(f"- [{lote_id}] Regla #{diag.regla_numero}: {diag.mensaje}")


def main(argv: list[str] | None = None) -> int:
    """Ejecuta el flujo completo: DSL -> Lark -> AST -> Intérprete -> Reporte."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    args = _construir_parser_cli().parse_args(argv)
    ruta_reglas = Path(args.reglas)
    ruta_datos = Path(args.datos)

    try:
        reglas = cargar_reglas_desde_archivo(ruta_reglas)
        lotes = cargar_lotes_desde_json(ruta_datos)
    except FileNotFoundError as exc:
        print(f"Archivo no encontrado: {exc.filename}", file=sys.stderr)
        return 1
    except ErrorSintaxisDSL as exc:
        print(f"Fallo en el archivo de reglas '{ruta_reglas}': {exc}", file=sys.stderr)
        return 1
    except (json.JSONDecodeError, ValueError) as exc:
        print(f"Fallo al leer el JSON '{ruta_datos}': {exc}", file=sys.stderr)
        return 1
    except ValidationError as exc:
        print(f"Datos inválidos en '{ruta_datos}':\n{exc}", file=sys.stderr)
        return 1

    evaluaciones: list[tuple[LoteAlimento, list[AlertaRescate]]] = []
    diagnosticos: list[tuple[str, DiagnosticoEjecucion]] = []
    for lote in lotes:
        alertas, diags = evaluar_lote_con_diagnosticos(reglas, lote.model_dump())
        evaluaciones.append((lote, alertas))
        diagnosticos.extend((lote.lote_id, diag) for diag in diags)

    if args.mostrar_ast:
        _imprimir_ast(reglas)
    _imprimir_reporte(evaluaciones)
    if diagnosticos:
        _imprimir_diagnosticos(diagnosticos)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
