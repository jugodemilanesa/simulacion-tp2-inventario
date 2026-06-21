# CLAUDE.md — TP2 Simulación (Inventario Jamón y Queso)

Trabajo Práctico Integrador N°2 de **Simulación**, UTN FRRe, año 2026. Cátedra: Vecchi / Aquino.
Grupo "Farming Simulator 2008". Continúa el caso del TP1.

> **Rama `jyq`:** este trabajo analiza el sabor **Jamón y Queso (JyQ / EJQ)**, que **SÍ presenta
> quiebres de stock** (a diferencia de Caprese, en `main`). Por eso es un mejor caso de estudio: el
> modelo de inventario tiene "filo" (hay ventas perdidas reales que recuperar). Donde este doc diga
> Caprese en archivos heredados, acá vale JyQ.

## Qué es

Estudio de simulación de un sistema de **inventario de empanadas de Jamón y Queso** en una sucursal de
"Central de Pizzas y Empanadas" (Resistencia). El local pide stock **todos los lunes** (sin excepción)
pero "a ojo": la **cantidad** que pide es inconsistente, así que a veces queda corto (**quiebre /
venta perdida**) y a veces se pasa (**sobreabastecimiento**). **Objetivo:** analizar la **situación
actual** (heurística semanal "a ojo") y compararla, con intervalos de confianza, contra el **Modelo A
canónico** (Pedido Variable, Momento Fijo / order-up-to a un nivel `CA`). El barrido de `S` queda como
soporte exploratorio.

## Documentos clave

- **Doc final (entregable académico):** `docs/TRABAJO-FINAL.md` (TP1 + 10 etapas TP2).
- **README (explicación simple para cualquiera):** `README.md`.
- **Mapa técnico del código:** `docs/ARQUITECTURA.md`.
- **Consigna:** `bibliografia/Lineamientos Actividad N° 2 .pdf`.
- **Bibliografía de la cátedra (modelos de inventario):** `bibliografia/Ejemplo Inventario PV MF.xlsx` (Modelo A resuelto + metodología de IC), `bibliografia/*evento a evento*`.
- **Specs/plans históricos (enfoque Caprese):** `docs/superpowers/{specs,plans}/2026-06-*`.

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
- Datos: `python3 preparar_datos_jyq.py` (CSV crudos de `data/jyq/` → CSV limpios en `data/`).
- Correr: `python3 run.py comparacion` (actual vs Modelo A) | `reporte` (HTML) | `validacion` | `sensibilidad` | `experimento` (barrido de soporte).

## Decisiones del modelo (no rediscutir salvo pedido)

- Δt = 1 día; simulación **terminal**, 245 días (= ventana de datos 15/08/2025 → 17/04/2026).
- Política: revisión periódica semanal, pedido los **lunes** = `máx(0, S − stock)`; recepción en `t+demora`.
- **Venta perdida** (no backorder): venta = mín(demanda, stock).
- Demanda L–V ~ Fisk(c=5.47, β=116, loc=−45.1); S–D ~ Fisk(c=3.64, β=80.9, loc=3); demora ~ Uniforme discreta {3,4}. Parámetros del **header de cada CSV en `data/jyq/`** (orden loc, c, scale). Reproducen las medias reales: L–V 77.5≈76.8, S–D 95.0≈93.1. No recalcular.
- Costo total = `h·Σstock + p·Σperdidas + K·nº_pedidos`.
- **Costos de FRANQUICIA anclados al PVP** (la sucursal revende, no fabrica; compra al central): `PRECIO_VENTA=1450`, `COSTO_UNITARIO=800` (transferencia, ~55% PVP), `P_VENTA_PERDIDA=PVP−c=650` (margen perdido por quiebre), `H_ALMACEN=0.66` (capital, i·c/365), `K_PEDIDO=3000`. El costo unitario es la perilla de sensibilidad.
- **El freezer NO es un factor** del estudio: ningún sabor llena el freezer (opera >90% solo 3/245 días). Sin descarte/capacidad. El foco es **ventas + el modelo de inventario**.
- **JyQ SÍ quiebra** (7 días con stock=0; 2 censurados con venta=0). La **censura es leve** (2/247 días) → se **acepta el ajuste Fisk del header tal cual** (se fitteó sobre los archivos L–V y S–D que ya vienen sin negativos) + caveat. El modelo **sí genera ventas perdidas** (ese es el punto del estudio).
- **Limpieza:** en JyQ la columna `vendidas` es **derivada** (`stock_ayer + ingreso − stock_hoy`), así que los recuentos físicos dan valores imposibles. Se descartan **7 atípicos** (4 negativos + 3 picos espejo >250) en `preparar_datos_jyq.py`. No son demanda medible.
- **Objetivo de-facto (situación actual):** order-up-to medido como **`stock del LUNES (día del pedido) + lo pedido`**, mediana sin atípicos (>`UMBRAL_ATIPICO=1100`) = **785**. OJO: medirlo con el stock de la víspera de la entrega (jue) lo subestima (~664) porque ya viene comido por las ventas lun→jue. El local apunta inconsistente (566–1279).
- **Modelo A canónico:** order-up-to `Q=máx(0, CA−stock)`; `CA = μ_{T+L}+z·σ_{T+L}` con servicio **99%** (p/h≈985) → **CA=1219**. El **óptimo de costo** del barrido (~1150) coincide con CA: como `p≫h`, el margen perdido domina al almacén → es óptimo stockear alto.
- **Conclusión = validar + MEJORAR (opuesto a Caprese):** el local **sub-stockea** (apunta a ~785, fill **0.938**, pierde margen y a veces se sobreabastece). El Modelo A formaliza un objetivo principista (CA=1219) → fill **0.998** y **~74% menos costo total** (≈$718k, diferencia apareada significativa). El stock alto del Modelo A **no es desperdicio**: está justificado por costo.
- **Validación:** demanda agregada sim vs real **0.077%** (18.359 vs 18.345) + fill simulado **0.938 ≈ servicio real ~0.95** + reconciliación semanal (24/34 semanas el stock cierra; las anomalías coinciden con los recuentos de inventario descartados).
- **CRN** entre escenarios; **diferencia apareada** para comparar (la comparación estadísticamente correcta). IC 95% como el Excel de la cátedra.
- Las **pruebas de números pseudoaleatorios ya las tiene el grupo en Excel** → no implementarlas.
- **No se usa ProModel** para simular (el libro es solo referencia metodológica).

## Datos (rama JyQ)

Los CSV crudos están en `data/jyq/` (exportados de la planilla del local). `preparar_datos_jyq.py`
genera en `data/`: `ventas_reales.csv` (fecha,vendidas — demanda limpia), `pedidos_reales.csv`
(fecha_lunes,cantidad,stock_ese_dia — **stock del lunes**), `stock_inicial.txt` (pedido medio semanal, 544).
