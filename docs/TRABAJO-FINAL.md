# Trabajo Práctico Integrador — Simulación

### Estudio de simulación del inventario de empanadas de Caprese

**UTN — Facultad Regional Resistencia · Simulación · 2026**
**Cátedra:** Vecchi / Aquino
**Grupo:** Farming Simulator 2008

> Documento final consolidado. Integra el TP1 (formulación, datos y ajuste de
> distribuciones) con el TP2 (desarrollo de las 10 etapas del estudio de simulación,
> experimentación, verificación, validación y conclusiones).
>
> *Nota sobre figuras:* las figuras estadísticas del ajuste de distribuciones (histogramas
> y salidas de Stat::Fit) se encuentran en el documento original del TP1 y en las planillas
> enlazadas. Las figuras de la simulación (diagrama del algoritmo y curva de costos) son
> archivos del repositorio (`results/`) y se referencian con su ruta.

---

# Índice

**Parte I — Formulación del problema (TP1)**
1. Situación problemática
2. Detalles del sistema
3. Variable de estudio
4. Toma de datos reales
5. Identificación de la distribución asociada
6. Generación de valores para las variables aleatorias

**Parte II — Estudio de simulación: las 10 etapas (TP2)**
1. Definición del sistema bajo estudio
2. Modelo conceptual (modelo base)
3. Recolección y análisis de datos
4. Modelo preliminar (implementación)
5. Verificación del modelo
6. Validación del modelo
7. Modelo final
8. Determinación de los escenarios
9. Análisis de sensibilidad
10. Documentación, conclusiones y recomendaciones

---

# PARTE I — Formulación del problema (TP1)

## 1. Situación problemática

Central de Pizzas y Empanadas es una cadena con más de 8 años de trayectoria y más de
100 sucursales en el país. Su producto más característico son las empanadas, con más de
15 sabores. La **sucursal de Resistencia** (Irigoyen 463) opera de lunes a viernes de
11:00 a 14:00 y todos los días de 19:30 a 00:30, y recibe pedidos por la app oficial,
teléfono y PedidosYa.

La sucursal recibe las empanadas ya preparadas, enviadas en cajas de 6 unidades desde
CABA, con una demora de **al menos 3 días**. Los pedidos de stock se hacen **una vez por
semana y de forma manual** por la gerente. Las empanadas se conservan congeladas en dos
freezers de **espacio limitado**.

Se identifican dos problemas de stock:

- Sabores de **alta rotación** (Jamón y Queso, Carne a Cuchillo) que **quiebran** antes
  de los 7 días.
- Sabores de **baja rotación** (**Caprese**, Puerro y Hongos, Roquefort con Jamón) que
  **sobran** cuando llega el pedido siguiente.

Mantener exceso de un sabor de baja rotación genera un **costo de oportunidad**: ese
espacio de freezer no puede usarse para los sabores más vendidos.

**Problema.** El espacio de freezer es limitado y, aun así, la Caprese sobra cada
semana. El local necesita estimar con precisión cuánto venderá y cuánto conviene tener.

**Objetivo de la simulación.** Determinar el nivel de stock de Caprese por semana que
**minimice el costo total** (exceso de almacenamiento, ventas perdidas y pedidos), y
analizar el comportamiento actual del sistema.

## 2. Detalles del sistema

El sistema modelado es la **reposición y venta de empanadas de Caprese** en la sucursal.
Opera de forma continua (se usa para pedir y registrar llegadas, no solo en horario de
atención). El pedido se hace en un día fijo: **los lunes**, una vez por semana.

Se distingue la demanda **entre semana** (doble turno) de la de **fin de semana** (solo
turno noche), porque difieren significativamente.

- **Estado:** cantidad de empanadas de Caprese en stock en el instante *t*.
- **Eventos:** venta (descuento de stock), emisión de la orden de reposición (semanal) y
  recepción del stock de la Central.
- **Entidades:** la orden de reposición (lote). *(El "pedido del cliente" del TP1 se
  simplificó a "empanadas vendidas por día".)*
- **Recurso:** los freezers (limitan el stock máximo).
- **Atributos de la orden:** fecha de pedido, fecha de ingreso, cantidad ingresada.

## 3. Variable de estudio

Variables del sistema (ambas discretas):

1. **Cantidad de empanadas de Caprese vendidas por día** (aleatoria, exógena, no
   controlada).
2. **Días de demora** de entrega del pedido semanal (aleatoria, exógena, no controlada).

