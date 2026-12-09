# Benchmark de propagación celular - R
# Ejecuta main.R un número de veces (>= 20) y guarda una tabla de tiempos y
# estadísticas en benchmark_results.txt.
#
# Uso:
#   Rscript benchmark.R            # 20 ejecuciones
#   Rscript benchmark.R --runs 30  # 30 ejecuciones

parse_args <- function(args) {
    runs <- 20L
    i <- 1L
    while (i <= length(args)) {
        if (args[i] %in% c("-n", "--runs")) {
            if (i == length(args)) stop("Falta el valor de ", args[i])
            runs <- as.integer(args[i + 1L])
            i <- i + 2L
        } else if (grepl("^[0-9]+$", args[i])) {
            runs <- as.integer(args[i])
            i <- i + 1L
        } else {
            stop("Argumento no reconocido: ", args[i])
        }
    }
    if (is.na(runs)) stop("Número de ejecuciones inválido.")
    runs
}

run_benchmark <- function(runs = 20L,
                          script = "main.R",
                          output = "benchmark_results.txt",
                          rscript = file.path(R.home("bin"), "Rscript")) {
    if (runs < 20L) {
        stop("El benchmark requiere al menos 20 ejecuciones.")
    }
    if (!file.exists(script)) {
        stop("No se encontró el script: ", script)
    }

    cells_total <- 500 * 500 * 200
    sim_times <- numeric(runs)
    wall_times <- numeric(runs)
    throughputs <- numeric(runs)

    quote_cmd <- function(x) if (grepl(" ", x, fixed = TRUE)) shQuote(x) else x
    rscript_cmd <- quote_cmd(rscript)

    for (run in seq_len(runs)) {
        t0 <- Sys.time()
        out <- system2(rscript_cmd, c("--vanilla", script), stdout = TRUE, stderr = TRUE)
        t1 <- Sys.time()

        timing <- grep("^SIMULATION_SECONDS=", out, value = TRUE)
        if (length(timing) == 0L) {
            stop("No se encontró SIMULATION_SECONDS en la ejecución ", run)
        }
        raw_value <- sub("^SIMULATION_SECONDS=", "", timing[[length(timing)]])
        value <- suppressWarnings(as.numeric(raw_value))
        if (is.na(value)) {
            stop("SIMULATION_SECONDS inválido en la ejecución ", run, ": ", raw_value)
        }

        sim_times[run] <- value
        wall_times[run] <- as.numeric(difftime(t1, t0, units = "secs"))
        throughputs[run] <- cells_total / value
        cat(sprintf("Ejecución %d/%d: %.6f s\n", run, runs, value))
    }

    mean_sim <- mean(sim_times)
    median_sim <- stats::median(sim_times)
    sd_sim <- sqrt(mean((sim_times - mean_sim)^2))
    min_sim <- min(sim_times)
    max_sim <- max(sim_times)
    cv <- if (mean_sim > 0) 100 * sd_sim / mean_sim else 0
    mean_wall <- mean(wall_times)
    mean_thr <- mean(throughputs)

    lines <- c(
        "Benchmark de propagación celular - R",
        sprintf("Fecha: %s", format(Sys.time(), "%Y-%m-%d %H:%M:%S %z")),
        sprintf("Ejecuciones: %d | Malla: 500x500 | Pasos por ejecución: 200 | Celdas recorridas: %d",
                runs, cells_total),
        "",
        "N;tiempo_simulacion_s;tiempo_proceso_s;celdas_por_segundo"
    )
    for (i in seq_len(runs)) {
        lines <- c(lines, sprintf("%d;%.9f;%.6f;%.0f",
                                  i, sim_times[i], wall_times[i], throughputs[i]))
    }
    lines <- c(
        lines,
        "",
        sprintf("Promedio de simulación (s): %.9f", mean_sim),
        sprintf("Mediana de simulación (s): %.9f", median_sim),
        sprintf("Desviación estándar poblacional (s): %.9f", sd_sim),
        sprintf("Coeficiente de variación (%%): %.2f", cv),
        sprintf("Mínimo / máximo de simulación (s): %.9f / %.9f", min_sim, max_sim),
        sprintf("Promedio de tiempo total del proceso (s): %.6f", mean_wall),
        sprintf("Throughput promedio (celdas/s): %.0f", mean_thr)
    )

    writeLines(lines, output, useBytes = TRUE)
    cat(sprintf("\nResultados guardados en %s\n", normalizePath(output, mustWork = FALSE)))
    cat(paste(tail(lines, 8), collapse = "\n"), "\n")
    invisible(lines)
}

if (sys.nframe() == 0L) {
    runs <- parse_args(commandArgs(trailingOnly = TRUE))
    run_benchmark(runs = runs)
}
