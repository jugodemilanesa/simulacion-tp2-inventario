# Trabajo Práctico Integrador — Simulación

### Estudio de simulación del inventario de empanadas de Jamón y Queso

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
1. Definición del sistema bajo estudio (la operación real es un *order-up-to* de facto al objetivo ≈ 785, inconsistente, que sub-stockea)
2. Modelo conceptual (bucle diario del inventario)
3. Recolección y análisis de datos (ventas, pedidos y demoras)
4. Modelo preliminar (implementación en Python)
5. Verificación del modelo
6. Validación del modelo (demanda agregada, servicio y reconciliación semanal)
7. Modelo final (parámetros congelados)
8. Determinación de los escenarios (situación actual vs. Modelo A canónico)
9. Análisis de sensibilidad (curva costo vs. nivel objetivo, costo de transferencia y sustitución de sabor)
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

El estudio se concentra en la **Jamón y Queso (JyQ)**, un sabor de **alta rotación**
(≈ 82 empanadas/día). La gerente repone **todos los lunes**, pero la **cantidad** que pide es
muy variable: el nivel al que apunta es **inconsistente** (objetivo implícito entre 566 y 1279,
mediana ≈ 785). El problema es que ese objetivo **no alcanza** a cubrir la demanda del intervalo
de protección (~10,5 días ≈ 866 unidades), de modo que JyQ **sí quiebra stock** (llega a cero
7 días en la ventana) y, por la misma inconsistencia, otras semanas se **sobreabastece**. El
costo de esa práctica es, sobre todo, **venta perdida** (margen que se deja de ganar al quebrar).

**Por qué se eligió la Jamón y Queso (justificación metodológica).** Se eligió **precisamente
porque sí quiebra**: es un sabor donde el modelo de inventario **tiene filo**, porque hay
**ventas perdidas reales que se pueden recuperar** (a diferencia de la Caprese, que nunca quiebra
y se estudia aparte). Hay una salvedad de censura: la venta observada es `venta = mín(demanda,
stock)`, así que los días sin stock el dato queda **censurado** (`venta < demanda`). En JyQ la
censura es **leve** — de 247 días, solo **2** quedaron del todo sin venta por falta de stock — y
el ajuste de demanda se hizo sobre los registros de L–V y fin de semana, que ya vienen limpios,
por lo que se **acepta con esa salvedad** (reproduce muy bien las medias reales, ver §5.1). En el
marco de variables de la cátedra: la **demanda es exógena** (dato de entrada, una f.d.p.) y la
**venta es endógena** (resultado del sistema).

**Problema.** La sucursal repone JyQ "a ojo", apuntando de facto a un nivel **inconsistente y
demasiado bajo** (≈ 785) que la deja **sub-stockeada** → pierde margen por quiebres. El objetivo
es **validar** que el modelo reproduce la realidad y **mejorar** la práctica: formalizar el "a
ojo" en una **regla principista** (un *order-up-to* canónico) que cubra la demanda y recupere
las ventas perdidas.

**Carácter de la sucursal: es una FRANQUICIA.** La sucursal **no fabrica** las empanadas:
las **compra a la Central** a un precio de transferencia y las **revende**. Esto fija toda la
estructura de costos del estudio: la materia prima nunca toca la sucursal (su inventario es
**solo producto terminado**), no hay costo de *setup* de producción, y todo el valor del
producto está **ya pagado** a la Central.

**Objetivo de la simulación.** Modelar la operación de reposición de JyQ, **analizar la
situación actual** (el criterio "a ojo" de la gerente) en términos de costo total y nivel
de servicio, y **compararla con un modelo de inventario canónico** de la bibliografía de la
cátedra (revisión periódica / *order-up-to*), para evaluar cuánto se mejora adoptando la
práctica actual. *(El enunciado original buscaba "el `S` óptimo"; el objetivo se reorientó a
**validar y mejorar** la práctica real contra un modelo de referencia: la gerente apunta de
facto a un nivel ≈ 785 inconsistente que sub-stockea, de modo que el aporte del modelo canónico
es **formalizar el "a ojo" en una regla principista que cubre la demanda y recupera las ventas
perdidas**.)*

## 2. Detalles del sistema

El sistema modelado es la **reposición y venta de empanadas de Jamón y Queso** en la sucursal.
Opera de forma continua (se usa para pedir y registrar llegadas, no solo en horario de
atención). El pedido se hace en un día fijo: **los lunes**, una vez por semana.

Se distingue la demanda **entre semana** (doble turno) de la de **fin de semana** (solo
turno noche), porque difieren significativamente.

- **Estado:** cantidad de empanadas de Jamón y Queso en stock en el instante *t*.
- **Eventos:** venta (descuento de stock), emisión de la orden de reposición (semanal) y
  recepción del stock de la Central.
