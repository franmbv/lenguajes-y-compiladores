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

mkdir -p "$BUILD_DIR"
"$MOJO_BIN" build "$SCRIPT_DIR/main.mojo" -o "$EXECUTABLE"

wall_start="$(date +%s%N)"
output="$("$EXECUTABLE" --repeticiones "$RUNS")"
wall_end="$(date +%s%N)"
wall_total="$(awk -v start="$wall_start" -v end="$wall_end" 'BEGIN { printf "%.6f", (end-start)/1000000000 }')"

mapfile -t simulation_times < <(printf '%s\n' "$output" | sed -n 's/.*Tiempo:[[:space:]]*\([0-9][0-9.]*\)[[:space:]]*ms.*/\1/p')

if (( ${#simulation_times[@]} != RUNS )); then
    echo "Se esperaban $RUNS tiempos y se leyeron ${#simulation_times[@]}." >&2
    printf '%s\n' "$output" >&2
    exit 1
fi

activas="$(printf '%s\n' "$output" | sed -n 's/.*Celdas activas:[[:space:]]*\([0-9][0-9]*\).*/\1/p' | head -n 1)"
activas="${activas:-desconocido}"

throughputs=()
for time_ms in "${simulation_times[@]}"; do
    throughputs+=("$(awk -v t="$time_ms" 'BEGIN { if (t > 0) printf "%.0f", 500*500*200/(t/1000); else print 0 }')")
done

median="$(printf '%s\n' "${simulation_times[@]}" | sort -n | awk -v n="$RUNS" '
    { values[NR]=$1 }
    END {
        if (n%2) printf "%.6f", values[(n+1)/2]
        else printf "%.6f", (values[n/2]+values[n/2+1])/2
    }')"

{
    printf 'Benchmark de propagación celular - Mojo\n'
    printf 'Fecha: %s\n' "$(date '+%Y-%m-%d %H:%M:%S %z')"
    printf 'Ejecuciones: %d | Malla: 500x500 | Pasos por ejecución: 200 | Celdas recorridas: 50000000\n\n' "$RUNS"
    printf 'N | tiempo_simulacion_ms | celdas_por_segundo\n'
    for ((i = 0; i < RUNS; i++)); do
        printf '%d | %s | %s\n' "$((i + 1))" "${simulation_times[i]}" "${throughputs[i]}"
    done
    printf '\n'
    printf '%s\n' "${simulation_times[@]}" | awk -v median="$median" '
        { values[NR]=$1; sum+=$1; sumsq+=$1*$1; if (NR==1 || $1<min) min=$1; if (NR==1 || $1>max) max=$1 }
        END {
            n=NR; mean=sum/n; variance=sumsq/n-mean*mean
            if (variance<0) variance=0
            printf "Promedio de simulación (ms): %.6f\n", mean
            printf "Mediana de simulación (ms): %s\n", median
            printf "Desviación estándar poblacional (ms): %.6f\n", sqrt(variance)
            printf "Coeficiente de variación (%%): %.2f\n", (mean>0 ? 100*sqrt(variance)/mean : 0)
            printf "Mínimo / máximo de simulación (ms): %.6f / %.6f\n", min, max
        }'
    printf 'Tiempo total del proceso (s): %s\n' "$wall_total"
    printf '%s\n' "${throughputs[@]}" | awk '{sum+=$1} END {printf "Throughput promedio (celdas/s): %.0f\n", sum/NR}'
    printf 'Celdas activas: %s\n' "$activas"
} > "$RESULTS"

printf '\nResultados guardados en %s\n' "$RESULTS"
tail -n 9 "$RESULTS"
