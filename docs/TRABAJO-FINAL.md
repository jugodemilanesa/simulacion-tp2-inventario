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
1. Definición del sistema bajo estudio (la operación real es un *order-up-to* de facto al objetivo ≈ 383, 100 % de servicio)
2. Modelo conceptual (bucle diario del inventario)
3. Recolección y análisis de datos (ventas, pedidos y demoras)
4. Modelo preliminar (implementación en Python)
5. Verificación del modelo
6. Validación del modelo (ventas = demanda sin censura, demanda agregada y reconciliación semanal)
7. Modelo final (parámetros congelados)
8. Determinación de los escenarios (situación actual vs. Modelo A canónico)
9. Análisis de sensibilidad (curva costo vs. nivel objetivo y costo de transferencia)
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
semana y de forma manual** por la gerente, que estima "a ojo" cuánto venderá hasta la
próxima reposición.

El estudio se concentra en la **Caprese**, un sabor de **baja rotación**. La gerente, al
reponer "a ojo", **sobreestima sistemáticamente** cuánto tener: el stock diario **nunca baja
de 29 unidades** y **jamás llega a cero** (100 % de nivel de servicio, ningún quiebre en toda
la ventana de datos). Eso es deliberado: la Caprese se eligió **precisamente porque nunca
quiebra**, y eso tiene una consecuencia metodológica central para el TP (ver más abajo). El
costo de esa práctica no es venta perdida — no hay — sino **capital inmovilizado** en stock
de baja rotación (el freezer es limitado y todas esas empanadas ya están pagadas a la Central).

**Por qué se eligió la Caprese (justificación metodológica).** La venta observada es
`venta = mín(demanda, stock)`: venta y demanda **coinciden solo cuando hay stock**. Como la
Caprese **nunca quebró** (stock mínimo 29, nunca 0), sus **ventas registradas son iguales a la
demanda real** → el dato es **no censurado**, y por lo tanto la **f.d.p. de demanda ajustada en
el TP1 es válida sin corrección**. Los sabores que **sí** quiebran registran `venta < demanda`
en las roturas (la demanda queda **censurada**: no se observa la que no se pudo atender), por
lo que su f.d.p. no se puede ajustar directamente de las ventas y **no se modelan**. En el marco
de variables de la cátedra: la **demanda es exógena** (dato de entrada, una f.d.p.) y la **venta
es endógena** (resultado del sistema); elegir un producto sin censura es lo que permite tratar
las ventas observadas como una muestra limpia de la demanda.

**Problema.** La sucursal repone Caprese "a ojo", apuntando de facto a un nivel alto
(≈ 383). Esa práctica da 100 % de servicio pero **inmoviliza capital** en stock de baja
rotación. El objetivo es **validar** que esa práctica es razonable y **afinarla**: formalizar
el "a ojo" en una **regla principista** (un *order-up-to* canónico) que dé el mismo servicio
con menos capital inmovilizado.

**Carácter de la sucursal: es una FRANQUICIA.** La sucursal **no fabrica** las empanadas:
las **compra a la Central** a un precio de transferencia y las **revende**. Esto fija toda la
estructura de costos del estudio: la materia prima nunca toca la sucursal (su inventario es
**solo producto terminado**), no hay costo de *setup* de producción, y todo el valor del
producto está **ya pagado** a la Central.