- **Entidades:** la orden de reposición (lote). *(El "pedido del cliente" del TP1 se
  simplificó a "empanadas vendidas por día".)*
- **Atributos de la orden:** fecha de pedido, fecha de ingreso, cantidad ingresada.

## 3. Variable de estudio

Variables del sistema (ambas discretas):

1. **Cantidad de empanadas de Jamón y Queso vendidas por día** (aleatoria, exógena, no
   controlada).
2. **Días de demora** de entrega del pedido semanal (aleatoria, exógena, no controlada).

La toma de datos abarcó del **15/08/2025 al 17/04/2026**. La venta de una JyQ se considera
registrada cuando el pedido impacta en el sistema; la cantidad diaria es la suma de los
registros del día.

## 4. Toma de datos reales

Fuentes (planillas del local, exportadas a `data/jyq/`):

- **Ventas Diarias** — stock, ingresos y ventas por día (combinado).
- **Lunes a Viernes** / **Fin de Semana** — ventas separadas por tipo de día (base del ajuste Fisk; ya sin negativos).
- **Valores Restock** — cantidades pedidas.

La cantidad pedida se hace "a ojo": cada lunes la gerente estima lo que se venderá hasta la
próxima reposición y pide en consecuencia, **siempre en cajas de 6** y en cantidades que en la
práctica resultan **múltiplos de 30**. No existe un nivel objetivo fijo y declarado; al
reconstruir el **objetivo implícito**, medido como **stock del lunes (día del pedido) + cantidad
pedida**, la gerente de facto apunta a un nivel en torno a **785 empanadas** (mediana **785** sin
atípicos), pero **muy inconsistente** (va de 566 a 1279). El patrón es un *order-up-to* **de
facto** hacia ≈ 785, nivel que **no alcanza** a cubrir la demanda → la sucursal **sub-stockea** y
quiebra. Por eso, en la Parte II, la "situación actual" se modela **fiel a la realidad** como un
***order-up-to* al objetivo de-facto ≈ 785**: cada lunes se pide `máx(0, 785 − stock)`. Este
modelo reproduce el comportamiento real — **fill ~0,94, con ventas perdidas** — coherente con los
quiebres que la realidad sí tuvo.

> **Nota de medición.** El objetivo de-facto se mide con el **stock del lunes** (día del pedido),
> no con el de la víspera de la entrega (jue/vie): ese último ya viene **comido por las ventas**
> lun→jue y subestima el objetivo (~664 en lugar de 785). Tomar el stock del lunes es lo correcto
> porque la política `order_up_to(S)` pide `S − stock_al_pedir`, es decir el lunes.

## 5. Identificación de la distribución asociada

### 5.1 Ventas diarias de Jamón y Queso

Se construyeron las tablas de frecuencia de unidades vendidas por día, separando fin de
semana de días hábiles, sobre los archivos de L–V y fin de semana (ya **sin** los recuentos
físicos negativos).

**Lunes a viernes:** valores en torno a 50–100 unidades, media **76,8**, mediana **71**.

**Sábados y domingos:** valores algo mayores, media **93,1**, mediana **90**.

Al ajustar con Stat::Fit, la distribución que mejor modela ambos casos (no rechazable) es
la **Log-logística (Fisk)**, elegida además por su uso en economía para fenómenos de ventas
y por la simplicidad de su función generadora. Es continua; se **discretiza** redondeando la
salida de la generadora. El ajuste reproduce casi exactamente las medias reales: **L–V 77,5 ≈
76,8** y **S–D 95,0 ≈ 93,1** (ver §6.2 para los parámetros).

### 5.2 Días de demora del proveedor

Para JyQ se **reutiliza el modelo de demora del TP1** (la logística del central es la misma).
El pedido se emite los **lunes** y las recepciones caen mayoritariamente **jueves y viernes**
(Mon + 3 o 4 días hábiles): de las 35 recepciones, ~11 a 3 días y ~24 a 4 días. Eso es
consistente con una **Uniforme discreta {3,4}** (la cola de 5 días, atípica y concentrada en
fiestas, se excluye igual que en el TP1). Distribución adoptada: **Uniforme discreta {3,4}**.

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

- **L–V:** `c = 5,47 ; β = 116 ; loc = −45,1`
- **S–D:** `c = 3,64 ; β = 80,9 ; loc = 3`

Despejando *x* e incorporando el parámetro de localización *loc*, la generadora final es:

```
x = loc + β · (u/(1−u))^(1/c)
```

- **L–V:** `x = −45,1 + 116 · (u/(1−u))^(1/5,47)`
- **S–D:** `x = 3 + 80,9 · (u/(1−u))^(1/3,64)`

---

