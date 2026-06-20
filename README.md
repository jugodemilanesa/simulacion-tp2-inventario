# Inventario de empanadas de Caprese — TP2 Simulación

Trabajo Práctico Integrador N°2 de **Simulación** — UTN FRRe, 2026.
Cátedra Vecchi / Aquino. Grupo *Farming Simulator 2008*. Continúa el caso del TP1.

Este proyecto usa una **simulación por computadora** para estudiar cómo conviene
pedir stock en una sucursal de franquicia. La forma actual de pedir es **razonable**
(de hecho apunta a un nivel sensato, ~380), pero **inconsistente**: lo hace "a ojo",
así que algunas semanas se queda corta y **pierde ventas** y otras se sobre-stockea
y **ocupa freezer** que necesitan otros sabores. El objetivo es **validar y afinar**
esa práctica: mostrar (con números) que una política **ordenada y consistente**
ahorra plata y libera lugar.

---

## 1. El problema, en criollo

Una sucursal de **"Central de Pizzas y Empanadas"** (Resistencia) vende, entre otras
cosas, **empanadas de Caprese**. Es un sabor de **baja rotación**: se vende poquito.

Ojo con un detalle clave: la sucursal **no fabrica** la empanada. Es una **franquicia**
que le **compra la empanada terminada al proveedor central** a un **precio de
transferencia de $800** (la vende al público a **$1450**). O sea: cada empanada vendida
deja un **margen de $650**, y cada vez que un cliente quiere una y no hay, ese margen
**se pierde**.

El local repone stock **una vez por semana, los lunes**. De hecho apunta a un nivel
**sensato** (alrededor de **380 empanadas**), pero pide **a ojo**: los objetivos
implícitos van de **184 a 457** semana a semana. Esa **inconsistencia** tiene dos
costos: cuando apunta bajo **se queda corta y pierde ventas** (a $650 de margen cada
una), y cuando apunta alto **sobre-stockea** y ocupa lugar del freezer, que es
**limitado** y compite con otros sabores de mayor rotación.

> **Importante:** revisando la reconciliación semanal de los datos, **no hay
> desperdicio de producto**: el stock cierra sin descarte en **29 de 33 semanas**. El
> único "agujero" global se concentra en un **ajuste de inventario de enero**, no en
> empanadas tiradas. El Product Owner lo confirma: **casi no se tira nada**.

Queremos dos cosas:

1. **Medir** cuánto cuesta la forma actual y cuánta venta pierde por su inconsistencia.
2. **Compararla** con una forma **ordenada y consistente** de pedir, y mostrar cuánto
   se ahorraría y cuánto freezer se liberaría.

---

## 2. Qué hace la simulación (sin tecnicismos)

El programa **imita la realidad día por día** durante **245 días** (que es la ventana
de datos que tenemos, del 15/08/2025 al 17/04/2026). Cada día:

- **inventa la demanda** de ese día (cuántas empanadas pide la gente) tirando un dato
  al azar, pero usando las distribuciones de venta reales que medimos en el TP1;
- **inventa la demora** del proveedor (3 o 4 días en entregar), también al azar;
- **vende** lo que puede (si no hay stock, esa venta se pierde: el cliente se va);
- los lunes **hace el pedido** de reposición;
- anota los **costos** del día y cuánto **freezer** quedó ocupado.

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
stock razonable**, alrededor de **380 empanadas** (el objetivo implícito —stock que
quedó más lo que pidió— tiene **mediana 383**, sin contar atípicos). El nivel está
bien; el problema es la **dispersión**: los objetivos van de **184 a 457** según la
semana. Pide "a ojo", y por eso a veces se queda corta y otras se pasa.

La señal está en la correlación entre "cuánto pidieron" y "cuánto stock tenían ese día":
con **todos** los lunes da **+0,10** (casi cero, parece que no miran el stock), pero si
sacamos los **5 lunes atípicos**, da **−0,46**: una correlación **negativa**, o sea que
**sí miran el stock** (piden menos cuando tienen más). El comportamiento de fondo es
sano; lo que falta es **consistencia**.

