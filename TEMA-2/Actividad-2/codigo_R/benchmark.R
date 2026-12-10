# Benchmark de propagación celular - R
# Ejecuta main.R con --repeticiones N (>= 20) y guarda una tabla de tiempos y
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
                          rscript = file.path(R.home("bin"),
                                              if (.Platform$OS.type == "windows") "Rscript.exe" else "Rscript")) {
    if (runs < 20L) {
        stop("El benchmark requiere al menos 20 ejecuciones.")
    }
    if (!file.exists(script)) {
        stop("No se encontró el script: ", script)
    }

    cells_total <- 500 * 500 * 200

    quote_cmd <- function(x) if (grepl(" ", x, fixed = TRUE)) shQuote(x) else x
    rscript_cmd <- quote_cmd(rscript)

    t0 <- Sys.time()
    out <- system2(rscript_cmd,
                   c("--vanilla", script, "--repeticiones", as.character(runs)),
                   stdout = TRUE, stderr = TRUE)
    t1 <- Sys.time()
    wall_total <- as.numeric(difftime(t1, t0, units = "secs"))

    time_lines <- grep("Tiempo:\\s*[0-9]+(\\.[0-9]+)?\\s*ms", out, value = TRUE)
    times_ms <- as.numeric(sub(".*Tiempo:\\s*([0-9]+(\\.[0-9]+)?)\\s*ms.*", "\\1", time_lines))
    if (length(times_ms) != runs || any(is.na(times_ms))) {
        stop("Se esperaban ", runs, " tiempos y se leyeron ", length(times_ms), ".")
    }

    activas_line <- grep("Celdas activas:\\s*[0-9]+", out, value = TRUE)
    activas <- if (length(activas_line) > 0L) {
        as.integer(sub(".*Celdas activas:\\s*([0-9]+).*", "\\1", activas_line[[1L]]))
    } else {
        NA_integer_
    }

    sim_s <- times_ms / 1000
    throughputs <- cells_total / sim_s
    mean_sim <- mean(sim_s)
    median_sim <- stats::median(sim_s)
    sd_sim <- sqrt(mean((sim_s - mean_sim)^2))
    min_sim <- min(sim_s)
    max_sim <- max(sim_s)
    cv <- if (mean_sim > 0) 100 * sd_sim / mean_sim else 0
    mean_thr <- mean(throughputs)

    lines <- c(
        "Benchmark de propagación celular - R",
        sprintf("Fecha: %s", format(Sys.time(), "%Y-%m-%d %H:%M:%S %z")),
        sprintf("Ejecuciones: %d | Malla: 500x500 | Pasos por ejecución: 200 | Celdas recorridas: %d",
                runs, cells_total),
        "",
        "N;tiempo_simulacion_ms;celdas_por_segundo"
    )
    for (i in seq_len(runs)) {
        lines <- c(lines, sprintf("%d;%.3f;%.0f", i, times_ms[i], throughputs[i]))
    }
    lines <- c(
        lines,
        "",
        sprintf("Promedio de simulación (ms): %.6f", mean_sim * 1000),
        sprintf("Mediana de simulación (ms): %.6f", median_sim * 1000),
        sprintf("Desviación estándar poblacional (ms): %.6f", sd_sim * 1000),
        sprintf("Coeficiente de variación (%%): %.2f", cv),
        sprintf("Mínimo / máximo de simulación (ms): %.6f / %.6f", min_sim * 1000, max_sim * 1000),
        sprintf("Tiempo total del proceso (s): %.6f", wall_total),
        sprintf("Throughput promedio (celdas/s): %.0f", mean_thr),
        sprintf("Celdas activas: %s", if (is.na(activas)) "desconocido" else as.character(activas))
    )

    writeLines(lines, output, useBytes = TRUE)
    cat(sprintf("\nResultados guardados en %s\n", normalizePath(output, mustWork = FALSE)))
    cat(paste(tail(lines, 9), collapse = "\n"), "\n")
    invisible(lines)
}

if (sys.nframe() == 0L) {
    runs <- parse_args(commandArgs(trailingOnly = TRUE))
    run_benchmark(runs = runs)
}
