# Inventario de empanadas de Jamón y Queso — TP2 Simulación

Trabajo Práctico Integrador N°2 de **Simulación** — UTN FRRe, 2026.
Cátedra Vecchi / Aquino. Grupo *Farming Simulator 2008*. Continúa el caso del TP1.

Este proyecto usa una **simulación por computadora** para estudiar cómo conviene pedir
stock en una sucursal de franquicia. La forma actual de pedir **se queda corta**: el
local apunta "a ojo" a un nivel inconsistente (~785 empanadas) que **no alcanza a cubrir
la demanda**, así que **pierde ventas por faltante de stock** (y a veces se pasa). El
objetivo es **validar** que el modelo reproduce la realidad y mostrar que una política
**principista y reproducible** (Modelo A, CA=1219) **recupera ese margen perdido**:
cuesta **~74% menos** en total dando casi 100% de servicio.

---

## 1. El problema, en criollo

Una sucursal de **"Central de Pizzas y Empanadas"** (Resistencia) vende, entre otras
cosas, **empanadas de Jamón y Queso (JyQ)**. Es un sabor de **alta rotación**: se vende
bastante (≈ **82 empanadas por día** en promedio).

Ojo con un detalle clave: la sucursal **no fabrica** la empanada. Es una **franquicia**
que le **compra la empanada terminada al proveedor central** a un **precio de
transferencia de $800** (la vende al público a **$1450**). O sea: cada empanada vendida
deja un **margen de $650**, y cada vez que un cliente quiere una y no hay, ese margen
**se pierde**.

El local repone stock **todos los lunes, sin excepción**, pero **a ojo**: la **cantidad**
que pide es muy variable, así que el nivel al que apunta es **inconsistente** (entre 566 y
1279 empanadas, mediana ~**785**). El problema es que ~785 **no alcanza**: la demanda en
el tiempo que tarda en llegar la reposición (~10,5 días ≈ 866 empanadas) **supera** ese
objetivo. Resultado: JyQ **sí quiebra stock** (se queda en cero 7 días en la ventana) y a
veces, al revés, se **sobreabastece** (semanas en que se piden de más y queda capital
dormido).

> **Reconciliación semanal:** el stock cierra bien en **24 de 34 semanas**. Los desajustes
> coinciden con **recuentos físicos de inventario** (que descartamos como dato sucio), no
> con el modelo.

Queremos dos cosas:

1. **Validar** que la simulación reproduce la realidad (el consumo total y el nivel de
   servicio del local).
2. **Mejorar** la práctica con una regla **principista y reproducible** (CA=1219) y medir
   cuánto se ahorra recuperando las ventas perdidas.

### Por qué elegimos Jamón y Queso (justificación metodológica)

JyQ se eligió **precisamente porque sí quiebra stock**: es un sabor donde el modelo de
inventario **tiene filo**, porque hay **ventas perdidas reales que se pueden recuperar**.
(El otro sabor que estudiamos, Caprese, nunca quiebra → no hay nada que mejorar; vive en
la rama `main`.)

Un detalle honesto: cuando un sabor quiebra, lo que el local registra son **ventas**, no
**demanda** (`ventas = mín(demanda, stock)`), así que los días sin stock el dato queda
**censurado** (se perdieron clientes que no figuran). En JyQ la censura es **leve**: de
247 días, solo **2** quedaron del todo sin venta por falta de stock. El ajuste de demanda
se hizo sobre los datos de lunes-a-viernes y fin de semana, que **ya vienen limpios**, así
que lo **aceptamos con esa salvedad**. Reproduce muy bien las medias reales (77,5 vs 76,8
en semana; 95,0 vs 93,1 el finde).

---

## 2. Qué hace la simulación (sin tecnicismos)

El programa **imita la realidad día por día** durante **245 días** (que es la ventana de
datos que tenemos, del 15/08/2025 al 17/04/2026). Cada día:

- **inventa la demanda** de ese día (cuántas empanadas pide la gente) tirando un dato al
  azar, pero usando las distribuciones de venta reales que medimos en el TP1;
- **inventa la demora** del proveedor (3 o 4 días en entregar), también al azar;
- **vende** lo que puede (si no hay stock, esa venta se **pierde**: el cliente se va);
- los lunes **hace el pedido** de reposición;
- anota los **costos** del día y cuánto **stock** quedó en inventario.

Como hay azar de por medio, una sola corrida no alcanza: el resultado podría ser suerte.
Por eso el programa **repite la simulación muchas veces** (llamamos a cada repetición una
**réplica**, por defecto 50) y promedia. Con esas réplicas calculamos un **intervalo de
confianza** (un "más/menos" que dice entre qué dos valores está, con 95% de seguridad, el
costo verdadero). Si dos resultados no se pisan, la diferencia es **real** y no casualidad.

> **Todo es reproducible.** El azar arranca siempre de la misma semilla
> (`SEMILLA_BASE = 12345`), así que cualquiera que corra el programa obtiene
> **exactamente los mismos números**.

---

## 3. Los dos modelos que comparamos

### Situación actual