**Objetivo de la simulación.** Modelar la operación de reposición de Caprese, **analizar
la situación actual** (el criterio "a ojo" de la gerente) en términos de costo total y
nivel de servicio, y **compararla con un modelo de inventario canónico** de la bibliografía
de la cátedra (revisión periódica / *order-up-to*), para evaluar si conviene afinar la
práctica actual. *(El enunciado original buscaba "el `S` óptimo"; tras la revisión de la
cátedra — Parte II §1 — el objetivo se reorientó a **validar y afinar** la práctica real
contra un modelo de referencia: la gerente ya apunta de facto a un nivel ≈ 383 con 100 % de
servicio. El estudio muestra un **trade-off servicio↔costo**: con servicio pleno el ≈ 383 es
near-óptimo, pero valuando el capital a su costo de oportunidad de surtido el óptimo baja a
≈ 280, liberando ≈ 26 % de costo a cambio de resignar ≈ 1 % de servicio.)*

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
pedida) se observa que la gerente, de facto, **sí apunta a un nivel** en torno a **383
empanadas** (mediana **383** sin atípicos). El patrón es un *order-up-to* **de facto** hacia
un objetivo ≈ 383, nivel alto que garantiza el **100 % de servicio** observado (el stock
nunca baja de 29). Por eso, en la Parte II, la "situación actual" se modela **fiel a la
realidad** como un ***order-up-to* al objetivo de-facto ≈ 383**: cada lunes se pide
`máx(0, 383 − stock)`. Este modelo reproduce el comportamiento real — **0 quiebres, 0 ventas
perdidas, fill rate 1,000** — sin introducir ventas perdidas que la realidad no tuvo.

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
**baja rotación** que la sucursal repone "a ojo" cada semana. La práctica apunta a un nivel
alto y **nunca quiebra** (stock diario mínimo 29, jamás 0 → **100 % de servicio**): su costo
no es venta perdida sino **capital inmovilizado** en stock.

**Por qué se eligió la Caprese (base metodológica del estudio).** La venta observada es
`venta = mín(demanda, stock)`, de modo que **venta y demanda coinciden solo cuando hay
stock**. La Caprese **nunca quebró** (stock mínimo 29), así que sus **ventas registradas
son iguales a la demanda real**: el dato es **no censurado** y la **f.d.p. de demanda
ajustada en el TP1 es válida sin corrección**. Los sabores que **sí** quiebran registran
`venta < demanda` en cada rotura — la demanda queda **censurada** (no se ve la que no se pudo
atender) — y por eso **no se modelan**. En el marco de variables de la cátedra: la **demanda
es exógena** (dato de entrada, una f.d.p.) y la **venta es endógena** (resultado del sistema);
elegir un producto que nunca quiebra es lo que permite usar las ventas observadas como muestra
limpia de la demanda. **Corolario para el modelo:** como la realidad no tuvo quiebres, el
modelo de la situación actual **no debe generar ventas perdidas** — modelarlas sería
introducir un fenómeno que el sistema real no presentó.

**El cambio de objetivo.** El enunciado original del TP1 buscaba "encontrar el nivel de
stock `S` que minimiza el costo total". Al revisar el avance, **la cátedra observó que la
operación real de la sucursal ya se aproxima a un *order-up-to* y es near-óptima**: la gerente
no aplica una regla de la teoría tal cual, sino un criterio "a ojo" que apunta de facto a un
nivel ≈ 383, con 100 % de servicio y cerca del óptimo de costo. Buscar el `S` óptimo "desde
cero" desconocería que la práctica actual ya es sensata. Por eso el objetivo se reorientó
hacia **validar y afinar**:

> **Nuevo objetivo:** analizar cuantitativamente la **situación actual** de reposición y
> **compararla con un modelo de inventario canónico** de la bibliografía de la cátedra,
> para decidir si conviene **afinar** la práctica actual adoptando ese modelo de referencia.

**Hallazgo: la operación real es un *order-up-to* de facto al objetivo ≈ 383.** Al reconstruir
el **objetivo implícito** de cada pedido (`stock al pedir + cantidad pedida`) aparece el nivel
hacia el cual la gerente de facto apunta:

| Objetivo implícito (stock + pedido) | Valor |
|---|---:|
| Mediana (todos los pedidos) | **388** |
| Mediana (sin los 5 atípicos) | **383** |
| Media | **374** |
| Desvío | **59** |

Ese objetivo ≈ 383 es **alto a propósito**: es lo que produce el **100 % de servicio**
observado (el stock nunca baja de 29). Todos los pedidos son, además, **múltiplos de 30** (se
piensa en cajas).

