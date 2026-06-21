# Diseño — Análisis de la situación actual vs. Modelo A canónico

**Fecha:** 2026-06-20
**Rama:** `analisis-situacion-actual`
**Caso:** inventario de empanadas de Caprese (sucursal Resistencia) — continúa el TP2.
**Reemplaza el objetivo previo** ("encontrar el `S` óptimo") por uno **descriptivo/comparativo**.

## 1. Contexto y motivación (por qué cambia el objetivo)

El estudio original buscaba el nivel `S` que minimiza el costo y lo comparaba contra una
supuesta "política actual" de order-up-to `S≈380`. **El profesor observó que la operación
real no se ajusta a ningún modelo de inventario conocido**, y los datos de pedidos reales
(`Pedidos_Capresse.xlsx`) lo confirman de forma contundente:

- **100 % de los pedidos son múltiplos de 30** (piden por bandeja/caja, "a ojo").
- **Correlación(cantidad pedida, stock al pedir) = +0,10** — un order-up-to puro daría
  ≈ −1,0. **Piden casi sin mirar el stock que tienen.**
- Casos como pedir **330 teniendo 352** en cámara (→682) o **420 teniendo 516** (→944).
- Si fuera order-up-to `S=380`, el error medio sería **76 empanadas/semana**.

Conclusión: la operación es **periódica en la forma** (piden los lunes) pero la **cantidad
no sigue una regla de reposición** → de ahí la sobre-acumulación que satura el freezer
(problema del enunciado). Por eso el objetivo correcto es **analizar la situación actual y
contrastarla con un modelo canónico**, no "optimizar" contra una política que no existe.

## 2. Objetivo

> Caracterizar y simular la **situación actual** de reposición (heurística semanal sin nivel
> objetivo) y compararla, **con intervalos de confianza**, contra el **Modelo A canónico**
> (Pedido Variable – Momento Fijo / order-up-to), parametrizado por **fórmula con un nivel
> de servicio objetivo**. Cuantificar la diferencia de costo, servicio y sobrante, y
> recomendar.

## 3. Los dos modelos (anclados en la bibliografía)

La cátedra (Excel `Ejemplo Inventario PV MF.xlsx`) modela el inventario con dos esquemas
canónicos. Este estudio usa el **Modelo A**, el más afín a la realidad porque la demora del
proveedor es conocida y la revisión ya es semanal.

| | **Situación actual** | **Modelo A — Pedido Variable, Momento Fijo** |
|---|---|---|
| Momento del pedido | fijo (lunes) | fijo (cada `T` = 7 días) |
| Cantidad pedida | "a ojo", múltiplos de 30, **sin nivel objetivo** | `Q = máx(0, CA − stock)` (**order-up-to** a `CA`) |
| Parámetro | — (heurística) | `CA` (nivel objetivo) y `T` |
| Cómo se modela | trace-driven (pedidos reales) **y** distribución empírica del pedido | regla order-up-to (motor actual) |

`CA` = "Cantidad de Abastecimiento" en la notación de la cátedra (lo que antes llamábamos `S`).
La metodología estadística del Excel (media, `STDEV.S`, `t = T.INV(α/2, n−1)`, IC `media ± t·s/√n`)
**coincide con la del motor actual** → se conserva y se presenta igual.

## 4. Arquitectura del código (reorganización ligera)

Bajo acoplamiento, alta cohesión: el **motor** no conoce las políticas; las **políticas** son
funciones chicas e intercambiables; la **comparación** orquesta. Cada módulo: una
responsabilidad, interfaz clara.

**Motor compartido (se mantiene):**
- `sim/calendario.py` — días, lunes, fin de semana.
- `sim/rng.py` — streams pseudoaleatorios + CRN. *Se agrega un stream de pedido* para la
  política empírica.
- `sim/demanda.py` — generación de demanda (Fisk por transformada inversa).
- `sim/modelo.py` — **bucle diario** con **política de pedido inyectable**
  (`politica_pedido(I, idx) -> Q`; default = order-up-to → comportamiento histórico intacto).
- `sim/costos.py` — costos y métricas por réplica.
- `sim/dataio.py` — carga/exportación CSV (*se agrega* `cargar_pedidos`).

**Capa nueva de políticas/modelos (alta cohesión):**
- `sim/politicas.py` — `order_up_to(CA)`, `traza(pedidos)`, `empirica(uniformes, pmf)` +
  constructor de la PMF empírica del pedido (múltiplos de 30).
