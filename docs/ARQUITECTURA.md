# ARQUITECTURA — Inventario Caprese (TP2 Simulación)

Mapa técnico del código para quien va a tocarlo. Todo es Python 3 **solo stdlib**
(salvo `matplotlib`, instalable por apt, que se usa únicamente para figuras). Para
el porqué del modelo (costos, distribuciones, política), ver
`docs/superpowers/specs/2026-06-17-simulacion-tp2-diseno.md`.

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
| `config.py` | Único lugar de parámetros: semilla, horizonte, ajustes Fisk, demora, costos (anclados al precio de venta; sucursal franquicia), capacidad de freezer, niveles a barrer. | Constantes: `SEMILLA_BASE`, `FECHA_INICIO`, `HORIZONTE_DIAS`, `DEMANDA_LV/SD`, `DEMORA_MIN/MAX`, `PERIODO_REVISION_DIAS`, `NIVEL_SERVICIO` (=0.99), `PRECIO_VENTA` (=1450), `COSTO_UNITARIO` (=800), `H_ALMACEN` (=0.66), `P_VENTA_PERDIDA` (=`PRECIO_VENTA−COSTO_UNITARIO`=650), `K_PEDIDO` (=3000), `FREEZER_CAPACIDAD`, `COSTO_DESCARTE` (=`COSTO_UNITARIO`=800), `S_NIVELES`, `PILOTO_REPLICAS`, `PRECISION_REL`, `CONFIANZA` | `datetime` |
| `sim/calendario.py` | Calendario del horizonte y predicados de día. | `es_finde(f)`, `es_lunes(f)`, `fechas_horizonte(inicio, n) -> [date]` | `datetime` |
| `sim/rng.py` | Streams pseudoaleatorios independientes y reproducibles; uniforme abierto en (0,1). | `secuencias_replica(semilla, n_dias, n_pedidos) -> (us_demanda, us_demora)`, `secuencia_pedido(semilla, n_pedidos) -> us_pedido`, `_uniforme_abierto(rnd)` | `random` |
| `sim/demanda.py` | Demanda diaria por transformada inversa de la Fisk (log-logística). | `fisk_inversa(u, c, beta, loc)`, `demanda_dia(u, es_finde) -> int` | `config` |
| `sim/modelo.py` | **El motor.** Simula una réplica día a día; acumula estadísticas. | `simular_replica(S, fechas, us_demanda, us_demora, stock_inicial, politica_pedido=None, registro_stock=None, capacidad=None) -> EstadisticasReplica`; dataclass `EstadisticasReplica`; `_demora(u)` | `demanda`, `calendario`, `config` |
| `sim/costos.py` | Convierte estadísticas de una réplica en costos y métricas. | `costos_replica(st, h, p, K, c_desc=0.0) -> {alm,vp,ped,desc,total}`, `metricas_replica(st) -> {fill_rate,pct_dias_sin_quiebre,sobrante_prom,sobrante_max}` | `statistics` |
| `sim/politicas.py` | Fábricas de políticas de pedido (inyectables al motor). | `order_up_to(CA)`, `traza(pedidos)`, `objetivo_ruidoso(uniformes, pmf_objetivos)`, `empirica(uniformes, pmf)`, `construir_pmf(cantidades)`, `muestrear_pmf(u, pmf)` | `collections` |
| `sim/nivel_objetivo.py` | Calcula el CA canónico del Modelo A por fórmula. | `nivel_objetivo_canonico(nivel_servicio=None, periodo=None, demora=None, semilla=None) -> int`, `momentos_diarios(semilla)` | `demanda`, `rng`, `config`, `statistics.NormalDist` |
| `sim/comparacion.py` | Corre escenarios con CRN, resume con IC y compara apareado. | `correr_escenario(construir_politica, n_replicas, stock_inicial, h, p, K, capacidad=None, c_desc=0.0) -> (costos_tot, filas)`, `resumen(costos_tot, filas)`, `diferencia_apareada(costos_a, costos_b)` | `modelo`, `rng`, `costos`, `calendario`, `experimento._t`, `config` |
| `sim/escenarios.py` | Orquesta el estudio comparativo (Modelo A vs situación actual, **sin descarte** por defecto) para CLI y reporte; caracteriza el objetivo implícito real. | `correr_estudio(n_replicas=50, capacidad=None, c_desc=None, h=None, p=None, K=None, ca=None, umbral_atipico=500) -> dict` (claves: `actual`, `modelo_a`, `dif`, `defacto`, `freezer`, `h`, `CA`, `pmf`, `pedidos`, `stock_inicial`, `capacidad`, `n_replicas`), `objetivo_defacto(pedidos, umbral_atipico=500) -> dict` | `statistics`, `dataio`, `politicas`, `nivel_objetivo`, `comparacion`, `config` |
| `sim/validacion.py` | Valida el modelo contra la realidad. **Validación principal: reconciliación semanal** (el stock cierra sin descarte). Demanda agregada y trayectoria de stock quedan como diagnóstico secundario. | `reconciliar_semanal(pedidos, ventas, umbral=80) -> dict` (leaks, n_consistentes, anomalías), `comparar_politica_actual(ventas_reales, stock_inicial, S_actual=380, n_replicas=30)`, `validar_trayectoria_stock(pedidos_reales, stock_inicial, n_replicas=30, capacidad=None)` | `modelo`, `rng`, `politicas`, `calendario`, `config`, `statistics` |
| `sim/experimento.py` | Barrido de niveles S: piloto, dimensionamiento de N, barrido final, IC. | `correr_replicas(S, n, h, p, K, stock_inicial=None)`, `piloto_por_nivel(...)`, `calcular_n(...)`, `calcular_n_por_nivel(...)`, `barrido(...)`, `_t(gl, confianza)` | `modelo`, `rng`, `costos`, `calendario`, `config` |
| `sim/sensibilidad.py` | Análisis de sensibilidad: S óptimo según razón p/h; costos según capacidad × costo de descarte. | `optimo_por_ratio(ratios, S_niveles, n_replicas, h_base)`, `sensibilidad_descarte(capacidades, costos_descarte, n_replicas=20)` | `experimento`, `comparacion`, `politicas`, `nivel_objetivo`, `dataio`, `config` |
| `sim/reporte.py` | Genera reporte HTML autocontenido con figuras embebidas (base64). | `generar_html(ruta="results/reporte.html", n_replicas=50) -> ruta` | `escenarios`, `validacion`, `sensibilidad`, `matplotlib`, `config` |
| `sim/dataio.py` | Carga CSV de entrada y exporta el barrido. | `cargar_ventas`, `cargar_demoras`, `cargar_pedidos`, `cargar_stock_inicial`, `exportar_barrido(res, path)` | `csv`, `datetime` |
| `preparar_datos.py` | Convierte los Excel de la sucursal a los CSV/TXT de entrada (parsea .xlsx con zipfile+ElementTree, solo stdlib). | `main()`, `leer_hoja`, `ventas_diarias`, `stock_inicial`, `demoras`, `pedidos_semanales` | `zipfile`, `xml`, `csv`, `datetime` |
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
   del freezer), se suma la cantidad que llega, y si `capacidad is not None` y se
   supera, **el excedente se descarta**: `descartes_total += I - capacidad; I = capacidad`.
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
`dias_inventario`, `sobrantes` (lista), `n_pedidos`, `dias_con_quiebre`, `n_dias`,
`descartes_total`. La conversión a $ y métricas la hace después `sim/costos.py`.

