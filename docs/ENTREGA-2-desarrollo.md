# ENTREGA 2 — Estudio de simulación del inventario de empanadas de Caprese

> Borrador para revisión del grupo. Desarrolla las **10 etapas de un estudio de
> simulación** (Cap. 1 de la bibliografía) aplicadas al caso de la sucursal de
> Resistencia. Las etapas 1–4 retoman y formalizan lo presentado en el TP1; las
> etapas 5–10 son el aporte de esta entrega. Una vez aprobado, se integra a
> `UTN-Simulación-TPI1-Grupo_Farming Simulator 2008.md`.

---

## Etapa 1 — Definición del sistema bajo estudio

El sistema es la **reposición y venta de empanadas de Caprese** en la sucursal de
Central de Pizzas y Empanadas (Resistencia). La Caprese es un sabor de **baja
rotación**: para cuando llega el pedido semanal siguiente todavía quedan unidades sin
vender, que ocupan un freezer de capacidad limitada. Mantener ese excedente es un
**costo de oportunidad** (espacio que no usan los sabores de alta rotación).

- **Frontera:** el subsistema de stock de Caprese. Entra mercadería desde la Central;
  sale por venta al cliente. El freezer impone el límite físico.
- **Entradas no controladas (variables aleatorias):** demanda diaria de Caprese y días
  de demora del proveedor.
- **Variable de decisión (controlada):** el **nivel objetivo de stock `S`**
  (*order-up-to*) con el que se arma el pedido semanal.
- **Variable de respuesta:** el **costo total** del horizonte.
- **Objetivo:** hallar el `S` que **minimiza el costo total** = almacenamiento +
  venta perdida + costo de pedido.

La política real hoy es informal: la gerente pide "a ojo" buscando que el stock quede
**por encima de ~380 unidades**. Ese valor se toma como **política actual de
referencia** (`S = 380`) para medir cuánto se ahorraría optimizando.

## Etapa 2 — Modelo conceptual (modelo base)

Simulación de **eventos a paso fijo** (Incremento de Tiempo Constante), `Δt = 1 día`,
horizonte **terminal de 245 días** (15/08/2025 → 17/04/2026). Cada día se ejecutan, en
este orden:

1. **Recepción:** si vence un pedido, ingresa al stock (se registra el sobrante previo).
2. **Demanda:** se genera la demanda del día (distinta para L–V y S–D).
3. **Venta (venta perdida):** `venta = mín(demanda, stock)`; lo no cubierto se pierde
   (no hay backorder: el cliente que no encuentra Caprese se va).
4. **Emisión de pedido:** los **lunes**, después de vender, `Q = máx(0, S − stock)`,
   con recepción en `t + demora`.
5. **Acumulación:** se suma el stock de fin de día (base del costo de almacenamiento).

El detalle del flujo está en el diagrama de una réplica (`results/diagrama_replica.png`).

## Etapa 3 — Recolección y análisis de datos

Se relevaron del Sistema integrado de stock y ventas de la sucursal:

| Fuente | Contenido | Período |
|---|---|---|
| `DatosCapresse.xlsx` | ventas diarias de Caprese | 15/08/2025 – 17/04/2026 (246 días) |
| `Pedidos_Capresse.xlsx` | pedidos semanales, stock y `S` objetivo real | 18/08/2025 – 06/04/2026 (34 pedidos) |
| `DatosDemora.xlsx` | demora real de cada pedido | 11/08/2025 – 01/06/2026 (43 pedidos) |

**Ajustes de distribución (del TP1, no se recalculan):** la demanda diaria sigue una
**Fisk (log-logística)** distinta según el tipo de día, y la demora una **uniforme
discreta**:

- Demanda **L–V**: Fisk `c = 6,16 ; β = 35,9 ; loc = −13,3`
- Demanda **S–D**: Fisk `c = 5,48 ; β = 27,1 ; loc = −4,4`
- Demora del proveedor: **Uniforme discreta {3, 4}** días

Estadísticos de los datos crudos: total **5.926** unidades vendidas, media **24,1/día**.
El `S` objetivo real de los pedidos resultó **muy variable** (media 427, rango 184–944),
lo que confirma que la política actual es informal y no un `S` fijo.

## Etapa 4 — Modelo preliminar (implementación)

El modelo se implementó en **Python 3 (solo biblioteca estándar)** por restricción del
entorno (sin numpy/pandas). Estructura modular:

- `sim/demanda.py` — muestreo de la Fisk por **transformada inversa**:
  `x = loc + β·(u/(1−u))^(1/c)`.
- `sim/rng.py` — generación pseudoaleatoria con **dos streams independientes** (demanda
  y demora) y **Números Aleatorios Comunes (CRN)**.
- `sim/modelo.py` — la corrida de una réplica (los 5 pasos diarios).
- `sim/costos.py` — `costo_total = h·Σstock + p·Σperdidas + K·nº_pedidos` y métricas
  (fill rate, % de días sin quiebre, sobrante medio).
- `sim/experimento.py`, `sim/sensibilidad.py`, `sim/validacion.py` — diseño de
  experimentos, sensibilidad y contraste con datos reales.

**Costos representativos** (se justifican y se barren por sensibilidad):
`h = 1,0` $/empanada·día, `p = 50,0` $/empanada perdida, `K = 200,0` $/pedido.
**Reproducibilidad total:** toda la aleatoriedad deriva de `SEMILLA_BASE = 12345`.

## Etapa 5 — Verificación del modelo

La verificación responde *"¿el programa hace lo que el modelo conceptual dice?"*. Se
abordó con una **suite de pruebas automatizadas** (`pytest`, 24 casos, todas en verde) y
controles de coherencia:

- **CRN correcto:** dos niveles de `S` distintos comparten exactamente la misma historia
  de demanda por réplica (`test_crn_misma_historia_distinto_S`) → las diferencias de
  costo son atribuibles a `S`, no al ruido.
- **Conservación del stock:** la venta nunca supera al stock disponible
  (`venta = mín(D, I)`); las pérdidas son exactamente `D − venta`.
- **Monotonías esperadas:** a mayor `S`, mayor sobrante medio y mayor costo de
  almacenamiento; el fill rate crece y se satura en 1,0 (sin quiebres) — todo se observa
  en el barrido, confirmando la lógica.
- **Pruebas unitarias** de demanda, costos, calendario (finde/lunes), carga de datos y
  cálculo del tamaño de muestra.

## Etapa 6 — Validación del modelo

La validación responde *"¿el modelo representa la realidad?"*, contrastando contra los
datos históricos del local (`python3 run.py validacion`).

**6.1 Validación de la demanda.** Simulando la política actual `S = 380` (30 réplicas)
y comparando las ventas totales:

| | Real | Simulado (S=380) |
|---|---:|---:|
| Ventas totales | **5.926** | **5.918** (rango 5.622–6.302) |
| Diferencia relativa | — | **0,13 %** |

El total real cae **dentro del rango simulado** y a 0,13 % de la media → el modelo de
demanda reproduce la realidad. *(Matiz: con `S = 380` el modelo no quiebra, por lo que
la comparación valida principalmente la demanda total agregada.)*

**6.2 Validación de la demora — observación documentada.** La demora real (43 pedidos)
mostró una **cola de 5 días** ausente en el modelo:

| Demora | Real | Modelo `Uniforme{3,4}` |
|---:|---:|---:|
| 3 días | 18 (41,9 %) | 50 % |
| 4 días | 21 (48,8 %) | 50 % |
| 5 días | 4 (9,3 %) | — |

Los **4 casos** de 5 días se concentran en **Navidad/Año Nuevo** (07, 19 y 26/12/2025 y
12/01/2026): son **atípicos** por el cierre logístico de las fiestas. Se decide
**dejarlos de lado** y conservar la `Uniforme{3,4}`; excluida esa cola, la distribución
real es **46,2 % / 53,8 %**, prácticamente la uniforme supuesta. La demora queda
**validada** para la operación normal.

> Las pruebas de números pseudoaleatorios (uniformidad e independencia) las realizó el
> grupo en planilla de cálculo y no se reimplementan aquí.

## Etapa 7 — Modelo final

Validado el modelo, se fija el **modelo raíz** para comparar escenarios. Parámetros
congelados:

- Horizonte 245 días, `Δt = 1 día`, simulación terminal.
- Demanda Fisk (L–V y S–D) por transformada inversa; demora `Uniforme{3,4}`.
- Venta perdida; pedido los lunes `Q = máx(0, S − stock)`; recepción en `t + demora`.
- Stock inicial real al 15/08/2025 = **367** (stock del primer lunes más las ventas de
  los días previos 15–17/08).
- Costos `h = 1`, `p = 50`, `K = 200`; semilla base 12345 con CRN entre escenarios.

## Etapa 8 — Determinación de los escenarios

