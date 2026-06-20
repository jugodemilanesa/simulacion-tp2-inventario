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
1. Definición del sistema bajo estudio (la operación real es un *order-up-to* ruidoso hacia ≈ 380)
2. Modelo conceptual (bucle diario, capacidad de freezer y descarte)
3. Recolección y análisis de datos (ventas, pedidos y demoras)
4. Modelo preliminar (implementación en Python)
5. Verificación del modelo
6. Validación del modelo (demanda agregada y trayectoria *trace-driven*)
7. Modelo final (parámetros congelados)
8. Determinación de los escenarios (situación actual vs. Modelo A canónico)
9. Análisis de sensibilidad (razón `p/h` y capacidad × costo de descarte)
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

**Carácter de la sucursal: es una FRANQUICIA.** La sucursal **no fabrica** las empanadas:
las **compra a la Central** a un precio de transferencia y las **revende**. Esto fija toda la
estructura de costos del estudio: la materia prima nunca toca la sucursal (su inventario es
**solo producto terminado**), no hay costo de *setup* de producción, y el producto que se
descarta es **producto terminado ya pagado** a la Central, sin valor de rescate.

**Objetivo de la simulación.** Modelar la operación de reposición de Caprese, **analizar
la situación actual** (el criterio "a ojo" de la gerente) en términos de costo total y
desperdicio, y **compararla con un modelo de inventario canónico** de la bibliografía de
la cátedra (revisión periódica / *order-up-to*), para evaluar si conviene reemplazar la
práctica actual. *(El enunciado original buscaba "el `S` óptimo"; tras la revisión de la
cátedra — Parte II §1 — el objetivo se reorientó a comparar la operación real contra un
modelo de referencia, porque la operación real no responde a un *order-up-to* limpio.)*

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

La cantidad pedida se hace "a ojo": cada lunes la gerente estima lo que se venderá hasta
la próxima reposición y pide en consecuencia, **siempre en cajas de 6** y en cantidades
que en la práctica resultan **múltiplos de 30**. No existe un nivel objetivo fijo y
declarado; sin embargo, al reconstruir el **objetivo implícito** (stock al pedir + cantidad
pedida) se observa que la gerente, de facto, **sí apunta a un nivel** en torno a **380
empanadas** (mediana **383** sin atípicos). El patrón no es un *order-up-to* limpio sino
**ruidoso/sucio**: redondeo a cajas, dispersión alta y **sobre-pedidos de fiestas** que
desbordan el freezer. Por eso, en la Parte II, la "situación actual" se modela de dos
formas complementarias: reproduciendo los **pedidos reales observados** (escenario
*trace-driven*) y, alternativamente, como un ***order-up-to* ruidoso hacia ≈ 380** (se
muestrea el objetivo implícito de su distribución real y el pedido es `máx(0, objetivo −
stock)`).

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

El sistema bajo estudio es la **reposición y venta de empanadas de Caprese**, un sabor de
**baja rotación** cuyo excedente semanal inmoviliza freezer (costo de oportunidad) y,
cuando el producto se pasa, se descarta.

**El cambio de objetivo.** El enunciado original del TP1 buscaba "encontrar el nivel de
stock `S` que minimiza el costo total". Al revisar el avance, **la cátedra observó que la
operación real de la sucursal no se corresponde con un *order-up-to* limpio**: la gerente no
aplica una regla de reposición de la teoría tal cual, sino un criterio "a ojo" que — como se
verá — apunta de facto a un nivel ≈ 380 pero con mucho ruido (redondeo a cajas, sobre-pedidos
de fiestas). Ajustar y optimizar un `S` sobre esa operación sucia mezclaría política y
desperdicio. Por eso el objetivo se reorientó:

> **Nuevo objetivo:** analizar cuantitativamente la **situación actual** de reposición y
> **compararla con un modelo de inventario canónico** de la bibliografía de la cátedra,
> para decidir si conviene adoptar ese modelo en lugar de la práctica actual.

