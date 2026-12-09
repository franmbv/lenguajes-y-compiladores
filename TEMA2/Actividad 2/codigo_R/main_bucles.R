# VERSIÓN DE REFERENCIA (NO es la principal): simulación con bucles anidados.
# Se conserva solo para la defensa, para mostrar el contraste de rendimiento
# frente a la versión vectorizada de main.R. Es intencionalmente lenta en R.
# Modelo y resultado idénticos a main.R.

invisible(compiler::enableJIT(3))

WIDTH <- 500L
HEIGHT <- 500L
STEPS <- 200L
IGNITION_PROBABILITY <- 0.62
RANDOM_MODULUS <- 2147483647

run_simulation <- function() {
    cell_count <- WIDTH * HEIGHT
    current <- integer(cell_count)
    next_cells <- integer(cell_count)
    random_state <- 2026
    current[(HEIGHT %/% 2L) * WIDTH + (WIDTH %/% 2L) + 1L] <- 1L

    start <- proc.time()[["elapsed"]]

    for (step in 0:(STEPS - 1L)) {
        for (row in 0:(HEIGHT - 1L)) {
            for (col in 0:(WIDTH - 1L)) {
                idx <- row * WIDTH + col + 1L
                state <- current[idx]

                if (state == 1L) {
                    next_cells[idx] <- 2L
                } else if (state == 2L) {
                    next_cells[idx] <- 2L
                } else {
                    burning_neighbors <- 0L
                    if (row > 0L && current[idx - WIDTH] == 1L) {
                        burning_neighbors <- burning_neighbors + 1L
                    }
                    if (row + 1L < HEIGHT && current[idx + WIDTH] == 1L) {
                        burning_neighbors <- burning_neighbors + 1L
                    }
                    if (col > 0L && current[idx - 1L] == 1L) {
                        burning_neighbors <- burning_neighbors + 1L
                    }
                    if (col + 1L < WIDTH && current[idx + 1L] == 1L) {
                        burning_neighbors <- burning_neighbors + 1L
                    }

                    if (burning_neighbors > 0L) {
                        ignition_chance <- 1 - (1 - IGNITION_PROBABILITY)^burning_neighbors
                        random_state <- (random_state * 48271) %% RANDOM_MODULUS
                        if (random_state / RANDOM_MODULUS < ignition_chance) {
                            next_cells[idx] <- 1L
                        } else {
                            next_cells[idx] <- 0L
                        }
                    } else {
                        next_cells[idx] <- 0L
                    }
                }
            }
        }
        swap_tmp <- current
        current <- next_cells
        next_cells <- swap_tmp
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
