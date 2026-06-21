# ARQUITECTURA — Inventario Jamón y Queso (TP2 Simulación)

Mapa técnico del código para quien va a tocarlo. Todo es Python 3 **solo stdlib**
(salvo `matplotlib`, instalable por apt, que se usa únicamente para figuras). Para
el porqué del modelo (costos, distribuciones, política, conclusiones), ver `CLAUDE.md`
y `docs/TRABAJO-FINAL.md`. **Rama `jyq`:** sabor que SÍ quiebra (ver CLAUDE.md).

---

## 1. Visión general

Motor de **simulación de eventos discretos** con paso fijo **Δt = 1 día**,
terminal (horizonte fijo de **245 días**, 15/08/2025 → 17/04/2026). Una **réplica**
= una corrida completa de los 245 días con una historia de azar fija derivada de la
semilla de esa réplica.

El diseño está en **capas, con bajo acoplamiento** y la dependencia siempre apunta
"hacia abajo":

```
            run.py        (CLI: parsea subcomando y arma salidas)
              │
   ┌──────────┼────────────┬──────────────┬──────────────┐
escenarios  experimento  validacion   sensibilidad   reporte   ← orquestación
   │           │             │             │             │
   └──── comparacion / nivel_objetivo / politicas / costos ────┐  ← lógica de estudio
                                  │                            │
                               modelo  ─── demanda ─── calendario  ← MOTOR
                                  │
                                 rng                              ← azar reproducible
                                  │
                               config                            ← parámetros (no depende de nada)
```

Ideas que definen la arquitectura:

- **El MOTOR no conoce las políticas de pedido.** `sim/modelo.py:simular_replica`
  recibe un callable `politica(I, idx) -> Q` y lo invoca cada lunes. No sabe si
  detrás hay un order-up-to, una traza histórica o un muestreo empírico.
- **Las POLÍTICAS son funciones chicas** (`sim/politicas.py`): closures que
  encapsulan su estado (CA, lista de pedidos, PMF) y exponen la firma uniforme
  `(I, idx) -> Q`.
- **La capa de COMPARACIÓN/ESCENARIOS orquesta**: corre N réplicas con CRN, resume
  con IC y compara escenarios apareados.
- **REPORTE y CLI son solo salidas** (HTML/PNG y stdout); no contienen lógica de
  modelado, la toman de `sim/escenarios.py` para que CLI y reporte muestren los
  mismos números.

---

## 2. Tabla de módulos

