# Inventario de empanadas de Caprese — TP2 Simulación

Trabajo Práctico Integrador N°2 de **Simulación** — UTN FRRe, 2026.
Cátedra Vecchi / Aquino. Grupo *Farming Simulator 2008*. Continúa el caso del TP1.

Este proyecto usa una **simulación por computadora** para estudiar cómo conviene
pedir stock en una sucursal de franquicia, y mostrar (con números) que la forma actual
de pedir **tira a la basura mucho producto que ya se pagó**.

---

## 1. El problema, en criollo

Una sucursal de **"Central de Pizzas y Empanadas"** (Resistencia) vende, entre otras
cosas, **empanadas de Caprese**. Es un sabor de **baja rotación**: se vende poquito.

Ojo con un detalle clave: la sucursal **no fabrica** la empanada. Es una **franquicia**
que le **compra la empanada terminada al proveedor central** a un **precio de
transferencia de $800** (la vende al público a **$1450**). O sea: cada empanada que
entra al freezer **ya está pagada**. Si después se tira, **se tira plata contante**.

El local repone stock **una vez por semana, los lunes**. El tema es que pide de forma
**ruidosa**: de hecho apunta a tener alrededor de **380 empanadas** en stock, pero le
sale impreciso, y **en fiestas se pasa de la raya**. Como el freezer es **limitado**,
cuando llega el pedido nuevo y todavía hay Caprese viejo del pedido anterior, **no
entra todo** y el excedente se **tira a la basura**. Y como esa empanada ya se le pagó
al central, ese descarte es la **pérdida más grande del sistema**.

Queremos dos cosas:

1. **Medir** cuánto cuesta y cuánto producto pagado se desperdicia con la forma actual.
2. **Compararla** con una forma **ordenada** de pedir y mostrar cuánto se ahorraría.

---

## 2. Qué hace la simulación (sin tecnicismos)

El programa **imita la realidad día por día** durante **245 días** (que es la ventana
de datos que tenemos, del 15/08/2025 al 17/04/2026). Cada día:

- **inventa la demanda** de ese día (cuántas empanadas pide la gente) tirando un dato
  al azar, pero usando las distribuciones de venta reales que medimos en el TP1;
- **inventa la demora** del proveedor (3 o 4 días en entregar), también al azar;
- **vende** lo que puede (si no hay stock, esa venta se pierde: el cliente se va);
- los lunes **hace el pedido** de reposición;
- anota los **costos** del día y cuántas empanadas se **tiraron**.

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

Mirando los datos descubrimos algo: la sucursal **de hecho sí apunta a un nivel de
stock**, alrededor de **380 empanadas** (el objetivo implícito —stock que quedó más lo
que pidió— tiene **mediana 383**). Pero apunta **mal**: lo hace de forma **ruidosa** y
en **fiestas se pasa**, y ahí es cuando el freezer se desborda.

La señal está en la correlación entre "cuánto pidieron" y "cuánto stock tenían ese día":
con **todos** los lunes da **+0,10** (casi cero, parece que no miran el stock), pero si
sacamos los **5 lunes atípicos de fiestas**, da **−0,46**: una correlación **negativa**,
o sea que **sí miran el stock** (piden menos cuando tienen más). El verdadero problema no
es que pidan "a ciegas", sino que apuntan a un objetivo **demasiado alto y ruidoso**.

La modelamos de **dos maneras** para no depender de una sola:

- **Trace** ("calco"): usamos los **pedidos reales tal cual** ocurrieron. Es la más
  fiel a lo que pasó, fiestas incluidas.
- **Order-up-to ~380 (ruidoso)**: cada lunes **sorteamos un objetivo** de la
  **distribución real de objetivos** (centrada en ~380) y reponemos hasta ahí. Esto
  reproduce el comportamiento de-facto y nos deja repetir muchas réplicas para sacar
  intervalos de confianza.

### Modelo A — la forma ordenada ("Pedido Variable, Momento Fijo")

Es la política clásica llamada **order-up-to** ("reponer hasta un nivel"). Funciona
igual que lo que ya hacen de-facto, pero con un objetivo **bien calculado y fijo**: cada
lunes se pide **lo justo para llegar al nivel objetivo**, mirando el stock que quedó.

> *Ejemplo:* si el objetivo es 339 y hoy quedan 90, se piden 249. Si quedan 300, se
> piden solo 39. Nunca se sobre-pide → el freezer no se desborda.

Ese nivel objetivo lo llamamos **CA** y **no se elige a dedo**: se calcula con una
fórmula estándar de **nivel de servicio**. Como acá la **venta perdida es muy cara**
(perder una venta cuesta el margen, $650, mientras tener stock de más cuesta centavos
por día → la razón `p/h` ≈ **985**), conviene un nivel de servicio alto, del **99%**.
Con nuestros datos, esa fórmula da **CA = 339** (más bajo que los ~380 de-facto, y sin
los excesos de fiestas).

---

## 4. Los costos (anclados al precio de venta real)

Los costos **no son de juguete**: salen del negocio real de la franquicia, anclados al
**precio de venta de $1450**:

- **Costo unitario (transferencia central): $800.** Lo que la sucursal le paga al
  central por cada empanada terminada (~55% del precio de venta).
- **Venta perdida: $650.** Es el **margen** que se pierde cuando un cliente quiere una
  empanada y no hay ($1450 − $800).
- **Descarte: $800.** Tirar una empanada cuesta su **costo unitario completo**: la
  empanada **ya se le pagó al central**, así que es plata que se va literalmente a la
  basura.