**Lectura.** La operación actual es un ***order-up-to* de facto** al objetivo ≈ 383. **Bajo el
objetivo declarado del negocio — nunca quebrar (la razón por la que se eligió Caprese) — la
práctica es near-óptima:** da 100 % de servicio y el nivel que garantiza 0 quiebres es ≈ 390,
de modo que el ≈ 383 actual está prácticamente en el nivel más magro compatible con servicio
pleno. Ahora bien, **si el capital inmovilizado se valúa a su costo de oportunidad** (no solo
el costo financiero, sino el de *surtido*: esa plata podría rotar en un sabor de mayor salida),
aparece un **trade-off servicio↔costo**: resignando ≈ 1 % de servicio se puede operar mucho más
magro. El estudio cuantifica ambas lecturas (Etapa 8–9).

**Cómo se modela la situación actual.** Se modela **fiel a la realidad** como un
***order-up-to* al objetivo de-facto ≈ 383**: cada lunes se pide `máx(0, 383 − stock)`. Así el
escenario reproduce el comportamiento real — **0 quiebres, 0 ventas perdidas, fill rate
1,000** — y el contraste con el **Modelo A** (nivel objetivo de costo mínimo por simulación)
mide el costo del colchón de servicio pleno.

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
  venta).
- **Entradas no controladas (aleatorias):** demanda diaria (Fisk) y demora del proveedor
  (Uniforme{3,4}).
- **Decisión bajo estudio:** la **política de reposición** — operación actual vs. Modelo A.
- **Variable de respuesta principal:** el **costo total** del horizonte, descompuesto en
  almacenamiento, venta perdida y pedido; complementado por el **nivel de servicio** (fill
  rate).

## Etapa 2 — Modelo conceptual

Simulación a **paso fijo** `Δt = 1 día`, **terminal**, horizonte de **245 días**
(15/08/2025 → 17/04/2026). Cada día se ejecuta esta secuencia:

1. **Recepción.** Si vence un pedido, ingresa al stock.
2. **Demanda.** Se genera la del día (L–V o S–D, según calendario).
3. **Venta (venta perdida).** `venta = mín(demanda, stock)`; lo no cubierto se pierde (no
   hay *backorder*).
4. **Emisión del pedido.** Los **lunes**, según la política activa: en la operación actual se
   pide `máx(0, 383 − stock)` (*order-up-to* al objetivo de-facto ≈ 383); en el Modelo A se
   pide `máx(0, CA − stock)`. El lote llega en `t + demora`.
5. **Acumulación.** Se suma el stock de fin de día (base del costo de almacenamiento).

**El stock no se pierde: solo inmoviliza capital.** El producto que sobra de una semana
queda disponible para la siguiente (no perece dentro del horizonte y no se descarta), de modo
que el excedente de Caprese representa **capital inmovilizado** — capturado como costo de
almacenamiento `h` —, no producto tirado. La reconciliación semanal del balance de stock lo
respalda (Etapa 6: el stock cierra sin faltante en 29 de 33 semanas; el único faltante material
proviene de un **ajuste de inventario de enero**, no de producto perdido). Por lo tanto el
modelo **no contabiliza descarte**.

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
momento de pedir: media **239**, **máximo 764**. El **objetivo implícito** (`stock + pedido`)
tiene **mediana 388** (todos) / **383** sin los 5 atípicos, **media 374** y **desvío 59** (ver
Etapa 1: es un *order-up-to* de facto al objetivo ≈ 383). De aquí sale el nivel **383** con el
que se modela la operación actual. El stock diario reconstruido **nunca baja de 29 ni llega a
0** → **0 quiebres, 100 % de servicio**: las ventas registradas son la demanda real (dato no
censurado, ver Etapa 1).

