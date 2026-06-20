# Inventario de empanadas de Caprese — TP2 Simulación

Trabajo Práctico Integrador N°2 de **Simulación** — UTN FRRe, 2026.
Cátedra Vecchi / Aquino. Grupo *Farming Simulator 2008*. Continúa el caso del TP1.

Este proyecto usa una **simulación por computadora** para estudiar cómo conviene
pedir stock en una pizzería, y mostrar (con números) que la forma actual de pedir
tira mucha plata a la basura.

---

## 1. El problema, en criollo

Una sucursal de **"Central de Pizzas y Empanadas"** (Resistencia) hace, entre otras
cosas, **empanadas de Caprese**. Es un sabor de **baja rotación**: se vende poquito.

El local repone stock **una vez por semana, los lunes**. El tema es que pide **"a
ojo"**: tira un número sin mirar bien cuánto le quedó en el freezer. Como el freezer
es **limitado**, cuando llega el pedido nuevo y todavía hay Caprese viejo del pedido
anterior, **no entra todo** y el excedente se **tira a la basura**. Plata perdida.

Queremos dos cosas:

1. **Medir** cuánto cuesta y cuánto se desperdicia con la forma actual de pedir.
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

### Situación actual ("a ojo")

Cada lunes piden una cantidad **variable** y, lo importante, **sin mirar cuánto stock
tienen**. En los datos reales se nota: la correlación entre "cuánto pidieron" y
"cuánto stock tenían ese día" es de **+0,10**, o sea **casi cero** (si miraran el
stock, pedirían poco cuando tienen mucho, y daría una correlación negativa fuerte).
Además los pedidos son siempre **múltiplos de 30**, otra señal de que es a ojo.

La modelamos de **dos maneras** para no depender de una sola:

- **Trace** ("calco"): usamos los **pedidos reales tal cual** ocurrieron. Es la más
  fiel a lo que pasó.
- **Empírica**: en cada lunes **sorteamos** la cantidad pedida de la **distribución de
  los pedidos reales**. Esto nos deja repetir muchas réplicas y sacar intervalos de
  confianza.

### Modelo A — la forma ordenada ("Pedido Variable, Momento Fijo")

Es la política clásica llamada **order-up-to** ("reponer hasta un nivel"). Funciona
así: cada lunes se fija un **nivel objetivo** y se pide **lo justo para llegar a ese
nivel**, mirando el stock que quedó.

> *Ejemplo:* si el objetivo es 314 y hoy quedan 90, se piden 224. Si quedan 300, se
> piden solo 14. Nunca se sobre-pide → el freezer no se desborda.

Ese nivel objetivo lo llamamos **CA** y **no se elige a dedo**: se calcula con una
fórmula estándar para cubrir el **95% de los pedidos sin quedarse sin stock** (lo que
se llama **nivel de servicio**). Con nuestros datos, esa fórmula da **CA = 314**.

---

## 4. Decisiones que pusimos a propósito (y que revisamos)

Hay dos números que **elegimos nosotros** como supuesto, no son verdades caídas del
cielo. Por eso los **ponemos a prueba** con un *análisis de sensibilidad* (correr la
simulación cambiando esos valores para ver si las conclusiones aguantan):

- **Capacidad del freezer: 764 empanadas.** Es lo que entra; si un pedido hace que el
  stock supere ese tope, el excedente se descarta. Lo fijamos cerca del stock máximo
  que se vio en la realidad.
- **Costo de tirar una empanada: $30.** Es lo que "duele" cada empanada que va a la
  basura.

Cambiando estos dos números arriba y abajo, la conclusión **no cambia**: la política
actual siempre desperdicia y siempre cuesta mucho más que el Modelo A.

---

## 5. Resultados principales

Salida de `python3 run.py comparacion` (semilla 12345, 50 réplicas):

| Escenario | Costo total | Empanadas tiradas | Fill rate |
|---|---:|---:|---:|
| Actual (trace)    | ~$120.800 | ~514 | 97,7% |
| Actual (empírica) | ~$131.400 | ~459 | 98,9% |
| **Modelo A (CA=314)** | **~$46.800** | **0** | 99,9% |

**Conclusiones:**

- La situación actual cuesta **≈ $121k–131k** y **tira ≈ 460–510 empanadas** a la
  basura en el horizonte estudiado.
- El **Modelo A** cuesta **≈ $47k** y **no tira ninguna** (nunca pide de más).
- La forma actual sale **alrededor de 2,8 veces más cara**, y la diferencia es
  **estadísticamente significativa** (no es casualidad: el "más/menos" del intervalo
  de confianza no llega a tapar la brecha).

> **El modelo es conservador:** asume que el freezer aguanta hasta 764 y que tirar
> cuesta solo $30. En la realidad el desperdicio es probablemente **mayor**, así que
> el ahorro real del Modelo A sería **incluso más grande** que el que mostramos.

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

- **Costo total:** la plata total que cuesta la operación (suma de los tres de abajo
  más el descarte).
- **Almacenamiento:** lo que cuesta tener empanadas guardadas (cuanto más stock
  inmóvil, más caro).
- **Venta perdida:** lo que se pierde cuando un cliente quiere una empanada y no hay.
- **Descarte:** lo que se **tira** porque no entró en el freezer. Es el corazón del
  problema.
- **Fill rate:** el **% de la demanda que se logró satisfacer** (100% = nunca faltó
  nada).
- **Sobrante:** cuántas empanadas **quedan en el freezer justo antes de reponer**
  (informamos el promedio y el máximo). Sobrante alto = se está pidiendo de más.

---

## 8. Cómo cambiar parámetros

Todo se configura en **`config.py`**, ordenado por secciones y comentado: costos
(almacenamiento, venta perdida, pedido, descarte), **capacidad del freezer**, **nivel
de servicio**, horizonte de días, distribuciones de demanda y demora, y la **semilla**.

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
