# Simulación de propagación en cuadrícula 2D (autómata celular de incendio).
# Versión VECTORIZADA (forma idiomática de R): en lugar de recorrer celda por
# celda con bucles anidados, en cada paso se aplican operaciones sobre el vector
# completo de la malla. El modelo es idéntico al de las otras implementaciones
# (misma semilla, mismo LCG, mismas reglas) y produce el mismo resultado.

invisible(compiler::enableJIT(3))

WIDTH <- 500L
HEIGHT <- 500L
STEPS <- 200L
IGNITION_PROBABILITY <- 0.62
RANDOM_MODULUS <- 2147483647

run_simulation <- function() {
    n <- WIDTH * HEIGHT
    current <- integer(n)

    random_state <- 2026
    current[(HEIGHT %/% 2L) * WIDTH + (WIDTH %/% 2L) + 1L] <- 1L

    # Posiciones de la primera y última columna (para no "envolver" filas).
    first_col <- seq.int(1L, n, by = WIDTH)
    last_col <- seq.int(WIDTH, n, by = WIDTH)

    start <- proc.time()[["elapsed"]]

    for (step in 0:(STEPS - 1L)) {
        burning <- current == 1L

        # Recuento de vecinos ardientes mediante desplazamientos del vector
        # (arriba/abajo = +-WIDTH, izquierda/derecha = +-1), todo vectorizado.
        up <- c(logical(WIDTH), burning[seq_len(n - WIDTH)])
        down <- c(burning[seq.int(WIDTH + 1L, n)], logical(WIDTH))
        left <- c(FALSE, burning[seq_len(n - 1L)])
        right <- c(burning[seq.int(2L, n)], FALSE)
        left[first_col] <- FALSE
        right[last_col] <- FALSE

        neighbors <- up + down + left + right

        # Transición de estados base: el frente ardiente (1) pasa a quemado (2);
        # las quemadas (2) se mantienen; las vacías (0) quedan 0 salvo ignición.
        next_state <- current
        next_state[burning] <- 2L

        can_ignite <- current == 0L & neighbors > 0L
        idx <- which(can_ignite)  # índices en orden de fila->columna (row-major)

        if (length(idx) > 0L) {
            nd <- length(idx)
            draws <- numeric(nd)
            state <- random_state
            # LCG idéntico al original, consumido solo en las celdas que pueden
            # arder y en el mismo orden, por lo que la secuencia es la misma.
            for (t in seq_len(nd)) {
                state <- (state * 48271) %% RANDOM_MODULUS
                draws[t] <- state / RANDOM_MODULUS
            }
            random_state <- state
            chance <- 1 - (1 - IGNITION_PROBABILITY)^neighbors[idx]
            next_state[idx] <- as.integer(draws < chance)
        }

        current <- next_state
    }

    elapsed <- proc.time()[["elapsed"]] - start

    burned <- sum(current == 2L)
    active <- sum(current == 1L)
    list(seconds = elapsed, burned = burned, active = active, grid = current)
}

result <- run_simulation()

cat(sprintf("SIMULATION_SECONDS=%.9f\n", result$seconds))
cat(sprintf("GRID=%dx%d STEPS=%d BURNED=%d ACTIVE=%d\n",
            WIDTH, HEIGHT, STEPS, result$burned, result$active))
cat("Vista final (cada caracter representa aproximadamente 10x10 celdas):\n")
for (row in seq(0L, HEIGHT - 1L, by = 10L)) {
    line_chars <- character(WIDTH %/% 10L)
    li <- 1L
    for (col in seq(0L, WIDTH - 1L, by = 10L)) {
        s <- result$grid[row * WIDTH + col + 1L]
        line_chars[li] <- if (s == 1L) "#" else if (s == 2L) "+" else "."
        li <- li + 1L
    }
    cat(paste0(line_chars, collapse = ""), "\n")
}
