# Simulación de propagación en R

Autómata celular de incendio/propagación sobre una malla de **500 × 500** celdas
durante **200** pasos. Cada celda puede estar:

| Carácter | Estado | Significado |
|:--:|--|--|
| `.` | `0` | Sin quemar |
| `#` | `1` | Frente activo (arde un solo paso) |
| `+` | `2` | Quemada (inerte) |

Reglas por paso:

- Una celda activa (`1`) pasa a quemada (`2`).
- Una celda quemada (`2`) permanece quemada.
- Una celda sin quemar (`0`) con `k` vecinos activos (arriba/abajo/izquierda/derecha,
  **no** en diagonal) se enciende con probabilidad `p = 1 - (1 - 0.62)^k`.
- Si no se enciende, permanece sin quemar.

Parámetros: semilla `2026`; LCG `state = (state * 48271) mod 2147483647`,
consumido solo en las celdas que pueden arder y en el mismo orden. Resultado
correcto (idéntico a la implementación de Mojo):

```
BURNED = 59080    ACTIVE = 596
```

---

## Contenido de esta carpeta

| Archivo | Descripción |
|--|--|
| `main.R` | Implementación **principal y vectorizada** (forma idiomática de R). |
| `main_bucles.R` | Versión de **referencia** con bucles anidados (intencionalmente lenta). |
| `benchmark.R` | Benchmark con **≥ 20 corridas**; escribe `benchmark_results.txt`. |
| `benchmark_results.txt` | Resultados del benchmark de R. |

`main.R` opera sobre el vector completo de la malla (conteo de vecinos por
desplazamientos, máscaras de borde y asignación en bloque) en lugar de recorrer
celda por celda. Producen el mismo resultado que `main_bucles.R`, pero la versión
vectorizada es **~22× más rápida** (≈72 s → ≈3,26 s).

---

## Requisitos

- **R 4.6.2** (probado con esta versión). No se requieren paquetes externos: solo
  R base (usa `compiler::enableJIT(3)`, incluido en R base).
- `Rscript` en el `PATH`, o usar la ruta completa de tu instalación.

> Ejemplo de ruta en Windows: `C:\Program Files\R\R-4.6.2\bin\Rscript.exe`
> (ajusta la versión `R-x.y.z` a la que tengas instalada). Puedes añadir
> `C:\Program Files\R\R-4.6.2\bin` al `PATH` para invocar solo `Rscript`.

---

## Ejecución

Desde esta carpeta (`codigo_R`):

```powershell
Rscript main.R
```

Si `Rscript` no está en el `PATH`:

```powershell
& "C:\Program Files\R\R-4.6.2\bin\Rscript.exe" main.R
```

Salida esperada (ejemplo):

```
SIMULATION_SECONDS=3.259500000
GRID=500x500 STEPS=200 BURNED=59080 ACTIVE=596
Vista final (cada caracter representa aproximadamente 10x10 celdas):
...
```

Versión de referencia con bucles anidados (solo para contraste en la defensa):

```powershell
Rscript main_bucles.R
```

> El tiempo (`SIMULATION_SECONDS`) se mide con `proc.time()` (reloj `elapsed`)
> **exclusivamente** alrededor del bucle de simulación: no incluye
> inicialización, arranque de R ni la impresión de la vista.

---

## Benchmark

```powershell
Rscript benchmark.R            # 20 corridas (mínimo)
Rscript benchmark.R --runs 30  # 30 corridas
```

- Ejecuta `main.R` con `Rscript --vanilla` en **procesos separados** N ≥ 20 veces.
- Lee la línea `SIMULATION_SECONDS=` de cada corrida.
- Escribe **`benchmark_results.txt`** con la tabla por corrida y las estadísticas
  finales: promedio, mediana, desviación estándar, coeficiente de variación,
  mínimo/máximo, tiempo total del proceso y throughput (celdas/s).
- Rechaza menos de 20 corridas (requisito para una estadística fiable).

---

## Resultados de referencia

Hardware de la toma: Intel Core i5-1035G1 (4 núcleos / 8 hilos), 8 GB DDR4-2667,
Windows 11 Home 64-bit. 20 corridas.

| Métrica | R (vectorizado) |
|--|--:|
| Promedio de simulación (s) | 3,2595 |
| Mediana de simulación (s) | 3,0850 |
| Desviación estándar (s) | 0,5136 |
| Coeficiente de variación (%) | 15,76 |
| Mínimo / máximo (s) | 2,55 / 4,36 |
| Tiempo del proceso (s) | 3,8226 |
| Throughput (celdas/s) | 15.702.104 |
| Resultado (BURNED / ACTIVE) | 59080 / 596 |

Frente a la implementación de Mojo (≈0,47 s de promedio), R resulta ≈7× más
lento en este problema. La comparación completa está en el README raíz y en
`../codigo_mojo/README.md`.

---

## Notas

- Se mide solo el bucle de simulación; no se incluye arranque, compilación ni
  impresión.
- Cada lenguaje se llevó a su forma óptima: en R, vectorizar es lo idiomático y
  rápido; en Mojo, los bucles explícitos los optimiza el compilador.

---