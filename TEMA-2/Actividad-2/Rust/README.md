# Simulación de propagación 2D: Rust

Esta versión recorre explícitamente las celdas de una cuadrícula de 500 × 500
durante 200 pasos. Una celda permanece activa si ya lo estaba o se activa si
alguno de sus cuatro vecinos ortogonales estaba activo en el paso anterior.

## Requisitos

- El compilador `rustc` con soporte para la edición 2021. No se necesita Cargo
  ni dependencias externas.
- Windows PowerShell para los comandos siguientes, que se ejecutan desde la
  raíz del repositorio.

Compruebe el compilador desde la raíz del repositorio:

```powershell
rustc --version
```

## Compilar y ejecutar una vez

Compile en modo optimizado:

```powershell
rustc --edition=2021 -C opt-level=3 "TEMA-2\Actividad-2\Rust\simulacion.rs" -o "TEMA-2\Actividad-2\Rust\simulacion.exe"
& ".\TEMA-2\Actividad-2\Rust\simulacion.exe"
```

La compilación se realiza una sola vez y no forma parte del tiempo que imprime
el programa. En otros sistemas, el ejecutable generado se llama `simulacion`
(sin `.exe`).

La salida debe incluir **80 401 celdas activas**. La regla mantiene activas
las celdas ya activas y activa una celda si alguno de sus cuatro vecinos
ortogonales estaba activo en el paso anterior. Los bordes no se conectan.

## Ejecutar varias repeticiones y calcular el promedio

El argumento `--repeticiones 5` ejecuta la simulación cinco veces dentro del
mismo proceso. El programa muestra cada duración y calcula el promedio:

```powershell
& ".\TEMA-2\Actividad-2\Rust\simulacion.exe" --repeticiones 5
```

La salida final será similar a `Promedio Rust (5 ejecuciones): XX.XX ms`.
Usa el valor real que imprima tu programa. La compilación queda fuera del
cronómetro; cada duración mide la simulación y excluye la inicialización de
los vectores y el conteo final.

Además de mostrar los resultados en consola, el programa los guarda en
`benchmark_results.txt` junto al ejecutable. El archivo incluye el tiempo de
cada repetición y el promedio, y se reemplaza al volver a ejecutar el programa.

## Medición de esta implementación

Registra CPU, RAM instalada, sistema operativo y versión de `rustc`. En
Windows puedes consultar:

```powershell
Get-CimInstance Win32_OperatingSystem | Select-Object -ExpandProperty Caption
Get-CimInstance Win32_Processor | Select-Object -ExpandProperty Name
[math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 2)
rustc --version
```

## Léxico y sintaxis usados

- Identificadores sensibles a mayúsculas; los nombres de este programa
  comienzan con letra o `_`.
- Palabras clave usadas: `use`, `fn`, `let`, `mut`, `for`, `in`, `if`, `else`,
  `match`, `return`.
- Tipos y literales: `usize`, `u8`, `f64`, enteros, flotantes y cadenas.
- Operadores usados: `=`, `+=`, `>=`, `==`, `&`, `->`, `..`, `::`.
- Los bloques se delimitan con `{}` y las instrucciones con `;`; los
  comentarios de línea comienzan con `//`.

Gramática esquemática de las estructuras empleadas:

```text
funcion   ::= "fn" IDENTIFICADOR "(" parametros? ")" ("->" tipo)? BLOQUE
ciclo     ::= "for" IDENTIFICADOR "in" expresion BLOQUE
condicion ::= "if" expresion BLOQUE ("else" BLOQUE)?
```

La lista anterior describe las palabras clave y construcciones presentes en
este programa; no es el inventario completo de las palabras reservadas de Rust.
