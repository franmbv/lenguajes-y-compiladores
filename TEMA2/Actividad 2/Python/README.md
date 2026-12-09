# Simulación de propagación 2D: Python + NumPy

Esta versión simula una cuadrícula de 500 × 500 durante 200 pasos. Una celda
permanece activa si ya lo estaba o se activa si algún vecino ortogonal estaba
activo en el paso anterior.

## Requisitos e instalación

- Python 3.9 o posterior.
- NumPy, instalado desde `requirements.txt`.
- Los comandos siguientes están escritos para PowerShell y se ejecutan desde
  la raíz del repositorio.

```powershell
python --version
python -m pip install -r "TEMA2\Actividad 2\Python\requirements.txt"
```

## Ejecutar

Una ejecución normal:

```powershell
python "TEMA2\Actividad 2\Python\simulacionpy.py"
```

La respuesta esperada es **80 401 celdas activas**. Para ver una representación
reducida de la cuadrícula cada 40 pasos:

```powershell
python "TEMA2\Actividad 2\Python\simulacionpy.py" --visualizar
```

No uses `--visualizar` para medir tiempos: imprimir la cuadrícula añade trabajo
que no forma parte de la simulación cronometrada.

## Medir varias ejecuciones y el promedio

Usa `--repeticiones 5` para ejecutar la simulación cinco veces en el mismo
proceso. El programa imprime el tiempo de cada ejecución y calcula el promedio
con `statistics.fmean`:

```powershell
python "TEMA2\Actividad 2\Python\simulacionpy.py" --repeticiones 5
```

Al final verás una línea similar a:

```text
Promedio Python + NumPy (5 ejecuciones): XX.XX ms
```

El número exacto depende del equipo. No copies `XX.XX`: usa el promedio que
imprima tu ejecución. El cronómetro de cada repetición mide los pasos de
propagación; excluye la creación inicial de los arreglos, el conteo final, la
carga de Python/NumPy y el arranque del proceso.

## Medición de esta implementación

Registra CPU, RAM instalada, sistema operativo y versiones de Python y NumPy.
En Windows puedes consultar:

```powershell
Get-CimInstance Win32_OperatingSystem | Select-Object -ExpandProperty Caption
Get-CimInstance Win32_Processor | Select-Object -ExpandProperty Name
[math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 2)
python --version
python -m pip show numpy
```

Ejecuta cinco repeticiones y registra los tiempos, el promedio y la memoria
pico. Mide esta última con una herramienta externa e indica cuál utilizaste;
el programa no la calcula. Completa la tabla con tus propias mediciones:

| Implementación | CPU, RAM y SO | Tiempos individuales (ms) | Promedio (ms) | Memoria pico (MB) |
|---|---|---|---:|---:|
| Python + NumPy | Completar | 1: __; 2: __; 3: __; 4: __; 5: __ | __ | __ |

El promedio es la suma de los tiempos dividida entre cinco. El programa lo
calcula automáticamente, así que no hay que promediar los tiempos a mano.

## Enfoque de la implementación

NumPy aplica operaciones vectorizadas sobre los arreglos, evitando recorrer
cada celda con bucles escritos en Python. El trabajo sigue siendo proporcional
a `pasos × filas × columnas`; NumPy ejecuta las operaciones sobre los arreglos
en código nativo.

## Léxico y sintaxis presentes en el programa

- Identificadores sensibles a mayúsculas, como `actual` y `simular_propagacion`.
- Palabras clave usadas: `import`, `as`, `def`, `for`, `in`, `if`, `return`.
- Literales: enteros, flotantes, booleanos (`True`) y cadenas.
- Operadores y delimitadores: `=`, `//`, `>=`, `+`, `()`, `[]`, `,`, `:`.
- La indentación delimita los bloques; `#` inicia comentarios.

```text
funcion   ::= "def" IDENTIFICADOR "(" parametros? ")" ":" BLOQUE
ciclo     ::= "for" IDENTIFICADOR "in" expresion ":" BLOQUE
condicion ::= "if" expresion ":" BLOQUE
```