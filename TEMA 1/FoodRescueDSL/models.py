"""Esquema de validación de datos de lotes de alimentos con Pydantic."""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field


class LoteAlimento(BaseModel):
    """Representa un lote donado validado física y sanitariamente."""

    model_config = ConfigDict(extra="forbid")

    lote_id: str = Field(..., min_length=1)
    alimento: str = Field(..., min_length=1)
    categoria: str = Field(..., min_length=1)
    cantidad_kg: float = Field(..., gt=0)
    dias_para_vencer: int = Field(..., ge=0)
    dias_cobertura: float = Field(..., ge=0)
    requiere_frio: bool
    temperatura_actual: float = Field(..., ge=-40.0, le=60.0)
    empaque_integro: bool


def cargar_lotes_desde_json(ruta: str | Path) -> list[LoteAlimento]:
    """Carga y valida una lista de lotes desde un archivo JSON en UTF-8."""
    contenido = Path(ruta).read_text(encoding="utf-8")
    datos = json.loads(contenido)
    if not isinstance(datos, list):
        raise ValueError("El archivo JSON de lotes debe contener una lista de objetos.")
    return [LoteAlimento.model_validate(item) for item in datos]
