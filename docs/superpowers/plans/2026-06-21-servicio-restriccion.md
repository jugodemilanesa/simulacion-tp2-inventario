# Modelo A por restricción de servicio — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Agregar una formulación alternativa del Modelo A que minimiza `h·stock + K·pedidos` sujeto a un objetivo de fill rate, donde la sustitución de sabor (`α`) relaja el fill propio requerido — sin poner precio al quiebre.

**Architecture:** Módulo nuevo `sim/nivel_servicio.py` (función pura `fill_requerido` + búsqueda en grilla `nivel_por_servicio` que reusa `barrido` con `p=0`). Un sweep `sensibilidad_servicio` en `sim/sensibilidad.py` recorre `α`, compara contra el escenario actual de-facto y expone el umbral `α*`. Salida por consola en `run.py`. No toca el caso base ni el Modelo A cost-based.

**Tech Stack:** Python 3 stdlib only (sin numpy/pandas). Tests con `pytest`.

## Global Constraints

- **Python 3 solo stdlib** para el motor (no hay pip). Tests: `python3 -m pytest -v`.
- **Código y comentarios en español.**
- **Reproducibilidad total:** toda aleatoriedad deriva de `config.SEMILLA_BASE`; nada sin semilla.
- **Commits SIN trailer de co-autoría.** Mensajes limpios, en español.
- **No tocar** el caso base (venta perdida pura) ni el Modelo A cost-based (`nivel_objetivo.py`).
- Constantes de costo: `h = config.H_ALMACEN`, `K = config.K_PEDIDO`. Umbral de atípicos: `config.UMBRAL_ATIPICO`.
- `σ` objetivo = **0.95** (servicio real observado, supuesto declarado).

## File Structure

- **Create** `sim/nivel_servicio.py` — `fill_requerido(sigma, alpha)` y `nivel_por_servicio(...)`.
- **Create** `tests/test_nivel_servicio.py` — tests de ambas + del sweep.
- **Modify** `sim/sensibilidad.py` — agregar `sensibilidad_servicio(...)` (reusa `_S_NIVELES_ALPHA` ya definido para el barrido de α).
- **Modify** `run.py` — apéndice de salida en `cmd_sensibilidad`.

---

### Task 1: `fill_requerido` (función pura)

**Files:**
- Create: `sim/nivel_servicio.py`
- Test: `tests/test_nivel_servicio.py`

**Interfaces:**
- Consumes: nada.
- Produces: `fill_requerido(sigma: float, alpha: float) -> float` — el fill propio que JyQ
  necesita para que el cliente perciba servicio `sigma` cuando una fracción `alpha` sustituye:
  `clamp((sigma − alpha) / (1 − alpha), 0.0, 1.0)`. A `alpha=0` da `sigma`; a `alpha>=sigma` da 0.

- [ ] **Step 1: Escribir el test que falla**

En `tests/test_nivel_servicio.py`:

```python
from sim.nivel_servicio import fill_requerido


def test_fill_requerido_sin_sustitucion_es_sigma():
    assert fill_requerido(0.95, 0.0) == 0.95


def test_fill_requerido_alpha_igual_sigma_es_cero():
    assert fill_requerido(0.95, 0.95) == 0.0


def test_fill_requerido_relaja_con_alpha():
    # (0.95 - 0.5) / (1 - 0.5) = 0.9
    assert abs(fill_requerido(0.95, 0.5) - 0.9) < 1e-9


def test_fill_requerido_clamp_a_cero_si_alpha_supera_sigma():
    assert fill_requerido(0.95, 0.97) == 0.0


def test_fill_requerido_monotona_decreciente_en_alpha():
    vals = [fill_requerido(0.95, a) for a in (0.0, 0.25, 0.5, 0.75, 0.95)]
    assert all(vals[i] >= vals[i + 1] for i in range(len(vals) - 1))
```

- [ ] **Step 2: Correr el test para verificar que falla**

Run: `python3 -m pytest tests/test_nivel_servicio.py -v`
Expected: FAIL con `ModuleNotFoundError: No module named 'sim.nivel_servicio'`.

- [ ] **Step 3: Implementación mínima**

Crear `sim/nivel_servicio.py`:

```python
"""Modelo A alternativo: nivel objetivo por RESTRICCIÓN DE SERVICIO.

No pone precio al quiebre. Minimiza h·stock + K·pedidos sujeto a que el fill
rate alcance un objetivo. La sustitución de sabor (α) relaja el fill propio
requerido: si el cliente que no encuentra JyQ compra otro sabor, JyQ puede
servir menos y aun así el cliente percibe el servicio objetivo σ.
"""


def fill_requerido(sigma, alpha):
    """Fill propio que JyQ necesita para que el cliente perciba servicio σ.

    El cliente percibe σ_cliente = fill_JyQ + α·(1 − fill_JyQ). Despejando el
    fill propio: (σ − α)/(1 − α), recortado a [0, 1]. A α=0 da σ; a α≥σ da 0
    (la sustitución sola ya cubre el objetivo, no hace falta stockear JyQ).
    """
    if alpha >= 1.0:
        return 0.0
    req = (sigma - alpha) / (1.0 - alpha)
    return min(max(req, 0.0), 1.0)
```

