#!/usr/bin/env bash
set -euo pipefail

RUNS="${1:-20}"
if ! [[ "$RUNS" =~ ^[0-9]+$ ]] || (( RUNS < 20 )); then
    echo "Uso: $0 [numero_de_ejecuciones>=20]" >&2
    exit 2
fi

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/setup.sh"
RESULTS="$SCRIPT_DIR/benchmark_results.txt"
BUILD_DIR="$SCRIPT_DIR/target"
EXECUTABLE="$BUILD_DIR/propagation"
simulation_times=()
wall_times=()
throughputs=()

mkdir -p "$BUILD_DIR"
"$MOJO_BIN" build "$SCRIPT_DIR/main.mojo" -o "$EXECUTABLE"

for ((run = 1; run <= RUNS; run++)); do
    wall_start="$(date +%s%N)"
    output="$("$EXECUTABLE")"
    wall_end="$(date +%s%N)"
    simulation_time="$(printf '%s\n' "$output" | sed -n 's/^SIMULATION_SECONDS=[[:space:]]*//p' | tail -n 1)"

    if ! [[ "$simulation_time" =~ ^[0-9]+([.][0-9]+)?([eE][-+]?[0-9]+)?$ ]]; then
        echo "No se pudo leer SIMULATION_SECONDS en la ejecución $run." >&2
        printf '%s\n' "$output" >&2
        exit 1
    fi

    wall_time="$(awk -v start="$wall_start" -v end="$wall_end" 'BEGIN { printf "%.9f", (end-start)/1000000000 }')"
    throughput="$(awk -v time="$simulation_time" 'BEGIN { if (time > 0) printf "%.0f", 500*500*200/time; else print 0 }')"
    simulation_times+=("$simulation_time")
    wall_times+=("$wall_time")
    throughputs+=("$throughput")
    printf 'Ejecución %d/%d: %s s de simulación\n' "$run" "$RUNS" "$simulation_time"
done

{
    printf 'Benchmark de propagación celular - Mojo\n'
    printf 'Fecha: %s\n' "$(date '+%Y-%m-%d %H:%M:%S %z')"
    printf 'Ejecuciones: %d | Malla: 500x500 | Pasos por ejecución: 200 | Celdas recorridas: 50000000\n\n' "$RUNS"
    printf 'N;tiempo_simulacion_s;tiempo_proceso_s;celdas_por_segundo\n'
    for ((i = 0; i < RUNS; i++)); do
        printf '%d;%s;%s;%s\n' "$((i + 1))" "${simulation_times[i]}" "${wall_times[i]}" "${throughputs[i]}"
    done
    printf '\n'
    printf '%s\n' "${simulation_times[@]}" | awk '
        { values[NR]=$1; sum+=$1; sumsq+=$1*$1; if (NR==1 || $1<min) min=$1; if (NR==1 || $1>max) max=$1 }
        END {
            n=NR; mean=sum/n; variance=sumsq/n-mean*mean
            if (variance<0) variance=0
            printf "Promedio de simulación (s): %.9f\n", mean
            printf "Desviación estándar poblacional (s): %.9f\n", sqrt(variance)
            printf "Coeficiente de variación (%%): %.2f\n", (mean>0 ? 100*sqrt(variance)/mean : 0)
            printf "Mínimo / máximo de simulación (s): %.9f / %.9f\n", min, max
        }'
    printf '%s\n' "${simulation_times[@]}" | sort -n | awk -v n="$RUNS" '
        { values[NR]=$1 }
        END {
            if (n%2) median=values[(n+1)/2]
            else median=(values[n/2]+values[n/2+1])/2
            printf "Mediana de simulación (s): %.9f\n", median
        }'
    printf '%s\n' "${wall_times[@]}" | awk '{sum+=$1} END {printf "Promedio de tiempo total del proceso (s): %.6f\n", sum/NR}'
    printf '%s\n' "${throughputs[@]}" | awk '{sum+=$1} END {printf "Throughput promedio (celdas/s): %.0f\n", sum/NR}'
} > "$RESULTS"

printf '\nResultados guardados en %s\n' "$RESULTS"
tail -n 7 "$RESULTS"
