# Políticas humanitarias de rescate y redistribución de alimentos (FoodRescueDSL)
# Prioridad operativa: 1 (Cuarentena) -> 2 (Urgente Frío) -> 3 (Rescate Hoy) -> ...

# Regla 1: Control sanitario inmediato por empaque roto o vencimiento hoy mismo
SI empaque_integro == FALSO O dias_para_vencer == 0 ENTONCES ACCION "[CUARENTENA] Aislar lote para inspeccion sanitaria inmediata"

# Regla 2: Alerta crítica por ruptura de cadena de frío en productos refrigerados/congelados
SI requiere_frio == VERDADERO Y (temperatura_actual > 6 O temperatura_actual < -20) ENTONCES ACCION "[URGENTE-FRIO] Restablecer cadena de frio y priorizar entrega hoy"

# Regla 3: Entrega urgente el mismo día para alimentos íntegros próximos a vencer
SI empaque_integro == VERDADERO Y dias_para_vencer >= 1 Y dias_para_vencer <= 2 ENTONCES ACCION "[RESCATE-HOY] Despachar hoy mismo a comedores comunitarios cercanos"

# Regla 4: Asignación prioritaria de transporte refrigerado para lotes medianos/grandes
SI requiere_frio == VERDADERO Y cantidad_kg >= 50 Y dias_para_vencer <= 5 Y empaque_integro == VERDADERO ENTONCES ACCION "[PRIORITARIO] Coordinar transporte refrigerado para distribucion esta semana"

# Regla 5: Transferencia solidaria de excedentes estables hacia bancos aliados
SI dias_cobertura > 7 Y cantidad_kg >= 80 Y empaque_integro == VERDADERO Y dias_para_vencer > 3 Y categoria != "carnicos" ENTONCES ACCION "[REDISTRIBUIR] Transferir excedente a bancos de alimentos aliados"

# Regla 6: Salida rápida para panadería y frutas en desayunos/meriendas comunitarias
SI (categoria == "panaderia" O categoria == "frutas") Y empaque_integro == VERDADERO Y dias_para_vencer <= 4 ENTONCES ACCION "[COMEDOR-EXPRESS] Incluir en ruta de desayuno y merienda solidaria"
