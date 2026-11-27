# FoodRescueDSL

Prototipo de **Lenguaje Específico de Dominio (DSL)** para la materia *Lenguajes y Compiladores*, orientado al rescate, control térmico y redistribución solidaria de alimentos perecederos en bancos de alimentos y comedores comunitarios (ODS 2 Hambre Cero y Meta 12.3).

## Flujo de Compilación e Interpretación

```text
reglas_rescate.dsl ─▶ grammar.lark (Lark LALR) ─▶ parser.py (Transformer) ─▶ ast_nodes.py (AST)
                                                                                   │
data/lotes_alimentos.json ─▶ models.py (Pydantic) ─────────────────────────────────▼
                                                                           interpreter.py ─▶ Plan de Rescate
```

## Estructura del Proyecto

- `grammar.lark`: Gramática formal EBNF sin ambigüedades (`Y` con mayor precedencia que `O`).
- `ast_nodes.py`: Nodos inmutables (`Regla`, `OperacionLogica`, `Comparacion`, `Variable`, `Literal`) desacoplados de Lark.
- `parser.py`: Analizador sintáctico con `Lark(..., parser="lalr")` y `Transformer` al AST.
- `interpreter.py`: Evaluador recursivo sobre el AST con cortocircuito lógico, validación estricta de tipos y trazabilidad auditable (sin `eval()`).
- `models.py`: Validación sanitaria y física de lotes con Pydantic (`LoteAlimento`).
- `reglas_rescate.dsl`: Reglas humanitarias editables sin tocar código Python.
- `data/lotes_alimentos.json`: Dataset con 12 lotes variados (`705.5 kg` totales).
- `main.py`: CLI que genera el plan priorizado de rescate y el resumen de impacto.
- `tests/test_dsl.py`: Suite de pruebas automatizadas con `pytest`.

## Instalación y Uso

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Ejecutar el motor de rescate:

```powershell
.\.venv\Scripts\python.exe main.py
```

Inspeccionar el AST generado junto al reporte:

```powershell
.\.venv\Scripts\python.exe main.py --mostrar-ast
```

Ejecutar las pruebas unitarias:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

## Demostración en Vivo Sugerida

1. Ejecuta `.\.venv\Scripts\python.exe main.py` y observa que el lote `LOT-005` (*Tomates maduros*, `72.0 kg`, vence en 3 días) permanece en almacenamiento estándar.
2. En `reglas_rescate.dsl`, cambia `dias_para_vencer <= 2` por `dias_para_vencer <= 4` en la Regla 3.
3. Vuelve a ejecutar `main.py` sin tocar código Python: `LOT-005` pasa automáticamente a `[RESCATE-HOY]`.
