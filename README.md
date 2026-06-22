# Inventario de empanadas de Caprese — TP2 Simulación

Trabajo Práctico Integrador N°2 de **Simulación** — UTN FRRe, 2026.
Cátedra Vecchi / Aquino. Grupo *Farming Simulator 2008*. Continúa el caso del TP1.

Este proyecto usa una **simulación por computadora** para estudiar cómo conviene pedir
stock en una sucursal de franquicia. La forma actual de pedir **da 100% de servicio**
(nunca deja a un cliente sin empanada), apuntando a un nivel alto (~383). La pregunta del
estudio es cuánto **cuesta** ese servicio pleno: modelamos la práctica actual **fiel a la
realidad** y la comparamos con la **misma política afinada al nivel de costo mínimo**. La
respuesta es un **trade-off servicio↔costo**, no un veredicto único.

---

## 1. El problema, en criollo

Una sucursal de **"Central de Pizzas y Empanadas"** (Resistencia) vende, entre otras
cosas, **empanadas de Caprese**. Es un sabor de **baja rotación**: se vende poquito.

Ojo con un detalle clave: la sucursal **no fabrica** la empanada. Es una **franquicia**
que le **compra la empanada terminada al proveedor central** a un **precio de
transferencia de $800** (la vende al público a **$1450**). O sea: cada empanada vendida
deja un **margen de $650**, y cada vez que un cliente quiere una y no hay, ese margen
**se pierde**.

El local repone stock **una vez por semana, los lunes**, apuntando "a ojo" a un nivel alto
de alrededor de **383 empanadas**, y **pide por cajas** (en los datos los pedidos son
múltiplos de 30). Lo notable de Caprese es que, con ese nivel, **nunca quiebra stock**: el
stock diario nunca baja de **29 empanadas** (mínimo histórico), así que **siempre hay para
vender** y el servicio es del **100%**. La contracara es que ese colchón cómodo deja mucho
**capital inmovilizado**: stock comprado que rota lento y espera en el freezer.

> **Importante:** revisando la reconciliación semanal de los datos, el stock cierra bien en
> **29 de 33 semanas**. El único "agujero" global se concentra en un **ajuste de inventario
> de enero**, no en faltantes de producto.

Queremos dos cosas:

1. **Modelar fiel la práctica actual** y medir su costo y su servicio.
2. **Compararla con la misma política afinada** (el nivel de costo mínimo) y ver cuánto
   capital se libera y a costa de qué.

### Por qué elegimos Caprese (justificación metodológica)

Caprese no se eligió al azar, ni por ser el sabor más vendido: se eligió **porque nunca
quiebra stock**. Y eso es clave para que el estudio sea válido.

Lo que el local registra son **ventas**, no **demanda**. Y se cumple siempre que
**ventas = mín(demanda, stock)**: solo se vende lo que la gente pide *y* lo que hay en
góndola. Las dos cantidades **coinciden únicamente cuando nunca falta stock**. Si en algún
momento el stock llega a cero, las ventas registradas quedan **censuradas** (venta <
demanda): se perdieron clientes que querían comprar y no aparecen en ningún lado, así que
el dato **subestima** la demanda real y no sirve para ajustar las distribuciones.

Caprese **nunca llega a cero** (stock diario mínimo 29), entonces para este sabor
**ventas = demanda real**: el dato está **completo, no censurado**. Por eso podemos ajustar
con confianza las distribuciones de demanda del TP1 y simular de forma honesta. Los sabores
de **alta rotación que sí quiebran** registran venta < demanda (dato censurado) y por eso
**quedan fuera** de este estudio.

---

## 2. Qué hace la simulación (sin tecnicismos)

El programa **imita la realidad día por día** durante **245 días** (la ventana de datos que
tenemos, del 15/08/2025 al 17/04/2026). Cada día:

- **inventa la demanda** de ese día tirando un dato al azar, usando las distribuciones de
  venta reales que medimos en el TP1;
