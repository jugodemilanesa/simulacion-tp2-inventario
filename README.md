# Inventario de empanadas de Caprese — TP2 Simulación

Trabajo Práctico Integrador N°2 de **Simulación** — UTN FRRe, 2026.
Cátedra Vecchi / Aquino. Grupo *Farming Simulator 2008*. Continúa el caso del TP1.

Este proyecto usa una **simulación por computadora** para estudiar cómo conviene
pedir stock en una sucursal de franquicia. La forma actual de pedir es **razonable y
near-óptima**: apunta a un nivel sensato (~383), **mantiene 100% de servicio** (nunca
deja un cliente sin empanada) y ya está **cerca del óptimo de costo** (~320–340). El
objetivo es **validar y afinar** esa práctica: confirmar con números que es sana y
mostrar que una política **principista y reproducible** (CA=339) da el **mismo
servicio** con un poco **menos de capital inmovilizado**.

---

## 1. El problema, en criollo

Una sucursal de **"Central de Pizzas y Empanadas"** (Resistencia) vende, entre otras
cosas, **empanadas de Caprese**. Es un sabor de **baja rotación**: se vende poquito.

Ojo con un detalle clave: la sucursal **no fabrica** la empanada. Es una **franquicia**
que le **compra la empanada terminada al proveedor central** a un **precio de
transferencia de $800** (la vende al público a **$1450**). O sea: cada empanada vendida
deja un **margen de $650**, y cada vez que un cliente quiere una y no hay, ese margen
**se pierde**.

El local repone stock **una vez por semana, los lunes**, apuntando a un nivel **sensato**
de alrededor de **383 empanadas**. Lo notable de Caprese es que, con ese nivel, **nunca
quiebra stock**: el stock diario nunca baja de **29 empanadas** (mínimo histórico), así
que **siempre hay para vender** y el servicio es del **100%**. La contracara es que ese
colchón cómodo deja un poco de **capital inmovilizado**: stock comprado que rota lento y
espera en el freezer.

> **Importante:** revisando la reconciliación semanal de los datos, el stock cierra
> bien en **29 de 33 semanas**. El único "agujero" global se concentra en un **ajuste
> de inventario de enero**, no en faltantes de producto.

Queremos dos cosas:

1. **Validar** que la forma actual es sana: que efectivamente da 100% de servicio y que
   su costo está cerca del óptimo.
2. **Afinarla** con una regla **principista y reproducible** (CA=339) y medir cuánto
   capital se libera manteniendo el mismo servicio.

### Por qué elegimos Caprese (justificación metodológica)

Caprese no se eligió al azar, ni por ser el sabor más vendido: se eligió **porque nunca
quiebra stock**. Y eso es clave para que el estudio sea válido.

Lo que el local registra son **ventas**, no **demanda**. Y se cumple siempre que
**ventas = mín(demanda, stock)**: solo se vende lo que la gente pide *y* lo que hay en
góndola. Las dos cantidades **coinciden únicamente cuando nunca falta stock**. Si en
algún momento el stock llega a cero, las ventas registradas quedan **censuradas** (venta
< demanda): se perdieron clientes que querían comprar y no aparecen en ningún lado, así
que el dato **subestima** la demanda real y no sirve para ajustar las distribuciones.

Caprese **nunca llega a cero** (stock diario mínimo 29), entonces para este sabor
**ventas = demanda real**: el dato está **completo, no censurado**. Por eso podemos
ajustar con confianza las distribuciones de demanda del TP1 y simular de forma honesta.
Los sabores de **alta rotación que sí quiebran** registran venta < demanda (dato
censurado) y por eso **quedan fuera** de este estudio: con ellos no sabríamos cuánta
demanda real hubo los días que faltó producto.

---

## 2. Qué hace la simulación (sin tecnicismos)

El programa **imita la realidad día por día** durante **245 días** (que es la ventana
de datos que tenemos, del 15/08/2025 al 17/04/2026). Cada día:

- **inventa la demanda** de ese día (cuántas empanadas pide la gente) tirando un dato
  al azar, pero usando las distribuciones de venta reales que medimos en el TP1;
- **inventa la demora** del proveedor (3 o 4 días en entregar), también al azar;
- **vende** lo que puede (si no hay stock, esa venta se pierde: el cliente se va);
- los lunes **hace el pedido** de reposición;
- anota los **costos** del día y cuánto **stock** quedó en inventario.

Como hay azar de por medio, una sola corrida no alcanza: el resultado podría ser
suerte. Por eso el programa **repite la simulación muchas veces** (llamamos a cada
repetición una **réplica**, por defecto 50) y promedia. Con esas réplicas calculamos
un **intervalo de confianza** (un "más/menos" que dice entre qué dos valores está, con
95% de seguridad, el costo verdadero). Si dos resultados no se pisan, la diferencia es
**real** y no casualidad.