**Demoras (43 pedidos).** Mayoría de **3–4 días**; hay una **cola de 5 días** concentrada
en las fiestas (pedidos fuera del lunes y una entrega en sábado) que se **excluye y
documenta** (Parte I §5.2). Para la operación normal la demora es **Uniforme discreta
{3,4}**.

**Prueba de consistencia de los datos (reconciliación del balance de stock).** A nivel
**global**, el balance de masa muestra un gap (`inicial 367 + ingresos 6.390 − ventas 5.926`
≠ stock final observado). Al **reconciliar semana a semana** (Etapa 6) el gap **no está
distribuido en el tiempo** sino **concentrado en un ajuste de inventario puntual de enero**:
en **29 de 33 semanas** el stock cierra sin faltante (`leak = stock + pedido − ventas −
stock_siguiente ≈ 0`). En síntesis, los **pedidos siguen al consumo** (Σpedidos 6.390 ≈
Σventas 5.926) y el balance de stock es consistente. El detalle de esta reconciliación fina se
desarrolla en la validación (Etapa 6).

## Etapa 4 — Modelo preliminar (implementación)

Implementado en **Python 3 (solo biblioteca estándar)** por restricción del entorno (sin
`pip`, sin numpy/pandas). Módulos principales:

- `sim/demanda.py` — generación Fisk por transformada inversa.
- `sim/rng.py` — pseudoaleatorios con **streams independientes** (demanda, demora) y
  **CRN** entre escenarios.
- `sim/calendario.py` — clasificación L–V / S–D y detección de lunes.
- `sim/politicas.py` — políticas de reposición: *order-up-to de facto* (objetivo fijo
  ≈ 383) y *Modelo A* (*order-up-to* al nivel objetivo óptimo).
- `sim/nivel_objetivo.py` — nivel `CA = μ_{T+L} + z·σ_{T+L}` con **servicio óptimo endógeno**
  por ratio crítico (newsvendor `CR = p/(p + h·T)`), y el óptimo refinado por simulación.
- `sim/modelo.py` — la réplica diaria (5 pasos del bucle de inventario).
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
| Almacenamiento (capital) | `h_cap` | **$0,66** /emp·día | = `i·c/365` con costo de capital financiero `i ≈ 0,30`; **piso contable** |
| Almacenamiento (operativo adoptado) | `h` | **$6,60** /emp·día | capital **+ costo sombra de oportunidad de surtido** (i implícita ≈ 300 %/año) |
| Costo de pedido | `K` | **$3.000** | costo administrativo/logístico de emitir la orden (≈ igual en ambos escenarios → no discrimina) |

Como la materia prima **no toca la sucursal** (franquicia), su inventario es **solo producto
terminado** y no hay costo de *setup* de producción.

**El costo de almacenamiento como precio sombra.** El `h` contable (capital financiero,
$0,66 = `i·c/365`) es solo un **piso**. El verdadero costo de mantener Caprese de más es el
**costo de oportunidad de *surtido***: el freezer **no es restricción** (Caprese ≈ 7 % de su
ocupación, casi nunca lleno), pero la **plata** metida en Caprese sobrante no puede comprar un
sabor de **mayor rotación** que sí se vende. Ese costo de oportunidad **no se modela como otro
producto** (su demanda está censurada por quiebres → fuera de alcance), sino que se **incorpora
como precio sombra subiendo `h`**. El valor operativo adoptado, **`h = $6,60`**, equivale a una
**tasa anual implícita `i = h·365/c ≈ 300 %`**; la sensibilidad de la Etapa 9 (anclada al
capital) recorre la banda 30 %→300 % y **justifica** esta elección. Con `h = 6,6`, la razón
`p/h ≈ 98` y el **nivel de servicio óptimo deja de ser 99 %**: se vuelve **endógeno** (ratio
crítico). **Reproducibilidad total:** todo deriva de `SEMILLA_BASE = 12345`.

## Etapa 5 — Verificación del modelo