# PARTE II — Estudio de simulación: las 10 etapas (TP2)

## Etapa 1 — Definición del sistema bajo estudio

El sistema bajo estudio es la **reposición y venta de empanadas de Jamón y Queso**, un sabor de
**alta rotación** (≈ 82/día) que la sucursal repone "a ojo" cada semana. La práctica apunta a un
nivel **inconsistente y demasiado bajo** (≈ 785) que **sí quiebra** (stock diario llega a 0 en 7
días de la ventana): su costo es, sobre todo, **venta perdida** (margen dejado de ganar).

**Por qué se eligió la Jamón y Queso (base metodológica del estudio).** Se eligió **porque sí
quiebra**: es donde el modelo de inventario **tiene filo**, con ventas perdidas reales por
recuperar (la Caprese, que nunca quiebra, se estudia aparte). Hay una salvedad de censura: la
venta observada es `venta = mín(demanda, stock)`, de modo que en las roturas el dato queda
**censurado** (`venta < demanda`). En JyQ la censura es **leve** (de 247 días, solo **2** del
todo sin venta por falta de stock) y el ajuste de demanda se hizo sobre los archivos de L–V y
fin de semana, ya limpios, por lo que se **acepta con esa salvedad** (reproduce las medias
reales). En el marco de variables de la cátedra: la **demanda es exógena** (dato de entrada, una
f.d.p.) y la **venta es endógena** (resultado del sistema). **Corolario para el modelo:** como la
realidad sí tuvo quiebres, el modelo de la situación actual **sí genera ventas perdidas** — ese
es justamente el fenómeno bajo estudio.

**El cambio de objetivo.** El enunciado original del TP1 buscaba "encontrar el nivel de stock
`S` que minimiza el costo total". La operación real de la sucursal **ya se aproxima a un
*order-up-to*** (pide los lunes hasta un nivel), pero ese nivel es **inconsistente y bajo** → la
deja sub-stockeada. Por eso el objetivo se reorientó hacia **validar y mejorar**:

> **Nuevo objetivo:** analizar cuantitativamente la **situación actual** de reposición y
> **compararla con un modelo de inventario canónico** de la bibliografía de la cátedra, para
> medir cuánto **mejora** la práctica adoptando ese modelo de referencia.

**Hallazgo: la operación real es un *order-up-to* de facto al objetivo ≈ 785, inconsistente.**
Al reconstruir el **objetivo implícito** de cada pedido (`stock del lunes + cantidad pedida`)
aparece el nivel hacia el cual la gerente de facto apunta:

| Objetivo implícito (stock del lunes + pedido) | Valor |
|---|---:|
| Mediana (todos los pedidos) | **831** |
| Mediana (sin los 5 atípicos de fiestas) | **785** |
| Mínimo – Máximo | **566 – 1279** |

Ese objetivo ≈ 785 es **demasiado bajo y muy variable**: no cubre la demanda del intervalo de
protección (~866 unidades), de ahí los quiebres. Todos los pedidos son, además, **múltiplos de
30** (se piensa en cajas).

**Lectura.** La operación actual es un ***order-up-to* de facto** al objetivo ≈ 785, pero
**inconsistente y corto**: a veces queda sin stock (quiebre) y a veces se pasa
(sobreabastecimiento). El valor de adoptar un modelo canónico es **formalizar el "a ojo" en una
regla principista** que **cubra la demanda** y **recupere las ventas perdidas**.

**Cómo se modela la situación actual.** Se modela **fiel a la realidad** como un ***order-up-to*
al objetivo de-facto ≈ 785**: cada lunes se pide `máx(0, 785 − stock)`. Así el escenario
reproduce el comportamiento real — **fill ~0,94, con ventas perdidas** — y el contraste con el
**Modelo A `CA = 1219`** mide cuánto margen perdido se recupera.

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

- **Frontera:** el subsistema de stock de Jamón y Queso (entra mercadería de la Central, sale
  por venta).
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
   pide `máx(0, 785 − stock)` (*order-up-to* al objetivo de-facto ≈ 785); en el Modelo A se
   pide `máx(0, CA − stock)`. El lote llega en `t + demora`.
5. **Acumulación.** Se suma el stock de fin de día (base del costo de almacenamiento).

**El stock no se pierde: solo inmoviliza capital.** El producto que sobra de una semana queda
disponible para la siguiente (no perece dentro del horizonte y no se descarta), de modo que el
excedente de JyQ representa **capital inmovilizado** — capturado como costo de almacenamiento
`h` —, no producto tirado. La reconciliación semanal del balance de stock lo respalda (Etapa 6:
el stock cierra sin faltante en 24 de 34 semanas; los desajustes coinciden con **recuentos de
inventario** físicos, no con producto perdido). Por lo tanto el modelo **no contabiliza
descarte**.

