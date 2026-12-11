import argparse
import statistics
import time
from pathlib import Path

import numpy as np


def guardar_resultados(resultados: list[str]) -> None:
    archivo = Path(__file__).with_name("benchmark_results.txt")
    archivo.write_text("\n".join(resultados) + "\n", encoding="utf-8")


def imprimir_mapa(grid: np.ndarray, out_filas: int = 25, out_cols: int = 50) -> None:
    filas, cols = grid.shape
    paso_f = max(1, filas // out_filas)
    paso_c = max(1, cols // out_cols)
    muestra = grid[::paso_f, ::paso_c]
    for fila in muestra:
        print("".join("#" if celda else "." for celda in fila))
    print("-" * out_cols)


def simular_propagacion(
    filas: int = 500,
    cols: int = 500,
    pasos: int = 200,
    mostrar_pasos: bool = False,
    cada_pasos: int = 40,
) -> tuple[int, float]:
    actual = np.zeros((filas, cols), dtype=np.bool_)
    siguiente = np.empty_like(actual)

    actual[filas // 2, cols // 2] = True

    inicio = time.perf_counter()

    for paso in range(1, pasos + 1):
        np.copyto(siguiente, actual)
        np.logical_or(siguiente[1:, :], actual[:-1, :], out=siguiente[1:, :])
        np.logical_or(siguiente[:-1, :], actual[1:, :], out=siguiente[:-1, :])
        np.logical_or(siguiente[:, 1:], actual[:, :-1], out=siguiente[:, 1:])
        np.logical_or(siguiente[:, :-1], actual[:, 1:], out=siguiente[:, :-1])

        actual, siguiente = siguiente, actual

        if mostrar_pasos and (paso % cada_pasos == 0 or paso == pasos):
            activas_paso = int(np.count_nonzero(actual))
            print(f"Paso {paso}/{pasos} - Activas: {activas_paso}")
            imprimir_mapa(actual)

    duracion_ms = (time.perf_counter() - inicio) * 1000.0
    activas = int(np.count_nonzero(actual))
    return activas, duracion_ms


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Simula la propagación en una cuadrícula 2D.")
    parser.add_argument(
        "--repeticiones",
        type=int,
        default=1,
        help="cantidad de ejecuciones para calcular el promedio (predeterminado: 1)",
    )
    parser.add_argument(
        "--visualizar",
        action="store_true",
        help="muestra una cuadrícula reducida cada 40 pasos; no usar para medir tiempos",
    )
    argumentos = parser.parse_args()

    if argumentos.repeticiones < 1:
        parser.error("--repeticiones debe ser al menos 1")
    if argumentos.visualizar and argumentos.repeticiones > 1:
        parser.error("--visualizar no se puede combinar con varias repeticiones")

    tiempos_ms = []
    resultados = []
    for repeticion in range(1, argumentos.repeticiones + 1):
        total_activas, tiempo_ms = simular_propagacion(
            mostrar_pasos=argumentos.visualizar,
            cada_pasos=40,
        )
        tiempos_ms.append(tiempo_ms)
        resultado = (
            f"Python + NumPy - Ejecución {repeticion}/{argumentos.repeticiones} "
            f"| Celdas activas: {total_activas} | Tiempo: {tiempo_ms:.2f} ms"
        )
        print(resultado)
        resultados.append(resultado)

    promedio_ms = statistics.fmean(tiempos_ms)
    promedio = (
        f"Promedio Python + NumPy ({argumentos.repeticiones} ejecuciones): "
        f"{promedio_ms:.2f} ms"
    )
    print(promedio)
    resultados.append(promedio)
    guardar_resultados(resultados)