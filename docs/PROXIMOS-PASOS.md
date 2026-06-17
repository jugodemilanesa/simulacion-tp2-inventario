# Próximos pasos — TP2 Simulación (Inventario Caprese)

_Última actualización: 2026-06-17. Retomar desde acá en la próxima sesión._

## Dónde quedamos

Simulador en Python **implementado y funcionando** (10 tareas del plan completas):
- `python3 -m pytest -q` → **22/22 tests pasan**.
- `python3 run.py experimento` → genera `results/barrido.csv` + `results/costo_vs_S.png`.
- `python3 run.py sensibilidad` → S óptimo por razón p/h.
- `python3 run.py validacion` → **pendiente**: requiere los CSV de datos reales en `data/`.

Documentos de referencia: diseño en `docs/superpowers/specs/2026-06-17-simulacion-tp2-diseno.md`,
plan en `docs/superpowers/plans/2026-06-17-simulacion-tp2.md`, contexto en `CLAUDE.md`.

## Resultados preliminares (costos representativos, p/h=50)

- **S óptimo ≈ 260** → costo 41.249, fill rate 0,977, sobrante prom 38,5.
- **Práctica actual (S≈380)** → costo 62.036 (+50%), fill 1,0, sobrante prom **152,9**.
- Conclusión: la política actual sobre-stockea fuerte; hay margen claro de mejora.
- Sensibilidad: S óptimo sube con p/h (240 / 260 / 280 para p/h = 10 / 50 / 100). Robusto.

## Propuestas pendientes (elegir y continuar)

1. **Refinar el cálculo de `N` (réplicas).** Hoy el piloto corre en el nivel medio (S=340), que
   tiene varianza casi nula (fill=1,0), por lo que `N` quedó en 10. Pero S=240 tiene semi-amplitud
   del IC ~7% (> 5% objetivo). Mejora: calcular `N` sobre el escenario de **mayor varianza** (o por
   escenario) para no subestimar las réplicas. Fortalece la justificación del nº de réplicas (rubric).
   - Archivo a tocar: `run.py` (`cmd_experimento`) y/o `sim/experimento.py` (`calcular_n`).

2. **Etapa fina del barrido.** Refinar la grilla de S con paso 10 alrededor de **240–280**
   (donde está el mínimo) para ubicar el óptimo con más precisión.
   - Archivo: `config.py` (`S_NIVELES`) o un barrido fino dedicado.

3. **Validación con datos reales.** Exportar de Google Sheets a CSV en `data/`:
   `ventas_reales.csv` (fecha,vendidas), `demoras_reales.csv` (fecha_pedido,dias_demora),
   `stock_inicial.txt` (entero al 15/08/2025). Luego `python3 run.py validacion`.

4. **Definir/justificar los valores de costo.** Hoy son representativos (`h=1`, `p=50`, `K=200`
   en `config.py`). Acordar valores defendibles o dejarlos explícitamente como "representativos +
   sensibilidad" en el informe.

5. **Pasar resultados al Word del TP.** Redactar las etapas con las salidas generadas:
   formulación del modelo, implementación, verificación (tests + pruebas degeneradas), validación,
   diseño de experimento (factor S, CRN, cálculo de N), experimentación (curva costo-vs-S),
   interpretación (óptimo vs práctica actual + sensibilidad). Ver mapeo en el spec de diseño.

## Recordatorios

- No es repo git → no hay commits; los archivos están en su lugar.
- Las **pruebas de pseudoaleatorios ya las tiene el grupo en Excel** (no implementar).
- No se usa ProModel.