La toma de datos abarcó del **15/08/2025 al 17/04/2026**; para la demora se pidieron
datos hasta el **01/06/2026**. La venta de una Caprese se considera registrada cuando el
pedido impacta en el sistema; la cantidad diaria es la suma de los registros del día.

## 4. Toma de datos reales

Fuentes (planillas de Google Sheets, exportadas a `data/`):

- **DatosCapresse** — ventas diarias.
- **Pedidos_Capresse** — pedidos semanales, stock y nivel objetivo real.
- **DatosDemora** — demora de cada pedido.

La cantidad pedida se hace "a ojo", con el criterio de que el stock quede **por encima de
~380 empanadas**: si para el lunes quedaban 150, se estimaba lo que se vendería hasta la
reposición y se pedía la diferencia. Para evaluar la situación actual se toma esa política
como referencia: `CP = máx(0, 380 − stock_actual + 80)`, donde 80 ≈ 4 días de venta a 20
unidades (cobertura del lead time).

## 5. Identificación de la distribución asociada

### 5.1 Ventas diarias de Caprese

Se construyeron las tablas de frecuencia de unidades vendidas por día, separando fin de
semana de días hábiles.

**Sábados y domingos** (frecuencia de días por cantidad vendida): valores entre 7 y 53,
con moda en torno a 16, 23 y 26 unidades. *(Histograma: figura `image2` del TP1.)*

**Lunes a viernes:** valores entre 2 y 66, con concentración entre 13 y 32 unidades.
*(Histograma: figura `image3` del TP1.)*

Al ajustar con Stat::Fit, la distribución que mejor modela ambos casos (no rechazable) es
la **Log-logística (Fisk)**, elegida además por su uso en economía para fenómenos de
ventas y por la simplicidad de su función generadora. Es continua; se **discretiza**
redondeando la salida de la generadora.

### 5.2 Días de demora del proveedor

Frecuencias observadas:

| Días de demora | Frecuencia |
|---:|---:|
| 3 | 18 |
| 4 | 21 |
| 5 | 4 |
| **Total** | **43** |

Se **excluyen los registros de 5 días**: tres corresponden a pedidos efectuados en días
distintos al lunes (fuera de la política fijada de emisión los lunes) y el cuarto a una
entrega en sábado, considerada anomalía. *(Estos casos, además, se concentran en el
período de Navidad/Año Nuevo, lo que refuerza su carácter atípico.)* Datos efectivos:

| Días de demora | Frecuencia |
|---:|---:|
| 3 | 18 |
| 4 | 21 |
| **Total** | **39** |

Con Stat::Fit, la distribución no rechazable y apropiada es la **Uniforme discreta {3,4}**.

## 6. Generación de valores para las variables aleatorias

Los números pseudoaleatorios se generaron en Excel (`=ALEATORIO()`) y se validaron con
las pruebas de **media, varianza, uniformidad (Chi-cuadrada) e independencia (corridas
arriba y abajo)** — disponibles en la planilla del grupo. Las variables se generan por
**transformada inversa**.

### 6.1 Días de demora — Uniforme discreta {3,4}

Partiendo de la densidad uniforme entre *a* y *b* e integrando, la acumulada para [3,4] es
`F(x) = x − 3`. Igualando a un pseudoaleatorio *u* y despejando:

```
x = u + 3        (redondeado al discretizar → 3 o 4)
```

### 6.2 Ventas diarias — Fisk (Log-logística)

CDF de la Fisk: `F(x) = 1 / (1 + (x/β)^(−c))`, con *c* forma y *β* escala. Parámetros de
Stat::Fit:

- **L–V:** `c = 6,16 ; β = 35,9 ; loc = −13,3`
- **S–D:** `c = 5,48 ; β = 27,1 ; loc = −4,4`

Despejando *x* e incorporando el parámetro de localización *loc*, la generadora final es:

```
x = loc + β · (u/(1−u))^(1/c)
```

- **L–V:** `x = −13,3 + 35,9 · (u/(1−u))^(1/6,16)`
- **S–D:** `x = −4,4 + 27,1 · (u/(1−u))^(1/5,48)`

---

# PARTE II — Estudio de simulación: las 10 etapas (TP2)

## Etapa 1 — Definición del sistema bajo estudio

El sistema es la reposición y venta de Caprese, un sabor de **baja rotación** cuyo
excedente semanal genera **costo de oportunidad** en un freezer limitado.