- **inventa la demora** del proveedor (3 o 4 días en entregar), también al azar;
- **vende** lo que puede (si no hay stock, esa venta se pierde: el cliente se va);
- los lunes **hace el pedido** de reposición (por cajas, múltiplos de 30);
- anota los **costos** del día y cuánto **stock** quedó en inventario.

Como hay azar de por medio, una sola corrida no alcanza. Por eso el programa **repite la
simulación 50 veces** (cada repetición es una **réplica**) y promedia. Con esas réplicas
calculamos un **intervalo de confianza** (un "más/menos" que dice entre qué dos valores
está, con 95% de seguridad, el costo verdadero). Si dos resultados no se pisan, la
diferencia es **real** y no casualidad.

> **Todo es reproducible.** El azar arranca siempre de la misma semilla
> (`SEMILLA_BASE = 12345`); cualquiera que corra el programa obtiene **exactamente los
> mismos números**. Y los números pseudoaleatorios pasan las cuatro pruebas de la
> bibliografía (medias, varianza, Chi-cuadrada y corridas) — ver `python3 run.py pruebas`.

---

## 3. Los dos escenarios que comparamos (¡son el mismo modelo!)

La operación real ya se comporta como una política **order-up-to** ("revisar cada semana y
reponer hasta un nivel objetivo"). Por eso **la situación actual y el "Modelo A" no son dos
modelos distintos: son la misma política, con distinto nivel objetivo**.

### Situación actual (fiel a la realidad)

La sucursal apunta de hecho a un nivel de **~383 empanadas** (el objetivo de-facto: stock
que quedó + lo que pidió). La modelamos tal cual: cada lunes repone hasta **383** (pidiendo
por cajas de 30), mirando el stock que quedó. Con ese nivel Caprese **nunca quiebra**: 100%
de servicio, **0 ventas perdidas**, igual que en la realidad. **No pretende ser óptima** —
es lo que el local hace.

### Modelo A (la misma política, afinada al costo mínimo)

Es **el mismo order-up-to**, pero con el nivel objetivo elegido para **minimizar el costo**
en lugar de "a ojo". La diferencia **no es la mecánica** (ambas reponen hasta un nivel),
es **de dónde sale el nivel**:

> *Ejemplo:* si el objetivo es 270 y hoy quedan 90, se piden 180 (6 cajas). Si quedan 260,
> se piden 30 (1 caja). Siempre se llega al mismo nivel, redondeando por cajas.

El nivel objetivo (lo llamamos **CA**) **no se elige a dedo**. Primero se calcula con una
**fórmula estándar de nivel de servicio** (ratio crítico): con nuestros costos da **CA ≈
309**. Después la **simulación lo refina a CA = 270** (la fórmula sobre-estima porque ignora
la venta perdida, la asimetría de la demanda y el redondeo por cajas). Que la fórmula y la
simulación coincidan en dirección es una **doble validación**.

---

## 4. Los costos (anclados al precio de venta real)

Los costos **no son de juguete**: salen del negocio real de la franquicia, anclados al
**precio de venta de $1450**:

- **Costo unitario (transferencia central): $800.** Lo que la sucursal le paga al central
  por cada empanada terminada (~55% del precio de venta).
- **Venta perdida: $650.** Es el **margen** que se pierde cuando un cliente quiere una
  empanada y no hay ($1450 − $800).
- **Almacenamiento: $6,60 por empanada y por día.** Acá está la clave del estudio (ver
  abajo).
- **Pedido: $3000** por reposición. Es **casi igual en los dos escenarios** (una vez por
  semana en ambos), así que **no discrimina** entre políticas.

### El costo de almacenamiento como "precio sombra"

El **piso contable** de tener una empanada guardada un día es apenas **$0,66** (el costo
financiero del capital, `i·c/365` con `i ≈ 30%`/año). Pero el verdadero costo de mantener
Caprese de más no es ese: el freezer **no es restricción** (Caprese es ~7% de su ocupación
y casi nunca está lleno), así que el problema no es el espacio sino el **capital**. La plata
metida en Caprese de baja rotación **podría estar comprando un sabor que se vende mucho
más rápido**. Ese **costo de oportunidad de surtido** lo incorporamos subiendo el
almacenamiento a **h = $6,60/día** (una tasa implícita de ~300%/año). Es el valor
**operativo adoptado**; la sensibilidad (anclada al capital puro) lo justifica.

Con `h = 6,60`, la razón `p/h ≈ 98`: la venta perdida sigue siendo más cara que el
almacenamiento, pero **el nivel de servicio óptimo ya no es un 99% fijo** — pasa a ser
**endógeno** (lo fija el ratio crítico), y con este `h` baja lo suficiente como para que
convenga operar más magro que el ~383 actual.

**Decisiones que ponemos a prueba con sensibilidad:** el **costo unitario `c` ($800)**, que
define el margen; y el **valor de `h`** como precio sombra (de capital puro 0,66 hasta el
operativo 6,6). Con capital puro **no** conviene afinar; recién valuando el costo de
oportunidad de surtido el Modelo A magro gana — hay un **break-even**.

---

## 5. Resultados principales

Salida de `python3 run.py comparacion` (semilla 12345, 50 réplicas, h = 6,6):

| Escenario | Costo total | Venta perdida | Fill rate | Stock/día |
|---|---:|---:|---:|---:|
| Actual (order-up-to ~383)        | $496.264 | $0 | 1,000 | 242 |
| **Modelo A (CA=270)**            | **$350.517** | **$31.460** | **0,992** | **133** |

**Conclusiones (es un trade-off servicio↔costo):**

- La situación actual cuesta **$496.264** con **$0 de venta perdida** y **100% de servicio**:
  Caprese nunca quiebra. **Si la prioridad es no quebrar nunca**, el ~383 es **near-óptimo**:
  el nivel que garantiza 0 quiebres ronda ese valor, así que casi no hay margen para bajar
  sin resignar servicio.
- El **Modelo A (CA=270)** cuesta **$350.517**, recortando el capital inmovilizado casi a la
  mitad (stock medio de **242 a 133 empanadas/día**). **Pero el ahorro no es gratis:**
  resigna **≈1% de servicio** (fill 1,000 → 0,992; ~$31.460 de venta perdida/año).
- Comparando réplica por réplica (números aleatorios comunes), el Modelo A cuesta
  **$145.747 ± $7.646** menos que la práctica actual: un **~29% de ahorro**,
  estadísticamente significativo. **Ese 29% es el precio del servicio pleno**, no un
  desperdicio que se corrige.
- La **curva de costo vs. nivel objetivo** tiene su mínimo en **270** (plateau estadístico
  250–290); el ~383 de-facto queda **~42% por encima** del óptimo.

> **El mensaje central:** la práctica actual **no está rota** — da 100% de servicio. El
> Modelo A no "arregla" un error: muestra que, **si se acepta resignar ~1% de servicio y se
> valúa el capital a su costo de oportunidad de surtido**, se puede operar mucho más magro
> (CA=270) y liberar ~29% de costo. **Es una decisión estratégica de la gerencia**, no un
> error a corregir.

**¿Le creemos al modelo?** Lo validamos contra la realidad (`python3 run.py validacion`).
Primero, **Caprese nunca quebró stock** (mínimo diario 29), lo que confirma que las
**ventas registradas = demanda real** (dato no censurado) y habilita el ajuste. La
**demanda agregada** simulada cae a **0,13%** de la real (excelente ajuste). Y la
**reconciliación semanal** muestra que el stock cierra bien en **29 de 33 semanas**; el
desajuste de enero es un **ajuste de inventario**, no un problema del modelo.

---

## 6. Cómo correrlo

No hay `pip` en el entorno; las dependencias se instalan por **apt**:

```bash
apt-get install -y python3-pytest python3-matplotlib
```

Luego:

```bash
python3 preparar_datos.py     # convierte los Excel reales a CSV en data/
python3 run.py comparacion    # actual vs Modelo A (la tabla de arriba)
python3 run.py pruebas        # pruebas de los números pseudoaleatorios (4 del libro)
python3 run.py reporte        # genera results/reporte.html (resumen visual)
python3 run.py validacion     # compara la simulación contra la realidad
python3 run.py sensibilidad   # prueba distintos supuestos (costo unitario c, p/h, precio sombra de h)
python3 -m pytest             # corre los tests
```

(También existe `python3 run.py experimento`, que barre distintos niveles objetivo y
grafica el costo de cada uno → `results/costo_vs_S.png`.)

---

## 7. Qué significa cada métrica

- **Costo total:** la plata total que cuesta la operación (suma de los de abajo).
- **Almacenamiento:** lo que cuesta tener empanadas guardadas ($6,60 por empanada y día;
  es **capital + costo de oportunidad de surtido**: cuanto más stock inmóvil de un sabor
  lento, más caro).
- **Venta perdida:** el **margen** ($650) que se pierde cuando un cliente quiere una
  empanada y no hay.
- **Fill rate:** el **% de la demanda que se logró satisfacer** (100% = nunca faltó nada).
- **Stock/día:** el promedio de empanadas en inventario por día. Menos stock promedio =
  **menos capital inmovilizado** en un sabor que rota lento.
- **Sobrante:** cuántas empanadas **quedan en inventario justo antes de reponer**
  (promedio y máximo). Sobrante alto = se está pidiendo de más.

---

## 8. Cómo cambiar parámetros

Todo se configura en **`config.py`**, ordenado por secciones y comentado: el **precio de
venta** (`PRECIO_VENTA = 1450`) y el **costo unitario** de transferencia (`COSTO_UNITARIO =
800`), de los que se deriva la venta perdida ($650); el almacenamiento operativo
(`H_ALMACEN = 6.6`) y el piso de capital (`H_CAPITAL = 0.66`); el **nivel del Modelo A**
(`CA_MODELO_A = 270`), el **tamaño de caja** (`LOTE_PEDIDO = 30`), el costo de pedido, el
horizonte, las distribuciones de demanda y demora, y la **semilla**.

Cambiás un número, volvés a correr, y el resultado se reproduce solito.

---

## 9. Reproducibilidad

**Todo el azar deriva de `SEMILLA_BASE = 12345`** (en `config.py`). Cada réplica usa una
semilla derivada de esa base, con streams separados para demanda y demora. Eso garantiza dos
cosas: (1) los resultados son **idénticos** en cada corrida, y (2) al comparar la situación
actual con el Modelo A, **ambos viven la misma historia** de demanda y demoras, así que las
diferencias de costo se deben a la **política de pedido** y no a la suerte (esto se llama
**Números Aleatorios Comunes**, CRN). El generador es el **Mersenne Twister (MT19937)** de
Python (período 2¹⁹⁹³⁷−1), y sus números pasan las cuatro pruebas del libro (`run.py pruebas`).

---

## Estructura del proyecto

```
config.py            todos los parámetros (costos, nivel objetivo, lote, semilla)
run.py               comandos: comparacion | pruebas | reporte | validacion | sensibilidad | experimento
preparar_datos.py    convierte los Excel reales a CSV (solo stdlib)
sim/                 el motor de simulación (modelo diario, costos, políticas, escenarios, pruebas de RNG…)
tests/               tests automáticos (pytest)
data/                datos reales del local (Excel + CSV)
results/             salidas: tablas, reporte HTML y gráficos
docs/                producción del grupo (entregables, borradores, diagramas)
bibliografia/        material de referencia (libros, consigna, extractos)
```