*¿El programa hace lo que el modelo conceptual dice?* Se abordó con una **suite de 44
pruebas automatizadas** (`pytest`, todas en verde: `python3 -m pytest -v`) más controles de
coherencia:

- **CRN correcto:** dos escenarios comparten exactamente la misma historia de demanda y
  demora por réplica → las diferencias de costo se deben a la **política**, no al ruido.
- **Conservación de la masa:** en cada paso `venta = mín(D, I)` y `pérdida = D − venta`; el
  stock sobrante se traslada íntegro al día siguiente (no se descarta).
- **Política Modelo A:** se verifica que el pedido es `máx(0, CA − stock)`.
- **Política *order-up-to* de facto:** se verifica que pide `máx(0, 383 − stock)` al objetivo
  de-facto ≈ 383, y que **no produce ventas perdidas** (reproduce los 0 quiebres reales).
- **Pruebas unitarias** de demanda (Fisk), costos, nivel objetivo, calendario, carga de
  datos (CSV), comparación apareada y tamaño de muestra.

## Etapa 6 — Validación del modelo

*¿El modelo representa la realidad?* (`python3 run.py validacion`). Se valida en tres
niveles: **ventas = demanda (dato no censurado)**, **demanda agregada** y **reconciliación
semanal del balance de stock**.

**6.0 Ventas = demanda (no hay censura).** Es la base de toda la validación. La Caprese
**nunca quebró** (stock diario mínimo 29, jamás 0 → **0 quiebres, fill rate 1,000**), de modo
que `venta = mín(demanda, stock) = demanda` en todos los días: las **ventas registradas son la
demanda real**, sin censura. Por eso la f.d.p. de demanda del TP1 (ajustada sobre esas ventas)
es válida sin corrección, y por eso el modelo de la situación actual **no genera ventas
perdidas** — coincide con la realidad, que tampoco las tuvo. (Un sabor que quebrara registraría
`venta < demanda` en las roturas: demanda censurada, no apta para este ajuste directo.)

**6.1 Demanda agregada.** Comparando la venta total real con la simulada:

| | Real | Simulado |
|---|---:|---:|
| Ventas totales (245 días) | **5.926** | **5.918** |
| Diferencia relativa | — | **0,13 %** |

A 0,13 % de la realidad → la **demanda agregada queda validada**.

**6.2 Reconciliación semanal del balance de stock.** Para verificar que los **pedidos siguen
al consumo** y que el balance de masa cierra (entradas = salidas + variación de stock), se
cierra el balance **semana a semana** con los datos reales:

```
leak = stock_al_pedir + pedido − ventas_de_la_semana − stock_al_pedir_siguiente
```

Si el balance cierra, `leak ≈ 0` cada semana. El resultado:

- **En 29 de 33 semanas el stock cierra sin faltante** (`leak ≈ 0`; media **+24** empanadas,
  ruido de redondeo y de borde de semana).
- Las **anomalías se concentran en enero** (un **ajuste de inventario** físico) más **una en
  febrero**, puntuales y no sistemáticas.
- A nivel global, **Σpedidos 6.390 ≈ Σventas 5.926** → los pedidos siguen al consumo.

**Conclusión:** la reconciliación fina muestra que **el balance de stock cierra semana a
semana** (el gap global se explica por un ajuste de inventario puntual de enero, no por una
fuga sistemática). El modelo de inventario queda validado.

**6.3 Demora.** Excluida la cola navideña de 5 días (Parte I §5.2), la demora real es
prácticamente **Uniforme{3,4}** → validada para la operación normal.

> Las pruebas de números pseudoaleatorios se realizaron en planilla (Parte I §6).

## Etapa 7 — Modelo final

Validado el modelo, se **congelan** los parámetros para comparar escenarios:

- Horizonte **245 días**, `Δt = 1 día`, terminal.
- Demanda **Fisk** (L–V y S–D); demora **Uniforme{3,4}**.
- **Venta perdida** `venta = mín(D, I)`; pedido los **lunes**; recepción en `t + demora`.
- **Stock inicial** real al 15/08/2025 = **367**.
- **Sin descarte** (el stock sobrante se traslada al día siguiente; validado en Etapa 6).
- **Modelo A:** *order-up-to* al **nivel objetivo de costo mínimo**. La fórmula canónica
  `CA = μ_{T+L} + z·σ_{T+L}` con **servicio óptimo endógeno** (ratio crítico `CR = p/(p+h·T)`,
  a `h = 6,6` da `z ≈ 1,5`) arroja **`CA ≈ 309`**; la **simulación lo refina a `CA = 280`** (la
  aproximación normal sobre-estima por venta perdida + demanda no-normal). Se adopta **280**.
- Costos `h = 6,60` (capital + sombra), `p = 650`, `K = 3.000`; semilla **12345** con **CRN**.
- **Intervalos de confianza al 95 %:** `media ± t·s/√n` con `t = T.INV(α/2, n−1)`,
  **idéntico al procedimiento de la planilla de la cátedra**.

## Etapa 8 — Determinación de los escenarios

Se comparan **dos escenarios** con **CRN** y **50 réplicas** cada uno, **valuando el capital al
costo operativo `h = 6,6`** (capital + costo sombra de surtido):

- **Actual (*order-up-to* al objetivo de-facto ≈ 383):** cada lunes pide `máx(0, 383 − stock)`.
  Reproduce la realidad: **100 % de servicio, 0 ventas perdidas**.
- **Modelo A (`CA = 280`):** *order-up-to* al **nivel objetivo de costo mínimo por simulación**
  a `h = 6,6` (la fórmula del ratio crítico corrobora ≈ 309).

**Resultados (50 réplicas, IC 95 %):**

| Escenario | Costo total | ±IC | Almac. | Vta perdida | Pedido | Fill | Stock medio/día |
|---|---:|---:|---:|---:|---:|---:|---:|
| Actual (de-facto 383) | **473.442** | 2.315 | 368.442 | **0** | 105.000 | **1,0000** | 228 |
| **Modelo A (CA=280)** | **349.477** | 7.468 | 209.041 | 36.036 | 104.400 | **0,9907** | 129 |

**Diferencia apareada (Actual − Modelo A):**

> **123.965 ± 8.331** (IC 95 %) → como el intervalo **no contiene el cero**, la diferencia es
> **estadísticamente significativa** (≈ **26 %** de menor costo).

El Modelo A cuesta **≈ 26 % menos**, recortando el capital inmovilizado a la mitad
(almacenamiento `$368.442 → $209.041`, stock medio `228 → 129` empanadas/día). **Pero el ahorro
no es gratis:** el Modelo A **resigna ≈ 1 % de servicio** (fill `1,0000 → 0,9907`, ≈ 55 unidades
perdidas/año, $36.036 de venta perdida), mientras que el de-facto mantiene **0 quiebres**. El
costo de pedido `K` es ≈ idéntico ($105.000 → no discrimina). La lectura correcta es un
**trade-off servicio↔costo**, no un desperdicio que se corrige:

- **Si la prioridad es nunca quebrar** (la premisa por la que se eligió Caprese): el de-facto
  **383 ya es near-óptimo** — el nivel que garantiza 0 quiebres es ≈ 390, así que el ≈ 383
  actual es prácticamente el más magro compatible con servicio pleno. **No hay ahorro material
  sin resignar servicio.**
- **Si se acepta ≈ 1 % de quiebre y se valúa el capital al costo de oportunidad de surtido:**
  el óptimo baja a **280** y libera ≈ 26 % de costo. **Ese 26 % es el precio del servicio
  pleno.**

## Etapa 9 — Análisis de sensibilidad

Se evalúan los ejes de incertidumbre del estudio.