- **Frontera:** el subsistema de stock de Caprese (entra mercadería de la Central, sale
  por venta; el freezer impone el tope físico).
- **Entradas no controladas (aleatorias):** demanda diaria y demora del proveedor.
- **Variable de decisión (controlada):** el **nivel objetivo `S`** (*order-up-to*) del
  pedido semanal.
- **Variable de respuesta:** el **costo total** del horizonte.
- **Objetivo:** hallar el `S` que **minimiza** el costo total = almacenamiento + venta
  perdida + pedido.

La política actual es informal (`S ≈ 380`, "a ojo"); se usa como **referencia** para
medir el ahorro de optimizar.

## Etapa 2 — Modelo conceptual (modelo base)

Simulación de **eventos a paso fijo**, `Δt = 1 día`, **terminal**, horizonte de **245
días** (15/08/2025 → 17/04/2026). Secuencia diaria:

1. **Recepción:** si vence un pedido, ingresa al stock (se registra el sobrante previo).
2. **Demanda:** se genera la del día (L–V o S–D).
3. **Venta (venta perdida):** `venta = mín(demanda, stock)`; lo no cubierto se pierde.
4. **Emisión de pedido:** los lunes, tras vender, `Q = máx(0, S − stock)`; llega en
   `t + demora`.
5. **Acumulación:** se suma el stock de fin de día (base del costo de almacenamiento).

Flujo completo en `results/diagrama_replica.png`.

![Algoritmo de una réplica](../results/diagrama_replica.png)

## Etapa 3 — Recolección y análisis de datos

| Fuente | Contenido | Período |
|---|---|---|
| `DatosCapresse.xlsx` | ventas diarias | 15/08/2025 – 17/04/2026 (246 días) |
| `Pedidos_Capresse.xlsx` | pedidos, stock, `S` objetivo real | 18/08/2025 – 06/04/2026 (34) |
| `DatosDemora.xlsx` | demora de cada pedido | 11/08/2025 – 01/06/2026 (43) |

Distribuciones (ajustes del TP1): demanda **Fisk** (parámetros de la Parte I §6.2) y
demora **Uniforme discreta {3,4}**. Estadísticos crudos: **5.926** unidades vendidas,
media **24,1/día**. El `S` objetivo real de los pedidos fue **muy variable** (media 427,
rango 184–944), confirmando que la política actual no es un `S` fijo.

## Etapa 4 — Modelo preliminar (implementación)

Implementado en **Python 3 (solo biblioteca estándar)** por restricción del entorno.
Módulos:

- `sim/demanda.py` — Fisk por transformada inversa.
- `sim/rng.py` — pseudoaleatorios con **dos streams independientes** y **CRN**.
- `sim/modelo.py` — la réplica (5 pasos diarios).
- `sim/costos.py` — `costo = h·Σstock + p·Σperdidas + K·nº_pedidos` y métricas.
- `sim/experimento.py`, `sensibilidad.py`, `validacion.py` — experimentos, sensibilidad
  y contraste con la realidad.

**Costos representativos** (barridos por sensibilidad): `h = 1,0` $/unidad·día,
`p = 50,0` $/unidad perdida, `K = 200,0` $/pedido. **Reproducibilidad total:** todo deriva
de `SEMILLA_BASE = 12345`.

## Etapa 5 — Verificación del modelo

*¿El programa hace lo que el modelo conceptual dice?* Se abordó con una **suite de 24
pruebas automatizadas** (`pytest`, todas en verde) y controles de coherencia:

- **CRN correcto:** dos `S` distintos comparten exactamente la misma historia de demanda
  por réplica → las diferencias de costo se deben a `S`, no al ruido.
- **Conservación del stock:** `venta = mín(D, I)`, pérdidas `= D − venta`.
- **Monotonías esperadas:** a mayor `S`, mayor sobrante y mayor almacenamiento; el fill
  rate crece y se satura en 1,0 — observado en el barrido.
- **Pruebas unitarias** de demanda, costos, calendario, carga de datos y tamaño de
  muestra.

## Etapa 6 — Validación del modelo

*¿El modelo representa la realidad?* (`python3 run.py validacion`).

**6.1 Demanda.** Simulando la política actual `S = 380` (30 réplicas):

| | Real | Simulado (S=380) |
|---|---:|---:|
| Ventas totales | **5.926** | **5.918** (rango 5.622–6.302) |
| Diferencia relativa | — | **0,13 %** |

