# CLAUDE.md — TP2 Simulación (Inventario Caprese)

Trabajo Práctico Integrador N°2 de **Simulación**, UTN FRRe, año 2026. Cátedra: Vecchi / Aquino.
Grupo "Farming Simulator 2008". Continúa el caso del TP1.

## Qué es

Estudio de simulación de un sistema de **inventario de empanadas de Caprese** en una sucursal de
"Central de Pizzas y Empanadas" (Resistencia). El local pide stock una vez por semana y le sobran
empanadas de baja rotación cuando llega el siguiente pedido (el freezer es limitado → costo de
oportunidad). Objetivo: encontrar el **nivel objetivo de stock `S` (order-up-to)** que **minimiza el
costo total** (almacenamiento + venta perdida + pedido).

## Documentos clave

- **Diseño (spec):** `docs/superpowers/specs/2026-06-17-simulacion-tp2-diseno.md` — modelo, costos, experimento.
- **Plan de implementación:** `docs/superpowers/plans/2026-06-17-simulacion-tp2.md` — 10 tareas TDD con código y tests.
- **Consigna:** `bibliografia/Lineamientos Actividad N° 2 .pdf` (exige desarrollar las 10 etapas de un estudio de simulación).
- **Doc de entrega (vivo):** `docs/UTN-Simulación-TPI1-Grupo_Farming Simulator 2008.md` (TP1 + sección "ENTREGA 2").
- **Doc final consolidado:** `docs/TRABAJO-FINAL.md` (TP1 + 10 etapas TP2, listo para entregar).
- **Bibliografía extractada:** `bibliografia/extractos/` (Cap.1 metodología y Cap.4 verif/validación, prosa limpia; Cap.2/3 con fórmulas degradadas por la extracción).

Convención de carpetas: **`docs/` = solo producción del grupo** (entregables, borradores,
diagramas). **`bibliografia/` = material de referencia** (libros, consigna, extractos).

## Cómo trabajamos (preferencias)

- **Ejecución del plan: por BACHES inline, con checkpoints de revisión.** NO un subagente por tarea
  (es caro para algo simple). Agrupar varias tareas, ejecutarlas, y parar para que el grupo revise.
- Código y comentarios **en español** (dominio del TP).
- **Reproducibilidad total:** ninguna aleatoriedad sin semilla; todo deriva de `SEMILLA_BASE`.
- **Commits SIN trailer de co-autoría** (nada de `Co-Authored-By`). Mensajes limpios, en español.

## Tooling

- **Python 3, solo stdlib** para el motor (no hay `pip` en el entorno → sin numpy/pandas).
- `pytest` y `matplotlib` se instalan por apt: `apt-get install -y python3-pytest python3-matplotlib`.
- Tests: `python3 -m pytest -v`
- Correr: `python3 run.py experimento` | `python3 run.py validacion` | `python3 run.py sensibilidad`

## Decisiones del modelo (no rediscutir salvo pedido)

- Δt = 1 día; simulación **terminal**, 245 días (= ventana de datos 15/08/2025 → 17/04/2026).
- Política: revisión periódica semanal, pedido los **lunes** = `máx(0, S − stock)`; recepción en `t+demora`.
- **Venta perdida** (no backorder): venta = mín(demanda, stock).
- Demanda L–V ~ Fisk(c=6.16, β=35.9, loc=−13.3); S–D ~ Fisk(c=5.48, β=27.1, loc=−4.4); demora ~ Uniforme discreta {3,4}. (Ajustes del TP1, no recalcular.)
- Objetivo: **minimizar costo total** = `h·Σstock + p·Σperdidas + K·nº_pedidos`. Costos representativos + sensibilidad en la razón `p/h`.
- **CRN** entre escenarios; **N réplicas** por intervalo de confianza (semi-amplitud relativa ≤ 5%, 95%).
- Las **pruebas de números pseudoaleatorios ya las tiene el grupo en Excel** → no implementarlas.
- **No se usa ProModel** para simular (el libro es solo referencia metodológica).

## Prerequisito para validación

Exportar de Google Sheets a CSV en `data/`: `ventas_reales.csv` (fecha,vendidas),
`demoras_reales.csv` (fecha_pedido,dias_demora), `stock_inicial.txt` (entero al 15/08/2025).
Las demás tareas se pueden hacer sin estos datos.