La modelamos de **dos maneras** para no depender de una sola:

- **Trace** ("calco"): usamos los **pedidos reales tal cual** ocurrieron. Es la más
  fiel a lo que pasó.
- **Order-up-to ~380 (errático)**: cada lunes **sorteamos un objetivo** de la
  **distribución real de objetivos** (centrada en ~380, pero dispersa) y reponemos
  hasta ahí. Esto reproduce el comportamiento de-facto —incluida su inconsistencia— y
  nos deja repetir muchas réplicas para sacar intervalos de confianza.

### Modelo A — la forma ordenada y consistente ("Pedido Variable, Momento Fijo")

Es la política clásica llamada **order-up-to** ("reponer hasta un nivel"). Funciona
igual que lo que ya hacen de-facto, pero con un objetivo **bien calculado y fijo**: cada
lunes se pide **lo justo para llegar al nivel objetivo**, mirando el stock que quedó. La
diferencia con la práctica actual **no es el nivel** (es parecido), es la
**consistencia**: siempre el mismo objetivo, sin quedarse corto ni pasarse.

> *Ejemplo:* si el objetivo es 339 y hoy quedan 90, se piden 249. Si quedan 300, se
> piden solo 39. Siempre se llega al mismo nivel, ni más ni menos.

Ese nivel objetivo lo llamamos **CA** y **no se elige a dedo**: se calcula con una
fórmula estándar de **nivel de servicio**. Como acá la **venta perdida es muy cara**
(perder una venta cuesta el margen, $650, mientras tener stock de más cuesta centavos
por día → la razón `p/h` ≈ **985**), conviene un nivel de servicio alto, del **99%**.
Con nuestros datos, esa fórmula da **CA = 339**.

---

## 4. Los costos (anclados al precio de venta real)

Los costos **no son de juguete**: salen del negocio real de la franquicia, anclados al
**precio de venta de $1450**:

- **Costo unitario (transferencia central): $800.** Lo que la sucursal le paga al
  central por cada empanada terminada (~55% del precio de venta).
- **Venta perdida: $650.** Es el **margen** que se pierde cuando un cliente quiere una
  empanada y no hay ($1450 − $800). Es el costo **dominante** del sistema.
- **Almacenamiento: $0,66 por empanada y por día.** Es el **costo de capital** de tener
  una empanada guardada un día. Además, el freezer es **limitado** y compite con otros
  sabores, así que el sobre-stock también se reporta como **lugares de freezer
  ocupados** (un costo de oportunidad físico, no solo financiero).
- **Pedido: $3000** por cada reposición. En la práctica es **casi igual en los dos
  escenarios** (se pide una vez por semana en ambos), así que **no discrimina** entre
  políticas.

Como la venta perdida ($650) es **muchísimo más cara** que tener stock de más ($0,66/día),
la razón `p/h` ≈ **985**: por eso conviene apuntar a un nivel de servicio alto (99%).

> **No hay costo de descarte.** El Product Owner confirmó —y la reconciliación semanal
> de datos lo respalda (29 de 33 semanas cierran sin descarte)— que **casi no se tira
> producto**. Por eso el caso base **no incluye un costo de descarte**. Queda como una
> **sensibilidad opcional** ("¿y si tuvieran que tirar?"), no como hallazgo central.

**Decisiones que revisamos con sensibilidad.** Un par de números los fijamos como
supuesto y los **ponemos a prueba** corriendo la simulación con valores distintos:

- **Capacidad del freezer: 764 empanadas.** Es lo que entra; el sobre-stock no se tira,
  pero **ocupa lugar** que necesitan otros sabores. Lo medimos como **lugares
  liberados**.
- La **razón `p/h`** (qué tan cara es la venta perdida frente al almacenamiento).

Cambiando estos números arriba y abajo, la conclusión **no cambia**: la política
actual, por inconsistente, **pierde ventas** y **ocupa más freezer** que el Modelo A.