El total real cae dentro del rango simulado y a 0,13 % de la media → la demanda queda
validada. *(Con `S = 380` el modelo no quiebra, por lo que valida la demanda agregada.)*

**6.2 Demora.** La demora real (43 pedidos) presenta una cola de 5 días (4 casos, 9,3 %)
que el modelo no contempla. Conforme a lo ya fundamentado en la Parte I §5.2, esos casos
se **excluyen** (pedidos fuera del lunes + una entrega en sábado, todos en el período de
fiestas). Excluida la cola, la distribución real es **46,2 % / 53,8 %**, prácticamente la
`Uniforme{3,4}` supuesta → demora validada para la operación normal.

> Las pruebas de números pseudoaleatorios se realizaron en planilla (Parte I §6).

## Etapa 7 — Modelo final

Validado el modelo, se fija el **modelo raíz** para comparar escenarios:

- Horizonte 245 días, `Δt = 1 día`, terminal.
- Demanda Fisk (L–V y S–D); demora `Uniforme{3,4}`.
- Venta perdida; pedido los lunes `Q = máx(0, S − stock)`; recepción en `t + demora`.
- Stock inicial real al 15/08/2025 = **367** (stock del primer lunes + ventas de los días
  previos 15–17/08).
- `h = 1`, `p = 50`, `K = 200`; semilla 12345 con CRN entre escenarios.

## Etapa 8 — Determinación de los escenarios

Cada **escenario es un nivel de `S`**; se barre `S ∈ {240, 260, …, 420}` (paso 20) con
**CRN**.

**Tamaño de muestra N (afinado).** Se exige semi-amplitud relativa del IC 95 % **≤ 5 %**.
Como la varianza del costo es **heterogénea** (los `S` bajos quiebran y son dispersos; los
altos no quiebran), se corre un **piloto de 10 réplicas por nivel** y se adopta el **N
máximo** sobre los niveles. Resultado: `S = 240` exige **N = 21** (el resto, 10) → se
adopta **N = 21**, garantizando la precisión en todo el barrido.

**Resultados (N = 21):**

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

El **mínimo de costo está en `S = 260`** (40.734).

![Costo total vs S](../results/costo_vs_S.png)

## Etapa 9 — Análisis de sensibilidad

El óptimo depende de la razón **`p/h`** (peso de la venta perdida frente al
almacenamiento), el parámetro más incierto:

| p/h | S óptimo |
|---:|---:|
| 10 | 240 |
| 50 | 260 |
| 100 | 280 |

Patrón **monótono y robusto**: a mayor castigo del quiebre, mayor `S`. Aun en el caso más
penalizado (`p/h = 100`) el óptimo (280) queda **muy por debajo de 380** → la conclusión
de sobre-stock es robusta.

## Etapa 10 — Documentación, conclusiones y recomendaciones

**Conclusión principal.** La política actual (`S ≈ 380`) logra 100 % de servicio pero
inmoviliza ~154 empanadas y cuesta **62.252**. El óptimo **`S = 260`** cuesta **40.734**
— un **ahorro ≈ 34,6 %** — sacrificando solo ~2 puntos de fill rate (98,0 %) y ~3 de días
sin quiebre (97,0 %). El sobrante medio cae de ~154 a ~39 unidades, liberando freezer para
los sabores de alta rotación.

**Recomendaciones.**

1. **Adoptar `S ≈ 260`** (o `280` si se prioriza servicio: cuesta 41.345 con 99,1 % de
   fill rate), reemplazando el criterio "a ojo" por un *order-up-to* fijo
   `Q = máx(0, S − stock)`.
2. **Reasignar la capacidad de freezer liberada** a Jamón y Queso / Carne a Cuchillo.
3. **Revisar `p/h` con datos contables reales** para afinar el óptimo dentro de 240–280.

**Limitaciones y trabajo futuro.**

- La validación de demanda es agregada; una validación más fina alimentaría la demanda
  real día a día para contrastar la dinámica del stock.
- La demora se modela `Uniforme{3,4}`; la cola navideña de 5 días podría incorporarse como
  escenario estacional.
- Conviene refinar la grilla alrededor del óptimo (240–280 con paso 10).

**Reproducibilidad.** Todo el estudio se reproduce con: `python3 preparar_datos.py`
(Excel → CSV), `python3 run.py experimento | sensibilidad | validacion` y
`python3 -m pytest`.