Flujo completo de una réplica en `results/diagrama_replica.png`.

![Algoritmo de una réplica](../results/diagrama_replica.png)

## Etapa 3 — Recolección y análisis de datos

| Fuente | Contenido | Período / volumen |
|---|---|---|
| `data/jyq/…Ventas Diarias.csv` → `ventas_reales.csv` | ventas diarias (sin los 7 atípicos) | 15/08/2025 – 17/04/2026 (239 días limpios) |
| `data/jyq/…Ventas Diarias.csv` → `pedidos_reales.csv` | pedido semanal y **stock del lunes** | 35 pedidos |
| `data/jyq/…Valores Restock.csv` | cantidades pedidas | 36 |
| `stock_inicial.txt` | pedido medio semanal | **544** |

**Ventas.** **18.345** empanadas en la ventana (**demanda media ≈ 82/día**: L–V 77, S–D 93).
Modeladas con la **Fisk** (parámetros de la Parte I §6.2), separando L–V de S–D. La columna
`vendidas` es **derivada** (`stock_ayer + ingreso − stock_hoy`), por lo que los **recuentos
físicos** dan valores imposibles; se descartan **7 atípicos** (4 negativos + 3 picos espejo).

**Pedidos (35 semanas).** Media **544**, desvío **115**, mediana **540**, **todos múltiplos de
30**, total **19.050**. El **objetivo implícito** (`stock del lunes + pedido`) tiene **mediana
831** (todos) / **785** sin los 5 atípicos de fiestas, y va de **566 a 1279** (ver Etapa 1: es un
*order-up-to* de facto ≈ 785, inconsistente). De aquí sale el nivel **785** con el que se modela
la operación actual. El stock diario reconstruido **llega a 0 en 7 días** → **sí hay quiebres**
(servicio real ~0,95): las ventas tienen censura **leve** los días sin stock (ver Etapa 1).

**Demoras.** El pedido se emite los **lunes** y las recepciones caen **jueves/viernes** (Mon + 3
o 4 días hábiles: ~11 a 3 días, ~24 a 4 días) → **Uniforme discreta {3,4}** (la cola de 5 días,
atípica y navideña, se excluye igual que en el TP1).

**Prueba de consistencia de los datos (reconciliación del balance de stock).** Al **reconciliar
semana a semana** (Etapa 6), en **24 de 34 semanas** el stock cierra sin faltante (`leak = stock
+ pedido − ventas − stock_siguiente ≈ 0`); los desajustes coinciden con los **recuentos físicos
de inventario** descartados. Los **pedidos siguen al consumo** (Σpedidos 19.050 ≈ Σventas 18.345)
y el balance de stock es consistente. El detalle se desarrolla en la validación (Etapa 6).

## Etapa 4 — Modelo preliminar (implementación)

Implementado en **Python 3 (solo biblioteca estándar)** por restricción del entorno (sin
`pip`, sin numpy/pandas). Módulos principales:

- `sim/demanda.py` — generación Fisk por transformada inversa.
- `sim/rng.py` — pseudoaleatorios con **streams independientes** (demanda, demora) y
  **CRN** entre escenarios.
- `sim/calendario.py` — clasificación L–V / S–D y detección de lunes.
- `sim/politicas.py` — políticas de reposición: *order-up-to de facto* (objetivo fijo
  ≈ 785) y *Modelo A* (*order-up-to* canónico, `CA = 1219`).
- `sim/nivel_objetivo.py` — cálculo canónico del nivel `CA = μ_{T+L} + z·σ_{T+L}`.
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
| Almacenamiento | `h` | **$0,66** /emp·día | = `i·c/365` con tasa de costo de capital `i ≈ 0,30`; es **capital inmovilizado** en stock (no costo de espacio) |
| Costo de pedido | `K` | **$3.000** | costo administrativo/logístico de emitir la orden (≈ igual en ambos escenarios → no discrimina) |

Como la materia prima **no toca la sucursal** (franquicia), su inventario es **solo producto
terminado** y no hay costo de *setup* de producción. La razón **`p/h ≈ 985`** es muy alta
(perder una venta cuesta casi mil veces más que guardar una empanada un día), lo que justifica
un **nivel de servicio del 99 %** en el Modelo A. **Reproducibilidad total:** todo deriva de
`SEMILLA_BASE = 12345`.

**Cómo se consiguieron estos valores.** Toda la estructura se **ancla a dos números** y el
resto se deriva:

- **`PVP = $1.450`** es el **único dato firme**: el precio observable al público.
- **`c = $800`** (costo de transferencia que la sucursal paga al central) es **confidencial**;
  se estimó en **≈ 55 % del PVP** y es la **perilla de sensibilidad** (se barre en Etapa 9): si
  el central cambia el precio, se reproduce todo y se ve si la conclusión aguanta.
