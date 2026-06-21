# Diseño — Modelo A por restricción de servicio (sustitución de sabor)

**Fecha:** 2026-06-21
**Rama:** `jyq-servicio` (desde `jyq`).
**Caso:** Central de Pizzas y Empanadas (sucursal Resistencia) — stock de empanadas de Jamón y Queso (JyQ).
**Grupo:** Farming Simulator 2008.

## Contexto y motivación

El estudio compara la **situación actual** ("a ojo", objetivo de-facto ≈785) contra el **Modelo A
canónico** (order-up-to `CA=1219`, derivado de un nivel de servicio del 99% justificado por `p/h≈985`).
Toda esa justificación descansa en **monetizar el quiebre**: `P_VENTA_PERDIDA = PVP − c = 650`.

Apareció una objeción de modelado: si JyQ no está, el cliente **reemplaza por otro sabor y listo**
(todas las empanadas cuestan igual → `Δmargen=0`). Entonces el quiebre **no es venta perdida pura**.
Esto ya se exploró como un eje de sensibilidad sobre `p` (barrido de la tasa de sustitución `α`, con
`p_eff = (1−α)·650`, en `sim/sensibilidad.py::sensibilidad_alpha`). Resultado: el stock óptimo es
robusto a `α` hasta valores altos, pero la **ventaja** del Modelo A se erosiona (75% → 18%).

Este diseño ataca la **debilidad de fondo**: el valor en pesos de un quiebre (`p`) es esencialmente
**incognoscible**. La formulación por restricción de servicio lo **esquiva**: en vez de minimizar un
costo que incluye `p·perdidas`, minimiza solo `h·stock + K·pedidos` **sujeto a** un objetivo de
servicio. Es como se gestiona el inventario en retail real (se fija un fill target, no un costo de
stockout inventado). Queda como **formulación alternativa del Modelo A, en paralelo** al cost-based —
no lo reemplaza.

## Decisiones de diseño (cerradas en brainstorming)

1. **Rol:** Modelo A alternativo, en paralelo. El cost-based (`CA=1219`) sigue siendo el principal.
2. **Métrica de servicio:** **fill rate** (tipo-2: unidades vendidas / demanda total). Es la métrica
   ya validada (sim 0.938 vs real ~0.95) y la que liga naturalmente con la sustitución.
3. **Entrada de la sustitución:** el cliente "ve" un servicio efectivo
   `σ_cliente = fill_JyQ + α·(1 − fill_JyQ)`. Para cumplir un objetivo `σ` de cara al cliente, el
   fill propio que JyQ necesita es:

   ```
   fill_requerido(σ, α) = clamp( (σ − α) / (1 − α), 0, 1 )
   ```

   A `α=0` da `σ`; a `α≥σ` da 0 (no hace falta stockear JyQ). Más sustitución → menos fill propio.
4. **Objetivo:** `σ = 0.95` (el servicio real observado), valor único. Declarado como supuesto.
5. **Búsqueda del óptimo (enfoque A):** búsqueda en grilla reusando `barrido`. Para cada `α`, el
   **S más chico cuyo `fill_prom` simulado ≥ `fill_requerido`**. Granularidad de S = 50.

## Hallazgo central esperado: el umbral de sustitución

La sustitución ayuda a **ambos** escenarios, no solo al Modelo A. El local actual (objetivo ≈785,
fill físico ≈0.938) tiene servicio de cara al cliente `0.938 + α·(1 − 0.938)`. Existe un **α umbral**

```
α* ≈ (σ − fill_actual) / (1 − fill_actual) ≈ (0.95 − 0.938) / (1 − 0.938) ≈ 0.19
```

por encima del cual **el local ya cumple σ=0.95 sin cambiar nada**: el stock extra del Modelo A no
compra servicio. Por debajo de `α*`, el Modelo A necesita `S_serv > 785` para cerrar la brecha. Este
umbral es el resultado interpretativo principal del modelo #2 (los números exactos salen de la sim).

## Arquitectura

Módulo nuevo **`sim/nivel_servicio.py`** (paralelo a `nivel_objetivo.py`, pero éste **sí simula**):