- [ ] **Step 4: Correr el test para verificar que pasa**

Run: `python3 -m pytest tests/test_nivel_servicio.py -v`
Expected: PASS (5 tests).

- [ ] **Step 5: Commit**

```bash
git add sim/nivel_servicio.py tests/test_nivel_servicio.py
git commit -m "feat: fill_requerido(σ, α) para Modelo A por servicio"
```

---

### Task 2: `nivel_por_servicio` (búsqueda en grilla)

**Files:**
- Modify: `sim/nivel_servicio.py`
- Test: `tests/test_nivel_servicio.py`

**Interfaces:**
- Consumes: `fill_requerido` (Task 1); `barrido(S_niveles, n_replicas, h, p, K, stock_inicial)`
  de `sim/experimento.py`, que devuelve `{S: {"media_total": float, "fill_prom": float, ...}}`.
- Produces: `nivel_por_servicio(sigma, alpha, S_niveles, n_replicas, h, K, stock0) -> dict` con
  claves `fill_requerido` (float), `S_serv` (int), `fill_logrado` (float), `costo_hk` (float,
  = `media_total` con `p=0`, o sea `alm+ped`), `alcanzado` (bool). `S_serv` es el **S más chico**
  de la grilla cuyo `fill_prom ≥ fill_requerido`; si ninguno alcanza, el de mayor `fill_prom` con
  `alcanzado=False`.

- [ ] **Step 1: Escribir el test que falla**

Agregar a `tests/test_nivel_servicio.py`:

```python
from sim.experimento import barrido
from sim.nivel_servicio import nivel_por_servicio
from sim.dataio import cargar_stock_inicial
import config

_GRID = list(range(0, 1351, 50))
_N = 10


def _stock0():
    return cargar_stock_inicial("data/stock_inicial.txt")


def test_nivel_por_servicio_devuelve_el_minimo_S_que_cumple():
    h, K = config.H_ALMACEN, config.K_PEDIDO
    s0 = _stock0()
    res = nivel_por_servicio(0.95, 0.0, _GRID, _N, h, K, s0)
    assert res["alcanzado"] is True
    assert res["fill_logrado"] >= res["fill_requerido"]
    # El nivel inmediato inferior de la grilla NO cumple (es el mínimo).
    idx = _GRID.index(res["S_serv"])
    if idx > 0:
        b = barrido(_GRID, _N, h, 0.0, K, s0)
        assert b[_GRID[idx - 1]]["fill_prom"] < res["fill_requerido"]


def test_nivel_por_servicio_S_no_creciente_en_alpha():
    h, K = config.H_ALMACEN, config.K_PEDIDO
    s0 = _stock0()
    serv = [nivel_por_servicio(0.95, a, _GRID, _N, h, K, s0)["S_serv"]
            for a in (0.0, 0.5, 0.9)]
    assert serv[0] >= serv[1] >= serv[2]


def test_nivel_por_servicio_costo_excluye_penalizacion():
    # Con p=0, costo_hk = alm+ped del S elegido: coincide con barrido(p=0).
    h, K = config.H_ALMACEN, config.K_PEDIDO
    s0 = _stock0()
    res = nivel_por_servicio(0.95, 0.0, _GRID, _N, h, K, s0)
    b = barrido(_GRID, _N, h, 0.0, K, s0)
    assert abs(res["costo_hk"] - b[res["S_serv"]]["media_total"]) < 1e-6
```

- [ ] **Step 2: Correr el test para verificar que falla**

Run: `python3 -m pytest tests/test_nivel_servicio.py -k nivel_por_servicio -v`
Expected: FAIL con `ImportError: cannot import name 'nivel_por_servicio'`.

- [ ] **Step 3: Implementación mínima**

Agregar a `sim/nivel_servicio.py` (import arriba, función debajo de `fill_requerido`):

```python
from sim.experimento import barrido
```