- **`p = PVP − c = $650`** se **deriva**: al quebrar no se pierde el precio entero sino el
  **margen** (la empanada no vendida tampoco se compró).
- **`h = i·c/365 = $0,66`/emp·día** se **deriva** del costo de **capital inmovilizado**, con tasa
  `i ≈ 0,30`/año. Es **solo el costo financiero** del stock dormido: la **electricidad del freezer
  no entra** porque es un **gasto fijo compartido** (el freezer corre 24/7 esté lleno o vacío, y
  los 16 sabores lo comparten → el costo marginal de una empanada más es ~0). La **perecibilidad
  tampoco pesa**: con la rotación de JyQ (~82/día) el stock se renueva en ~8 días, muy por debajo
  de la vida útil de un congelado → sin descarte. La sensibilidad a `h` (Etapa 9) muestra que
  haría falta multiplicarlo **~30-60×** para alterar la conclusión.
- **`K = $3.000`** por pedido es el costo administrativo/logístico de emitir la orden; como se
  pide los lunes en **ambos** escenarios, es idéntico y **no discrimina**.

`c`, `i` y `K` son **supuestos razonables del grupo** (no datos auditados del local), de ahí que
`c` se trate como confidencial y se ponga a prueba por sensibilidad.

## Etapa 5 — Verificación del modelo

*¿El programa hace lo que el modelo conceptual dice?* Se abordó con una **suite de 40
pruebas automatizadas** (`pytest`, todas en verde: `python3 -m pytest -v`) más controles de
coherencia:

- **CRN correcto:** dos escenarios comparten exactamente la misma historia de demanda y
  demora por réplica → las diferencias de costo se deben a la **política**, no al ruido.
- **Conservación de la masa:** en cada paso `venta = mín(D, I)` y `pérdida = D − venta`; el
  stock sobrante se traslada íntegro al día siguiente (no se descarta).
- **Política Modelo A:** se verifica que el pedido es `máx(0, CA − stock)`.
- **Política *order-up-to* de facto:** se verifica que pide `máx(0, 785 − stock)` al objetivo
  de-facto ≈ 785, y que con un `S` alto y demanda mediana **casi no quiebra** (mecánica correcta).
- **Pruebas unitarias** de demanda (Fisk), costos, nivel objetivo, calendario, carga de
  datos (CSV), comparación apareada y tamaño de muestra.

## Etapa 6 — Validación del modelo

*¿El modelo representa la realidad?* (`python3 run.py validacion`). Se valida en tres
niveles: **censura leve y servicio** (fill simulado ≈ real), **demanda agregada** y
**reconciliación semanal del balance de stock**.

**6.0 Censura leve y servicio.** A diferencia de la Caprese, JyQ **sí quiebra** (stock 0 en 7
días, fill real ~0,95). La venta es `venta = mín(demanda, stock)`, así que en las roturas el dato
queda **censurado**; pero la censura es **leve** (solo **2** días del todo sin venta) y el ajuste
Fisk se hizo sobre los archivos limpios de L–V y fin de semana, por lo que **se acepta con esa
salvedad**. La prueba clave: el **fill simulado de la política actual (0,938)** coincide con el
**servicio real (~0,95)** → el modelo reproduce el sub-stockeo del local sin inventar ni omitir
quiebres.

**6.1 Demanda agregada.** Comparando la venta total real con la simulada (con la política actual):

| | Real | Simulado |
|---|---:|---:|
| Ventas totales | **18.345** | **18.359** |
| Diferencia relativa | — | **0,077 %** |

A 0,077 % de la realidad → la **demanda agregada queda validada** (ajuste casi perfecto: al medir
bien el objetivo de-facto, el modelo reproduce a la vez el consumo total y el nivel de servicio).

**6.2 Reconciliación semanal del balance de stock.** Para verificar que los **pedidos siguen al
consumo** y que el balance de masa cierra (entradas = salidas + variación de stock), se cierra el
balance **semana a semana** con los datos reales:

```
leak = stock_del_lunes + pedido − ventas_de_la_semana − stock_del_lunes_siguiente
```

Si el balance cierra, `leak ≈ 0` cada semana. El resultado:

- **En 24 de 34 semanas el stock cierra sin faltante** (`leak ≈ 0`; ruido de redondeo y de borde
  de semana).
- Las **anomalías coinciden con los recuentos físicos de inventario** (los 7 atípicos descartados
  en `preparar_datos_jyq.py`), puntuales y no sistemáticas.
- A nivel global, **Σpedidos 19.050 ≈ Σventas 18.345** → los pedidos siguen al consumo.

