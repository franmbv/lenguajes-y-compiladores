# Propagación determinista en R

Autómata celular sobre una malla de **500 × 500** durante **200** pasos. Cada
celda está activa o inactiva:

- Una celda activa permanece activa.
- Una celda inactiva se activa si al menos uno de sus cuatro vecinos ortogonales
  (arriba, abajo, izquierda o derecha, nunca en diagonal) estaba activo en el
  paso anterior.

Se parte de una única celda activa en el centro, así que el resultado es siempre el mismo que en las versiones de Python, Rust y Mojo:

```
80401 celdas activas
```

## Archivos

| Archivo | Descripción |
|--|--|
| `main.R` | Implementación principal, vectorizada. |
| `main_bucles.R` | Versión alternativa con bucles anidados y el mismo resultado. |
| `benchmark.R` | Ejecuta ≥ 20 corridas y escribe `benchmark_results.txt`. |
| `benchmark_results.txt` | Resultados del benchmark. |

`main.R` trabaja sobre el vector completo de la malla (vecinos por
desplazamientos, bordes con máscaras y combinación booleana en bloque) en lugar
de recorrer celda por celda.

## Requisitos

- **R 4.6.2** (probado con esta versión). No se requieren paquetes externos: usa
  solo R base, incluido `compiler::enableJIT(3)`.
- `Rscript` en el `PATH`, o la ruta completa de tu instalación.

Ejemplo de ruta en Windows: `C:\Program Files\R\R-4.6.2\bin\Rscript.exe`
(ajusta `R-x.y.z` a la versión instalada). Si añades
`C:\Program Files\R\R-4.6.2\bin` al `PATH`, puedes invocar solo `Rscript`.

## Ejecución

Desde esta carpeta (`codigo_R`):

```powershell
Rscript main.R                       # 1 ejecución
Rscript main.R --repeticiones 5      # 5 ejecuciones + promedio
```

Si `Rscript` no está en el `PATH`:

```powershell
& "C:\Program Files\R\R-4.6.2\bin\Rscript.exe" main.R --repeticiones 5
```

Salida esperada:

```
R - Ejecución 1/5 | Celdas activas: 80401 | Tiempo: 1930.00 ms
R - Ejecución 2/5 | Celdas activas: 80401 | Tiempo: 2100.00 ms
...
Promedio R (5 ejecuciones): 2050.00 ms
```

Para la versión alternativa con bucles anidados:

```powershell
Rscript main_bucles.R
```

El tiempo se mide con `proc.time()` (reloj `elapsed`) solo alrededor del bucle
de simulación: no incluye inicialización, arranque de R ni impresión.

## Benchmark

```powershell
Rscript benchmark.R            # 20 corridas (mínimo)
Rscript benchmark.R --runs 30  # 30 corridas
```

El script ejecuta `main.R` con `Rscript --vanilla` en un proceso separado
pidiendo N ≥ 20 repeticiones y escribe en `benchmark_results.txt` la tabla por
corrida junto con promedio, mediana, desviación estándar, coeficiente de
variación, mínimo/máximo, tiempo total y throughput.

## Resultados de referencia

Se agrego una version del mismo script denominada `main_bucles.R` donde el codigo
no utiliza vectorizacion sino bucles anidados, lo cual es tambien una comparativa importante
ya que R por su estructura interna como lenguaje es mucho menos eficiente usando bucles que vectorizacion

Hardware de la toma: Intel Core i5-1035G1 (4 núcleos / 8 hilos), 8 GB
DDR4-2667, Windows 11 Home 64-bit. 20 corridas.

| Métrica | R |
|--|--:|
| Promedio de simulación (s) | 2,1265 |
| Mediana de simulación (s) | 2,1200 |
| Desviación estándar (s) | 0,1104 |
| Coeficiente de variación (%) | 5,19 |
| Mínimo / máximo (s) | 1,9300 / 2,3800 |
| Tiempo total del proceso, 20 corridas (s) | 42,9631 |
| Throughput (celdas/s) | 23.575.717 |
| Resultado (celdas activas) | 80401 |