---

## 4. Inyección de políticas (`sim/politicas.py`)

Esto es lo que desacopla el motor de los modelos de reposición. Cada fábrica
devuelve un callable con la firma uniforme `politica(I, idx) -> Q`:

- **`order_up_to(CA)`** — Modelo A (Pedido Variable, Momento Fijo): `máx(0, CA − I)`.
- **`traza(pedidos)`** — situación actual *trace-driven*: reemite el pedido real
  histórico `pedidos[idx]` (el más fiel; valida la dinámica observada).
- **`objetivo_ruidoso(uniformes, pmf_objetivos)`** — **escenario del actual** (clave
  `actual` en `correr_estudio`): order-up-to *ruidoso*. Cada semana sortea un nivel
  objetivo de la PMF empírica de los objetivos reales (`stock + pedido`) **excluyendo
  los atípicos** (≤ `umbral_atipico`: picos de fiestas + el ajuste de inventario de
  enero) y pide la diferencia `máx(0, objetivo − I)`. Modela la situación actual
  estocástica respetando que la sucursal de-facto apunta a un nivel (~380) con
  variabilidad. Permite réplicas independientes e IC.
- **`empirica(uniformes, pmf)`** — variante *"stress"*: muestrea la **cantidad**
  pedida de la PMF empírica, independiente del stock a mano. Al ignorar la estructura
  order-up-to (no se ajusta al stock disponible) es más extrema; se conserva como
  contraste, no se usa en el caso base.