**Conclusión:** la reconciliación fina muestra que **el balance de stock cierra semana a semana**
(los desajustes se explican por recuentos de inventario, no por una fuga sistemática). El modelo
de inventario queda validado.

**6.3 Demora.** Excluida la cola navideña de 5 días (Parte I §5.2), la demora real es
prácticamente **Uniforme{3,4}** → validada para la operación normal.

> Las pruebas de números pseudoaleatorios se realizaron en planilla (Parte I §6).

## Etapa 7 — Modelo final

Validado el modelo, se **congelan** los parámetros para comparar escenarios:

- Horizonte **245 días**, `Δt = 1 día`, terminal.
- Demanda **Fisk** (L–V y S–D); demora **Uniforme{3,4}**.
- **Venta perdida** `venta = mín(D, I)`; pedido los **lunes**; recepción en `t + demora`.
- **Stock inicial** = pedido medio semanal = **544**.
- **Sin descarte** (el stock sobrante se traslada al día siguiente; validado en Etapa 6).
- **Modelo A canónico:** `CA = μ_{T+L} + z·σ_{T+L}` con `T = 7`, `L = 3,5` (demora
  esperada) y **nivel de servicio 99 %** (`z ≈ 2,33`, justificado por `p/h ≈ 985`) →
  **`CA = 1219`**.
- Costos `h = 0,66`, `p = 650`, `K = 3.000`; semilla **12345** con **CRN** entre escenarios.
- **Intervalos de confianza al 95 %:** `media ± t·s/√n` con `t = T.INV(α/2, n−1)`,
  **idéntico al procedimiento de la planilla de la cátedra**.

## Etapa 8 — Determinación de los escenarios

Se comparan **dos escenarios** con **CRN** y **50 réplicas** cada uno:

- **Actual (*order-up-to* al objetivo de-facto ≈ 785):** cada lunes pide `máx(0, 785 − stock)`.
  Reproduce la realidad: **sub-stockea, fill ~0,94, con ventas perdidas**.
- **Modelo A (`CA = 1219`):** *order-up-to* canónico al 99 % de servicio.

**Resultados (50 réplicas, IC 95 %):**

| Escenario | Costo total | ±IC | Almac. | Vta perdida | Pedido | Fill | Stock medio/día |
|---|---:|---:|---:|---:|---:|---:|---:|
| Actual (de-facto 785) | **973.864** | 69.937 | 48.356 | **820.508** | 105.000 | **0,938** | 299 |
| **Modelo A (CA=1219)** | **253.355** | 19.220 | 110.538 | 37.817 | 105.000 | **0,997** | 684 |

**Diferencia apareada (Actual − Modelo A):**

> **720.509 ± 65.124** (IC 95 %) → como el intervalo **no contiene el cero**, la diferencia es
> **estadísticamente significativa** (≈ **74 %** de menor costo).

El Modelo A cuesta **≈ 74 % menos** que la operación actual, y la diferencia es **enteramente
venta perdida recuperada**: el actual pierde **$820.508** en margen por quebrar (fill 0,938),
mientras el Modelo A lo baja a **$37.817** (fill 0,997). A cambio sube el almacenamiento
(`$48.356 → $110.538`, stock medio `299 → 684` empanadas/día), pero ese costo extra es **chico**
frente al margen rescatado. El costo de pedido `K` es idéntico en ambos ($105.000 → no
discrimina). El valor del Modelo A es **formalizar el "a ojo" (objetivo ≈ 785, inconsistente) en
una regla principista (`CA = 1219`) que cubre la demanda y recupera las ventas perdidas**.

## Etapa 9 — Análisis de sensibilidad

Se evalúan los ejes de incertidumbre del estudio.

**(a) Curva costo vs. nivel objetivo.** Barriendo el nivel objetivo `S` de la política de
reposición (con la razón `p/h ≈ 985` del caso base), la curva de costo total **baja fuerte** al
subir `S` (la venta perdida domina) y tiene su **mínimo en ≈ 1150**, achatándose hacia arriba:

| Nivel objetivo `S` | Costo total |
|---:|---:|
| 785 (de-facto) | ≈ $973.864 |
| 1000 | ≈ $305.551 |
| **1150 (mínimo)** | **≈ $243.571** |
| 1219 (CA 99 %) | ≈ $246.003 |
| 1300 | ≈ $256.175 |

El **`CA = 1219` canónico acierta**: cae junto al mínimo de costo (~1150). El nivel de-facto ≈ 785
queda **muy a la izquierda**, en plena zona de ventas perdidas. Como `p ≫ h`, el margen perdido
domina al almacenamiento → **es óptimo stockear alto**: el stock alto del Modelo A **no es
desperdicio**, está justificado por costo. El aporte del Modelo A es **subir el objetivo hacia
≈ 1150–1219** para cubrir la demanda y recuperar margen.

