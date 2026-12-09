# Simulación de propagación en Mojo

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
correcto (idéntico a la implementación de R):

```
BURNED = 59080    ACTIVE = 596
```

---

## Contenido de esta carpeta

| Archivo | Descripción |
|--|--|
| `main.mojo` | Implementación en Mojo. |
| `benchmark.sh` | Benchmark con **≥ 20 corridas**; escribe `benchmark_results.txt`. |
| `setup.sh` | Activa el entorno de Mojo (vía pixi). Debe usarse con `source`. |
| `pixi.toml` | Definición del entorno (mojo + sysroot). |
| `pixi.lock` | Versiones fijadas/reproducibles del entorno. |
| `benchmark_results.txt` | Resultados del benchmark de Mojo. |
| `target/propagation` | Binario compilado (generado por `mojo build`). |

---

## Requisitos

Mojo **no tiene build nativo para Windows**: esta carpeta se ejecuta en **WSL2
(Ubuntu)**. El entorno se gestiona con **pixi** (<https://pixi.sh>).

| Componente | Versión usada |
|--|--|
| Mojo | 1.2.0 |
| pixi | última estable |
| Ubuntu | 26.04 (WSL2) |

El `pixi.toml` fija:

- `mojo >= 1.2.0, <2`
- `sysroot_linux-64 >= 2.34`  ← **obligatorio**
- `c-compiler >= 1.9`
- Canales: `conda.modular.com/max` y `conda-forge`; plataforma `linux-64`.

> **¿Por qué `sysroot_linux-64 >= 2.34`?** Sin glibc ≥ 2.34 el runtime de Mojo
> falla al enlazar con `undefined reference to 'dlerror@GLIBC_2.34'` (el sysroot
> por defecto de conda era 2.28). Fijar 2.34+ resuelve el problema.

---

## Configuración del entorno

1. **Habilitar WSL2** e instalar Ubuntu (desde PowerShell):

   ```powershell
   wsl --install -d Ubuntu
   ```

2. **Instalar pixi** dentro de WSL:

   ```bash
   curl -fsSL https://pixi.sh/install.sh | bash
   ```

3. **Instalar/crear el entorno** desde esta carpeta (`codigo_mojo`):

   ```bash
   pixi install
   ```

---

## Compilación y ejecución

Desde esta carpeta (`codigo_mojo`) en WSL:

Opción A — con el script de activación (recomendada):

```bash
source ./setup.sh                                   # deja `mojo` en el PATH
mkdir -p target
mojo build main.mojo -o target/propagation          # compilar (release)
./target/propagation                                # ejecutar
```

> `setup.sh` debe **ejecutarse con `source`** (no como `./setup.sh`), porque
> modifica el `PATH` de la sesión actual.

Opción B — sin `setup.sh`, usando pixi directamente:

```bash
pixi run mojo build main.mojo -o target/propagation
pixi run ./target/propagation
```

Opción C — desde PowerShell (situado en esta carpeta; WSL hereda el directorio
actual):

```powershell
wsl -d Ubuntu -- bash -lc "source ./setup.sh && mkdir -p target && mojo build main.mojo -o target/propagation && ./target/propagation"
```

Salida esperada (ejemplo; Mojo imprime un espacio tras `=`):

```
SIMULATION_SECONDS= 0.465924340
GRID= 500 x 500  STEPS= 200  BURNED= 59080  ACTIVE= 596
Vista final (cada caracter representa aproximadamente 10x10 celdas):
...
```

> El tiempo se mide con `std.time.perf_counter_ns` **exclusivamente** alrededor
> del bucle de simulación: no incluye inicialización, compilación, arranque del
> proceso ni la impresión de la vista.

---

## Benchmark

```bash
bash ./benchmark.sh        # 20 corridas (mínimo, por defecto)
bash ./benchmark.sh 50     # 50 corridas
```

O desde PowerShell (situado en esta carpeta):

```powershell
wsl -d Ubuntu -- bash ./benchmark.sh
```

- Compila una vez en release y ejecuta el binario N ≥ 20 veces.
- Lee `SIMULATION_SECONDS=` de cada corrida.
- Escribe **`benchmark_results.txt`** con la tabla por corrida y las estadísticas
  finales: promedio, mediana, desviación estándar, coeficiente de variación,
  mínimo/máximo, tiempo total del proceso y throughput (celdas/s).
- Rechaza menos de 20 corridas.

---

## Resultados de referencia

Hardware de la toma: Intel Core i5-1035G1 (4 núcleos / 8 hilos), 8 GB DDR4-2667,
Windows 11 Home 64-bit (Mojo sobre WSL2 Ubuntu). 20 corridas.

| Métrica | Mojo (bucles) |
|--|--:|
| Promedio de simulación (s) | 0,4659 |
| Mediana de simulación (s) | 0,4732 |
| Desviación estándar (s) | 0,0683 |
| Coeficiente de variación (%) | 14,65 |
| Mínimo / máximo (s) | 0,3616 / 0,5944 |
| Tiempo del proceso (s) | 0,6902 |
| Throughput (celdas/s) | 109.648.875 |
| Resultado (BURNED / ACTIVE) | 59080 / 596 |

Frente a la implementación de R vectorizada (≈3,26 s de promedio), Mojo resulta
≈7× más rápido en este problema. La comparación completa está en el README raíz
y en `../codigo_R/README.md`.

---

## Notas y limitaciones

- **Distinto sistema operativo:** Mojo corre en WSL2 (Ubuntu) porque no ofrece
  build nativo para Windows; R corre nativo en Windows. Se declara como
  limitación del benchmark.
- Se mide solo el bucle de simulación; no se incluye arranque, compilación ni
  impresión.
- Cada lenguaje se llevó a su forma óptima: en Mojo, los bucles explícitos los
  optimiza el compilador; en R, se vectoriza.

---