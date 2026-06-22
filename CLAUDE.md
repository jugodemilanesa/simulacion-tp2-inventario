# CLAUDE.md — TP2 Simulación (Inventario Caprese)

Trabajo Práctico Integrador N°2 de **Simulación**, UTN FRRe, año 2026. Cátedra: Vecchi / Aquino.
Grupo "Farming Simulator 2008". Continúa el caso del TP1.

## Qué es

Estudio de simulación de un sistema de **inventario de empanadas de Caprese** en una sucursal de
"Central de Pizzas y Empanadas" (Resistencia). El local pide stock una vez por semana "a ojo" de
forma inconsistente, lo que le genera roturas de stock (ventas perdidas). **Objetivo (replanteado a
pedido del profesor):** analizar la **situación actual** de
reposición (heurística semanal "a ojo", que no sigue ningún modelo conocido) y compararla, con
intervalos de confianza, contra el **Modelo A canónico** (Pedido Variable, Momento Fijo / order-up-to
a un nivel `CA`). El barrido de `S` quedó como soporte exploratorio.

## Documentos clave

- **TP1 (fuente FIRME):** `bibliografia/UTN-Simulación-TPI1-Grupo_Farming Simulator 2008-1.pdf` — válido hasta "Generación de valores". **Todo lo de "ENTREGA 2" en adelante es BORRADOR** (NO usar como verdad).
- **Secciones de E2 (entregable, para pegar al docx):** `docs/entrega2-secciones-faltantes.md` (números canónicos: 50 réplicas, actual 383 + cajas de 30, Modelo A=270, ~29 %).
- **Reescrituras del TP1 (para alinear el PDF):** `docs/reescrituras-tp1.md`.
- **README (explicación simple para cualquiera):** `README.md`.
- **Mapa técnico del código:** `docs/ARQUITECTURA.md`.
- **Diagrama del algoritmo:** `docs/diagrama-replica.md` (+ `results/diagrama_replica.png`).
- **Consigna:** `bibliografia/Lineamientos Actividad N° 2 .pdf`.
- **Bibliografía de la cátedra (modelos de inventario):** `bibliografia/Ejemplo Inventario PV MF.xlsx` (Modelo A resuelto + metodología de IC), `bibliografia/*evento a evento*`.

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
- Costo total = `h·Σstock + p·Σperdidas + K·nº_pedidos`.
- **Costos de FRANQUICIA anclados al PVP** (la sucursal revende, no fabrica; compra al central): `PRECIO_VENTA=1450`, `COSTO_UNITARIO=800` (transferencia, ~55% PVP), `P_VENTA_PERDIDA=PVP−c=650` (margen perdido por quiebre), `K_PEDIDO=3000`. El costo unitario es la perilla de sensibilidad.
- **`h` tiene dos valores:** `H_CAPITAL=0.66` (solo capital, i·c/365, piso contable) y **`H_ALMACEN=6.6` = h OPERATIVO ADOPTADO** = capital + **costo sombra de oportunidad de surtido** (el capital en Caprese sobrante podría rotar en un sabor de mayor salida; tasa implícita i≈300%/año). El freezer NO es restricción → el costo de oportunidad es de **capital/surtido**, no de espacio. No se modela el otro sabor (demanda censurada) → se incorpora como **precio sombra** en `h`. La sensibilidad anclada a H_CAPITAL justifica el 6.6.
- **El freezer NO es un factor** del estudio: con el stock de todos los sabores se vio que Caprese es ~7% del freezer y casi nunca está lleno → no es restricción. Sin descarte/capacidad. El foco es **ventas + el modelo de inventario**.
- **Caprese se eligió porque NUNCA quiebra stock** (stock diario mín 29) → `ventas = demanda` (dato **no censurado**, `venta = mín(demanda, stock)` coinciden si hay stock). Por eso el ajuste de demanda es válido. La **situación actual** (de-facto 383) reproduce ese 0-quiebres (fill 1.000). El **Modelo A óptimo (280) SÍ genera ~1% de ventas perdidas** a propósito: es el trade-off servicio↔costo (ver conclusión). Los sabores que sí quiebran tienen demanda censurada → no se modelan.
- **Validación:** ventas=demanda (sin censura) + demanda agregada (0,13%) + **reconciliación semanal** (29/33 semanas el stock cierra; la anomalía de enero es un ajuste de inventario).
- **Modelo A:** order-up-to `Q=máx(0, CA−stock)` al **nivel objetivo de costo mínimo por simulación** = **CA=280** (a h=6.6). El **servicio óptimo es ENDÓGENO** (ratio crítico `CR=p/(p+h·T)`, ya NO un 99% fijo): la fórmula da ≈309, la simulación lo refina a 280. `CA_MODELO_A=280` en config (reproducible vía `run.py experimento`). Situación actual = **order-up-to FIEL al objetivo de-facto** (mediana 383); reproduce el 0-quiebres real (fill 1.000).
- **Conclusión = TRADE-OFF servicio↔costo (no "validar + ~4%"):** (1) con **servicio pleno** (la premisa "nunca quiebra"), el de-facto **383 ya es near-óptimo** (el nivel 0-quiebres es ~390); (2) valuando el capital al costo sombra de surtido (h=6.6), el óptimo baja a **280** y ahorra **~26%** ($123.965 apareado) **resignando ~1% de servicio** (fill 0.991, ~55 u/año perdidas). **El 26% es el PRECIO del servicio pleno, no desperdicio.** Break-even del costo de capital ≈ ×2 (con capital puro NO conviene afinar).
- **CRN** entre escenarios; **diferencia apareada** para comparar (la comparación estadísticamente correcta). IC 95% como el Excel de la cátedra.
- Las **pruebas de números pseudoaleatorios ya las tiene el grupo en Excel** → no implementarlas.
- **No se usa ProModel** para simular (el libro es solo referencia metodológica).

## Prerequisito para validación

Exportar de Google Sheets a CSV en `data/`: `ventas_reales.csv` (fecha,vendidas),
`demoras_reales.csv` (fecha_pedido,dias_demora), `stock_inicial.txt` (entero al 15/08/2025).
Las demás tareas se pueden hacer sin estos datos.