**(b) Costo unitario de transferencia (confidencial).** El **costo `c`** del que derivan tanto
`h` (almacenamiento) como `p` (margen / venta perdida) es **confidencial**, así que se barre.
La conclusión es robusta: el ordenamiento (Modelo A muy por debajo de la operación actual) y la
ubicación del óptimo en la zona alta (~1100–1200) se mantienen en el rango de `c` explorado.

**(c) Sustitución de sabor (¿el quiebre es realmente una venta perdida?).** El caso base asume
**venta perdida pura**: si no hay JyQ, el cliente se va y se pierde todo el margen
(`p = PVP − c = 650`). Pero **todas las empanadas cuestan igual**, así que un cliente que no
encuentra JyQ puede **comprar otro sabor** (cualquiera, sin suponer uno en particular) y el local
igual vende. Llamamos **`α` (tasa de sustitución)** a la fracción que reemplaza. Lo más plausible es
**`α` alto** (el cliente cambia de sabor con facilidad), así que enfocamos el rango **0,90–0,99**, y
lo miramos por **dos lentes** según qué se cuente como costo.

*Lente costo (precia el `(1 − α)` que se va de verdad).* El quiebre cuesta `p_eff = (1 − α)·650`
(`Δmargen = 0`, todos los sabores rinden igual). Re-buscando el óptimo de costo:

| `α` | `p_eff` | óptimo `S*` | ahorro óptimo vs. actual |
|---:|---:|---:|---:|
| 0,90 | 65 | 1000 | 17 % |
| 0,93 | 45 | 950 | 10 % |
| 0,95 | 33 | 900 | 5 % |
| 0,97 | 20 | 850 | 1 % |
| 0,99 | 7 | 0 | 21 % |

**Por costo conviene seguir stockeando alto hasta `α ≈ 0,97`**: el `S*` se mantiene por encima de
~850 (arriba del de-facto 785) porque la **venta de JyQ es grande y `h` es minúsculo** — un quiebre
casi gratis multiplicado por mucho volumen todavía supera al almacenamiento. Recién cerca de
**`α ≈ 0,98–0,99`** el óptimo se desploma a 0. Eso sí: el nivel **canónico `CA = 1219` queda
sobre-stockeado** en este rango; aparece un **cruce en `α ≈ 0,94`** donde el local actual (785),
con menos capital inmovilizado, pasa a ser **más barato que el `CA = 1219`** (≈ $195k vs. ≈ $217k a
`α = 0,95`).

*Lente servicio (no precia el quiebre; exige servicio al cliente).* Formulación alternativa: minimiza
solo `h·stock + K·pedidos` **sujeto a** `σ = 0,95` de cara al cliente. Como el cliente "ve"
`σ_cliente = fill + α·(1 − fill)`, el fill propio que JyQ necesita es `(σ − α)/(1 − α)`, que **cae
con `α`**. El `S_serv` es el nivel mínimo que lo cumple:

| `α` | fill propio req. | `S_serv` | costo h+K |
|---:|---:|---:|---:|
| 0,90 | 0,500 | 300 | ≈ $115.054 |
| 0,93 | 0,286 | 200 | ≈ $108.241 |
| 0,95 | 0,000 | 0 | ≈ $1.092 |
| 0,97 | 0,000 | 0 | ≈ $1.092 |
| 0,99 | 0,000 | 0 | ≈ $1.092 |

*Significado de las columnas:* **`p_eff`** = costo efectivo del quiebre; **`S*`** = nivel que minimiza
el costo total; **fill propio req.** = servicio que JyQ debe dar por sí solo; **`S_serv`** = nivel
mínimo que cumple `σ` sin tasar el quiebre; **costo h+K** = almacenamiento + pedidos de ese nivel.
Con **`α ≥ 0,95` la sustitución sola ya alcanza `σ`** → `S_serv = 0` (no hace falta stock dedicado de
JyQ). El umbral donde el **local actual ya cumple `σ`** sin cambiar nada está en **`α* ≈ 0,21`**
(su servicio de cara al cliente es `0,937 + α·0,063`).

**Conclusión del apartado.** La respuesta depende de **qué se cuenta**. Si se valora el margen de los
clientes que **no** sustituyen (lente costo), el Modelo A **sigue conviniendo** incluso con
sustitución muy alta, aunque el nivel óptimo se corre hacia ~850–1000 (el `CA = 1219` queda alto).
Si solo importa que el cliente se vaya con **alguna** empanada (lente servicio), por encima de
`α ≈ 0,95` **no hace falta stock dedicado de JyQ**. **Caveat de acoplamiento:** esa demanda sustituida
**no desaparece**, recae en otros sabores — con sustitución alta el problema se mueve al **nivel del
surtido (pooling)**, fuera del alcance de este estudio de un solo sabor.