Mirando los datos, la sucursal **apunta de hecho a un nivel de stock de ~785 empanadas**
(el objetivo de-facto). Importante cómo se mide: es el **stock del lunes (día del pedido)
más lo que pide** — el nivel al que busca llegar. Con ese objetivo, JyQ **sí quiebra** a
veces (no llega a cubrir la demanda) y a veces se pasa: es un order-up-to **inconsistente,
"a ojo"**.

Por eso la modelamos como un **order-up-to al objetivo de-facto (~785)**: cada lunes se
repone hasta ~785 mirando el stock que quedó. Ese modelo **reproduce el servicio real**
(fill ~0,94, parecido al ~0,95 medido) y **sí genera ventas perdidas**, porque **en la
realidad también las hubo**.

### Modelo A — la forma principista y reproducible ("Pedido Variable, Momento Fijo")

Es la misma política **order-up-to** ("reponer hasta un nivel"), pero con el objetivo
calculado por una **regla estándar** en lugar de "a ojo". Cada lunes se pide **lo justo
para llegar al nivel objetivo**, mirando el stock que quedó. La diferencia con la práctica
actual **no es la mecánica** (ambas son order-up-to), es **de dónde sale el nivel**: en vez
del ~785 inconsistente, el Modelo A usa un objetivo **derivado de una fórmula de nivel de
servicio**, **más alto y consistente**, que cubre la demanda y casi no deja quebrar.

> *Ejemplo:* si el objetivo es 1219 y hoy quedan 300, se piden 919. Si quedan 800, se
> piden 419. Siempre se llega al mismo nivel, ni más ni menos.

Ese nivel objetivo lo llamamos **CA** y **no se elige a dedo**: se calcula con una fórmula
estándar de **nivel de servicio**. Como acá la **venta perdida es muy cara** (perder una
venta cuesta el margen, $650, mientras tener stock de más cuesta centavos por día → la
razón `p/h` ≈ **985**), conviene un nivel de servicio alto, del **99%**. Con nuestros
datos, esa fórmula da **CA = 1219** — muy por encima del ~785 de-facto, que es justamente
lo que le faltaba al local para no quebrar.

---

## 4. Los costos (anclados al precio de venta real)

Los costos **no son de juguete**: salen del negocio real de la franquicia, anclados al
**precio de venta de $1450**:

- **Costo unitario (transferencia central): $800.** Lo que la sucursal le paga al central
  por cada empanada terminada (~55% del precio de venta).
- **Venta perdida: $650.** Es el **margen** que se pierde cuando un cliente quiere una
  empanada y no hay ($1450 − $800). Es la **penalización unitaria dominante** (muchísimo
  más cara que el almacenamiento), y por eso es la que justifica apuntar a un servicio
  alto. En JyQ **sí se materializa**: el local pierde plata por quebrar.
- **Almacenamiento: $0,66 por empanada y por día.** Es el **costo de capital inmovilizado**
  de tener una empanada comprada y guardada un día (no es espacio físico: es la plata que
  la sucursal ya pagó al central y que queda dormida en stock).
- **Pedido: $3000** por cada reposición. En la práctica es **casi igual en los dos
  escenarios** (se pide una vez por semana en ambos), así que **no discrimina** entre
  políticas.

Como la venta perdida ($650) es **muchísimo más cara** que tener stock de más ($0,66/día),
la razón `p/h` ≈ **985**. Esto tiene una consecuencia importante: **conviene stockear
alto**. El barrido de niveles confirma que el **óptimo de costo (~1150)** casi coincide con
el CA de 99% (1219); el stock alto del Modelo A **no es desperdicio**, está **justificado
por costo** (perder margen es mucho peor que pagar almacenamiento).

**Decisiones que revisamos con sensibilidad.** Un par de números los fijamos como supuesto
y los **ponemos a prueba** corriendo la simulación con valores distintos:

- El **costo unitario de transferencia `c` ($800)**, que define el margen y, con él, la
  venta perdida ($650 = $1450 − $800).
- La **razón `p/h`** (qué tan cara es la venta perdida frente al almacenamiento).

---

## 5. Resultados principales

Salida de `python3 run.py comparacion` (semilla 12345, 50 réplicas):

| Escenario | Costo total | Venta perdida | Fill rate | Stock/día |
|---|---:|---:|---:|---:|
| Actual (order-up-to ~785)        | $973.864 | $820.508 | 0,938 | 299 |
| **Modelo A (CA=1219)**           | **$253.355** | **$37.817** | **0,997** | **683** |

**Conclusiones:**

- La situación actual cuesta **$973.864**, y la mayor parte (**$820.508**) es **venta
  perdida**: el local apunta a ~785, queda corto y **pierde margen** por quebrar (fill
  0,938 → ~6% de la demanda no se sirve).
- El **Modelo A** cuesta **$253.355**: triplica el stock (de ~299 a ~683 empanadas/día)
  pero **recupera casi todas las ventas perdidas** (fill 0,997). El gasto extra en
  almacenamiento es **chico** frente al margen que rescata.