| Módulo | Qué hace | Funciones / símbolos públicos clave | Depende de |
|---|---|---|---|
| `config.py` | Único lugar de parámetros: semilla, horizonte, ajustes Fisk, demora, costos (anclados al precio de venta; sucursal franquicia), niveles a barrer. | Constantes: `SEMILLA_BASE`, `FECHA_INICIO`, `HORIZONTE_DIAS`, `DEMANDA_LV/SD`, `DEMORA_MIN/MAX`, `PERIODO_REVISION_DIAS`, `NIVEL_SERVICIO` (=0.99), `PRECIO_VENTA` (=1450), `COSTO_UNITARIO` (=800), `H_ALMACEN` (=0.66), `P_VENTA_PERDIDA` (=`PRECIO_VENTA−COSTO_UNITARIO`=650), `K_PEDIDO` (=3000), `S_NIVELES`, `PILOTO_REPLICAS`, `PRECISION_REL`, `CONFIANZA` | `datetime` |
| `sim/calendario.py` | Calendario del horizonte y predicados de día. | `es_finde(f)`, `es_lunes(f)`, `fechas_horizonte(inicio, n) -> [date]` | `datetime` |
| `sim/rng.py` | Streams pseudoaleatorios independientes y reproducibles; uniforme abierto en (0,1). | `secuencias_replica(semilla, n_dias, n_pedidos) -> (us_demanda, us_demora)`, `secuencia_pedido(semilla, n_pedidos) -> us_pedido`, `_uniforme_abierto(rnd)` | `random` |
| `sim/demanda.py` | Demanda diaria por transformada inversa de la Fisk (log-logística). | `fisk_inversa(u, c, beta, loc)`, `demanda_dia(u, es_finde) -> int` | `config` |
| `sim/modelo.py` | **El motor.** Simula una réplica día a día; acumula estadísticas. | `simular_replica(S, fechas, us_demanda, us_demora, stock_inicial, politica_pedido=None, registro_stock=None) -> EstadisticasReplica`; dataclass `EstadisticasReplica`; `_demora(u)` | `demanda`, `calendario`, `config` |
| `sim/costos.py` | Convierte estadísticas de una réplica en costos y métricas. | `costos_replica(st, h, p, K) -> {alm,vp,ped,total}`, `metricas_replica(st) -> {fill_rate,pct_dias_sin_quiebre,sobrante_prom,sobrante_max}` | `statistics` |
| `sim/politicas.py` | Fábricas de políticas de pedido (inyectables al motor). | `order_up_to(CA)`, `traza(pedidos)`, `objetivo_ruidoso(uniformes, pmf_objetivos)`, `empirica(uniformes, pmf)`, `construir_pmf(cantidades)`, `muestrear_pmf(u, pmf)` | `collections` |
| `sim/nivel_objetivo.py` | Calcula el CA canónico del Modelo A por fórmula. | `nivel_objetivo_canonico(nivel_servicio=None, periodo=None, demora=None, semilla=None) -> int`, `momentos_diarios(semilla)` | `demanda`, `rng`, `config`, `statistics.NormalDist` |
| `sim/comparacion.py` | Corre escenarios con CRN, resume con IC y compara apareado. | `correr_escenario(construir_politica, n_replicas, stock_inicial, h, p, K) -> (costos_tot, filas)`, `resumen(costos_tot, filas)`, `diferencia_apareada(costos_a, costos_b)` | `modelo`, `rng`, `costos`, `calendario`, `experimento._t`, `config` |
| `sim/escenarios.py` | Orquesta el estudio comparativo (Modelo A vs situación actual) para CLI y reporte; caracteriza el objetivo implícito real. Corre **dos `order_up_to`**: el actual (objetivo de-facto ~785 = `round(defacto["mediana_sin_atip"])`) y el Modelo A (CA de fórmula). | `correr_estudio(n_replicas=50, h=None, p=None, K=None, ca=None, umbral_atipico=None) -> dict` (claves: `CA`, **`objetivo_actual`**, `n_replicas`, `h`, `actual`, `modelo_a`, `dif`, `pmf`, `pedidos`, `stock_inicial`, `defacto`), `objetivo_defacto(pedidos, umbral_atipico=None) -> dict` (None → `config.UMBRAL_ATIPICO=1100`) | `statistics`, `dataio`, `politicas`, `nivel_objetivo`, `comparacion`, `config` |
| `sim/validacion.py` | Valida el modelo contra la realidad. **Validación principal: reconciliación semanal** (el stock cierra) + demanda agregada (0,077%). Trayectoria de stock como diagnóstico secundario. | `reconciliar_semanal(pedidos, ventas, umbral=80) -> dict` (leaks, n_consistentes, anomalías), `comparar_politica_actual(ventas_reales, stock_inicial, S_actual=None, n_replicas=30)` (None → `config.S_ACTUAL`), `validar_trayectoria_stock(pedidos_reales, stock_inicial, n_replicas=30)` | `modelo`, `rng`, `politicas`, `calendario`, `config`, `statistics` |
| `sim/experimento.py` | Barrido de niveles S: piloto, dimensionamiento de N, barrido final, IC. | `correr_replicas(S, n, h, p, K, stock_inicial=None)`, `piloto_por_nivel(...)`, `calcular_n(...)`, `calcular_n_por_nivel(...)`, `barrido(...)`, `_t(gl, confianza)` | `modelo`, `rng`, `costos`, `calendario`, `config` |
| `sim/sensibilidad.py` | Análisis de sensibilidad: S óptimo según razón p/h; brecha actual vs Modelo A según el costo unitario de transferencia. El actual también es un `order_up_to` al objetivo de-facto (~785, filtrado por `config.UMBRAL_ATIPICO`). | `optimo_por_ratio(ratios, S_niveles, n_replicas, h_base)`, `sensibilidad_costo_unitario(costos_unitarios, n_replicas=20)` | `experimento`, `comparacion`, `politicas`, `nivel_objetivo`, `dataio`, `config` |
| `sim/reporte.py` | Genera reporte HTML autocontenido con figuras embebidas (base64). | `generar_html(ruta="results/reporte.html", n_replicas=50) -> ruta` | `escenarios`, `validacion`, `sensibilidad`, `matplotlib`, `config` |
| `sim/dataio.py` | Carga CSV de entrada y exporta el barrido. | `cargar_ventas`, `cargar_demoras`, `cargar_pedidos`, `cargar_stock_inicial`, `exportar_barrido(res, path)` | `csv`, `datetime` |
| `preparar_datos_jyq.py` | Convierte los CSV crudos de `data/jyq/` a los CSV/TXT de entrada; limpia los 7 atípicos (recuentos) y mide el objetivo de-facto con el **stock del lunes**. | `main()`, `leer_combinado`, `es_atipico` | `csv`, `datetime` |
| `run.py` | CLI: subcomandos `comparacion / reporte / validacion / sensibilidad / experimento`. | `cmd_comparacion`, `cmd_reporte`, `cmd_validacion`, `cmd_sensibilidad`, `cmd_experimento` | todo lo de arriba, `argparse`, `matplotlib` |