- `sim/nivel_objetivo.py` — cálculo **canónico de `CA = μ_{T+L} + z·σ_{T+L}`**
  (`z` desde `NIVEL_SERVICIO`; `μ, σ` de la demanda estimados reproduciblemente con semilla).

**Capa de experimentación/comparación:**
- `sim/comparacion.py` — **comando principal**: corre *situación actual* vs *Modelo A* con
  **CRN**; reporta costo + IC de cada uno y **la diferencia apareada con su IC** (comparación
  estadísticamente correcta que aprovecha el CRN).
- `sim/experimento.py` — se conserva como **soporte** (costo vs `CA`, barrido, N por nivel),
  reencuadrado como "exploración", no como objetivo.
- `sim/validacion.py` — se amplía con **validación trace-driven** (trayectoria de stock
  simulada vs stock real de los lunes).

**CLI `run.py`:** `comparacion` (principal), `validacion` (mejorado), `reporte` (HTML),
`experimento` y `sensibilidad` (soporte).

### Refactor de `correr_replicas`
Se generaliza para aceptar `politica_pedido` opcional (default = order-up-to `S`, idéntico a
hoy). `comparacion.py` la invoca con políticas explícitas y **semillas compartidas por réplica**
→ diferencias apareadas válidas.

## 5. Configuración (`config.py` por secciones)

Un único `config.py` reorganizado en bloques comentados (qué es cada parámetro, unidades,
origen): `Reproducibilidad / Horizonte / Demanda / Demora / Política (T + nivel de servicio) /
Costos / Situación actual / Experimento`. Sin dependencias; editar un valor y reproducir.
Parámetro nuevo: `PERIODO_REVISION_DIAS = 7`, `NIVEL_SERVICIO = 0.95`.

## 6. Datos

- `preparar_datos.py` emite además `data/pedidos_reales.csv`
  (`fecha_lunes, cantidad, stock_ese_dia`) desde `Pedidos_Capresse.xlsx`.
- `sim/dataio.py:cargar_pedidos()` lo lee para la política `traza` y la PMF empírica.

## 7. Metodología estadística

- **CRN** entre escenarios: misma historia de demanda/demora por réplica → la diferencia de
  costo se debe a la **política**, no al ruido.
- **IC 95 % estilo cátedra:** `media ± t·s/√n`, `t = T.INV(α/2, n−1)`.
- **Diferencia apareada** `Δ_r = Costo_actual,r − Costo_modeloA,r` → IC sobre `mean(Δ)`.
  Si el IC no incluye 0, la diferencia es estadísticamente significativa (aprovecha la
  correlación que induce el CRN; mucho más preciso que comparar IC marginales).
- **N réplicas:** semi-amplitud relativa ≤ 5 % (se reutiliza `calcular_n`).

## 8. Cálculo canónico de `CA`

`CA = μ_{T+L} + z·σ_{T+L}` donde:
- `T = PERIODO_REVISION_DIAS` (7), `L` = demora esperada del proveedor (≈3,5; se documenta el
  supuesto y se puede usar el peor caso 4).
- `μ_{T+L}`, `σ_{T+L}` = media y desvío de la demanda acumulada en el intervalo de protección
  `T+L`, estimados por Monte Carlo reproducible (semilla) sobre `demanda_dia`, ponderando la
  composición L–V / S–D. Se documenta la aproximación i.i.d. por día.
- `z = NormalDist().inv_cdf(NIVEL_SERVICIO)` (stdlib).

## 9. Métricas (qué representa cada una + correcciones)

- `alm = h·Σstock` (almacenamiento), `vp = p·Σperdidas` (venta perdida),
  `ped = K·n_pedidos` (pedido; **casi constante** → se documenta que no discrimina).
- `fill_rate` = servicio β (fracción de **unidades** satisfechas).
- `pct_dias_sin_quiebre` = servicio de ciclo (fracción de **días** sin faltante).
- `sobrante_prom` = stock medio justo antes de reponer; **se agrega `sobrante_max`**
  (pico de cámara → dimensiona el freezer).
- **Corrección:** exportar las componentes `alm/vp/ped` por escenario (hoy el CSV solo
  guarda el total, pese a que el diseño las promete).

## 10. Validación (trace-driven)