- **`fill_requerido(sigma, alpha)`** → `clamp((σ−α)/(1−α), 0, 1)`. Pura, sin estado, testeable.
- **`nivel_por_servicio(sigma, alpha, S_niveles, n_replicas, h, K, stock0)`** → corre
  `barrido(S_niveles, n_replicas, h, p=0, K, stock0)`. Con `p=0`, `media_total = alm + ped` (el
  objetivo exacto del #2, sin precio del quiebre) y el `fill_prom` sale de la misma corrida.
  Devuelve un dict con: `fill_requerido`, `S_serv` (el S más chico con `fill_prom ≥ fill_requerido`),
  `fill_logrado`, `costo_hk` (= `media_total` de ese S), `alcanzado` (bool). Si **ningún** S de la
  grilla alcanza el fill requerido, devuelve el de mayor fill con `alcanzado=False`.

Reusa `barrido` (de `sim/experimento.py`). **No toca** el caso base ni el Modelo A cost-based.

## Sweep y comparación

En **`sim/sensibilidad.py`**: **`sensibilidad_servicio(sigma, alphas, n_replicas)`** recorre `α` y,
por cada uno, llama a `nivel_por_servicio` y calcula la referencia del escenario actual. Devuelve
`{α: {...}}` con, por fila:

- `fill_req` = `fill_requerido(σ, α)`
- `S_serv`, `fill_logrado`, `costo_hk`, `alcanzado` (del Modelo A por servicio)
- `serv_cliente_actual` = `fill_actual + α·(1 − fill_actual)` con `fill_actual` medido por sim del
  objetivo de-facto (785) — **independiente de la grilla**, se simula una vez
- `actual_cumple` (bool) = `serv_cliente_actual ≥ σ`
- referencia fija: `CA = 1219` (cost-based) para contraste de magnitud

`fill_actual` se obtiene simulando el objetivo de-facto con las mismas réplicas/semillas (CRN), una
sola vez (no depende de `α`).

## Output (`run.py`)

En `cmd_sensibilidad`, **apéndice nuevo** debajo del bloque de `α`. Encabezado declarando `σ=0.95` y
una línea por `α`:

```
α | fill_req | S_serv | fill_logrado | costo h+K | serv-cliente actual (¿cumple?)
```

`α` de prueba: `[0.0, 0.1, 0.19, 0.25, 0.5, 0.75]` (incluye el entorno del umbral ≈0.19).

## Testing — `tests/test_nivel_servicio.py`

- **`fill_requerido`:** `f(σ,0)=σ`; `f(σ,σ)=0`; monótona **decreciente** en `α`; clamp en `[0,1]`
  (p. ej. `α>σ` ⇒ 0).
- **`nivel_por_servicio`** (semilla fija → reproducible): a `α=0`, el `S_serv` devuelto cumple
  `fill_logrado ≥ 0.95` y el nivel **inmediato inferior** de la grilla **no** lo cumple (verifica que
  es el mínimo); `S_serv` es **no-creciente** al aumentar `α`.

Tooling: `python3 -m pytest -v` (apt: `python3-pytest`). Reproducibilidad total vía `SEMILLA_BASE`.

## Caveats para el doc

- **Granularidad de S = 50** (heredada del barrido).
- **`σ=0.95`** es el servicio real observado, declarado como supuesto (no un óptimo derivado).
- La sustitución **ayuda a ambos** (actual y Modelo A) → de ahí el umbral `α*`. No es que el Modelo A
  "gane" más con sustitución; al contrario, por encima de `α*` la decisión de stockear alto deja de
  estar justificada **por servicio** (consistente con lo que mostró el barrido de `α` por costo).
- Es una formulación **complementaria**: sigue sin pronunciarse sobre el óptimo económico (eso es el
  cost-based). Su valor es **no depender de `p`**.

## Fuera de alcance (YAGNI)

- Modelo de dos sabores acoplado (recuperación endógena) — se descartó; basta el argumento de que
  Caprese casi nunca quiebra.
- `α` dinámico / erosión de demanda — sin datos para calibrar.
- Barrer múltiples `σ` o grilla `σ×α` — se fijó `σ=0.95` único.