- La diferencia es **grande y enteramente por venta perdida recuperada**: comparando
  réplica por réplica (números aleatorios comunes), el Modelo A cuesta **$720.509 ±
  $65.124** menos que la práctica actual. Es un **~74% de ahorro**. El intervalo no tapa la
  brecha, así que la diferencia es **real y significativa**.
- La **curva de costo vs. nivel objetivo** baja fuerte hasta la zona **~1100–1200** y se
  aplana: el ~785 de-facto está **muy a la izquierda del óptimo**, en plena zona de
  ventas perdidas.

> **El mensaje central:** la práctica actual **se queda corta** — apunta a un nivel
> inconsistente que no cubre la demanda y pierde margen por quiebres. El Modelo A
> **formaliza el "a ojo" en una regla principista y reproducible (CA=1219)** que **recupera
> ese margen** dando casi 100% de servicio, con **~74% menos costo total**. Acá sí hay una
> mejora concreta, no solo un ajuste fino.

**¿Le creemos al modelo?** Lo validamos contra la realidad (`python3 run.py validacion`).
La **demanda agregada** simulada cae a **0,077%** de la real (18.359 vs 18.345 empanadas:
ajuste casi perfecto). El **fill simulado del actual** (0,938) coincide con el **servicio
real** (~0,95). Y la **reconciliación semanal** muestra que el stock cierra bien en **24 de
34 semanas**; los desajustes coinciden con **recuentos de inventario** descartados, no con
el modelo.

---

## 6. Cómo correrlo

No hay `pip` en el entorno; las dependencias se instalan por **apt**:

```bash
apt-get install -y python3-pytest python3-matplotlib
```

Luego:

```bash
python3 preparar_datos_jyq.py # convierte los CSV crudos de data/jyq/ a CSV limpios en data/
python3 run.py comparacion    # actual vs Modelo A (la tabla de arriba)
python3 run.py reporte        # genera results/reporte.html (resumen visual)
python3 run.py validacion     # compara la simulación contra la realidad
python3 run.py sensibilidad   # prueba distintos supuestos (costo unitario c, p/h)
python3 -m pytest             # corre los tests
```

(También existe `python3 run.py experimento`, que barre distintos niveles objetivo y
grafica el costo de cada uno.)

---

## 7. Qué significa cada métrica

- **Costo total:** la plata total que cuesta la operación (suma de los de abajo).
- **Almacenamiento:** lo que cuesta tener empanadas guardadas ($0,66 por empanada y día;
  es **capital inmovilizado**: cuanto más stock inmóvil, más caro).
- **Venta perdida:** el **margen** ($650) que se pierde cuando un cliente quiere una
  empanada y no hay. En JyQ es **la métrica que manda**: la práctica actual pierde mucho
  acá, y todo el valor del Modelo A está en recuperarla.
- **Fill rate:** el **% de la demanda que se logró satisfacer** (100% = nunca faltó nada).
- **Stock/día:** el promedio de empanadas en inventario por día. Más stock = más capital
  inmovilizado, pero también menos quiebres.
- **Sobrante:** cuántas empanadas **quedan en inventario justo antes de reponer**
  (informamos el promedio y el máximo).

---

## 8. Cómo cambiar parámetros

Todo se configura en **`config.py`**, ordenado por secciones y comentado: el **precio de
venta** (`PRECIO_VENTA = 1450`) y el **costo unitario** de transferencia del central
(`COSTO_UNITARIO = 800`), de los que se deriva la venta perdida (margen, $650); el resto de
costos (almacenamiento, pedido), el **nivel de servicio**, el horizonte de días, las
**distribuciones de demanda** (parámetros Fisk de JyQ) y demora, y la **semilla**.

Cambiás un número, volvés a correr, y el resultado se reproduce solito. No hace falta tocar
el código de la simulación.

---

## 9. Reproducibilidad

**Todo el azar deriva de `SEMILLA_BASE = 12345`** (en `config.py`). Cada réplica usa una
semilla derivada de esa base, con streams separados para demanda y demora. Eso garantiza
dos cosas: (1) los resultados son **idénticos** en cada corrida, y (2) al comparar la
situación actual con el Modelo A, **ambos viven la misma historia** de demanda y demoras,
así que las diferencias de costo se deben a la **política de pedido** y no a la suerte
(esto se llama **Números Aleatorios Comunes**, CRN).

---

## Estructura del proyecto

```
config.py              todos los parámetros (costos, nivel de servicio, semilla)
run.py                 comandos: comparacion | reporte | validacion | sensibilidad | experimento
preparar_datos_jyq.py  convierte los CSV crudos de data/jyq/ a CSV limpios (solo stdlib)
sim/                   el motor de simulación (modelo diario, costos, políticas, escenarios…)
tests/                 tests automáticos (pytest)
data/jyq/              datos crudos del local (CSV exportados de la planilla)
data/                  CSV limpios que consume el motor
results/               salidas: tablas, reporte HTML y gráficos
docs/                  producción del grupo (entregables, borradores, diagramas)
bibliografia/          material de referencia (libros, consigna, extractos)
```