> **Todo es reproducible.** El azar arranca siempre de la misma semilla
> (`SEMILLA_BASE = 12345`), así que cualquiera que corra el programa obtiene
> **exactamente los mismos números**.

---

## 3. Los dos modelos que comparamos

### Situación actual

Mirando los datos descubrimos que la sucursal **apunta de hecho a un nivel de stock
razonable**, alrededor de **383 empanadas** (el objetivo de-facto —stock que quedó más
lo que pidió—). Con ese nivel, Caprese **nunca quiebra**: 100% de servicio, **0 ventas
perdidas**. La práctica actual es, en los hechos, una política **order-up-to** que
apunta a ~383.

Por eso la modelamos **fiel**: un **order-up-to al objetivo de-facto (~383)**. Cada
lunes se repone hasta ~383 mirando el stock que quedó, igual que lo que el local hace en
la práctica. Ese modelo **reproduce el 100% de servicio real** (cero quiebres) y nos
deja repetir muchas réplicas para sacar intervalos de confianza. No genera ventas
perdidas, porque **en la realidad tampoco las hubo**.

### Modelo A — la forma principista y reproducible ("Pedido Variable, Momento Fijo")

Es la misma política **order-up-to** ("reponer hasta un nivel"), pero con el objetivo
calculado por una **regla estándar** en lugar de "a ojo". Cada lunes se pide **lo justo
para llegar al nivel objetivo**, mirando el stock que quedó. La diferencia con la
práctica actual **no es la mecánica** (ambas son order-up-to), es **de dónde sale el
nivel**: en vez del ~383 de-facto, el Modelo A usa un objetivo **derivado de una fórmula
de nivel de servicio**, que da **un poco más bajo** y libera capital sin perder servicio.

> *Ejemplo:* si el objetivo es 339 y hoy quedan 90, se piden 249. Si quedan 300, se
> piden solo 39. Siempre se llega al mismo nivel, ni más ni menos.

Ese nivel objetivo lo llamamos **CA** y **no se elige a dedo**: se calcula con una
fórmula estándar de **nivel de servicio**. Como acá la **venta perdida es muy cara**
(perder una venta cuesta el margen, $650, mientras tener stock de más cuesta centavos
por día → la razón `p/h` ≈ **985**), conviene un nivel de servicio alto, del **99%**.
Con nuestros datos, esa fórmula da **CA = 339** — apenas por debajo del ~383 de-facto,
lo justo para bajar el capital inmovilizado manteniendo el 100% de servicio.

---

## 4. Los costos (anclados al precio de venta real)

Los costos **no son de juguete**: salen del negocio real de la franquicia, anclados al
**precio de venta de $1450**:

- **Costo unitario (transferencia central): $800.** Lo que la sucursal le paga al
  central por cada empanada terminada (~55% del precio de venta).
- **Venta perdida: $650.** Es el **margen** que se pierde cuando un cliente quiere una
  empanada y no hay ($1450 − $800). Es la **penalización unitaria dominante** (muchísimo
  más cara que el almacenamiento), y por eso es la que justifica apuntar a un servicio
  alto. En la práctica actual no se materializa (100% de servicio), pero es el riesgo que
  el nivel objetivo busca evitar.
- **Almacenamiento: $0,66 por empanada y por día.** Es el **costo de capital
  inmovilizado** de tener una empanada comprada y guardada un día (no es espacio físico:
  es la plata que la sucursal ya pagó al central y que queda dormida en stock que rota
  lento).
- **Pedido: $3000** por cada reposición. En la práctica es **casi igual en los dos
  escenarios** (se pide una vez por semana en ambos), así que **no discrimina** entre
  políticas.

Como la venta perdida ($650) es **muchísimo más cara** que tener stock de más ($0,66/día),
la razón `p/h` ≈ **985**: por eso conviene apuntar a un nivel de servicio alto (99%).

**Decisiones que revisamos con sensibilidad.** Un par de números los fijamos como
supuesto y los **ponemos a prueba** corriendo la simulación con valores distintos:

- El **costo unitario de transferencia `c` ($800)**, que define el margen y, con él, la
  venta perdida ($650 = $1450 − $800): si el central cambia el precio de transferencia,
  ¿se sostiene la conclusión?
- La **razón `p/h`** (qué tan cara es la venta perdida frente al almacenamiento).

Cambiando estos números arriba y abajo, la conclusión **no cambia**: la práctica actual
es sana (100% de servicio) y el Modelo A da el **mismo servicio** con un poco menos de
capital inmovilizado; el óptimo de costo se mantiene en la zona ~320–340.

---

## 5. Resultados principales

Salida de `python3 run.py comparacion` (semilla 12345, 50 réplicas):

| Escenario | Costo total | Venta perdida | Fill rate | Stock/día |
|---|---:|---:|---:|---:|
| Actual (order-up-to ~383)        | $141.844 | $0 | 1,000 | 228 |
| **Modelo A (CA=339)**            | **$135.912** | **~$988** | **1,000** | **185** |

