# VERSIÓN DE REFERENCIA (NO es la principal): simulación determinista con bucles
# anidados. Se conserva solo para la defensa, para mostrar el contraste de
# rendimiento frente a la versión vectorizada de main.R. Mismo modelo y mismo
# resultado (80401) que main.R, Python y Rust.

invisible(compiler::enableJIT(3))

WIDTH <- 500L
HEIGHT <- 500L
STEPS <- 200L

simular_propagacion <- function(filas = WIDTH, cols = HEIGHT, pasos = STEPS) {
    n <- filas * cols
    actual <- integer(n)
    siguiente <- integer(n)
    actual[(filas %/% 2L) * cols + (cols %/% 2L) + 1L] <- 1L

    inicio <- proc.time()[["elapsed"]]

    for (paso in seq_len(pasos)) {
        for (f in 0:(filas - 1L)) {
            offset <- f * cols
            for (c in 0:(cols - 1L)) {
                idx <- offset + c + 1L
                if (actual[idx] == 1L) {
                    siguiente[idx] <- 1L
                    next
                }

                vecinos <- 0L
                if (f > 0L && actual[(f - 1L) * cols + c + 1L] == 1L) vecinos <- vecinos + 1L
                if (f + 1L < filas && actual[(f + 1L) * cols + c + 1L] == 1L) vecinos <- vecinos + 1L
                if (c > 0L && actual[offset + (c - 1L) + 1L] == 1L) vecinos <- vecinos + 1L
                if (c + 1L < cols && actual[offset + (c + 1L) + 1L] == 1L) vecinos <- vecinos + 1L

                siguiente[idx] <- if (vecinos >= 1L) 1L else 0L
            }
        }
        tmp <- actual
        actual <- siguiente
        siguiente <- tmp
    }

    duracion_ms <- (proc.time()[["elapsed"]] - inicio) * 1000

    list(activas = sum(actual == 1L), ms = duracion_ms)
}

main <- function() {
    args <- commandArgs(trailingOnly = TRUE)
    repeticiones <- 1L
    i <- 1L
    while (i <= length(args)) {
        if (args[i] == "--repeticiones") {
            if (i == length(args)) stop("Falta el valor para --repeticiones")
            repeticiones <- as.integer(args[i + 1L])
            i <- i + 2L
        } else {
            stop("Uso: Rscript main_bucles.R [--repeticiones N]")
        }
    }
    if (is.na(repeticiones) || repeticiones < 1L) {
        stop("--repeticiones debe ser al menos 1")
    }

    tiempos <- numeric(repeticiones)
    for (repeticion in seq_len(repeticiones)) {
        resultado <- simular_propagacion()
        tiempos[repeticion] <- resultado$ms
        cat(sprintf("R (bucles) - Ejecución %d/%d | Celdas activas: %d | Tiempo: %.2f ms\n",
                    repeticion, repeticiones, resultado$activas, resultado$ms))
    }
    cat(sprintf("Promedio R (bucles) (%d ejecuciones): %.2f ms\n", repeticiones, mean(tiempos)))
}

main()