```python
def nivel_por_servicio(sigma, alpha, S_niveles, n_replicas, h, K, stock0):
    """S más chico que cumple fill ≥ fill_requerido(σ, α), minimizando h+K.

    Corre el barrido con p=0 (la penalización por quiebre se EXCLUYE del
    objetivo: ese es el punto de la formulación por servicio). Con p=0,
    media_total = alm + ped. El fill es físico (no depende de p).
    """
    req = fill_requerido(sigma, alpha)
    res = barrido(S_niveles, n_replicas, h, 0.0, K, stock0)
    cumplen = [S for S in sorted(res) if res[S]["fill_prom"] >= req]
    if cumplen:
        S_serv, alcanzado = cumplen[0], True
    else:
        S_serv, alcanzado = max(res, key=lambda S: res[S]["fill_prom"]), False
    return {
        "fill_requerido": req,
        "S_serv": S_serv,
        "fill_logrado": res[S_serv]["fill_prom"],
        "costo_hk": res[S_serv]["media_total"],
        "alcanzado": alcanzado,
    }
```

- [ ] **Step 4: Correr el test para verificar que pasa**

Run: `python3 -m pytest tests/test_nivel_servicio.py -v`
Expected: PASS (todos: 5 de Task 1 + 3 de Task 2).

- [ ] **Step 5: Commit**

```bash
git add sim/nivel_servicio.py tests/test_nivel_servicio.py
git commit -m "feat: nivel_por_servicio — min S que cumple el fill objetivo"
```

---

### Task 3: `sensibilidad_servicio` (sweep + comparación con el actual)

**Files:**
- Modify: `sim/sensibilidad.py`
- Test: `tests/test_nivel_servicio.py`

**Interfaces:**
- Consumes: `nivel_por_servicio` (Task 2); `_S_NIVELES_ALPHA` (ya definido en `sensibilidad.py`,
  `list(range(0, 1351, 50))`); `correr_escenario`, `resumen`, `order_up_to`, `cargar_pedidos`,
  `cargar_stock_inicial`, `config` (ya importados en `sensibilidad.py`).
- Produces: `sensibilidad_servicio(sigma, alphas, n_replicas=15, S_niveles=None) -> dict`
  `{alpha: {...campos de nivel_por_servicio..., "serv_cliente_actual": float,
  "actual_cumple": bool}}`. `serv_cliente_actual = fill_actual + α·(1−fill_actual)` con
  `fill_actual` medido por sim del objetivo de-facto (785) una sola vez (independiente de α).

- [ ] **Step 1: Escribir el test que falla**

Agregar a `tests/test_nivel_servicio.py`:

```python
from sim.sensibilidad import sensibilidad_servicio


def test_sensibilidad_servicio_marca_umbral_de_alpha():
    out = sensibilidad_servicio(0.95, [0.0, 0.75], n_replicas=10)
    # A α=0 el local actual (fill≈0.94) NO cumple σ=0.95; a α alto sí.
    assert out[0.0]["actual_cumple"] is False
    assert out[0.75]["actual_cumple"] is True
    # serv_cliente_actual crece con α.
    assert out[0.75]["serv_cliente_actual"] > out[0.0]["serv_cliente_actual"]
    # Cada fila trae los campos del nivel por servicio.
    assert "S_serv" in out[0.0] and "fill_requerido" in out[0.0]
```

- [ ] **Step 2: Correr el test para verificar que falla**

Run: `python3 -m pytest tests/test_nivel_servicio.py -k sensibilidad_servicio -v`
Expected: FAIL con `ImportError: cannot import name 'sensibilidad_servicio'`.

- [ ] **Step 3: Implementación mínima**

En `sim/sensibilidad.py`, agregar el import al bloque de imports de arriba:

```python
from sim.nivel_servicio import nivel_por_servicio
```

Y agregar la función al final del archivo:

```python
def sensibilidad_servicio(sigma, alphas, n_replicas=15, S_niveles=None):
    """Modelo A por restricción de servicio, barriendo la tasa de sustitución α.

    Para cada α: el fill propio requerido es fill_requerido(σ, α), y S_serv es el
    mínimo S que lo cumple (minimizando h+K, sin precio del quiebre). Se compara
    contra el escenario ACTUAL de-facto (785), que también se beneficia de la
    sustitución: su servicio de cara al cliente es fill_actual + α·(1−fill_actual).
    Por encima del α umbral, el actual ya cumple σ y el stock extra no compra
    servicio. fill_actual se mide una sola vez (es físico, no depende de α).

    Devuelve {α: {fill_requerido, S_serv, fill_logrado, costo_hk, alcanzado,
                  serv_cliente_actual, actual_cumple}}.
    """
    niveles = _S_NIVELES_ALPHA if S_niveles is None else S_niveles
    pedidos = cargar_pedidos("data/pedidos_reales.csv")
    stock0 = cargar_stock_inicial("data/stock_inicial.txt")
    obj_actual = round(median([s + q for _, q, s in pedidos
                               if s + q <= config.UMBRAL_ATIPICO]))  # 785
    h, K = config.H_ALMACEN, config.K_PEDIDO
    # Fill físico del actual, una sola vez (con p=0: el fill no depende de p).
    act = correr_escenario(lambda u: order_up_to(obj_actual),
                           n_replicas, stock0, h, 0.0, K)
    fill_actual = resumen(*act)["fill"]
    out = {}
    for a in alphas:
        nv = nivel_por_servicio(sigma, a, niveles, n_replicas, h, K, stock0)
        serv_cliente = fill_actual + a * (1.0 - fill_actual)
        nv["serv_cliente_actual"] = serv_cliente
        nv["actual_cumple"] = serv_cliente >= sigma
        out[a] = nv
    return out
```