---

## 3. El bucle diario (`sim/modelo.py:simular_replica`)

El corazón del motor. Recorre `t = 0 … len(fechas)-1` (245 días) ejecutando, **en
este orden**, los eventos del día. El orden es deliberado y carga el sentido del
modelo. Hay un diagrama de flujo completo en `docs/diagrama-replica.md` (Mermaid +
PNG en `results/diagrama_replica.png`); abajo va la versión en prosa.

Estado: `I` = stock a mano; `llegadas` = dict `{índice_día -> cantidad que llega}`;
`idx_pedido` = nº de pedidos emitidos.

1. **Recepción.** Si `t` está en `llegadas`: se registra primero `I` actual en
   `st.sobrantes` (lo viejo que sobró justo antes de reponer — costo de oportunidad
   del inventario inmovilizado) y se suma la cantidad que llega.
2. **Demanda.** `D = demanda_dia(us_demanda[t], es_finde(f))` — Fisk por transformada
   inversa, parámetros L–V o S–D según el día.
3. **Venta perdida.** `V = mín(D, I); I -= V`. Lo no servido (`D - V`) se pierde, **no
   queda como backorder**; si hubo faltante se cuenta `dias_con_quiebre`.
4. **Emisión de pedido (solo lunes, después de vender).** `Q = politica_pedido(I, idx_pedido)`.
   Si `Q > 0`, se sortea la demora (`_demora(us_demora[idx])` ∈ {3,4}) y se agenda la
   recepción en `llegadas[t + demora]`; se incrementa `n_pedidos` e `idx_pedido`. Si
   `politica_pedido` es `None`, el motor usa por defecto el **Modelo A canónico**
   `Q = máx(0, S − I)`.

Al cierre de cada día se acumula `dias_inventario += I` (base de `h·Σstock`). Si se
pasó `registro_stock` (una lista), se le agrega el stock de fin de día — sirve para
validar la trayectoria contra la realidad.

`EstadisticasReplica` (dataclass) acumula: `demanda_total`, `perdidas_total`,
`dias_inventario`, `sobrantes` (lista), `n_pedidos`, `dias_con_quiebre`, `n_dias`.
La conversión a $ y métricas la hace después `sim/costos.py`.

---

## 4. Inyección de políticas (`sim/politicas.py`)

Esto es lo que desacopla el motor de los modelos de reposición. Cada fábrica
devuelve un callable con la firma uniforme `politica(I, idx) -> Q`:

- **`order_up_to(CA)`** — `máx(0, CA − I)`. **Es la única política que usa el estudio
  base.** Se instancia **dos veces**: una al **objetivo de-facto** (~785, situación
  actual) y otra al **CA de fórmula** (Modelo A, 1219). El motor por sí solo no distingue
  "actual" de "Modelo A": ambos son el mismo callable order-up-to con distinto nivel.
- **`traza(pedidos)`** — situación actual *trace-driven*: reemite el pedido real
  histórico `pedidos[idx]` (el más fiel; valida la dinámica observada). Función de
  librería; **no se usa en el caso base** (sí en `validacion.validar_trayectoria_stock`).
- **`objetivo_ruidoso(uniformes, pmf_objetivos)`** — order-up-to *ruidoso*: cada semana
  sortea un nivel objetivo de la PMF empírica de los objetivos reales (`stock + pedido`)
  y pide `máx(0, objetivo − I)`. Opción de librería que modelaba el actual como
  estocástico, pero **el estudio base ya NO la usa**: el actual se modela como
  `order_up_to` determinista al objetivo de-facto (~785). A diferencia de Caprese, JyQ
  **sí quiebra**, así que el modelo **sí genera ventas perdidas** (ese es el punto).
- **`empirica(uniformes, pmf)`** — variante *"stress"*: muestrea la **cantidad**
  pedida de la PMF empírica, independiente del stock a mano. Opción de librería de
  contraste; **no se usa en el caso base**.

Auxiliares: `construir_pmf(cantidades)` arma `[(valor, prob)]` ordenada;
`muestrear_pmf(u, pmf)` aplica transformada inversa sobre la acumulada. `construir_pmf`
sí lo usa `escenarios.py`, pero solo para **la figura** del reporte (no para emitir
pedidos).

Gracias a esta indirección, agregar un nuevo modelo de reposición **no toca el
motor**: se escribe una fábrica acá y se la inyecta.

---

## 5. Reproducibilidad y CRN (`sim/rng.py`)

Todo el azar deriva de `config.SEMILLA_BASE`; la réplica `r` usa `SEMILLA_BASE + r`.
Hay **tres streams independientes**, separados por offsets grandes para que no se
solapen:

- **demanda**: `random.Random(semilla)` → `us_demanda`.
- **demora**: `random.Random(semilla + 10_000_000)` → `us_demora`.
- **pedido** (política empírica): `random.Random(semilla + 20_000_000)` → `us_pedido`
  (función `secuencia_pedido`).

`_uniforme_abierto(rnd)` re-muestrea hasta obtener `u` estrictamente en (0,1): evita
exactamente 0 o 1 porque la inversa Fisk `loc + β·(u/(1−u))^(1/c)` diverge en ambos
extremos.

**CRN (Common Random Numbers):** al comparar escenarios, la réplica `r` de cada
escenario usa las mismas secuencias (misma "historia de azar"). Así las diferencias
de costo se deben a la política, no al ruido → la comparación apareada es mucho más
precisa (ver §7).

---

## 6. Nivel objetivo canónico (`sim/nivel_objetivo.py`)

`nivel_objetivo_canonico(...)` calcula el CA del Modelo A por la fórmula

```
CA = μ_{T+L} + z · σ_{T+L}
```

donde `T` = período de revisión (7 días), `L` = demora esperada (promedio de
`DEMORA_MIN`/`MAX` = 3.5). `momentos_diarios(semilla)` estima por **Monte Carlo**
(`_N_MUESTRAS = 100_000`) la media y el desvío diarios para L–V y S–D. Sobre el
intervalo de protección `T+L` se compone la demanda con peso semanal 5/7 L–V y 2/7
S–D para obtener `μ` y `var`; `z = NormalDist().inv_cdf(NIVEL_SERVICIO)`. Devuelve el
CA redondeado (entero).

---

## 7. Comparación estadística (`sim/comparacion.py`)

- **`correr_escenario(construir_politica, n, ...)`** corre `n` réplicas con CRN:
  para cada `r` deriva los tres streams desde `SEMILLA_BASE + r`, construye la
  política con `construir_politica(us_pedido)`, simula y guarda costos+métricas.
  Devuelve `(costos_tot, filas)`.