Cada **escenario es un nivel de `S`**. Se barre `S ∈ {240, 260, …, 420}` (paso 20),
comparando todos los escenarios con **CRN** (misma historia de azar por réplica).

**Tamaño de muestra N (afinado).** Se exige una semi-amplitud relativa del IC 95 %
**≤ 5 %**. Como la varianza del costo es **heterogénea** (los `S` bajos quiebran y son
muy dispersos; los altos no quiebran y son casi deterministas), se corre un **piloto de
10 réplicas en cada nivel** y se calcula el `N` requerido por nivel, adoptando el
**máximo** (escenario de peor varianza). Resultado: `S = 240` exige **N = 21** y el resto
N = 10 → se adopta **N = 21**, garantizando la precisión en todo el barrido.

**Resultados del barrido (N = 21):**

| S | Costo medio | ±IC 95 % | Fill rate | % días sin quiebre | Sobrante medio |
|---:|---:|---:|---:|---:|---:|
| 240 | 43.272 | ±1.700 | 0,959 | 0,943 | 26,8 |
| **260** | **40.734** | ±1.170 | 0,980 | 0,970 | 38,9 |
| 280 | 41.345 | ±742 | 0,991 | 0,985 | 55,7 |
| 300 | 44.236 | ±507 | 0,997 | 0,994 | 76,4 |
| 320 | 48.179 | ±512 | 0,999 | 0,998 | 95,6 |
| 340 | 52.725 | ±569 | 1,000 | 1,000 | 115,0 |
| 360 | 57.481 | ±574 | 1,000 | 1,000 | 134,4 |
| **380** | **62.252** | ±573 | 1,000 | 1,000 | 153,8 |
| 400 | 67.023 | ±572 | 1,000 | 1,000 | 173,2 |
| 420 | 71.795 | ±572 | 1,000 | 1,000 | 192,7 |

El **mínimo de costo está en `S = 260`** (40.734). La curva completa con el óptimo y la
política actual marcados está en `results/costo_vs_S.png`.

## Etapa 9 — Análisis de sensibilidad

El óptimo depende de la razón **`p/h`** (cuánto pesa una venta perdida frente al
almacenamiento), el parámetro más incierto. Variando `p/h`:

| p/h | S óptimo |
|---:|---:|
| 10 | 240 |
| 50 | 260 |
| 100 | 280 |

Patrón **monótono y robusto**: a mayor castigo del quiebre, conviene subir `S`. Pero aun
en el caso más penalizado (`p/h = 100`) el óptimo (280) queda **muy por debajo** del
umbral actual de 380 → la conclusión de sobre-stock es **robusta** a la estructura de
costos.

## Etapa 10 — Documentación, conclusiones y recomendaciones

**Conclusión principal.** La política actual (`S ≈ 380`) logra 100 % de servicio pero
inmoviliza en promedio **~154 empanadas** y cuesta **62.252**. El nivel óptimo
**`S = 260`** cuesta **40.734** — un **ahorro ≈ 34,6 %** — sacrificando solo ~2 puntos de
fill rate (98,0 %) y ~3 puntos de días sin quiebre (97,0 %). El sobrante medio baja de
~154 a ~39 unidades, liberando freezer para sabores de alta rotación.

**Recomendaciones.**

1. **Bajar el nivel objetivo a `S ≈ 260`** (o `280` si se prioriza el servicio: cuesta
   apenas 41.345 con 99,1 % de fill rate). Reemplazar el criterio "a ojo" por un
   *order-up-to* fijo `Q = máx(0, S − stock)`.
2. **Reservar la capacidad de freezer liberada** para Jamón y Queso / Carne a Cuchillo
   (los sabores que sí quiebran).
3. **Revisar `p/h` con datos contables reales** para afinar el óptimo dentro del rango
   240–280.

**Limitaciones y trabajo futuro.**

- La validación de demanda es agregada; una validación más fina alimentaría la demanda
  real día a día para contrastar la dinámica del stock.
- La demora se modela `Uniforme{3,4}`; la cola navideña de 5 días podría incorporarse en
  un escenario estacional específico.
- Conviene refinar la grilla alrededor del óptimo (S = 240–280 con paso 10) para mayor
  precisión.

**Reproducibilidad.** Todo el estudio se reproduce con:
`python3 preparar_datos.py` (Excel → CSV), `python3 run.py experimento`,
`python3 run.py sensibilidad`, `python3 run.py validacion`, `python3 -m pytest`.