## Etapa 10 — Documentación, conclusiones y recomendaciones

**Conclusión principal.** La simulación **valida** el modelo y muestra una **mejora concreta** en
la reposición de JyQ. La práctica actual es un ***order-up-to* de facto al objetivo ≈ 785**
(objetivo implícito, stock del lunes + pedido, mediana 785 sin atípicos), pero **inconsistente y
demasiado bajo** (va de 566 a 1279): no cubre la demanda del intervalo de protección (~866) → la
sucursal **sub-stockea** y pierde margen (fill 0,938, stock 0 en 7 días). El modelo reproduce esa
realidad: la **demanda agregada** simulada queda a **0,077 %** de la real (18.359 vs 18.345) y el
**fill simulado (0,938) coincide con el servicio real (~0,95)**; la reconciliación semanal cierra
en **24 de 34 semanas** (los desajustes son **recuentos de inventario**) y los pedidos siguen al
consumo (Σpedidos 19.050 ≈ Σventas 18.345). El aporte del **Modelo A canónico** (revisión
periódica / *order-up-to* con `CA = 1219`, nivel de servicio 99 %) es **formalizar el "a ojo" en
una regla principista** que **cubre la demanda y recupera las ventas perdidas**: cuesta
**$253.355** frente a **$973.864** de la operación actual — un **≈ 74 %** menos (diferencia
apareada **$720.509 ± $65.124**, **estadísticamente significativa**). La mejora es **venta perdida
recuperada** (de **$820.508** a **$37.817**); a cambio sube el almacenamiento (stock medio
**299 → 684** empanadas/día), pero ese costo extra es chico frente al margen rescatado, porque
`p ≫ h`. La curva de costo confirma que el óptimo está en **≈ 1150**, donde el `CA = 1219`
canónico acierta — el stock alto **no es desperdicio**, está justificado por costo.

**Recomendaciones.**

1. **Adoptar el Modelo A (Pedido Variable, Momento Fijo):** cada lunes pedir
   `máx(0, CA − stock)` con `CA ≈ 1219` (o el óptimo de costo ≈ 1150), en lugar del criterio "a
   ojo". Es directamente operable (la revisión semanal ya existe) y formaliza el objetivo ≈ 785
   de-facto, que se queda corto, en una regla principista que cubre la demanda.
2. **El beneficio es recuperar ventas perdidas:** el valor del modelo es **dejar de quebrar**
   (fill 0,938 → 0,997) recuperando margen. El stock medio sube (≈ 385 empanadas/día más), pero
   como el margen perdido es ~985 veces más caro que almacenar, el balance es **fuertemente
   favorable** (~74 % menos costo total).
3. **Recalibrar `CA` periódicamente** con la demanda y la demora observadas, y revisar `p/h`
   con datos contables reales (con `p/h ≈ 985` y servicio 99 %, `CA = 1219`; la curva de costo
   sitúa el óptimo en ≈ 1150).

**Limitaciones y trabajo futuro.**

- El ajuste de demanda tiene **censura leve** (2 días sin venta por falta de stock): se aceptó por
  ser marginal, pero con más quiebres convendría corregir la censura (p. ej. imputar la demanda
  los días de quiebre) antes de re-ajustar la f.d.p.
- El estudio asume **sin descarte** (el stock sobrante se traslada al día siguiente, respaldado
  por la reconciliación semanal). Si apareciera perecibilidad de producto, habría que incorporar
  fechas de vencimiento por lote.
- El **Modelo B `(s, Q)`** quedó fuera de alcance; podría evaluarse si el local adoptara
  monitoreo continuo del stock.
- La **curva de costo vs. nivel objetivo** se conserva como soporte de la elección de `CA`
  (avala que ≈ 1150 es el rango sensato).
- La **tasa de sustitución `α`** (Etapa 9.c) no se midió: se trató como eje de sensibilidad. El
  modelo trata la sustitución como un único parámetro y no captura el **acoplamiento** entre sabores
  (que el sustituto también pueda quebrar) ni la **erosión de demanda** por quiebres crónicos; con
  datos de venta por sabor podría calibrarse y, si hiciera falta, modelarse como sistema de dos
  sabores acoplado.

**Reproducibilidad.** Todo el estudio se reproduce con: `python3 preparar_datos_jyq.py`
(CSV crudos → CSV limpios), `python3 run.py experimento | sensibilidad | validacion` y
`python3 -m pytest`. El comando `sensibilidad` incluye los barridos de sustitución de la Etapa 9.c
(por costo y por restricción de servicio). Toda la aleatoriedad deriva de `SEMILLA_BASE = 12345`.