**Hallazgo: la operación real es un *order-up-to* RUIDOSO hacia ≈ 380.** Al reconstruir el
**objetivo implícito** de cada pedido (`stock al pedir + cantidad pedida`) aparece un nivel
hacia el cual la gerente de facto apunta:

| Objetivo implícito (stock + pedido) | Valor |
|---|---:|
| Mediana (todos los pedidos) | **388** |
| Mediana (sin los 5 atípicos de fiestas) | **383** |
| Media | **374** |
| Desvío | **59** |

El indicador decisivo es la **correlación entre cantidad pedida y stock al pedir**: en un
*order-up-to* el pedido es `máx(0, S − stock)`, así que debería caer cuando sube el stock
(correlación negativa). Tomando **todos** los pedidos la correlación es **+0,10** (parece
una heurística sin estructura); pero **excluyendo los 5 atípicos de fiestas** la correlación
pasa a **−0,46** — es decir, **cuando saca los sobre-pedidos de Navidad/Año Nuevo, la
operación SÍ se comporta como un *order-up-to*** (se pide menos cuando hay más). Todos los
pedidos son, además, **múltiplos de 30** (se piensa en cajas, lo que agrega ruido de
redondeo).

**Lectura.** La operación actual **no es un *order-up-to* limpio**, pero tampoco una
heurística arbitraria: es un ***order-up-to* sucio** hacia ≈ 380, contaminado por redondeo a
cajas y por **sobre-pedidos de fiestas que desbordan el freezer** (el verdadero origen del
desperdicio).

**¿Conviene modelarlo como un *order-up-to* limpio? Discusión.**

- **A favor:** los datos lo respaldan (objetivo implícito concentrado en ≈ 380; correlación
  −0,46 sin atípicos); es la forma natural de comparar contra el Modelo A.
- **En contra:** el ajuste es **flojo** (desvío 59, +0,10 con todos los pedidos); **excluir
  los atípicos sería modelar afuera justamente el desperdicio**, que es el problema bajo
  estudio; y el nivel de-facto (≈ 380) es **más alto que el `CA = 339` óptimo del Modelo A**,
  por lo que limpiarlo borraría la brecha que se quiere medir.

**Resolución del estudio.** Para no perder ni la fidelidad ni el desperdicio, la situación
actual se modela en **dos escenarios**: el ***trace-driven*** (reproduce los pedidos reales,
fiestas incluidas — el más fiel al desperdicio) y un ***order-up-to* ruidoso hacia ≈ 380**
(muestrea el objetivo implícito de su distribución real). El Modelo A `CA = 339` se contrasta
contra ambos.

**Los dos modelos canónicos de inventario** (bibliografía de la cátedra, planilla
*"Ejemplo Inventario PV MF"*):

- **Modelo A — Revisión periódica / Pedido Variable, Momento Fijo (*order-up-to*).** Cada
  `T` fijo se revisa el stock y se pide hasta un nivel objetivo `CA`. El **momento** del
  pedido es fijo (semanal); la **cantidad** es variable.
- **Modelo B — Punto de reorden / cantidad fija `(s, Q)`.** Se pide una cantidad fija `Q`
  cuando el stock cae por debajo de un punto `s`. El momento es variable; la cantidad es
  fija.

Se adopta el **Modelo A** como referencia porque encaja con la operación de la sucursal:
**la revisión ya es semanal** (la gerente pide los lunes) y **la demora del proveedor es
conocida y corta** (3–4 días), condiciones naturales del Pedido Variable / Momento Fijo. El
Modelo B se menciona como **alternativa fuera de alcance** (exigiría monitoreo continuo del
stock, que el local no realiza).

**Frontera y variables del sistema:**

- **Frontera:** el subsistema de stock de Caprese (entra mercadería de la Central, sale por
  venta; el freezer impone un tope físico y el excedente sobre ese tope se descarta).
- **Entradas no controladas (aleatorias):** demanda diaria (Fisk) y demora del proveedor
  (Uniforme{3,4}).
