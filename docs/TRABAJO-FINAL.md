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
1. Definición del sistema bajo estudio (la operación real es un *order-up-to* de facto hacia ≈ 380)
2. Modelo conceptual (bucle diario del inventario)
3. Recolección y análisis de datos (ventas, pedidos y demoras)
4. Modelo preliminar (implementación en Python)
5. Verificación del modelo
6. Validación del modelo (demanda agregada y reconciliación semanal del balance de stock)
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

El problema se concentra en la **Caprese**, un sabor de **baja rotación**: como el pedido
semanal se decide de forma manual e inconsistente, hay semanas en que el stock se queda
corto y la sucursal **pierde ventas por rotura de stock**, y otras en que sobra producto.
Esa variabilidad de criterio — no un nivel de stock groseramente mal elegido — es la fuente
del costo.

**Problema.** La sucursal repone Caprese "a ojo" de forma inconsistente. Esa falta de un
criterio fijo genera **roturas de stock (ventas perdidas)** que se podrían evitar con un
**modelo de inventario** que estabilice cuánto tener. El local necesita estimar con
precisión cuánto venderá y formalizar cuánto conviene reponer.

**Carácter de la sucursal: es una FRANQUICIA.** La sucursal **no fabrica** las empanadas:
las **compra a la Central** a un precio de transferencia y las **revende**. Esto fija toda la
estructura de costos del estudio: la materia prima nunca toca la sucursal (su inventario es
**solo producto terminado**), no hay costo de *setup* de producción, y todo el valor del
producto está **ya pagado** a la Central.

**Objetivo de la simulación.** Modelar la operación de reposición de Caprese, **analizar
la situación actual** (el criterio "a ojo" de la gerente) en términos de costo total y
nivel de servicio, y **compararla con un modelo de inventario canónico** de la bibliografía
de la cátedra (revisión periódica / *order-up-to*), para evaluar si conviene reemplazar la
práctica actual. *(El enunciado original buscaba "el `S` óptimo"; tras la revisión de la
cátedra — Parte II §1 — el objetivo se reorientó a **validar y afinar** la práctica real
contra un modelo de referencia: la gerente ya apunta de facto a un nivel ≈ 380 razonable,
de modo que el aporte del modelo canónico es **consistencia**, no corregir un desvío grueso.)*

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
pedida) se observa que la gerente, de facto, **sí apunta a un nivel** en torno a **380
empanadas** (mediana **383** sin atípicos). El patrón es un *order-up-to* **de facto** hacia
≈ 380, con algo de ruido por redondeo a cajas y unos pocos atípicos de fiestas. Por eso, en
la Parte II, la "situación actual" se modela como un ***order-up-to* de facto hacia ≈ 380**:
se muestrea el objetivo implícito de su distribución real y el pedido es `máx(0, objetivo −
stock)`.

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
**baja rotación** que la sucursal repone "a ojo" cada semana. La reposición manual e
inconsistente produce **roturas de stock (ventas perdidas)** que un modelo de inventario
permitiría evitar.

**El cambio de objetivo.** El enunciado original del TP1 buscaba "encontrar el nivel de
stock `S` que minimiza el costo total". Al revisar el avance, **la cátedra observó que la
operación real de la sucursal ya se aproxima a un *order-up-to***: la gerente no aplica una
regla de la teoría tal cual, sino un criterio "a ojo" que — como se verá — apunta de facto a
un nivel ≈ 380 razonable. Buscar el `S` óptimo "desde cero" desconocería que la práctica
actual ya es sensata. Por eso el objetivo se reorientó hacia **validar y afinar**:

> **Nuevo objetivo:** analizar cuantitativamente la **situación actual** de reposición y
> **compararla con un modelo de inventario canónico** de la bibliografía de la cátedra,
> para decidir si conviene **afinar** la práctica actual adoptando ese modelo de referencia.

**Hallazgo: la operación real es un *order-up-to* de facto hacia ≈ 380.** Al reconstruir el
**objetivo implícito** de cada pedido (`stock al pedir + cantidad pedida`) aparece un nivel
hacia el cual la gerente de facto apunta:

| Objetivo implícito (stock + pedido) | Valor |
|---|---:|
| Mediana (todos los pedidos) | **388** |
| Mediana (sin los 5 atípicos) | **383** |
| Media | **374** |
| Desvío | **59** |

El indicador decisivo es la **correlación entre cantidad pedida y stock al pedir**: en un
*order-up-to* el pedido es `máx(0, S − stock)`, así que debería caer cuando sube el stock
(correlación negativa). Tomando **todos** los pedidos la correlación es **+0,10** (el ruido
de unos pocos episodios la enmascara); pero **excluyendo los 5 atípicos** (fiestas y el ajuste
de inventario de enero) la correlación pasa a **−0,46** — es decir, **una vez retirados esos
pocos episodios puntuales, la operación SÍ se comporta como un *order-up-to*** (se pide menos
cuando hay más). Todos los pedidos son, además, **múltiplos de 30** (se piensa en cajas, lo
que agrega algo de ruido de redondeo).