**Conclusiones:**

- La situación actual cuesta **$141.844** con **$0 de venta perdida** y **100% de
  servicio**: Caprese nunca quiebra, así que nunca se va un cliente sin empanada. La
  práctica actual es **razonable y near-óptima**.
- El **Modelo A** cuesta **$135.912**, también con **100% de servicio** (su venta
  perdida es de apenas ~$988, despreciable). No mejora el servicio —ya estaba en el
  techo— sino que **libera capital**: baja el stock promedio de **228 a 185
  empanadas/día**.
- La diferencia es **chica y enteramente capital inmovilizado**: comparando réplica por
  réplica (números aleatorios comunes), el Modelo A cuesta **$5.933 ± $1.181** menos que
  la práctica actual. Es un **~4% de ahorro**, todo por menos stock dormido (ambos dan
  el mismo servicio). El intervalo no tapa la brecha, así que la diferencia es **real**,
  pero **modesta**.
- La **curva de costo vs. nivel objetivo** tiene su mínimo en la zona **~320–340**; el
  ~383 de-facto está **apenas por encima**, lo que confirma que la práctica actual ya
  estaba **cerca del óptimo**.

> **El mensaje central:** la práctica actual **no está rota** — da 100% de servicio, 0
> ventas perdidas y un costo cercano al óptimo. El valor del Modelo A **no es ahorrar por
> desperdicio ni por roturas** (no las hay): es **formalizar el "a ojo" en una regla
> principista y reproducible (CA=339)** que da el **mismo servicio** con un poco **menos
> de capital inmovilizado** (~4%, $5.933). Es validar y afinar, no rescatar.

**¿Le creemos al modelo?** Lo validamos contra la realidad (`python3 run.py
validacion`). Primero, **Caprese nunca quebró stock** (mínimo diario 29), lo que confirma
que las **ventas registradas = demanda real** (dato no censurado) y habilita el ajuste.
La **demanda agregada** simulada cae a **0,13%** de la real (excelente ajuste). Y la
**reconciliación semanal** muestra que el stock cierra bien en **29 de 33 semanas**
(pedidos que siguen al consumo); el desajuste de enero es un **ajuste de inventario**, no
un problema del modelo.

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
- **Almacenamiento:** lo que cuesta tener empanadas guardadas ($0,66 por empanada y
  día; es **capital inmovilizado**: cuanto más stock inmóvil, más caro).
- **Venta perdida:** el **margen** ($650) que se pierde cuando un cliente quiere una
  empanada y no hay. En Caprese es **prácticamente nula** (la práctica actual da 100% de
  servicio), pero es la métrica que justifica apuntar a un nivel de servicio alto: si
  bajáramos demasiado el stock, esta penalización se dispararía.
- **Fill rate:** el **% de la demanda que se logró satisfacer** (100% = nunca faltó
  nada).
- **Stock/día:** el promedio de empanadas en inventario por día. Menos stock promedio =
  **menos capital inmovilizado** en un sabor que rota lento.
- **Sobrante:** cuántas empanadas **quedan en inventario justo antes de reponer**
  (informamos el promedio y el máximo). Sobrante alto = se está pidiendo de más.

---

## 8. Cómo cambiar parámetros

Todo se configura en **`config.py`**, ordenado por secciones y comentado: el
**precio de venta** (`PRECIO_VENTA = 1450`) y el **costo unitario** de transferencia
del central (`COSTO_UNITARIO = 800`), de los que se deriva la venta perdida (margen,
$650); el resto de costos (almacenamiento, pedido), el **nivel de servicio**, el
horizonte de días, las distribuciones de demanda y demora, y la **semilla**.

Cambiás un número, volvés a correr, y el resultado se reproduce solito. No hace falta
tocar el código de la simulación.

---

## 9. Reproducibilidad

**Todo el azar deriva de `SEMILLA_BASE = 12345`** (en `config.py`). Cada réplica usa
una semilla derivada de esa base, con streams separados para demanda y demora. Eso
garantiza dos cosas: (1) los resultados son **idénticos** en cada corrida, y (2) al
comparar la situación actual con el Modelo A, **ambos viven la misma historia** de
demanda y demoras, así que las diferencias de costo se deben a la **política de
pedido** y no a la suerte (esto se llama **Números Aleatorios Comunes**, CRN).

---

## Estructura del proyecto

```
config.py            todos los parámetros (costos, nivel de servicio, semilla)
run.py               comandos: comparacion | reporte | validacion | sensibilidad | experimento
preparar_datos.py    convierte los Excel reales a CSV (solo stdlib)
sim/                 el motor de simulación (modelo diario, costos, políticas, escenarios…)
tests/               tests automáticos (pytest)
data/                datos reales del local (Excel + CSV)
results/             salidas: tablas, reporte HTML y gráficos
docs/                producción del grupo (entregables, borradores, diagramas)
bibliografia/        material de referencia (libros, consigna, extractos)
```
