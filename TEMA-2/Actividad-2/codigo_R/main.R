# Simulación de propagación determinista en cuadrícula 2D (autómata celular).
# Mismo modelo que las implementaciones de Python y Rust: una celda activa
# permanece activa y una celda inactiva se activa si al menos uno de sus cuatro
# vecinos ortogonales estaba activo en el paso anterior. Resultado: 80401.
#
# Uso:
#   Rscript main.R                       # 1 ejecución
#   Rscript main.R --repeticiones 5      # 5 ejecuciones + promedio

invisible(compiler::enableJIT(3))

WIDTH <- 500L
HEIGHT <- 500L
STEPS <- 200L

simular_propagacion <- function(filas = WIDTH, cols = HEIGHT, pasos = STEPS) {
    n <- filas * cols
    actual <- logical(n)
    actual[(filas %/% 2L) * cols + (cols %/% 2L) + 1L] <- TRUE

    # Posiciones de la primera y última columna (para no "envolver" filas).
    first_col <- seq.int(1L, n, by = cols)
    last_col <- seq.int(cols, n, by = cols)

    inicio <- proc.time()[["elapsed"]]

    for (paso in seq_len(pasos)) {
        arriba <- c(logical(cols), actual[seq_len(n - cols)])
        abajo <- c(actual[seq.int(cols + 1L, n)], logical(cols))
        izquierda <- c(FALSE, actual[seq_len(n - 1L)])
        derecha <- c(actual[seq.int(2L, n)], FALSE)
        izquierda[first_col] <- FALSE
        derecha[last_col] <- FALSE

        actual <- actual | arriba | abajo | izquierda | derecha
    }

    duracion_ms <- (proc.time()[["elapsed"]] - inicio) * 1000

    list(activas = sum(actual), ms = duracion_ms)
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
            stop("Uso: Rscript main.R [--repeticiones N]")
        }
    }
    if (is.na(repeticiones) || repeticiones < 1L) {
        stop("--repeticiones debe ser al menos 1")
    }

    tiempos <- numeric(repeticiones)
    for (repeticion in seq_len(repeticiones)) {
        resultado <- simular_propagacion()
        tiempos[repeticion] <- resultado$ms
        cat(sprintf("R - Ejecución %d/%d | Celdas activas: %d | Tiempo: %.2f ms\n",
                    repeticion, repeticiones, resultado$activas, resultado$ms))
    }
    cat(sprintf("Promedio R (%d ejecuciones): %.2f ms\n", repeticiones, mean(tiempos)))
}

main()