---

## 5. Resultados principales

Salida de `python3 run.py comparacion` (semilla 12345, 50 réplicas):

| Escenario | Costo total | Venta perdida | Fill rate | Stock/día |
|---|---:|---:|---:|---:|
| Actual (de-facto ~380, errático) | ~$174.229 | ~$37.232 | 0,990 | 217 |
| **Modelo A (CA=339)**            | **~$135.912** | **~$988** | **1,000** | **185** |

**Conclusiones:**

- La situación actual cuesta **≈ $174k**, sobre todo por **venta perdida (~$37k)**: su
  inconsistencia hace que algunas semanas se quede corta y deje clientes sin empanada
  (fill rate 99,0%).
- El **Modelo A** cuesta **≈ $136k** y, al ser consistente, **casi no pierde ventas**
  (~$988, fill rate 100,0%). El ahorro viene de **dejar de perder ventas**, no de
  descartes (no hay).
- La diferencia es **estadísticamente significativa**: comparando réplica por réplica
  (números aleatorios comunes), el Modelo A ahorra **$38.318 ± $8.933** frente a la
  práctica actual (el "más/menos" del intervalo de confianza no tapa la brecha, así que
  **no es casualidad**). Es un **~22% de ahorro**.
- Además **libera ~32 lugares de freezer por día** (de ~764): el Modelo A mantiene un
  stock promedio de **185/día** contra **217/día** de la práctica actual. Ese lugar
  liberado queda para sabores de **alta rotación**.

> **El mensaje central:** la práctica actual es **razonable**, no un desastre. El Modelo
> A **no la reemplaza, la afina**: le pone **consistencia** a la reposición, ahorra
> **~22%** eliminando las roturas de stock y **libera freezer**. **No hay desperdicio
> de producto que corregir.**

**¿Le creemos al modelo?** Lo validamos contra la realidad (`python3 run.py
validacion`). La **demanda agregada** simulada cae a **0,13%** de la real (excelente
ajuste). Y la **reconciliación semanal** muestra que el stock cierra **sin descarte en
29 de 33 semanas**: no hay desperdicio sistemático, lo que confirma que el caso base
**no debe incluir descarte**.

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

- **Costo total:** la plata total que cuesta la operación (suma de los de abajo).
- **Almacenamiento:** lo que cuesta tener empanadas guardadas ($0,66 por empanada y
  día; cuanto más stock inmóvil, más caro).
- **Venta perdida:** el **margen** ($650) que se pierde cuando un cliente quiere una
  empanada y no hay. Es el **corazón del problema**: la inconsistencia de la práctica
  actual la dispara.
- **Fill rate:** el **% de la demanda que se logró satisfacer** (100% = nunca faltó
  nada).
- **Stock/día (y lugares de freezer liberados):** el promedio de empanadas en el
  freezer por día. Como el freezer es **limitado** y compite con otros sabores, menos
  stock promedio = **más lugares liberados** para alta rotación.
- **Sobrante:** cuántas empanadas **quedan en el freezer justo antes de reponer**
  (informamos el promedio y el máximo). Sobrante alto = se está pidiendo de más.

> **Sensibilidad opcional — "¿y si tiraran?":** el caso base **no** computa descarte
> (no hay desperdicio real). Si se quisiera explorar un escenario hipotético en que el
> sobre-stock se tira, se activaría como una sensibilidad aparte, no como parte del
> resultado principal.

---

## 8. Cómo cambiar parámetros

Todo se configura en **`config.py`**, ordenado por secciones y comentado: el
**precio de venta** (`PRECIO_VENTA = 1450`) y el **costo unitario** de transferencia
del central (`COSTO_UNITARIO = 800`), de los que se deriva la venta perdida (margen,
$650); el resto de costos (almacenamiento, pedido), la **capacidad del freezer**, el
**nivel de servicio**, el horizonte de días, las distribuciones de demanda y demora, y
la **semilla**.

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