- **`resumen(costos_tot, filas)`** → medias de cada componente + `costo_medio` y la
  semi-amplitud del IC 95% (t de Student vía `experimento._t`).
- **`diferencia_apareada(costos_a, costos_b)`** → Δ apareada réplica a réplica
  `A−B`. Como ambos escenarios comparten la historia de azar (CRN), la varianza de
  la diferencia es chica y el IC es **mucho más preciso** que comparar los dos IC
  marginales por separado. `significativa` = el IC de la diferencia no contiene 0.

`sim/escenarios.py:correr_estudio` arma con esto **dos escenarios apareados, ambos
`order_up_to`**: `actual` (order-up-to al objetivo de-facto `objetivo_actual` =
`round(defacto["mediana_sin_atip"])` ≈ 785) y `modelo_a` (order-up-to al CA de fórmula
= 1219). Calcula la `dif` apareada (`actual − modelo_a`) y devuelve el dict que consumen
tanto el CLI (`cmd_comparacion`) como el reporte HTML — garantiza que ambos muestren
exactamente los mismos números. Claves del dict: **`CA`, `objetivo_actual`,
`n_replicas`, `h`, `actual`, `modelo_a`, `dif`, `pmf`, `pedidos`, `stock_inicial`,
`defacto`**. A diferencia de Caprese, acá el actual **sub-stockea** (fill ~0,938, pierde
margen): la brecha (~74% menos costo total) es **venta perdida recuperada**, no solo
capital. Antes de correr, `objetivo_defacto(pedidos, umbral_atipico)` caracteriza el
objetivo implícito real (mediana/media/desvío con y sin atípicos); **clave: el objetivo
order-up-to se mide con el stock del LUNES + pedido**, no con el de la víspera de la
entrega (ese subestima). Su salida queda en la clave **`defacto`** y de ahí sale el nivel
de-facto (`mediana_sin_atip`). La `pmf` que se devuelve es la PMF de **cantidades**
pedidas, solo para la figura.

---

## 8. Flujo de datos

```
data/jyq/*.csv ──preparar_datos_jyq.py──> data/*.csv + stock_inicial.txt ──simulación──> results/
 (CSV crudos del local)                   (entradas limpias)                             (salidas)
```

- **Entrada cruda:** `data/jyq/Pedidos JyQ - Ventas Diarias.csv` (combinado),
  `... Lunes a Viernes.csv` y `... Fin de Semana.csv` (base del ajuste Fisk, ya sin
  negativos), `... Valores Restock.csv`.
- **`preparar_datos_jyq.py`** (solo stdlib) limpia los 7 atípicos (recuentos físicos) y
  genera: `data/ventas_reales.csv` (fecha,vendidas), `data/pedidos_reales.csv`
  (fecha_lunes,cantidad,**stock del lunes**), `data/stock_inicial.txt` (pedido medio
  semanal, 544). La demanda L–V/S–D sale de los **headers** de los CSV crudos.
- **`sim/dataio.py`** carga esos CSV para validación y escenarios.
- **Salidas en `results/`:** `barrido.csv` (experimento), `reporte.html` (reporte),
  PNGs (`costo_vs_S.png`, `diagrama_replica.png`).

---

## 9. Decisiones deliberadas (a evaluar)

Como la sucursal es **franquicia**, los costos se anclan al precio de transferencia
que paga al central (`COSTO_UNITARIO = 800`) y al PVP (`PRECIO_VENTA = 1450`):
`P_VENTA_PERDIDA = 1450 − 800 = 650` (margen perdido por quiebre), `H_ALMACEN = 0.66`
$/emp·día, `K_PEDIDO = 3000` por pedido.

El almacenamiento `H_ALMACEN = 0.66` $/emp·día es **capital inmovilizado** (≈ `i·c/365`
con tasa de mantenimiento `i ≈ 0.30`): cada empanada en stock es plata pagada al central
que no rota. Como `p/h ≈ 985`, el margen perdido domina al almacén → es óptimo stockear
alto (el óptimo de costo del barrido, ~1150, coincide con el CA de 99%). El estudio valida
y **mejora**: el local sub-stockea (~785) y el Modelo A recupera margen.