- **Decisión bajo estudio:** la **política de reposición** — operación actual vs. Modelo A.
- **Variable de respuesta principal:** el **costo total** del horizonte, descompuesto en
  almacenamiento, venta perdida, pedido y **descarte**.

## Etapa 2 — Modelo conceptual

Simulación a **paso fijo** `Δt = 1 día`, **terminal**, horizonte de **245 días**
(15/08/2025 → 17/04/2026). Cada día se ejecuta esta secuencia:

1. **Recepción.** Si vence un pedido, ingresa al stock. Si el ingreso hace superar la
   **capacidad del freezer** `FREEZER_CAPACIDAD`, el **excedente se descarta** (y se
   contabiliza a `COSTO_DESCARTE`).
2. **Demanda.** Se genera la del día (L–V o S–D, según calendario).
3. **Venta (venta perdida).** `venta = mín(demanda, stock)`; lo no cubierto se pierde (no
   hay *backorder*).
4. **Emisión del pedido.** Los **lunes**, según la política activa: en la operación actual se
   reproduce el pedido real (*trace*) o se muestrea el objetivo implícito ≈ 380 y se pide
   `máx(0, objetivo − stock)` (*order-up-to* ruidoso); en el Modelo A se pide
   `máx(0, CA − stock)`. El lote llega en `t + demora`.
5. **Acumulación.** Se suma el stock de fin de día (base del costo de almacenamiento).

**La capacidad de freezer es una decisión deliberada del modelo** (no un dato duro) y por
eso se somete a sensibilidad (Etapa 9). El **costo de descarte**, en cambio, está **anclado
al carácter de franquicia**: lo que se tira es **producto terminado ya pagado a la Central**,
sin rescate, por lo que se valúa al **costo de transferencia completo**:

- `FREEZER_CAPACIDAD = 764` empanadas (≈ el máximo stock real observado al pedir).
- `COSTO_DESCARTE = 800` $/empanada (= costo de transferencia `c`; el producto se perdió
  entero).

El **Modelo A** trabaja con un nivel objetivo bajo (`CA = 339`), por lo que **nunca alcanza
la capacidad y no descarta**. La operación actual, en cambio, acumula y descarta. Conviene
remarcar que el modelo es **conservador**: solo descarta por **falta de capacidad**,
mientras que en la realidad también se descarta por **perecibilidad** (producto vencido aun
con lugar en el freezer). En consecuencia, el modelo **subestima** el desperdicio real.

Flujo completo de una réplica en `results/diagrama_replica.png`.

![Algoritmo de una réplica](../results/diagrama_replica.png)

## Etapa 3 — Recolección y análisis de datos

| Fuente | Contenido | Período / volumen |
|---|---|---|
| `DatosCapresse.xlsx` → `ventas_reales.csv` | ventas diarias | 15/08/2025 – 17/04/2026 (245 días) |
| `Pedidos_Capresse.xlsx` → `pedidos_reales.csv` | pedido semanal y stock al pedir | 34 pedidos |
| `DatosDemora.xlsx` → `demoras_reales.csv` | demora de cada pedido | 43 pedidos |
| `stock_inicial.txt` | stock al 15/08/2025 | **367** |

**Ventas.** **5.926** empanadas en 245 días (**≈ 24/día**). Modeladas con la **Fisk**
(parámetros de la Parte I §6.2), separando L–V de S–D.

**Pedidos (34 semanas).** Media **188**, desvío **84**, **todos múltiplos de 30**. Stock al
momento de pedir: media **239**, **máximo 764** (este máximo fija la capacidad de freezer
del modelo). El **objetivo implícito** (`stock + pedido`) tiene **mediana 388** (todos) /
**383** sin los 5 atípicos de fiestas, **media 374** y **desvío 59**; la correlación
pedido–stock es **+0,10** con todos los pedidos y **−0,46** sin atípicos (ver Etapa 1: es un
*order-up-to* ruidoso hacia ≈ 380). Estos pedidos alimentan el escenario *trace-driven* (se
reproduce la secuencia exacta) y el escenario ***order-up-to* ruidoso** (se muestrea el
objetivo implícito de su distribución real).