- **Almacenamiento: $0,66 por empanada y por día.** Lo que cuesta tener una empanada
  guardada en el freezer un día.
- **Pedido: $3000** por cada reposición.

Como la venta perdida ($650) es **muchísimo más cara** que tener stock de más ($0,66/día),
la razón `p/h` ≈ **985**: por eso conviene apuntar a un nivel de servicio alto (99%).

**Decisiones que revisamos con sensibilidad.** Un par de números los fijamos como
supuesto y los **ponemos a prueba** corriendo la simulación con valores distintos:

- **Capacidad del freezer: 764 empanadas.** Es lo que entra; si un pedido hace que el
  stock supere ese tope, el excedente se descarta. Lo fijamos cerca del stock máximo
  que se vio en la realidad.
- La **razón `p/h`** (qué tan cara es la venta perdida frente al almacenamiento).

Cambiando estos números arriba y abajo, la conclusión **no cambia**: la política
actual siempre desperdicia producto pagado y siempre cuesta mucho más que el Modelo A.

---

## 5. Resultados principales

Salida de `python3 run.py comparacion` (semilla 12345, 50 réplicas):

| Escenario | Costo total | Descarte ($) | Empanadas tiradas | Fill rate |
|---|---:|---:|---:|---:|
| Actual (trace)            | ~$664.374 | ~$411.088 | ~514 | 97,7% |
| Actual (order-up-to ~380) | ~$293.353 | ~$131.216 | ~164 | 99,3% |
| **Modelo A (CA=339)**     | **~$135.912** | **$0** | **0** | 100,0% |

**Conclusiones:**

- La situación actual cuesta **≈ $293k** (modelo order-up-to ~380) a **≈ $664k**
  (calco de los pedidos reales), y **tira entre 164 y 514 empanadas** a la basura.
- En plata de **producto ya pagado**, la franquicia **tira entre $131.000 y $411.000**
  en descarte.
- El **Modelo A** cuesta **≈ $136k**, **no tira ninguna empanada** ($0 de descarte) y
  satisface el **100%** de la demanda.
- La forma actual sale entre **2,2 veces** (order-up-to ~380) y **4,9 veces** (calco)
  más cara que el Modelo A.
- La diferencia es **estadísticamente significativa**: comparando réplica por réplica
  (números aleatorios comunes), el Modelo A ahorra **$157.441 ± $30.645** frente al
  order-up-to ~380 (el "más/menos" del intervalo de confianza no llega a tapar la
  brecha, así que **no es casualidad**).

> **El mensaje central:** con costos realistas de franquicia, **el desperdicio de
> producto que ya se pagó es la pérdida dominante**, y el Modelo A **la elimina por
> completo** (descarte $0).

**¿Le creemos al modelo?** Lo validamos contra la realidad (`python3 run.py
validacion`). El **calco (trace)** sigue la trayectoria real de stock con un error medio
de ~199 empanadas por lunes. El modelo **order-up-to ~380** es **más fiel todavía**: da
un stock promedio de **273 empanadas/día** contra **~239 reales**. O sea: el
comportamiento de-facto de la sucursal **sí es** apuntar a un objetivo alto, y el modelo
lo captura bien.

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
python3 run.py sensibilidad   # prueba distintos supuestos (freezer, costos, p/h)
python3 -m pytest             # corre los tests
```

(También existe `python3 run.py experimento`, que barre distintos niveles objetivo y
grafica el costo de cada uno.)

---

## 7. Qué significa cada métrica

- **Costo total:** la plata total que cuesta la operación (suma de los de abajo más el
  descarte).
- **Almacenamiento:** lo que cuesta tener empanadas guardadas ($0,66 por empanada y
  día; cuanto más stock inmóvil, más caro).
- **Venta perdida:** el **margen** ($650) que se pierde cuando un cliente quiere una
  empanada y no hay.
- **Descarte:** lo que cuesta **tirar producto que ya se pagó** al central. Cada
  empanada que no entró en el freezer y va a la basura cuesta su **costo unitario
  completo ($800)**. Es el corazón del problema.
- **Fill rate:** el **% de la demanda que se logró satisfacer** (100% = nunca faltó
  nada).
- **Sobrante:** cuántas empanadas **quedan en el freezer justo antes de reponer**
  (informamos el promedio y el máximo). Sobrante alto = se está pidiendo de más.

---

## 8. Cómo cambiar parámetros

Todo se configura en **`config.py`**, ordenado por secciones y comentado: el
**precio de venta** (`PRECIO_VENTA = 1450`) y el **costo unitario** de transferencia
del central (`COSTO_UNITARIO = 800`), de los que se derivan la venta perdida (margen) y
el descarte; el resto de costos (almacenamiento, pedido), la **capacidad del freezer**,
el **nivel de servicio**, el horizonte de días, las distribuciones de demanda y demora,
y la **semilla**.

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
config.py            todos los parámetros (costos, freezer, nivel de servicio, semilla)
run.py               comandos: comparacion | reporte | validacion | sensibilidad | experimento
preparar_datos.py    convierte los Excel reales a CSV (solo stdlib)
sim/                 el motor de simulación (modelo diario, costos, políticas, escenarios…)
tests/               tests automáticos (pytest)
data/                datos reales del local (Excel + CSV)
results/             salidas: tablas, reporte HTML y gráficos
docs/                producción del grupo (entregables, borradores, diagramas)
bibliografia/        material de referencia (libros, consigna, extractos)
```
