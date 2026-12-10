from std.time import perf_counter_ns
from std.sys import argv


comptime WIDTH = 500
comptime HEIGHT = 500
comptime STEPS = 200


def fmt2(x: Float64) -> String:
    var scaled = Int(x * 100.0 + 0.5)
    var whole = scaled // 100
    var frac = scaled % 100
    var frac_str = String(frac)
    if frac < 10:
        frac_str = "0" + frac_str
    return String(whole) + "." + frac_str


def simular_propagacion(filas: Int, cols: Int, pasos: Int) -> Tuple[Int, Float64]:
    var total = filas * cols
    var actual = List[Int]()
    var siguiente = List[Int]()
    for _ in range(total):
        actual.append(0)
        siguiente.append(0)

    var centro = (filas // 2) * cols + (cols // 2)
    actual[centro] = 1

    var inicio = perf_counter_ns()

    for _ in range(pasos):
        for f in range(filas):
            var fila_offset = f * cols
            for c in range(cols):
                var idx = fila_offset + c
                if actual[idx] == 1:
                    siguiente[idx] = 1
                    continue

                var vecinos_activos = 0
                if f > 0 and actual[(f - 1) * cols + c] == 1:
                    vecinos_activos += 1
                if f + 1 < filas and actual[(f + 1) * cols + c] == 1:
                    vecinos_activos += 1
                if c > 0 and actual[fila_offset + (c - 1)] == 1:
                    vecinos_activos += 1
                if c + 1 < cols and actual[fila_offset + (c + 1)] == 1:
                    vecinos_activos += 1

                if vecinos_activos >= 1:
                    siguiente[idx] = 1
                else:
                    siguiente[idx] = 0

        swap(actual, siguiente)

    var duracion_ms = Float64(perf_counter_ns() - inicio) / 1.0e6

    var activas = 0
    for idx in range(total):
        if actual[idx] == 1:
            activas += 1

    return (activas, duracion_ms)


def main() raises:
    var args = argv()
    var repeticiones = 1
    if len(args) > 1:
        if len(args) != 3 or args[1] != "--repeticiones":
            print("Uso: propagation [--repeticiones N]")
            return
        repeticiones = Int(args[2])
        if repeticiones < 1:
            print("--repeticiones debe ser al menos 1")
            return

    var tiempos = List[Float64]()
    for repeticion in range(1, repeticiones + 1):
        var resultado = simular_propagacion(WIDTH, HEIGHT, STEPS)
        var activas = resultado[0]
        var tiempo_ms = resultado[1]
        tiempos.append(tiempo_ms)
        print("Mojo - Ejecución " + String(repeticion) + "/" + String(repeticiones) +
              " | Celdas activas: " + String(activas) +
              " | Tiempo: " + fmt2(tiempo_ms) + " ms")

    var suma = 0.0
    for i in range(len(tiempos)):
        suma += tiempos[i]
    var promedio = suma / Float64(repeticiones)
    print("Promedio Mojo (" + String(repeticiones) + " ejecuciones): " + fmt2(promedio) + " ms")
