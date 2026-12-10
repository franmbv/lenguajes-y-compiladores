# Propagación determinista en Mojo

Autómata celular sobre una malla de **500 × 500** durante **200** pasos. Cada
celda está activa o inactiva:

- Una celda activa permanece activa.
- Una celda inactiva se activa si al menos uno de sus cuatro vecinos ortogonales
  (arriba, abajo, izquierda o derecha, nunca en diagonal) estaba activo en el
  paso anterior.

Se parte de una única celda activa en el centro, sin azar de por medio por lo que el resultado es siempre el mismo que en las versiones de Python, Rust y R:

```
80401 celdas activas
```

## Archivos

| Archivo | Descripción |
|--|--|
| `main.mojo` | Implementación en Mojo. |
| `setup.sh` | Activa el entorno de Mojo mediante pixi. Se usa con `source`. |
| `benchmark.sh` | Ejecuta ≥ 20 corridas y escribe `benchmark_results.txt`. |
| `pixi.toml` | Definición del entorno. |
| `pixi.lock` | Versiones fijas del entorno. |
| `benchmark_results.txt` | Resultados del benchmark. |

## Requisitos

Mojo no tiene build nativo para Windows, por lo que esta carpeta se ejecuta en
**WSL2 (Ubuntu)**. El entorno se gestiona con **pixi** (<https://pixi.sh>).

| Componente | Versión |
|--|--|
| Mojo | 1.2.0 |
| pixi | última estable |
| Ubuntu | 26.04 (WSL2) |

El `pixi.toml` fija `mojo >= 1.2.0, <2`, `sysroot_linux-64 >= 2.34`,
`c-compiler >= 1.9` y usa los canales `conda.modular.com/max` y `conda-forge`
sobre la plataforma `linux-64`.

## Preparar el entorno

1. Instala WSL2 con Ubuntu (desde PowerShell):

   ```powershell
   wsl --install -d Ubuntu
   ```

2. Instala pixi dentro de WSL:

   ```bash
   curl -fsSL https://pixi.sh/install.sh | bash
   ```

3. Crea el entorno desde esta carpeta (`codigo_mojo`):

   ```bash
   pixi install
   ```

## Compilar y ejecutar

Desde esta carpeta (`codigo_mojo`) en WSL.

**Opción A — con el script de activación (recomendada):**

```bash
source ./setup.sh                                   # pone mojo en el PATH
mkdir -p target
mojo build main.mojo -o target/propagation          # compila en release
./target/propagation                                # 1 ejecución
./target/propagation --repeticiones 5               # 5 ejecuciones + promedio
```

`setup.sh` debe ejecutarse con `source` para que el cambio de `PATH` afecte a la
sesión actual.

**Opción B — directamente con pixi:**

```bash
pixi run mojo build main.mojo -o target/propagation
pixi run ./target/propagation --repeticiones 5
```

**Opción C — desde PowerShell (situado en esta carpeta):**

```powershell
wsl -d Ubuntu -- bash -lc "source ./setup.sh && mkdir -p target && mojo build main.mojo -o target/propagation && ./target/propagation --repeticiones 5"
```

Salida esperada:

```
Mojo - Ejecución 1/5 | Celdas activas: 80401 | Tiempo: 404.45 ms
Mojo - Ejecución 2/5 | Celdas activas: 80401 | Tiempo: 428.72 ms
...
Promedio Mojo (5 ejecuciones): 439.52 ms
```

El tiempo se mide con `std.time.perf_counter_ns` solo alrededor del bucle de
simulación: no incluye inicialización, compilación, arranque del proceso ni
impresión.

## Benchmark

```bash
bash ./benchmark.sh        # 20 corridas (mínimo)
bash ./benchmark.sh 50     # 50 corridas
```

Desde PowerShell (situado en esta carpeta):

```powershell
wsl -d Ubuntu -- bash ./benchmark.sh
```

El script compila una vez en release, ejecuta el binario una sola vez con
`--repeticiones N` y escribe en `benchmark_results.txt` la tabla por corrida
junto con promedio, mediana, desviación estándar, coeficiente de variación,
mínimo/máximo, tiempo total y throughput. Requiere N ≥ 20.

## Resultados de referencia

Hardware de la toma: Intel Core i5-1035G1 (4 núcleos / 8 hilos), 8 GB
DDR4-2667, Windows 11 Home 64-bit (Mojo sobre WSL2 Ubuntu). 20 corridas.

| Métrica | Mojo |
|--|--:|
| Promedio de simulación (s) | 0,4507 |
| Mediana de simulación (s) | 0,4273 |
| Desviación estándar (s) | 0,0666 |
| Coeficiente de variación (%) | 14,77 |
| Mínimo / máximo (s) | 0,3936 / 0,6843 |
| Tiempo total del proceso, 20 corridas (s) | 9,3070 |
| Throughput (celdas/s) | 112.859.575 |
| Resultado (celdas activas) | 80401 |