Dos parámetros quedan abiertos a **sensibilidad**:

- **Costo unitario de transferencia (`COSTO_UNITARIO = 800`)** — es confidencial y
  fija la venta perdida `P_VENTA_PERDIDA = PRECIO_VENTA − c`. Se barre en
  `sim/sensibilidad.py:sensibilidad_costo_unitario`, que mide cómo cambia la brecha
  actual vs Modelo A al mover `c`.
- **Nivel de servicio (`NIVEL_SERVICIO = 0.99`)** — fija el `z` con que se calcula el
  CA (`CA = μ_{T+L} + z·σ_{T+L}` → CA = 1219). El 99% sale de que `p/h ≈ 985` empuja el
  óptimo a un nivel alto. La robustez del nivel objetivo frente a la razón `p/h` se
  explora con `sim/sensibilidad.py:optimo_por_ratio`.

---

## 10. Dónde tocar para cambiar cada cosa

| Quiero… | Archivo |
|---|---|
| Cambiar un parámetro (semilla, horizonte, costos, niveles S, nivel de servicio) | `config.py` |
| Agregar una **nueva política de pedido** | `sim/politicas.py` (nueva fábrica `(I, idx)->Q`); inyectarla en `sim/escenarios.py`. El caso base usa solo `order_up_to`; `objetivo_ruidoso`/`empirica`/`traza` quedan como opciones de librería |
| Cambiar el **nivel de-facto del actual** (~785) o el filtro de atípicos | `sim/escenarios.py:objetivo_defacto` (define `mediana_sin_atip`) y `config.UMBRAL_ATIPICO`; cómo se mide el objetivo (stock del lunes + pedido) está en `preparar_datos_jyq.py` |
| Cambiar/agregar una **métrica o componente de costo** | `sim/costos.py` (y `EstadisticasReplica` en `sim/modelo.py` si requiere un acumulador nuevo) |
| Cambiar la distribución de demanda o de demora | `sim/demanda.py` / `sim/modelo.py:_demora` (+ parámetros en `config.py`) |
| Agregar un **nuevo escenario** al estudio | `sim/escenarios.py:correr_estudio` |
| Cambiar la **validación principal** (reconciliación semanal) o el umbral de anomalía | `sim/validacion.py:reconciliar_semanal` |
| Cambiar la **sensibilidad** (S óptimo por p/h, o brecha vs costo unitario) | `sim/sensibilidad.py:optimo_por_ratio` / `sensibilidad_costo_unitario` |
| Agregar/cambiar una **figura o sección del reporte** | `sim/reporte.py` |
| Cambiar cómo se dimensiona N o se barre S | `sim/experimento.py` |
| Cambiar el cálculo del CA | `sim/nivel_objetivo.py` |
| Cambiar el parsing de los CSV crudos de entrada | `preparar_datos_jyq.py` |
| Agregar un subcomando de CLI | `run.py` |

---

## 11. Cómo correr y testear

Preparar datos (una vez, requiere los CSV crudos en `data/jyq/`):

```bash
python3 preparar_datos_jyq.py
```

Comandos del CLI (`run.py`):

```bash
python3 run.py comparacion [--replicas N]   # Actual (order-up-to de-facto ~785) vs Modelo A (CA=1219); diferencia apareada
python3 run.py reporte      [--replicas N]   # genera results/reporte.html
python3 run.py validacion                    # reconciliación semanal (stock cierra) + demanda agregada (0,077%)
python3 run.py sensibilidad                  # S óptimo por razón p/h; brecha actual vs Modelo A según costo unitario
python3 run.py experimento                   # piloto → dimensiona N → barrido S → S óptimo + costo_vs_S.png
```

`--replicas` por defecto = 50 en `comparacion` y `reporte`.

Tests:

```bash
python3 -m pytest -v
```

(Instalación del tooling por apt: `apt-get install -y python3-pytest python3-matplotlib`.)
