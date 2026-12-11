use std::time::Instant;

fn simular_propagacion(filas: usize, cols: usize, pasos: usize) -> (usize, f64) {
    let mut actual: Vec<u8> = vec![0; filas * cols];
    let mut siguiente: Vec<u8> = vec![0; filas * cols];

    let centro = (filas / 2) * cols + (cols / 2);
    actual[centro] = 1;

    let inicio = Instant::now();

    for _ in 0..pasos {
        for f in 0..filas {
            let fila_offset = f * cols;
            for c in 0..cols {
                let idx = fila_offset + c;
                if actual[idx] == 1 {
                    siguiente[idx] = 1;
                    continue;
                }

                let mut vecinos_activos = 0u8;
                if f > 0 && actual[(f - 1) * cols + c] == 1 {
                    vecinos_activos += 1;
                }
                if f + 1 < filas && actual[(f + 1) * cols + c] == 1 {
                    vecinos_activos += 1;
                }
                if c > 0 && actual[fila_offset + (c - 1)] == 1 {
                    vecinos_activos += 1;
                }
                if c + 1 < cols && actual[fila_offset + (c + 1)] == 1 {
                    vecinos_activos += 1;
                }

                siguiente[idx] = if vecinos_activos >= 1 { 1 } else { 0 };
            }
        }

        std::mem::swap(&mut actual, &mut siguiente);
    }

    let duracion_ms = inicio.elapsed().as_secs_f64() * 1000.0;
    let activas = actual.iter().filter(|&&v| v == 1).count();
    (activas, duracion_ms)
}

fn obtener_repeticiones() -> Result<usize, String> {
    let mut argumentos = std::env::args().skip(1);
    let opcion = match argumentos.next() {
        Some(opcion) => opcion,
        None => return Ok(1),
    };

    if opcion != "--repeticiones" {
        return Err("Uso: simulacion [--repeticiones N]".to_string());
    }

    let valor = argumentos
        .next()
        .ok_or_else(|| "Falta el valor para --repeticiones".to_string())?;
    if argumentos.next().is_some() {
        return Err("Uso: simulacion [--repeticiones N]".to_string());
    }

    let repeticiones = valor
        .parse::<usize>()
        .map_err(|_| "--repeticiones debe ser un entero positivo".to_string())?;
    if repeticiones == 0 {
        return Err("--repeticiones debe ser al menos 1".to_string());
    }

    Ok(repeticiones)
}

fn guardar_resultados(resultados: &[String]) -> std::io::Result<()> {
    let archivo = std::env::current_exe()?.with_file_name("benchmark_results.txt");
    std::fs::write(archivo, format!("{}\n", resultados.join("\n")))
}

fn main() {
    let repeticiones = match obtener_repeticiones() {
        Ok(repeticiones) => repeticiones,
        Err(mensaje) => {
            eprintln!("{}", mensaje);
            std::process::exit(2);
        }
    };

    let mut tiempos_ms = Vec::with_capacity(repeticiones);
    let mut resultados = Vec::with_capacity(repeticiones + 1);
    for repeticion in 1..=repeticiones {
        let (total_activas, tiempo_ms) = simular_propagacion(500, 500, 200);
        tiempos_ms.push(tiempo_ms);
        let resultado = format!(
            "Rust - Ejecución {}/{} | Celdas activas: {} | Tiempo: {:.2} ms",
            repeticion, repeticiones, total_activas, tiempo_ms
        );
        println!("{}", resultado);
        resultados.push(resultado);
    }

    let promedio_ms = tiempos_ms.iter().sum::<f64>() / repeticiones as f64;
    let promedio = format!(
        "Promedio Rust ({} ejecuciones): {:.2} ms",
        repeticiones, promedio_ms
    );
    println!("{}", promedio);
    resultados.push(promedio);

    if let Err(error) = guardar_resultados(&resultados) {
        eprintln!("No se pudieron guardar los resultados: {}", error);
        std::process::exit(1);
    }
}