# Actividad III — Lenguaje AERO (DSL para Control de Drones)

Programas operativos y simulador 3D (reto adicional) del Lenguaje de Dominio Específico **AERO**, diseñado para la supervisión autónoma e Interfaz Hombre-Máquina (HMI) de vehículos aéreos no tripulados (Tema 2, Asignación II).

## Estructura de Archivos

| Archivo / Carpeta | Descripción |
| :--- | :--- |
| `programas/escenario_a_patrulla.aero` | Programa completo en AERO para el Escenario Operativo A (patrulla perimetral, evasión dinámica de obstáculos y gestión crítica de batería). |
| `programas/escenario_b_entrega.aero` | Programa completo en AERO para el Escenario Operativo B (misión de entrega adaptativa, validación pre-vuelo y plan alternativo seguro). |
| `simulador_3d/` | Simulador 3D en el navegador (Three.js + intérprete real de AERO en JavaScript, sin dependencias que instalar). |

## Cómo ejecutar el Simulador 3D

No requiere instalar paquetes. Desde la carpeta `TEMA 2/Actividad 3`, levanta un servidor local con Python:

```powershell
python -m http.server 8000
```

Luego abre en tu navegador:

```text
http://localhost:8000/simulador_3d/
```

En la interfaz podrás elegir entre el **Escenario A** y el **Escenario B**, seleccionar distintas condiciones del entorno (ruta despejada, obstáculo evadible, obstáculo persistente, batería crítica, turbulencia o pre-vuelo fallido) e incluso editar el código `.aero` en vivo antes de pulsar **Ejecutar Misión**.