**Demoras (43 pedidos).** Mayoría de **3–4 días**; hay una **cola de 5 días** concentrada
en las fiestas (pedidos fuera del lunes y una entrega en sábado) que se **excluye y
documenta** (Parte I §5.2). Para la operación normal la demora es **Uniforme discreta
{3,4}**.

**Prueba de consistencia de los datos (reconciliación del balance de stock).** El balance
de masa debería cerrar así:

```
inicial 367 + ingresos por pedidos 6.390 − ventas 5.926 = 831  (stock final esperado)
```

pero el stock final **realmente observado** es **208**. La diferencia,
**831 − 208 ≈ 620 empanadas**, no se vendió ni quedó en freezer: **se descartó**. Esta
reconciliación, hecha solo con los datos reales, **confirma que el descarte existe y es
material** (~620 unidades en el horizonte) y justifica incorporarlo al modelo.

## Etapa 4 — Modelo preliminar (implementación)

Implementado en **Python 3 (solo biblioteca estándar)** por restricción del entorno (sin
`pip`, sin numpy/pandas). Módulos principales:

- `sim/demanda.py` — generación Fisk por transformada inversa.
- `sim/rng.py` — pseudoaleatorios con **streams independientes** (demanda, demora,
  objetivo implícito del *order-up-to* ruidoso) y **CRN** entre escenarios.
- `sim/calendario.py` — clasificación L–V / S–D y detección de lunes.
- `sim/politicas.py` — políticas de reposición: *trace* (pedidos reales), *order-up-to
  ruidoso* (objetivo implícito muestreado, ≈ 380) y *Modelo A* (*order-up-to* canónico).
- `sim/nivel_objetivo.py` — cálculo canónico del nivel `CA = μ_{T+L} + z·σ_{T+L}`.
- `sim/modelo.py` — la réplica diaria (5 pasos, con capacidad y descarte).
- `sim/costos.py` — costo total y métricas.
- `sim/escenarios.py`, `sim/experimento.py`, `sim/comparacion.py`,
  `sim/sensibilidad.py`, `sim/validacion.py` — armado de escenarios, corrida de réplicas,
  comparación apareada con IC, sensibilidad y contraste con la realidad.

**Costos (anclados al precio de venta y al carácter de franquicia).** La sucursal revende
producto terminado comprado a la Central; toda la estructura se deriva del **precio de venta
PVP = $1.450** y del **costo de transferencia `c = $800`** (≈ 55 % del PVP):

| Parámetro | Símbolo | Valor | Fundamento |
|---|---|---:|---|
| Precio de venta | PVP | **$1.450** | precio al público |
| Costo de transferencia (compra al central) | `c` | **$800** | ≈ 55 % del PVP (confidencial → se barre en sensibilidad) |
| Venta perdida | `p` | **$650** | **margen** dejado de ganar = PVP − c |
| Descarte | `c_desc` | **$800** | producto terminado **ya pagado**, sin rescate → costo de transferencia completo |
| Almacenamiento | `h` | **$0,66** /emp·día | = `i·c/365` con tasa de costo de capital `i ≈ 0,30` |
| Costo de pedido | `K` | **$3.000** | costo administrativo/logístico de emitir la orden |

Como la materia prima **no toca la sucursal** (franquicia), su inventario es **solo producto
terminado**, no hay costo de *setup* de producción, y el descarte se valúa al costo de
transferencia completo. La razón **`p/h ≈ 985`** es muy alta (perder una venta cuesta casi
mil veces más que guardar una empanada un día), lo que justifica un **nivel de servicio del
99 %** en el Modelo A. **Reproducibilidad total:** todo deriva de `SEMILLA_BASE = 12345`.