Auxiliares: `construir_pmf(cantidades)` arma `[(valor, prob)]` ordenada;
`muestrear_pmf(u, pmf)` aplica transformada inversa sobre la acumulada.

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

`sim/escenarios.py:correr_estudio` arma con esto **dos escenarios apareados**:
`actual` (situación de-facto ~380, construida con **`objetivo_ruidoso(u, pmf_obj)`**)
y `modelo_a` (order-up-to al CA de fórmula). Por defecto corre **sin descarte**
(`capacidad=None`): el caso base reencuadrado no modela desperdicio (el PO confirmó que
no se tira producto). Calcula la `dif` apareada (`actual − modelo_a`) y devuelve el dict
que consumen tanto el CLI (`cmd_comparacion`) como el reporte HTML — garantiza que ambos
muestren exactamente los mismos números. Claves del dict: **`actual`, `modelo_a`, `dif`,
`defacto`, `freezer`, `h`, `CA`, `pmf`, `pedidos`, `stock_inicial`, `capacidad`,
`n_replicas`** (ya **no** `trace`/`empirica`/`dif_emp`/`dif_trace`). Antes de correr,
`objetivo_defacto(pedidos, umbral_atipico)` caracteriza el objetivo implícito real
(mediana/media/desvío con y sin atípicos, nº de atípicos, y correlación pedido-stock —
~−0,46 sin atípicos); su salida queda en la clave **`defacto`** y alimenta la PMF de
objetivos (que excluye los atípicos > umbral) y el reporte.