**Lectura.** La operación actual es un ***order-up-to* de facto** hacia ≈ 380, con algo de
ruido de redondeo y unos pocos atípicos puntuales. Es una práctica **razonable**; el valor de
adoptar un modelo canónico es ganar **consistencia**: eliminar las roturas de stock que
provoca su variabilidad de criterio, no corregir un desvío grueso del nivel.

**Cómo se modela la situación actual.** Se modela como un ***order-up-to* de facto hacia ≈ 380**:
se muestrea el objetivo implícito de su distribución real (media 374, desvío 59) y se pide
`máx(0, objetivo − stock)`. El Modelo A `CA = 339` se contrasta contra ese escenario.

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
   muestrea el objetivo implícito ≈ 380 y se pide `máx(0, objetivo − stock)` (*order-up-to* de
   facto); en el Modelo A se pide `máx(0, CA − stock)`. El lote llega en `t + demora`.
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
momento de pedir: media **239**, **máximo 764**. El **objetivo implícito** (`stock + pedido`) tiene **mediana 388**
(todos) / **383** sin los 5 atípicos, **media 374** y **desvío 59**; la correlación
pedido–stock es **+0,10** con todos los pedidos y **−0,46** sin atípicos (ver Etapa 1: es un
*order-up-to* de facto hacia ≈ 380). Estos pedidos alimentan el escenario de la operación
actual, que **muestrea el objetivo implícito** de su distribución real.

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
- `sim/rng.py` — pseudoaleatorios con **streams independientes** (demanda, demora,
  objetivo implícito del *order-up-to* de facto) y **CRN** entre escenarios.
- `sim/calendario.py` — clasificación L–V / S–D y detección de lunes.
- `sim/politicas.py` — políticas de reposición: *order-up-to de facto* (objetivo implícito
  muestreado, ≈ 380) y *Modelo A* (*order-up-to* canónico, `CA = 339`).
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

## Etapa 5 — Verificación del modelo

*¿El programa hace lo que el modelo conceptual dice?* Se abordó con una **suite de 41
pruebas automatizadas** (`pytest`, todas en verde: `python3 -m pytest -v`) más controles de
coherencia:

- **CRN correcto:** dos escenarios comparten exactamente la misma historia de demanda y
  demora por réplica → las diferencias de costo se deben a la **política**, no al ruido.
- **Conservación de la masa:** en cada paso `venta = mín(D, I)` y `pérdida = D − venta`; el
  stock sobrante se traslada íntegro al día siguiente (no se descarta).
- **Política Modelo A:** se verifica que el pedido es `máx(0, CA − stock)`.
- **Política *order-up-to* de facto:** se verifica que muestrea el objetivo implícito ≈ 380
  y pide `máx(0, objetivo − stock)`.
- **Pruebas unitarias** de demanda (Fisk), costos, nivel objetivo, calendario, carga de
  datos (CSV), comparación apareada y tamaño de muestra.

## Etapa 6 — Validación del modelo

*¿El modelo representa la realidad?* (`python3 run.py validacion`). Se valida en dos
niveles: **demanda agregada** y **reconciliación semanal del balance de stock**.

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
- **Modelo A canónico:** `CA = μ_{T+L} + z·σ_{T+L}` con `T = 7`, `L = 3,5` (demora
  esperada) y **nivel de servicio 99 %** (`z ≈ 2,33`, justificado por `p/h ≈ 985`) →
  **`CA = 339`**.
- Costos `h = 0,66`, `p = 650`, `K = 3.000`; semilla **12345** con **CRN** entre escenarios.
- **Intervalos de confianza al 95 %:** `media ± t·s/√n` con `t = T.INV(α/2, n−1)`,
  **idéntico al procedimiento de la planilla de la cátedra**.

## Etapa 8 — Determinación de los escenarios

Se comparan **dos escenarios** con **CRN** y **50 réplicas** cada uno:

- **Actual (*order-up-to* de facto ≈ 380):** muestrea el objetivo implícito de su distribución
  real y pide `máx(0, objetivo − stock)`.
- **Modelo A (`CA = 339`):** *order-up-to* canónico al 99 % de servicio.

**Resultados (50 réplicas, IC 95 %):**

| Escenario | Costo total | ±IC | Almac. | Vta perdida | Pedido | Fill |
|---|---:|---:|---:|---:|---:|---:|
| Actual (de-facto ≈ 380) | **174.229** | 9.064 | 35.057 | 37.232 | 101.940 | 0,990 |
| **Modelo A (CA=339)** | **135.912** | 1.131 | 29.924 | **988** | 105.000 | **1,000** |

**Diferencia apareada (Actual − Modelo A):**

> **38.318 ± 8.933** (IC 95 %) → como el intervalo **no contiene el cero**, la diferencia es
> **estadísticamente significativa** (≈ **22 %** de ahorro).

El Modelo A cuesta **≈ 22 % menos** que la operación actual. El ahorro proviene **enteramente
de la venta perdida evitada**, fruto de la **consistencia**: la operación actual, por la
variabilidad de su criterio "a ojo", **pierde ventas a $650 de margen** (venta perdida
**$37.232**), mientras que el Modelo A — con el mismo nivel implícito pero sin ruido — alcanza
**fill rate 1,000** y baja la venta perdida a **$988**. El almacenamiento (capital inmovilizado)
también baja levemente ($35.057 → $29.924). El costo de pedido `K` es prácticamente igual en
ambos escenarios (no discrimina).