## Etapa 5 — Verificación del modelo

*¿El programa hace lo que el modelo conceptual dice?* Se abordó con una **suite de 41
pruebas automatizadas** (`pytest`, todas en verde: `python3 -m pytest -v`) más controles de
coherencia:

- **CRN correcto:** dos escenarios comparten exactamente la misma historia de demanda y
  demora por réplica → las diferencias de costo se deben a la **política**, no al ruido.
- **Conservación de la masa:** en cada paso `venta = mín(D, I)`, `pérdida = D − venta` y el
  descarte solo aparece cuando el ingreso supera `FREEZER_CAPACIDAD`.
- **Política Modelo A:** se verifica que el pedido es `máx(0, CA − stock)` y que con
  `CA = 339` el stock **nunca** llega a 764 (descarte = 0).
- **Política *trace*:** se verifica que reproduce **exactamente** la secuencia de pedidos
  reales en sus lunes.
- **Pruebas unitarias** de demanda (Fisk), costos, nivel objetivo, calendario, carga de
  datos (CSV), comparación apareada y tamaño de muestra.

## Etapa 6 — Validación del modelo

*¿El modelo representa la realidad?* (`python3 run.py validacion`). Se valida en dos
niveles, demanda agregada y trayectoria del stock.

**6.1 Demanda agregada.** Comparando la venta total real con la simulada:

| | Real | Simulado |
|---|---:|---:|
| Ventas totales (245 días) | **5.926** | **5.918** |
| Diferencia relativa | — | **0,13 %** |

A 0,13 % de la realidad → la **demanda agregada queda validada**.

**6.2 Trayectoria del stock (*trace-driven*).** Alimentando el modelo con los **pedidos
reales** y los **calendarios reales**, se contrasta el stock simulado lunes a lunes contra
el stock real registrado:

- **Con freezer de 764** (modelo final, *trace-driven*): error medio **199** empanadas, error
  máximo **575** empanadas por lunes. La trayectoria sigue la forma real, con desvío explicado
  por el descarte por perecibilidad que el modelo no captura.
- **Modelo *order-up-to* ruidoso hacia ≈ 380:** reproduce un **stock promedio de 273/día**
  frente a **≈ 239/día** real — **mucho más fiel** que el viejo modelo de pedido independiente
  (que daba **436/día**, casi el doble de lo real). Reconstruir el objetivo implícito y
  apuntar a ≈ 380 captura mejor el nivel de operación real.

La trayectoria *trace-driven* valida que el mecanismo de capacidad + descarte es **necesario
y direccionalmente correcto**, aunque conservador.

**6.3 Demora.** Excluida la cola navideña de 5 días (Parte I §5.2), la demora real es
prácticamente **Uniforme{3,4}** → validada para la operación normal.

> Las pruebas de números pseudoaleatorios se realizaron en planilla (Parte I §6).

## Etapa 7 — Modelo final

Validado el modelo, se **congelan** los parámetros para comparar escenarios:

- Horizonte **245 días**, `Δt = 1 día`, terminal.
- Demanda **Fisk** (L–V y S–D); demora **Uniforme{3,4}**.
- **Venta perdida** `venta = mín(D, I)`; pedido los **lunes**; recepción en `t + demora`.
- **Stock inicial** real al 15/08/2025 = **367**.
- **Decisión deliberada:** `FREEZER_CAPACIDAD = 764` (el excedente sobre la capacidad se
  descarta al recibir). **Anclado a franquicia:** `COSTO_DESCARTE = 800` $/empanada (producto
  terminado ya pagado, sin rescate = costo de transferencia).
- **Modelo A canónico:** `CA = μ_{T+L} + z·σ_{T+L}` con `T = 7`, `L = 3,5` (demora
  esperada) y **nivel de servicio 99 %** (`z ≈ 2,33`, justificado por `p/h ≈ 985`) →
  **`CA = 339`**.
