# CLAUDE.md — TP2 Simulación (Inventario Caprese)

Trabajo Práctico Integrador N°2 de **Simulación**, UTN FRRe, año 2026. Cátedra: Vecchi / Aquino.
Grupo "Farming Simulator 2008". Continúa el caso del TP1.

## Qué es

Estudio de simulación de un sistema de **inventario de empanadas de Caprese** en una sucursal de
"Central de Pizzas y Empanadas" (Resistencia). El local pide stock una vez por semana y le sobran
empanadas de baja rotación cuando llega el siguiente pedido (el freezer es limitado → se descarta
producto). **Objetivo (replanteado a pedido del profesor):** analizar la **situación actual** de
reposición (heurística semanal "a ojo", que no sigue ningún modelo conocido) y compararla, con
intervalos de confianza, contra el **Modelo A canónico** (Pedido Variable, Momento Fijo / order-up-to
a un nivel `CA`). El barrido de `S` quedó como soporte exploratorio.

## Documentos clave

- **Diseño (spec) vigente:** `docs/superpowers/specs/2026-06-20-analisis-situacion-actual-vs-modelo-a.md`.
- **Plan de implementación vigente:** `docs/superpowers/plans/2026-06-20-analisis-situacion-actual-vs-modelo-a.md`.
- **Doc final (entregable académico):** `docs/TRABAJO-FINAL.md` (TP1 + 10 etapas TP2).
- **README (explicación simple para cualquiera):** `README.md`.
- **Mapa técnico del código:** `docs/ARQUITECTURA.md`.
- **Consigna:** `bibliografia/Lineamientos Actividad N° 2 .pdf`.
- **Bibliografía de la cátedra (modelos de inventario):** `bibliografia/Ejemplo Inventario PV MF.xlsx` (Modelo A resuelto + metodología de IC), `bibliografia/*evento a evento*`.
- **Spec/plan del enfoque ANTERIOR (histórico):** `docs/superpowers/{specs,plans}/2026-06-17-*`.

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
- Datos: `python3 preparar_datos.py` (Excel → CSV en `data/`).
- Correr: `python3 run.py comparacion` (actual vs Modelo A) | `reporte` (HTML) | `validacion` | `sensibilidad` | `experimento` (barrido de soporte).

## Decisiones del modelo (no rediscutir salvo pedido)

- Δt = 1 día; simulación **terminal**, 245 días (= ventana de datos 15/08/2025 → 17/04/2026).
- Política: revisión periódica semanal, pedido los **lunes** = `máx(0, S − stock)`; recepción en `t+demora`.
- **Venta perdida** (no backorder): venta = mín(demanda, stock).
- Demanda L–V ~ Fisk(c=6.16, β=35.9, loc=−13.3); S–D ~ Fisk(c=5.48, β=27.1, loc=−4.4); demora ~ Uniforme discreta {3,4}. (Ajustes del TP1, no recalcular.)
- Costo total = `h·Σstock + p·Σperdidas + K·nº_pedidos + c_desc·descartes`.
- **Costos de FRANQUICIA anclados al PVP** (la sucursal revende, no fabrica; compra al central): `PRECIO_VENTA=1450`, `COSTO_UNITARIO=800` (transferencia, ~55% PVP), `P_VENTA_PERDIDA=PVP−c=650` (margen), `COSTO_DESCARTE=c=800` (producto ya pagado), `H_ALMACEN=0.66` (i·c/365), `K_PEDIDO=3000`. El costo unitario es la perilla de sensibilidad.
- **SIN descarte en el caso base:** el PO confirmó que no hay desperdicio sistemático y la **reconciliación semanal** lo respalda (el stock cierra: 29/33 semanas leak≈0; el gap se concentra en un ajuste de inventario de enero). El descarte (`FREEZER_CAPACIDAD`, `COSTO_DESCARTE`) queda como **sensibilidad opcional**. El freezer es limitado y compite por espacio → el beneficio se reporta como **lugares liberados**.
- **Modelo A canónico:** order-up-to `Q=máx(0, CA−stock)`; `CA = μ_{T+L}+z·σ_{T+L}` con servicio **99%** (p/h≈985) → **CA=339**. Situación actual = **order-up-to ruidoso hacia ~380** (de-facto: mediana 383, corr −0,46 sin atípicos), excluyendo los objetivos atípicos.
- **Conclusión = validar + afinar:** la práctica actual es razonable; el Modelo A aporta **consistencia** (~22% de ahorro, sobre todo eliminando roturas de stock) y libera ~32 lugares de freezer. No hay desperdicio.
- **CRN** entre escenarios; **diferencia apareada** para comparar (la comparación estadísticamente correcta). IC 95% como el Excel de la cátedra.
- Las **pruebas de números pseudoaleatorios ya las tiene el grupo en Excel** → no implementarlas.
- **No se usa ProModel** para simular (el libro es solo referencia metodológica).

## Prerequisito para validación

Exportar de Google Sheets a CSV en `data/`: `ventas_reales.csv` (fecha,vendidas),
`demoras_reales.csv` (fecha_pedido,dias_demora), `stock_inicial.txt` (entero al 15/08/2025).
Las demás tareas se pueden hacer sin estos datos.