- [ ] **Step 4: Correr el test para verificar que pasa**

Run: `python3 -m pytest tests/test_nivel_servicio.py -v`
Expected: PASS (todos).

- [ ] **Step 5: Commit**

```bash
git add sim/sensibilidad.py tests/test_nivel_servicio.py
git commit -m "feat: sensibilidad_servicio — sweep de α y umbral vs actual"
```

---

### Task 4: Salida en `run.py`

**Files:**
- Modify: `run.py` (función `cmd_sensibilidad`, e import del módulo de sensibilidad).

**Interfaces:**
- Consumes: `sensibilidad_servicio` (Task 3).
- Produces: salida por consola; sin API nueva. Verificación manual (no unit test, porque `run.py`
  importa `matplotlib`, que se instala aparte).

- [ ] **Step 1: Ampliar el import de sensibilidad en `run.py`**

Localizar el import existente:

```python
from sim.sensibilidad import (optimo_por_ratio, sensibilidad_costo_unitario,
                              sensibilidad_alpha)
```

y reemplazarlo por:

```python
from sim.sensibilidad import (optimo_por_ratio, sensibilidad_costo_unitario,
                              sensibilidad_alpha, sensibilidad_servicio)
```

- [ ] **Step 2: Agregar el bloque de salida al final de `cmd_sensibilidad`**

Después del bloque que imprime la sensibilidad a `α` (el `for a, v in sorted(alpha.items()): ...`),
agregar:

```python
    print(f"\nModelo A por RESTRICCIÓN DE SERVICIO (σ=0.95; α relaja el fill propio):")
    print("  (ref: actual de-facto=785 | cost-based CA≈1219; acá el objetivo es h+K mínimo a σ)")
    serv = sensibilidad_servicio(0.95, [0.0, 0.10, 0.19, 0.25, 0.50, 0.75], n_replicas=15)
    for a, v in sorted(serv.items()):
        cumple = "sí" if v["actual_cumple"] else "NO"
        alc = "" if v["alcanzado"] else " (no alcanza)"
        print(f"  α={a:.2f} fill_req={v['fill_requerido']:.3f} -> S_serv={v['S_serv']:4d}{alc} "
              f"fill={v['fill_logrado']:.3f} costo h+K={v['costo_hk']:8.0f} | "
              f"actual-cliente={v['serv_cliente_actual']:.3f} (cumple {cumple})")
```

- [ ] **Step 3: Verificar el sweep en aislado (sin matplotlib)**

Run:
```bash
python3 -c "
from sim.sensibilidad import sensibilidad_servicio
out = sensibilidad_servicio(0.95, [0.0, 0.10, 0.19, 0.25, 0.50, 0.75], n_replicas=15)
for a, v in sorted(out.items()):
    print(f\"α={a:.2f} fill_req={v['fill_requerido']:.3f} S_serv={v['S_serv']:4d} \"
          f\"fill={v['fill_logrado']:.3f} hk={v['costo_hk']:.0f} \"
          f\"act_cli={v['serv_cliente_actual']:.3f} cumple={v['actual_cumple']}\")
"
```
Expected: 6 filas; `actual_cumple` pasa de `False` (α≤0.10) a `True` alrededor de α≈0.19; `S_serv`
no-creciente al subir α.

- [ ] **Step 4: Correr la suite completa**

Run: `python3 -m pytest -v`
Expected: PASS (incluida `tests/test_nivel_servicio.py`). Requiere `python3-pytest` instalado por apt.

- [ ] **Step 5: Commit**

```bash
git add run.py
git commit -m "feat: salida del Modelo A por servicio en cmd_sensibilidad"
```

---

## Notas de ejecución

- `pytest` y `matplotlib` se instalan por apt (`sudo apt-get install -y python3-pytest python3-matplotlib`),
  no por pip. Si `run.py` no importa por falta de matplotlib, verificar el sweep en aislado (Task 4, Step 3).
- El barrido de α de costo (`sensibilidad_alpha`) y el caso base quedan **intactos**: esta feature
  solo agrega. Si algún test del caso base o del cost-based se rompe, es un error de esta rama.