- Costos `h = 0,66`, `p = 650`, `K = 3.000`, `c_desc = 800`; semilla **12345** con **CRN**
  entre escenarios.
- **Intervalos de confianza al 95 %:** `media ± t·s/√n` con `t = T.INV(α/2, n−1)`,
  **idéntico al procedimiento de la planilla de la cátedra**.

## Etapa 8 — Determinación de los escenarios

Se comparan **tres escenarios** con **CRN** y **50 réplicas** cada uno:

- **Actual (*trace*):** reproduce los pedidos reales observados (fiestas incluidas).
- **Actual (*order-up-to* ruidoso ≈ 380):** muestrea el objetivo implícito de su distribución
  real y pide `máx(0, objetivo − stock)`.
- **Modelo A (`CA = 339`):** *order-up-to* canónico al 99 % de servicio.

**Resultados (50 réplicas, IC 95 %, capacidad 764, descarte $800):**

| Escenario | Costo total | ±IC | Almac. | Vta perdida | Descarte | Tiradas (u.) | Fill | Sobr. máx |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Actual (*trace*) | **664.374** | 33.165 | 60.481 | 90.805 | 411.088 | 514 | 0,977 | 683 |
| Actual (*order-up-to* ≈ 380) | **293.353** | 30.511 | 44.146 | 28.951 | 131.216 | 164 | 0,993 | 627 |
| **Modelo A (CA=339)** | **135.912** | 1.131 | 29.924 | 988 | **0** | **0** | **1,000** | **255** |

**Diferencia apareada (Actual *order-up-to* ≈ 380 − Modelo A):**

> **157.441 ± 30.645** (IC 95 %) → como el intervalo **no contiene el cero**, la diferencia
> es **estadísticamente significativa**.

El Modelo A cuesta **menos de la mitad** del escenario *order-up-to* ruidoso (la operación
actual cuesta **≈ 2,2×** el Modelo A modelándola como *order-up-to* sucio, y **≈ 4,9×** si se
reproduce el *trace* real con sus fiestas). El Modelo A además **no descarta ni una
empanada**, **no tira producto**, alcanza fill rate **1,000** y baja el sobrante máximo a 255
vs. ~630–680. El gran motor del costo actual es el **descarte** ($131k a $411k de producto ya
pagado), que el Modelo A **elimina por completo**. La ventaja del modelo canónico es grande y
robusta a la forma en que se modele la operación actual (*trace* o *order-up-to* ruidoso).

## Etapa 9 — Análisis de sensibilidad

Se evalúan los dos ejes de incertidumbre del estudio.

**(a) Razón `p/h`** (peso de la venta perdida frente al almacenamiento), explorada con un
**barrido de soporte** sobre el nivel objetivo `S`. El `S` de costo mínimo se desplaza de
forma **monótona**:

| p/h | S de costo mínimo |
|---:|---:|
| 10 | 240 |
| 50 | 260 |
| 100 | 280 |

A mayor castigo del quiebre, mayor nivel objetivo conviene. En todos los casos el óptimo
queda **muy por debajo** del stock que sostiene la operación actual → confirma el
sobre-stock. *(Este barrido es exploratorio: respalda que el `CA = 339` del Modelo A es
razonable, pero la decisión del estudio es de política, no de búsqueda de `S`.)*

**(b) Capacidad de freezer × costo de descarte.** La capacidad es una decisión deliberada y
el **costo de transferencia `c`** (del cual derivan tanto el descarte como `h`) es
**confidencial**, así que ambos se barren. Variando capacidad y costo de descarte, el **costo
de la operación actual** se mueve en un rango muy amplio — de **≈ $360.000** (capacidad 573,
descarte $400) a **≈ $960.000** (capacidad 573, descarte $1.600) — mientras que el **costo del
Modelo A queda ≈ $135.000 e insensible** (nunca descarta ni se acerca a la capacidad):

| | Operación actual | Modelo A |
|---|---:|---:|
| Rango de costo según (capacidad, descarte) | **~$360k – ~$960k** | **~$135k (insensible)** |