**(a) Barrido del nivel objetivo (a `h = 6,6`).** Se barren **21 niveles** de `S`
(240→420, paso 10), cada uno con **N = 36–83 réplicas** (calculado por **varianza** para
garantizar la precisión relativa del IC; el nivel de mayor dispersión fija el N). La curva de
costo total tiene un **mínimo en 280**, con un **plateau estadístico 260–300** (IC solapados):

| Nivel objetivo `S` | Costo total | Fill | |
|---:|---:|---:|---|
| 280 | **≈ $344.000** | 0,991 | **← óptimo (plateau 260–300)** |
| 309 | ≈ $405.000 | ~1,000 | fórmula ratio crítico |
| 383 (de-facto) | ≈ $474.000 | ~1,000 | **+38 % sobre el óptimo** |

El **óptimo de simulación (280)** y la **fórmula del ratio crítico (309)** coinciden en
dirección — doble validación, método empírico ↔ analítico —; la fórmula normal sobre-estima
porque ignora la venta perdida. El de-facto 383 queda **fuera del plateau** (+38 % sobre el
óptimo): a `h = 6,6` el sobre-stock es **estadísticamente significativo**. (Figura
`results/costo_vs_S.png`.)

**(b) Sensibilidad a `H` como precio sombra (la justificación del `h = 6,6`).** El valor de `h`
no es un dato contable rígido sino una **valuación del capital**. Se barre **anclando al capital
puro `h_cap = 0,66`** y subiendo hasta el operativo adoptado; cada punto tiene una **tasa anual
implícita `i = h·365/c`** con nombre económico. Para cada `h` se busca el **nivel objetivo
óptimo** (barrido libre):

| Precio sombra | `h` | `i` implícita | S óptimo | Brecha apareada (actual − óptimo) |
|---|---:|---:|---:|---:|
| ×1 — capital financiero | 0,66 | 30 % | 320 | **−16.444** (el de-facto gana) |
| ×2 — capital de trabajo | 1,32 | 60 % | 310 | −487 (≈ empate) |
| ×5 — + margen de rotación | 3,30 | 151 % | 300 | +47.382 (16 %) |
| **×10 — surtido pleno [ADOPTADO]** | **6,60** | **300 %** | **280** | **+127.164 (27 %)** |

Dos lecturas clave: (1) **el óptimo se desliza de 320 a 280** a medida que se valúa más el
capital — siempre **por debajo del de-facto 383**; (2) hay un **break-even**: adoptar el nivel
magro vence al de-facto **solo si el costo sombra es real** (con capital puro, ×1, el de-facto
383 es mejor; recién desde ≈ ×2 conviene afinar). El valor adoptado (×10, surtido pleno) lo
justifica con holgura. Y es **conservador**: el costo de oportunidad *pleno* de surtido (capital
rotando cada ≈ 9 días al 81 % de margen) implicaría una tasa aún mayor (> 1.000 %/año), de modo
que el ahorro estimado es una **cota inferior**. (Figura `results/sensibilidad_h_optimo.png`.)

**(c) Costo unitario de transferencia (confidencial).** El **costo `c`** del que derivan tanto
`h` como `p` es **confidencial**, así que se barre. La conclusión es robusta: el ordenamiento y
la dirección del óptimo se mantienen en el rango de `c` explorado.

## Etapa 10 — Documentación, conclusiones y recomendaciones

**Conclusión principal.** La simulación arroja un **trade-off servicio↔costo**, no un veredicto
único. La práctica actual es un ***order-up-to* de facto al objetivo ≈ 383** que da **100 % de
servicio** (stock diario mínimo 29, **0 quiebres, fill rate 1,000**). El balance de stock es
consistente: la reconciliación semanal cierra en 29 de 33 semanas (el único gap material es un
**ajuste de inventario de enero**) y los pedidos siguen al consumo (Σpedidos 6.390 ≈ Σventas
5.926). Como la Caprese nunca quiebra, sus **ventas son la demanda real** (dato no censurado),
lo que sostiene todo el ajuste de la f.d.p. Sobre esa base, las dos lecturas son:

- **Con servicio pleno como restricción** (la premisa por la que se eligió Caprese — nunca
  quebrar): el de-facto **≈ 383 ya es near-óptimo**. El nivel que garantiza 0 quiebres es ≈ 390,
  de modo que el ≈ 383 actual es prácticamente el más magro compatible con 100 % de servicio.
  **No hay ahorro material por extraer.**
- **Valuando el capital a su costo de oportunidad de surtido** (`h = 6,6`, tasa implícita
  ≈ 300 %/año; el capital en Caprese sobrante podría rotar en un sabor de mayor salida): el
  **óptimo de costo baja a `CA = 280`** (fórmula del ratio crítico corrobora ≈ 309), que cuesta
  **$349.477** frente a **$473.442** del de-facto — un **≈ 26 % menos** (diferencia apareada
  **$123.965 ± $8.331**, **estadísticamente significativa**), recortando el stock medio de
  **228** a **129** empanadas/día. **Ese 26 % es el precio del servicio pleno:** se obtiene
  resignando ≈ 1 % de servicio (fill 0,991, ≈ 55 unidades/año perdidas).

La sensibilidad confirma el marco: el óptimo se desliza **320 → 280** según cuánto se valúe el
capital, **siempre por debajo del de-facto 383**, con un **break-even** en ≈ ×2 (el ahorro
existe solo si el costo sombra es real). El óptimo de simulación y la fórmula del ratio crítico
**coinciden en dirección** (doble validación).

**Recomendaciones.**

1. **Es una decisión estratégica de la gerencia, no un error a corregir.** Si el mandato es
   **nunca quebrar**, la práctica actual (≈ 383) es adecuada y no requiere cambios. Si se acepta
   **un nivel de servicio del ≈ 99 %**, conviene **adoptar el Modelo A** (cada lunes pedir
   `máx(0, 280 − stock)`) y liberar ≈ 26 % de costo / casi la mitad del capital inmovilizado.
2. **Cuantificar el costo de oportunidad real del capital.** El ahorro depende de cuánto valga
   la plata inmovilizada: con capital financiero puro (30 %/año) **no** conviene afinar; recién
   desde ≈ 60 %/año el Modelo A magro gana. La gerencia debería estimar la tasa real (¿hay un
   sabor de mayor rotación esperando ese capital?) para ubicarse en la banda.
3. **Recalibrar `CA` periódicamente** con la demanda, la demora y el costo de capital
   observados; el nivel de servicio óptimo es **endógeno** (ratio crítico `CR = p/(p+h·T)`) y se
   mueve con `h`.

**Limitaciones y trabajo futuro.**

- El estudio asume **sin descarte** (el stock sobrante se traslada al día siguiente, respaldado
  por la reconciliación semanal). Si en el futuro apareciera perecibilidad de producto, habría
  que incorporar fechas de vencimiento por lote.
- La validación es **agregada** (demanda 0,13 %) y por **reconciliación semanal**; incorporar
  fechas de vencimiento por lote permitiría modelar la perecibilidad explícitamente si llegara
  a observarse.
- El **Modelo B `(s, Q)`** quedó fuera de alcance; podría evaluarse si el local adoptara
  monitoreo continuo del stock.
- El **costo sombra de surtido** se incorpora como precio sombra en `h` (no se modela el sabor
  de mayor rotación, cuya demanda está censurada por quiebres). Cuantificar su demanda real
  permitiría estimar el costo de oportunidad directamente en lugar de vía `h`.
- La **curva de costo vs. nivel objetivo** y la **sensibilidad de `H`** sustentan la elección
  del óptimo (≈ 280 a `h = 6,6`) y el break-even del costo de capital.

**Reproducibilidad.** Todo el estudio se reproduce con: `python3 preparar_datos.py`
(Excel → CSV), `python3 run.py experimento | sensibilidad | validacion` y
`python3 -m pytest`. Toda la aleatoriedad deriva de `SEMILLA_BASE = 12345`.