El descarte por capacidad de freezer pasó a ser **sensibilidad opcional** ("¿y si
tiraran el excedente?"): se activa pasando `capacidad`/`c_desc` a `correr_estudio` o
desde `sim/sensibilidad.py:sensibilidad_descarte`, pero **no es parte del caso base**.

---

## 8. Flujo de datos

```
data/*.xlsx ──preparar_datos.py──> data/*.csv + stock_inicial.txt ──simulación──> results/
 (Excel sucursal)                  (entradas limpias)                              (salidas)
```

- **Entrada cruda:** `data/DatosCapresse.xlsx`, `data/Pedidos_Capresse.xlsx`,
  `data/DatosDemora.xlsx`.
- **`preparar_datos.py`** (solo stdlib: un .xlsx es un ZIP de XML, se parsea con
  `zipfile` + `ElementTree`) genera:
  `data/ventas_reales.csv` (fecha,vendidas), `data/demoras_reales.csv`
  (fecha_pedido,dias_demora), `data/pedidos_reales.csv`
  (fecha_lunes,cantidad,stock_ese_dia), `data/stock_inicial.txt` (entero al 15/08/2025).
- **`sim/dataio.py`** carga esos CSV para validación y escenarios.
- **Salidas en `results/`:** `barrido.csv` (experimento), `reporte.html` (reporte),
  PNGs (`costo_vs_S.png`, `diagrama_replica.png`).

---

## 9. Decisiones deliberadas (a evaluar)

Como la sucursal es **franquicia**, los costos se anclan al precio de transferencia
que paga al central (`COSTO_UNITARIO = 800`) y al PVP (`PRECIO_VENTA = 1450`):
`P_VENTA_PERDIDA = 1450 − 800 = 650` (margen perdido por quiebre), `H_ALMACEN = 0.66`
$/emp·día, `K_PEDIDO = 3000` por pedido.

**El caso base NO descarta.** El estudio se reencuadró a "sin descarte / validar +
afinar": el PO confirmó que la sucursal no tira producto, y la reconciliación semanal
(`validacion.reconciliar_semanal`) lo respalda (los pedidos siguen al consumo, leak
≈ 0). El freezer limitado se trata como **lugares liberados** —cuánto espacio deja
libre el Modelo A para sabores de alta rotación—, **no** como un costo de descarte.
El almacenamiento `H_ALMACEN = 0.66` es capital inmovilizado.

El descarte por capacidad existe como **sensibilidad OPCIONAL** ("¿y si tiraran el
excedente?"), con dos parámetros que **no actúan en el caso base**:

- **`FREEZER_CAPACIDAD = 764`** — si se pasa `capacidad` a `modelo.simular_replica`,
  el stock por encima se descarta. En el caso base `capacidad=None` (sin tope).
- **`COSTO_DESCARTE = COSTO_UNITARIO = 800`** — el descarte valdría el **costo de
  transferencia completo** (empanadas ya pagadas al central, tiradas sin rescate).

Se **barren por sensibilidad** en `sim/sensibilidad.py:sensibilidad_descarte`
(capacidad × costo_descarte). Detalle importante: **el Modelo A (CA = 339) nunca
descarta** —su order-up-to mantiene el stock bajo la capacidad—, así que su costo es
insensible a estos parámetros y sirve de control.

---

## 10. Dónde tocar para cambiar cada cosa

| Quiero… | Archivo |
|---|---|
| Cambiar un parámetro (semilla, horizonte, costos, capacidad, niveles S, nivel de servicio) | `config.py` |
| Agregar una **nueva política de pedido** | `sim/politicas.py` (nueva fábrica `(I, idx)->Q`, p.ej. `objetivo_ruidoso`); inyectarla en `sim/escenarios.py` |
| Cambiar cómo se **caracteriza el objetivo de-facto** del actual (mediana/desvío/corr) | `sim/escenarios.py:objetivo_defacto` (alimenta `objetivo_ruidoso` y la clave `defacto`) |
| Cambiar/agregar una **métrica o componente de costo** | `sim/costos.py` (y `EstadisticasReplica` en `sim/modelo.py` si requiere un acumulador nuevo) |
| Cambiar la distribución de demanda o de demora | `sim/demanda.py` / `sim/modelo.py:_demora` (+ parámetros en `config.py`) |
| Agregar un **nuevo escenario** al estudio | `sim/escenarios.py:correr_estudio` |
| Cambiar la **validación principal** (reconciliación semanal sin descarte) o el umbral de anomalía | `sim/validacion.py:reconciliar_semanal` |
| Activar el **descarte** (sensibilidad opcional "¿y si tiraran el excedente?") | pasar `capacidad`/`c_desc` a `correr_estudio`, o `sim/sensibilidad.py:sensibilidad_descarte` |
| Agregar/cambiar una **figura o sección del reporte** | `sim/reporte.py` |
| Cambiar cómo se dimensiona N o se barre S | `sim/experimento.py` |
| Cambiar el cálculo del CA | `sim/nivel_objetivo.py` |
| Cambiar el parsing de los Excel de entrada | `preparar_datos.py` |
| Agregar un subcomando de CLI | `run.py` |

---

## 11. Cómo correr y testear

Preparar datos (una vez, requiere los .xlsx en `data/`):

```bash
python3 preparar_datos.py
```

Comandos del CLI (`run.py`):

```bash
python3 run.py comparacion [--replicas N]   # Actual (de-facto ~380) vs Modelo A, sin descarte; informa lugares de freezer liberados
python3 run.py reporte      [--replicas N]   # genera results/reporte.html
python3 run.py validacion                    # reconciliación semanal (stock cierra sin descarte) + demanda agregada
python3 run.py sensibilidad                  # S óptimo por razón p/h; capacidad × costo de descarte (sensibilidad opcional)
python3 run.py experimento                   # piloto → dimensiona N → barrido S → S óptimo + costo_vs_S.png
```

`--replicas` por defecto = 50 en `comparacion` y `reporte`.

Tests:

```bash
python3 -m pytest -v
```

(Instalación del tooling por apt: `apt-get install -y python3-pytest python3-matplotlib`.)