**Conclusión robusta:** sea cual sea el valor exacto del costo de transferencia, la capacidad
o el costo de descarte, el Modelo A siempre es **drásticamente más barato** — y la brecha
**crece** cuanto más cara es la empanada descartada. La superioridad del modelo canónico **no
depende** de los parámetros confidenciales ni de los que el grupo eligió deliberadamente.

## Etapa 10 — Documentación, conclusiones y recomendaciones

**Conclusión principal.** La operación actual de reposición de Caprese es un ***order-up-to*
ruidoso hacia ≈ 380** (objetivo implícito mediana 383 sin atípicos, correlación pedido–stock
−0,46 al excluir las fiestas), contaminado por redondeo a cajas y sobre-pedidos de fiestas que
desbordan el freezer. Como **la sucursal es una franquicia que revende producto terminado ya
pagado a la Central**, ese desbordamiento se traduce en **desperdicio puro y caro**: la
operación actual cuesta del orden de **$293.000** (modelada como *order-up-to* ruidoso) a
**$664.000** (reproduciendo el *trace* real con fiestas), y el grueso es **descarte de
producto ya pagado** — entre **$131.000 y $411.000** en el horizonte. El **Modelo A canónico**
(revisión periódica / *order-up-to* con `CA = 339`, nivel de servicio 99 %) cuesta **$135.912**
— **≈ 45 % del *order-up-to* ruidoso y ≈ 20 % del *trace***, es decir, el actual cuesta de
**2,2× a 4,9×** el Modelo A —, **no descarta ni una empanada**, **no tira producto**, alcanza
fill rate **1,000** y baja el sobrante máximo a 255. La diferencia apareada
(**$157.441 ± $30.645**) es **estadísticamente significativa** y la conclusión es **robusta** a
la razón `p/h`, al costo de transferencia confidencial y a las decisiones de capacidad y
descarte (de hecho, **se fortalece** cuanto más realistas/altos son los costos).

**Recomendaciones.**

1. **Adoptar el Modelo A (Pedido Variable, Momento Fijo):** cada lunes pedir
   `máx(0, CA − stock)` con `CA = 339`, en lugar del criterio "a ojo". Es directamente
   operable (la revisión semanal ya existe) y baja el objetivo del ≈ 380 de-facto al 339
   canónico.
2. **Eliminar el descarte y liberar freezer:** el Modelo A no acumula excedentes, con lo que
   desaparece el desperdicio de producto ya pagado a la Central y se libera capacidad de
   freezer para los sabores de alta rotación (Jamón y Queso, Carne a Cuchillo).
3. **Recalibrar `CA` periódicamente** con la demanda y la demora observadas, y revisar
   `p/h` con datos contables reales (el barrido de soporte sitúa el nivel conveniente entre
   240 y 280 según ese cociente; con `p/h ≈ 985` y servicio 99 %, `CA = 339`).

**Limitaciones y trabajo futuro.**

- **El modelo es conservador:** descarta solo por **capacidad**, no por **perecibilidad**;
  por lo tanto **subestima el desperdicio real** y, con él, la ventaja del Modelo A. La
  brecha real es probablemente **aún mayor** que la medida.
- La validación de la trayectoria es *trace-driven* y agregada; incorporar fechas de
  vencimiento por lote permitiría modelar la perecibilidad explícitamente.
- El **Modelo B `(s, Q)`** quedó fuera de alcance; podría evaluarse si el local adoptara
  monitoreo continuo del stock.
- El **barrido de `S`** se conserva como **soporte exploratorio** (avala que `CA = 339` es
  un nivel sensato), no como el objetivo del estudio.

**Reproducibilidad.** Todo el estudio se reproduce con: `python3 preparar_datos.py`
(Excel → CSV), `python3 run.py experimento | sensibilidad | validacion` y
`python3 -m pytest`. Toda la aleatoriedad deriva de `SEMILLA_BASE = 12345`.