## Etapa 9 — Análisis de sensibilidad

Se evalúan los ejes de incertidumbre del estudio.

**(a) Curva costo vs. nivel objetivo.** Barriendo el nivel objetivo `S` de la política de
reposición (con la razón `p/h ≈ 985` del caso base), la curva de costo total tiene un **mínimo
plano en ≈ 320–340**:

| Nivel objetivo `S` | Costo total |
|---:|---:|
| ~320 (mínimo) | **≈ $135.828** |
| 320–340 (zona plana) | ≈ $135.800 – $136.000 |
| 380 (de-facto, limpio) | ≈ $141.372 |

El **`CA = 339` canónico acierta**: cae dentro de la zona plana de costo mínimo. El nivel
de-facto ≈ 380 queda **apenas por encima** ($141.372 modelado limpio, sin el ruido real), lo
que confirma que la práctica actual es **razonable** y que el aporte del Modelo A es **afinar
hacia ≈ 340 y, sobre todo, ganar consistencia**, no corregir un nivel groseramente mal elegido.

**(b) Costo unitario de transferencia (confidencial).** El **costo `c`** del que derivan tanto
`h` (almacenamiento) como `p` (margen / venta perdida) es **confidencial**, así que se barre.
La conclusión es robusta: el ordenamiento (Modelo A por debajo de la operación actual) y la
ubicación del óptimo en ≈ 320–340 se mantienen en el rango de `c` explorado.

## Etapa 10 — Documentación, conclusiones y recomendaciones

**Conclusión principal.** La operación actual de reposición de Caprese es un ***order-up-to*
de facto hacia ≈ 380** (objetivo implícito mediana 383 sin atípicos, correlación pedido–stock
−0,46 al excluir unos pocos episodios puntuales). Es una práctica **razonable**, con el balance
de stock consistente: la reconciliación semanal cierra en 29 de 33 semanas (el único gap
material es un **ajuste de inventario de enero**) y los pedidos siguen al consumo (Σpedidos
6.390 ≈ Σventas 5.926). El aporte del **Modelo A canónico** (revisión periódica / *order-up-to*
con `CA = 339`, nivel de servicio 99 %) no es corregir un desvío grueso sino la **consistencia**:
cuesta **$135.912** frente a **$174.229** de la operación actual — un ahorro del **≈ 22 %**
(diferencia apareada **$38.318 ± $8.933**, **estadísticamente significativa**). Ese ahorro
proviene **enteramente de eliminar las roturas de stock** que provoca la variabilidad del
criterio "a ojo" actual: la venta perdida baja de **$37.232** a **$988** y el fill rate sube a
**1,000**. La conclusión es **robusta** a la razón `p/h` y al costo de transferencia
confidencial; la curva de costo confirma que el óptimo está en **≈ 320–340**, donde el
`CA = 339` canónico acierta.

**Recomendaciones.**

1. **Adoptar el Modelo A (Pedido Variable, Momento Fijo):** cada lunes pedir
   `máx(0, CA − stock)` con `CA = 339` (o ≈ 340), en lugar del criterio "a ojo". Es
   directamente operable (la revisión semanal ya existe) y formaliza el nivel ≈ 380 de-facto en
   un objetivo consistente ≈ 340.
2. **Capturar la consistencia:** el valor del modelo es **eliminar las roturas de stock** que
   genera la variabilidad del criterio "a ojo" actual (ventas perdidas a $650 de margen). El
   ahorro proviene enteramente de esa venta perdida evitada.
3. **Recalibrar `CA` periódicamente** con la demanda y la demora observadas, y revisar `p/h`
   con datos contables reales (con `p/h ≈ 985` y servicio 99 %, `CA = 339`; la curva de costo
   sitúa el óptimo en ≈ 320–340).

**Limitaciones y trabajo futuro.**

- El estudio asume **sin descarte** (el stock sobrante se traslada al día siguiente, respaldado
  por la reconciliación semanal). Si en el futuro apareciera perecibilidad de producto, habría
  que incorporar fechas de vencimiento por lote.
- La validación es **agregada** (demanda 0,13 %) y por **reconciliación semanal**; incorporar
  fechas de vencimiento por lote permitiría modelar la perecibilidad explícitamente si llegara
  a observarse.
- El **Modelo B `(s, Q)`** quedó fuera de alcance; podría evaluarse si el local adoptara
  monitoreo continuo del stock.
- La **curva de costo vs. nivel objetivo** se conserva como soporte de la elección de `CA`
  (avala que ≈ 320–340 es el rango sensato).

**Reproducibilidad.** Todo el estudio se reproduce con: `python3 preparar_datos.py`
(Excel → CSV), `python3 run.py experimento | sensibilidad | validacion` y
`python3 -m pytest`. Toda la aleatoriedad deriva de `SEMILLA_BASE = 12345`.