Con la política `traza` (pedidos reales) y demanda/demora estocásticas, la **trayectoria de
stock simulada** debe seguir la **real** (stock de los lunes de `Pedidos_Capresse`). Valida la
**dinámica del inventario**, no solo la demanda agregada (la validación previa, con `S=380`,
nunca quebraba). Se reporta el error medio/máximo de la trayectoria.

## 11. Reporte HTML (`sim/reporte.py` → `results/reporte.html`)

Archivo **autocontenido y portable** (un solo `.html`, imágenes PNG de matplotlib embebidas en
base64, plantilla con f-strings de stdlib — sin JS externo). Contenido para ver/analizar/discutir:
1. Problema y objetivo en lenguaje simple.
2. Los dos modelos (tabla comparativa).
3. Caracterización de la situación actual (múltiplos de 30, corr ≈ 0, picos de stock).
4. Resultados: tabla *situación actual vs Modelo A* (costo + IC, componentes, fill, sobrante
   prom/max, quiebres) y **la diferencia apareada con su IC**.
5. Figuras: costo comparado con IC; trayectoria de stock (validación trace-driven vs real);
   distribución del pedido actual vs order-up-to.
6. Conclusión y recomendación.
Comando: `python3 run.py reporte`.

## 12. Documentación (3 docs con roles claros)

- **`README.md`** — explicación **simple para cualquiera**: el problema del freezer, qué hace
  la simulación, los dos modelos (cómo piden hoy vs Modelo A), cómo correrlo, qué significan
  costo/fill/sobrante, cómo cambiar parámetros.
- **`docs/TRABAJO-FINAL.md`** — entregable académico (10 etapas) **reescrito** con el nuevo
  objetivo: análisis de la situación actual vs Modelo A; validación trace-driven; comparación
  con IC + diferencia apareada; recomendación.
- **`docs/ARQUITECTURA.md`** — mapa técnico: cada módulo (qué hace, cómo se usa, de qué
  depende), el bucle diario, el flujo de datos, cómo cambiar parámetros. Absorbe el diagrama
  del bucle (`diagrama-replica.md`).
- **Se eliminan:** `docs/ENTREGA-2-desarrollo.md`, `docs/PROXIMOS-PASOS.md`,
  `docs/UTN-Simulación-TPI1-Grupo_Farming Simulator 2008.md` (borradores/duplicados ya
  consolidados en TRABAJO-FINAL).

## 13. Tests

Se preservan los 24 existentes. Se agregan:
- `politicas`: `order_up_to` ≡ comportamiento default; `traza` reproduce los pedidos dados;
  `empirica` respeta la PMF.
- `nivel_objetivo`: `CA` crece con `NIVEL_SERVICIO`; usa T+L.
- `comparacion`: signo de la diferencia apareada; CRN comparte demanda por réplica.
- `dataio`: `cargar_pedidos`.

## 13b. Addendum (en ejecución) — Capacidad de freezer y descarte

**Decisión deliberada, a evaluar por sensibilidad.** La validación trace-driven destapó que
la operación real **sobre-ordena** (Σpedidos 6.390 vs Σventas 5.926): sin un mecanismo de
descarte, el stock simulado se dispara a niveles imposibles (2.534) y la comparación queda
viciada. Por aritmética, `367 + 6.390 − 5.926 = 831` esperado vs **208 real** ⇒ ~620
empanadas **descartadas** (el desperdicio del freezer, núcleo del problema).

Se agrega al motor: `capacidad` de freezer (al recibir un pedido, el excedente se descarta y
se cuenta en `descartes_total`) y `COSTO_DESCARTE`. Parámetros **deliberados y a evaluar**:
`FREEZER_CAPACIDAD = 764` (≈ máx real observado), `COSTO_DESCARTE = 30` (representativo). El
Modelo A (CA≈314) nunca supera la capacidad → no descarta (asimetría justa). El modelo es
**conservador** (descarta solo por capacidad; la realidad descarta más por perecibilidad) →
subestima el desperdicio actual. Se barre `(capacidad, costo_descarte)` por sensibilidad.

## 14. Fuera de alcance (YAGNI)

- Modelo B (Punto de reorden / cantidad fija) — se menciona en docs pero no se implementa.
- Estacionalidad de la demanda (queda como trabajo futuro).
- Cualquier dependencia fuera de stdlib + matplotlib/pytest por apt.
- Optimización como objetivo (el barrido queda como soporte exploratorio).
