# Simulación TP2 — Inventario Caprese — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Construir en Python un simulador de inventario (revisión periódica order-up-to `S`, demanda estocástica, venta perdida) que encuentre el `S` óptimo por costo total, lo valide contra datos reales y haga análisis de sensibilidad.

**Architecture:** Motor de simulación terminal día-a-día (Δt = 1 día) en módulos chicos y testeables. Un orquestador de experimento corre el barrido de `S` con números aleatorios comunes (CRN) y calcula réplicas/IC. Salidas: tablas CSV y figuras. Toda la aleatoriedad pasa por streams con semilla fija (reproducible).

**Tech Stack:** Python 3 (stdlib: `random`, `statistics`, `math`, `csv`, `datetime`, `dataclasses`, `argparse`); `pytest` para tests; `matplotlib` para figuras. Sin numpy/pandas (no hay pip; matplotlib y pytest se instalan por apt).

## Global Constraints

- Lenguaje: Python 3, solo stdlib + `matplotlib` + `pytest`. Instalar deps con `apt-get install -y python3-pytest python3-matplotlib`.
- Reproducibilidad: ninguna llamada a aleatoriedad sin semilla. Toda secuencia deriva de `SEMILLA_BASE`.
- CRN: la réplica `r` usa exactamente las mismas secuencias de demanda y demora en todos los niveles de `S`.
- Demanda diaria en unidades enteras ≥ 0: `max(0, round(...))`.
- Horizonte terminal fijo: 245 días desde el 15/08/2025.
- Distribuciones (del TP1, no recalcular): L–V Fisk `c=6.16, β=35.9, loc=−13.3`; S–D Fisk `c=5.48, β=27.1, loc=−4.4`; demora Uniforme discreta `{3,4}`.
- Pseudoaleatorios: se generan; las **pruebas** ya las tiene el grupo (Excel) → NO implementarlas acá.
- Código y comentarios en español (consistente con el dominio del TP).

## Prerequisito de datos (manual, una vez)

Antes de la Tarea 8 (validación) el grupo debe exportar de Google Sheets a CSV en `data/`:
- `data/ventas_reales.csv` — columnas: `fecha,vendidas` (ventas diarias reales de Caprese).
- `data/demoras_reales.csv` — columnas: `fecha_pedido,dias_demora`.
- `data/stock_inicial.txt` — un entero: stock real de Caprese al 15/08/2025.

Si todavía no están, las Tareas 1–7 y 9 se pueden hacer igual; solo la 8 los necesita.

## File Structure

```
config.py              # parámetros globales (S, costos, horizonte, semillas, fechas)
sim/__init__.py
sim/demanda.py         # transformada inversa Fisk + muestreo de demanda diaria
sim/calendario.py      # fecha -> tipo de día (LV/SD) y si es lunes
sim/rng.py             # streams CRN: secuencias de u por réplica
sim/modelo.py          # motor de una réplica: dado S y secuencias -> estadísticas
sim/costos.py          # estadísticas -> componentes de costo y total
sim/experimento.py     # barrido de S, réplicas con CRN, cálculo de N e IC
sim/dataio.py          # cargar datos reales, exportar resultados a CSV
sim/validacion.py      # política actual vs datos reales
sim/sensibilidad.py    # barrido de la razón p/h
run.py                 # CLI: experimento / validacion / sensibilidad + figuras
tests/test_*.py
data/                  # datos reales (CSV) — ver prerequisito
results/               # salidas generadas (CSV + PNG)
```

---

### Task 1: Scaffold + config + transformada inversa Fisk

**Files:**
- Create: `config.py`, `sim/__init__.py`, `sim/demanda.py`, `tests/test_demanda.py`

**Interfaces:**
- Produces:
  - `config` con constantes (ver código).
  - `sim.demanda.fisk_inversa(u: float, c: float, beta: float, loc: float) -> float`
  - `sim.demanda.demanda_dia(u: float, es_finde: bool) -> int`

- [ ] **Step 1: Instalar dependencias**

Run: `apt-get install -y python3-pytest python3-matplotlib`
Expected: termina sin error; `python3 -c "import matplotlib"` no falla.

- [ ] **Step 2: Escribir `config.py`**

```python
from datetime import date

SEMILLA_BASE = 12345
FECHA_INICIO = date(2025, 8, 15)
HORIZONTE_DIAS = 245

S_NIVELES = list(range(240, 421, 20))   # 240,260,...,420

DEMANDA_LV = dict(c=6.16, beta=35.9, loc=-13.3)
DEMANDA_SD = dict(c=5.48, beta=27.1, loc=-4.4)
DEMORA_MIN, DEMORA_MAX = 3, 4

# Costos representativos (se justifican y se barren por sensibilidad)
H_ALMACEN = 1.0      # $ por empanada por día
P_VENTA_PERDIDA = 50.0   # $ por empanada no vendida (margen perdido)
K_PEDIDO = 200.0     # $ fijo por orden

STOCK_INICIAL_DEFAULT = 380   # se reemplaza por el real para validación

PILOTO_REPLICAS = 10
PRECISION_REL = 0.05   # semi-amplitud relativa del IC objetivo
CONFIANZA = 0.95
```

- [ ] **Step 3: Escribir test que falla** en `tests/test_demanda.py`

```python
import math
from sim.demanda import fisk_inversa, demanda_dia
from config import DEMANDA_LV

def test_fisk_mediana_en_u_05():
    # En u=0.5, (u/(1-u))=1 => x = loc + beta
    x = fisk_inversa(0.5, **DEMANDA_LV)
    assert math.isclose(x, DEMANDA_LV["loc"] + DEMANDA_LV["beta"], rel_tol=1e-9)

def test_fisk_monotona_creciente():
    assert fisk_inversa(0.2, **DEMANDA_LV) < fisk_inversa(0.8, **DEMANDA_LV)

def test_demanda_dia_no_negativa_y_entera():
    d = demanda_dia(0.001, es_finde=False)  # u chico + loc negativo -> clamp a 0
    assert isinstance(d, int) and d >= 0
```

- [ ] **Step 4: Correr test (debe fallar)**

Run: `python3 -m pytest tests/test_demanda.py -v`
Expected: FAIL (ImportError / función no definida).

- [ ] **Step 5: Implementar `sim/demanda.py`**

```python
from config import DEMANDA_LV, DEMANDA_SD

def fisk_inversa(u, c, beta, loc):
    # x = loc + beta * (u/(1-u))^(1/c)
    return loc + beta * (u / (1.0 - u)) ** (1.0 / c)

def demanda_dia(u, es_finde):
    params = DEMANDA_SD if es_finde else DEMANDA_LV
    x = fisk_inversa(u, **params)
    return max(0, round(x))
```

- [ ] **Step 6: Correr test (debe pasar)**

Run: `python3 -m pytest tests/test_demanda.py -v`
Expected: PASS (3 passed).

- [ ] **Step 7: Commit**

```bash
git init 2>/dev/null; git add config.py sim/__init__.py sim/demanda.py tests/test_demanda.py
git commit -m "feat: config y transformada inversa Fisk para la demanda"
```
(Si `git` no se usa en el proyecto, omitir el commit.)

---

### Task 2: Calendario (tipo de día y lunes)

**Files:**
- Create: `sim/calendario.py`, `tests/test_calendario.py`

**Interfaces:**
- Produces:
  - `sim.calendario.es_finde(f: date) -> bool` (True si sábado o domingo)
  - `sim.calendario.es_lunes(f: date) -> bool`
  - `sim.calendario.fechas_horizonte(inicio: date, n: int) -> list[date]`

- [ ] **Step 1: Escribir test que falla** en `tests/test_calendario.py`

```python
from datetime import date
from sim.calendario import es_finde, es_lunes, fechas_horizonte

def test_es_finde():
    assert es_finde(date(2025, 8, 16))   # sábado
    assert es_finde(date(2025, 8, 17))   # domingo
    assert not es_finde(date(2025, 8, 18))  # lunes

def test_es_lunes():
    assert es_lunes(date(2025, 8, 18))
    assert not es_lunes(date(2025, 8, 19))

def test_fechas_horizonte_largo_y_orden():
    fs = fechas_horizonte(date(2025, 8, 15), 245)
    assert len(fs) == 245
    assert fs[0] == date(2025, 8, 15)
    assert fs[1] == date(2025, 8, 16)
```

- [ ] **Step 2: Correr test (debe fallar)**

Run: `python3 -m pytest tests/test_calendario.py -v`
Expected: FAIL (módulo no existe).

- [ ] **Step 3: Implementar `sim/calendario.py`**

```python
from datetime import timedelta

def es_finde(f):
    return f.weekday() >= 5   # 5=sábado, 6=domingo

def es_lunes(f):
    return f.weekday() == 0

def fechas_horizonte(inicio, n):
    return [inicio + timedelta(days=i) for i in range(n)]
```

- [ ] **Step 4: Correr test (debe pasar)**

Run: `python3 -m pytest tests/test_calendario.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add sim/calendario.py tests/test_calendario.py
git commit -m "feat: calendario (tipo de día y lunes)"
```

---

### Task 3: RNG con números aleatorios comunes (CRN)

**Files:**
- Create: `sim/rng.py`, `tests/test_rng.py`

**Interfaces:**
- Produces:
  - `sim.rng.secuencias_replica(semilla: int, n_dias: int, n_pedidos: int) -> tuple[list[float], list[float]]`
    devuelve `(us_demanda, us_demora)`, listas de uniformes en (0,1). Streams independientes (dos `random.Random`).

**Concepto CRN:** la réplica `r` se identifica con una semilla fija `SEMILLA_BASE + r`. Esa semilla produce SIEMPRE las mismas secuencias, sin importar `S`. Así, al comparar dos `S` en la misma réplica, ven la misma "historia" de demanda y demora.

- [ ] **Step 1: Escribir test que falla** en `tests/test_rng.py`

```python
from sim.rng import secuencias_replica

def test_reproducible_misma_semilla():
    a = secuencias_replica(7, 10, 4)
    b = secuencias_replica(7, 10, 4)
    assert a == b

def test_distinta_semilla_distinta_secuencia():
    a = secuencias_replica(7, 10, 4)
    b = secuencias_replica(8, 10, 4)
    assert a != b

def test_largos_y_rango():
    us_d, us_dem = secuencias_replica(1, 245, 35)
    assert len(us_d) == 245 and len(us_dem) == 35
    assert all(0.0 < u < 1.0 for u in us_d + us_dem)
```

- [ ] **Step 2: Correr test (debe fallar)**

Run: `python3 -m pytest tests/test_rng.py -v`
Expected: FAIL.

- [ ] **Step 3: Implementar `sim/rng.py`**

```python
import random

def _uniforme_abierto(rnd):
    # evita exactamente 0 o 1 (la inversa Fisk diverge en 0 y 1)
    u = rnd.random()
    while u <= 0.0 or u >= 1.0:
        u = rnd.random()
    return u

def secuencias_replica(semilla, n_dias, n_pedidos):
    rnd_d = random.Random(semilla)            # stream demanda
    rnd_dem = random.Random(semilla + 10_000_000)  # stream demora (independiente)
    us_demanda = [_uniforme_abierto(rnd_d) for _ in range(n_dias)]
    us_demora = [_uniforme_abierto(rnd_dem) for _ in range(n_pedidos)]
    return us_demanda, us_demora
```

- [ ] **Step 4: Correr test (debe pasar)**

Run: `python3 -m pytest tests/test_rng.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add sim/rng.py tests/test_rng.py
git commit -m "feat: streams CRN reproducibles para demanda y demora"
```

---

### Task 4: Motor de una réplica

**Files:**
- Create: `sim/modelo.py`, `tests/test_modelo.py`

**Interfaces:**
- Consumes: `demanda_dia`, `es_finde`, `es_lunes`, `fechas_horizonte`, `config`.
- Produces:
  - `@dataclass sim.modelo.EstadisticasReplica` con campos:
    `demanda_total:int, perdidas_total:int, dias_inventario:int, sobrantes:list[int], n_pedidos:int, dias_con_quiebre:int, n_dias:int`
  - `sim.modelo.simular_replica(S:int, fechas:list[date], us_demanda:list[float], us_demora:list[float], stock_inicial:int) -> EstadisticasReplica`

**Lógica diaria (orden):** recepción → demanda → venta (mín) → si es lunes, pedir `máx(0,S−I)` con llegada en `hoy+demora`. `sobrantes` registra `I` al inicio del día de recepción, ANTES de sumar `Q`. Demora discretizada: `3 + round(u)` acotado a `{3,4}`.

- [ ] **Step 1: Escribir test que falla** en `tests/test_modelo.py`

```python
from sim.calendario import fechas_horizonte
from sim.modelo import simular_replica
from config import FECHA_INICIO

def _us(n, v):  # secuencia constante
    return [v] * n

def test_S_enorme_sin_ventas_perdidas():
    fechas = fechas_horizonte(FECHA_INICIO, 30)
    st = simular_replica(100000, fechas, _us(30, 0.5), _us(10, 0.5), 100000)
    assert st.perdidas_total == 0
    assert st.dias_con_quiebre == 0

def test_S_cero_y_stock_inicial_cero_todo_perdido():
    fechas = fechas_horizonte(FECHA_INICIO, 30)
    st = simular_replica(0, fechas, _us(30, 0.5), _us(10, 0.5), 0)
    assert st.perdidas_total == st.demanda_total
    assert st.demanda_total > 0

def test_inventario_nunca_negativo_y_demanda_positiva():
    fechas = fechas_horizonte(FECHA_INICIO, 60)
    st = simular_replica(380, fechas, _us(60, 0.5), _us(10, 0.5), 380)
    assert st.dias_inventario >= 0
    assert st.n_dias == 60
    # con S=380 y demanda mediana ~23, no debería haber quiebres frecuentes
    assert st.dias_con_quiebre <= 5
```

- [ ] **Step 2: Correr test (debe fallar)**

Run: `python3 -m pytest tests/test_modelo.py -v`
Expected: FAIL.

- [ ] **Step 3: Implementar `sim/modelo.py`**

```python
from dataclasses import dataclass, field
from sim.demanda import demanda_dia
from sim.calendario import es_finde, es_lunes
from config import DEMORA_MIN, DEMORA_MAX

@dataclass
class EstadisticasReplica:
    demanda_total: int = 0
    perdidas_total: int = 0
    dias_inventario: int = 0
    sobrantes: list = field(default_factory=list)
    n_pedidos: int = 0
    dias_con_quiebre: int = 0
    n_dias: int = 0

def _demora(u):
    d = DEMORA_MIN + round(u)          # u in (0,1): ~mitad 3, ~mitad 4
    return min(max(d, DEMORA_MIN), DEMORA_MAX)

def simular_replica(S, fechas, us_demanda, us_demora, stock_inicial):
    st = EstadisticasReplica(n_dias=len(fechas))
    I = stock_inicial
    llegadas = {}          # indice_dia -> cantidad que llega ese día
    idx_pedido = 0
    for t, f in enumerate(fechas):
        # 1) Recepción
        if t in llegadas:
            st.sobrantes.append(I)     # lo que sobró justo antes de reponer
            I += llegadas.pop(t)
        # 2) Demanda
        D = demanda_dia(us_demanda[t], es_finde(f))
        st.demanda_total += D
        # 3) Venta (venta perdida)
        V = min(D, I)
        I -= V
        perdidas = D - V
        st.perdidas_total += perdidas
        if perdidas > 0:
            st.dias_con_quiebre += 1
        # 4) Emisión de pedido (lunes, después de vender)
        if es_lunes(f):
            Q = max(0, S - I)
            if Q > 0 and idx_pedido < len(us_demora):
                dem = _demora(us_demora[idx_pedido])
                if t + dem < len(fechas):
                    llegadas[t + dem] = llegadas.get(t + dem, 0) + Q
                st.n_pedidos += 1
                idx_pedido += 1
        # acumular almacenamiento (stock al fin del día)
        st.dias_inventario += I
    return st
```

- [ ] **Step 4: Correr test (debe pasar)**

Run: `python3 -m pytest tests/test_modelo.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add sim/modelo.py tests/test_modelo.py
git commit -m "feat: motor de simulación de una réplica con venta perdida"
```

---

### Task 5: Costos y métricas derivadas

**Files:**
- Create: `sim/costos.py`, `tests/test_costos.py`

**Interfaces:**
- Consumes: `EstadisticasReplica`.
- Produces:
  - `sim.costos.costos_replica(st, h, p, K) -> dict` con claves `alm, vp, ped, total`.
  - `sim.costos.metricas_replica(st) -> dict` con `fill_rate, pct_dias_sin_quiebre, sobrante_prom`.

- [ ] **Step 1: Escribir test que falla** en `tests/test_costos.py`

```python
from sim.modelo import EstadisticasReplica
from sim.costos import costos_replica, metricas_replica

def test_costos_arithmetic():
    st = EstadisticasReplica(demanda_total=100, perdidas_total=10,
                             dias_inventario=200, sobrantes=[5, 15],
                             n_pedidos=4, dias_con_quiebre=3, n_dias=30)
    c = costos_replica(st, h=1.0, p=50.0, K=200.0)
    assert c["alm"] == 200.0
    assert c["vp"] == 500.0
    assert c["ped"] == 800.0
    assert c["total"] == 1500.0

def test_metricas():
    st = EstadisticasReplica(demanda_total=100, perdidas_total=10,
                             dias_inventario=200, sobrantes=[5, 15],
                             n_pedidos=4, dias_con_quiebre=3, n_dias=30)
    m = metricas_replica(st)
    assert abs(m["fill_rate"] - 0.9) < 1e-9
    assert abs(m["pct_dias_sin_quiebre"] - 27/30) < 1e-9
    assert m["sobrante_prom"] == 10.0
```

- [ ] **Step 2: Correr test (debe fallar)**

Run: `python3 -m pytest tests/test_costos.py -v`
Expected: FAIL.

- [ ] **Step 3: Implementar `sim/costos.py`**

```python
from statistics import mean

def costos_replica(st, h, p, K):
    alm = h * st.dias_inventario
    vp = p * st.perdidas_total
    ped = K * st.n_pedidos
    return {"alm": alm, "vp": vp, "ped": ped, "total": alm + vp + ped}

def metricas_replica(st):
    fill = 1.0 - (st.perdidas_total / st.demanda_total) if st.demanda_total else 1.0
    pct = (st.n_dias - st.dias_con_quiebre) / st.n_dias if st.n_dias else 1.0
    sob = mean(st.sobrantes) if st.sobrantes else 0.0
    return {"fill_rate": fill, "pct_dias_sin_quiebre": pct, "sobrante_prom": sob}
```

- [ ] **Step 4: Correr test (debe pasar)**

Run: `python3 -m pytest tests/test_costos.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add sim/costos.py tests/test_costos.py
git commit -m "feat: cálculo de costos y métricas por réplica"
```

---

### Task 6: Orquestador de experimento (réplicas, CRN, N, IC)

**Files:**
- Create: `sim/experimento.py`, `tests/test_experimento.py`

**Interfaces:**
- Consumes: `secuencias_replica`, `simular_replica`, `costos_replica`, `metricas_replica`, `fechas_horizonte`, `config`.
- Produces:
  - `sim.experimento.correr_replicas(S, n_replicas, h, p, K, stock_inicial=None) -> list[dict]` (cada dict = costos+métricas de una réplica; usa semillas `SEMILLA_BASE+r`).
  - `sim.experimento.calcular_n(costos_totales, precision_rel, confianza) -> int` (fórmula del IC).
  - `sim.experimento.barrido(S_niveles, n_replicas, h, p, K, stock_inicial=None) -> dict[int, dict]` (por S: `media_total, semi_ic, fill_prom, pct_prom, sobrante_prom`). **CRN garantizado**: la réplica `r` usa la misma `secuencias_replica(SEMILLA_BASE+r, ...)` en todos los S.

- [ ] **Step 1: Escribir test que falla** en `tests/test_experimento.py`

```python
from sim.experimento import correr_replicas, calcular_n, barrido
from config import H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO

def test_crn_misma_historia_distinto_S():
    # Con CRN, dos S distintos comparten secuencias por réplica:
    # la demanda_total de la réplica r debe ser idéntica entre S=300 y S=400.
    a = correr_replicas(300, 5, H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO)
    b = correr_replicas(400, 5, H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO)
    assert [r["demanda_total"] for r in a] == [r["demanda_total"] for r in b]

def test_calcular_n_positivo():
    costos = [1000, 1100, 950, 1050, 1200, 980, 1020, 1090, 1010, 1005]
    n = calcular_n(costos, precision_rel=0.05, confianza=0.95)
    assert isinstance(n, int) and n >= 1

def test_barrido_devuelve_todos_los_niveles():
    res = barrido([300, 340, 380], 5, H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO)
    assert set(res.keys()) == {300, 340, 380}
    assert all("media_total" in v and "semi_ic" in v for v in res.values())
```

Nota: para que el test CRN funcione, `correr_replicas` debe incluir `demanda_total` en cada dict de salida (agregarlo además de costos/métricas).

- [ ] **Step 2: Correr test (debe fallar)**

Run: `python3 -m pytest tests/test_experimento.py -v`
Expected: FAIL.

- [ ] **Step 3: Implementar `sim/experimento.py`**

```python
import math
from statistics import mean, stdev
from sim.rng import secuencias_replica
from sim.modelo import simular_replica
from sim.costos import costos_replica, metricas_replica
from sim.calendario import fechas_horizonte
import config

# t de Student aprox (95%) por gl; fallback 1.96 para gl grande
_T95 = {1:12.706,2:4.303,3:3.182,4:2.776,5:2.571,6:2.447,7:2.365,8:2.306,
        9:2.262,10:2.228,15:2.131,20:2.086,30:2.042,60:2.000,120:1.980}

def _t(gl, confianza=0.95):
    if confianza != 0.95:
        return 1.96
    if gl in _T95:
        return _T95[gl]
    claves = sorted(_T95)
    for k in claves:
        if gl <= k:
            return _T95[k]
    return 1.96

def correr_replicas(S, n_replicas, h, p, K, stock_inicial=None):
    if stock_inicial is None:
        stock_inicial = config.STOCK_INICIAL_DEFAULT
    fechas = fechas_horizonte(config.FECHA_INICIO, config.HORIZONTE_DIAS)
    n_pedidos_max = config.HORIZONTE_DIAS // 7 + 2
    salida = []
    for r in range(n_replicas):
        us_d, us_dem = secuencias_replica(config.SEMILLA_BASE + r,
                                          config.HORIZONTE_DIAS, n_pedidos_max)
        st = simular_replica(S, fechas, us_d, us_dem, stock_inicial)
        fila = costos_replica(st, h, p, K)
        fila.update(metricas_replica(st))
        fila["demanda_total"] = st.demanda_total
        salida.append(fila)
    return salida

def calcular_n(costos_totales, precision_rel, confianza=0.95):
    n0 = len(costos_totales)
    x = mean(costos_totales)
    s = stdev(costos_totales)
    t = _t(n0 - 1, confianza)
    n = (t * s / (precision_rel * x)) ** 2
    return max(n0, math.ceil(n))

def barrido(S_niveles, n_replicas, h, p, K, stock_inicial=None):
    res = {}
    for S in S_niveles:
        filas = correr_replicas(S, n_replicas, h, p, K, stock_inicial)
        totales = [f["total"] for f in filas]
        x = mean(totales)
        semi = _t(len(totales) - 1) * (stdev(totales) / math.sqrt(len(totales))) \
            if len(totales) > 1 else 0.0
        res[S] = {
            "media_total": x,
            "semi_ic": semi,
            "fill_prom": mean(f["fill_rate"] for f in filas),
            "pct_prom": mean(f["pct_dias_sin_quiebre"] for f in filas),
            "sobrante_prom": mean(f["sobrante_prom"] for f in filas),
        }
    return res
```

- [ ] **Step 4: Correr test (debe pasar)**

Run: `python3 -m pytest tests/test_experimento.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add sim/experimento.py tests/test_experimento.py
git commit -m "feat: orquestador de experimento con CRN, cálculo de N e IC"
```

---

### Task 7: Carga/exportación de datos (CSV)

**Files:**
- Create: `sim/dataio.py`, `tests/test_dataio.py`

**Interfaces:**
- Produces:
  - `sim.dataio.cargar_ventas(path) -> list[tuple[date,int]]`
  - `sim.dataio.cargar_demoras(path) -> list[int]`
  - `sim.dataio.cargar_stock_inicial(path) -> int`
  - `sim.dataio.exportar_barrido(res:dict, path) -> None` (CSV: `S,media_total,semi_ic,fill_prom,pct_prom,sobrante_prom`)

- [ ] **Step 1: Escribir test que falla** en `tests/test_dataio.py`

```python
from datetime import date
from sim.dataio import cargar_ventas, exportar_barrido

def test_cargar_ventas(tmp_path):
    p = tmp_path / "v.csv"
    p.write_text("fecha,vendidas\n2025-08-15,20\n2025-08-16,15\n")
    datos = cargar_ventas(str(p))
    assert datos == [(date(2025,8,15),20),(date(2025,8,16),15)]

def test_exportar_barrido(tmp_path):
    p = tmp_path / "out.csv"
    res = {300: {"media_total":1000.0,"semi_ic":20.0,"fill_prom":0.9,
                 "pct_prom":0.95,"sobrante_prom":12.0}}
    exportar_barrido(res, str(p))
    txt = p.read_text()
    assert "S,media_total" in txt and "300" in txt
```

- [ ] **Step 2: Correr test (debe fallar)**

Run: `python3 -m pytest tests/test_dataio.py -v`
Expected: FAIL.

- [ ] **Step 3: Implementar `sim/dataio.py`**

```python
import csv
from datetime import date

def _fecha(s):
    y, m, d = map(int, s.split("-"))
    return date(y, m, d)

def cargar_ventas(path):
    out = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out.append((_fecha(row["fecha"]), int(row["vendidas"])))
    return out

def cargar_demoras(path):
    out = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out.append(int(row["dias_demora"]))
    return out

def cargar_stock_inicial(path):
    with open(path, encoding="utf-8") as f:
        return int(f.read().strip())

def exportar_barrido(res, path):
    cols = ["S","media_total","semi_ic","fill_prom","pct_prom","sobrante_prom"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for S in sorted(res):
            v = res[S]
            w.writerow([S, v["media_total"], v["semi_ic"], v["fill_prom"],
                        v["pct_prom"], v["sobrante_prom"]])
```

- [ ] **Step 4: Correr test (debe pasar)**

Run: `python3 -m pytest tests/test_dataio.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add sim/dataio.py tests/test_dataio.py
git commit -m "feat: carga de datos reales y exportación de resultados CSV"
```

---

### Task 8: Validación contra datos reales

**Files:**
- Create: `sim/validacion.py`, `tests/test_validacion.py`

**Requiere:** los CSV del prerequisito de datos.

**Interfaces:**
- Consumes: `cargar_ventas`, `cargar_stock_inicial`, `simular_replica`, `secuencias_replica`, `config`.
- Produces:
  - `sim.validacion.comparar_politica_actual(ventas_reales, stock_inicial, S_actual=380, n_replicas=30) -> dict`
    devuelve `{"real": {...}, "sim": {...}, "dif_rel": {...}}` comparando ventas totales reales vs. ventas simuladas medias (demanda satisfecha) y nº de días con quiebre.

**Idea:** la validación compara los **agregados** que sí son observables en la historia (ventas totales, días sin stock) entre el sistema real con su política actual y la simulación de esa misma política. No se exige reproducir día a día (la demanda es estocástica), sino que el real caiga dentro del rango simulado.

- [ ] **Step 1: Escribir test que falla** en `tests/test_validacion.py`

```python
from datetime import date
from sim.validacion import comparar_politica_actual

def test_comparacion_estructura():
    ventas = [(date(2025,8,15), 20)] * 30
    out = comparar_politica_actual(ventas, stock_inicial=380,
                                   S_actual=380, n_replicas=5)
    assert "real" in out and "sim" in out and "dif_rel" in out
    assert "ventas_totales" in out["sim"]
```

- [ ] **Step 2: Correr test (debe fallar)**

Run: `python3 -m pytest tests/test_validacion.py -v`
Expected: FAIL.

- [ ] **Step 3: Implementar `sim/validacion.py`**

```python
from statistics import mean
from sim.rng import secuencias_replica
from sim.modelo import simular_replica
from sim.calendario import fechas_horizonte
import config

def comparar_politica_actual(ventas_reales, stock_inicial, S_actual=380, n_replicas=30):
    n_dias = len(ventas_reales)
    fechas = fechas_horizonte(config.FECHA_INICIO, n_dias)
    ventas_tot_sim, dias_quiebre_sim = [], []
    n_ped_max = n_dias // 7 + 2
    for r in range(n_replicas):
        us_d, us_dem = secuencias_replica(config.SEMILLA_BASE + r, n_dias, n_ped_max)
        st = simular_replica(S_actual, fechas, us_d, us_dem, stock_inicial)
        ventas_tot_sim.append(st.demanda_total - st.perdidas_total)
        dias_quiebre_sim.append(st.dias_con_quiebre)
    real_ventas = sum(v for _, v in ventas_reales)
    sim_ventas = mean(ventas_tot_sim)
    real = {"ventas_totales": real_ventas}
    sim = {"ventas_totales": sim_ventas,
           "ventas_min": min(ventas_tot_sim), "ventas_max": max(ventas_tot_sim),
           "dias_quiebre_prom": mean(dias_quiebre_sim)}
    dif = {"ventas_totales": abs(sim_ventas - real_ventas) / real_ventas
           if real_ventas else 0.0}
    return {"real": real, "sim": sim, "dif_rel": dif}
```

- [ ] **Step 4: Correr test (debe pasar)**

Run: `python3 -m pytest tests/test_validacion.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add sim/validacion.py tests/test_validacion.py
git commit -m "feat: validación de la política actual contra datos reales"
```

---

### Task 9: Análisis de sensibilidad (razón p/h)

**Files:**
- Create: `sim/sensibilidad.py`, `tests/test_sensibilidad.py`

**Interfaces:**
- Consumes: `barrido`, `config`.
- Produces:
  - `sim.sensibilidad.optimo_por_ratio(ratios:list[float], S_niveles, n_replicas, h_base) -> dict[float,int]`
    para cada `ratio = p/h`, fija `h=h_base`, `p=ratio*h_base`, corre el barrido y devuelve el `S` de menor `media_total`.

- [ ] **Step 1: Escribir test que falla** en `tests/test_sensibilidad.py`

```python
from sim.sensibilidad import optimo_por_ratio

def test_optimo_por_ratio_devuelve_S_valido():
    S_niveles = [300, 340, 380]
    out = optimo_por_ratio([10, 50, 100], S_niveles, n_replicas=5, h_base=1.0)
    assert set(out.keys()) == {10, 50, 100}
    assert all(s in S_niveles for s in out.values())

def test_mayor_ratio_no_baja_el_S_optimo():
    # Penalizar más la venta perdida no debería empujar a un S más chico.
    S_niveles = [260, 300, 340, 380, 420]
    out = optimo_por_ratio([5, 200], S_niveles, n_replicas=8, h_base=1.0)
    assert out[200] >= out[5]
```

- [ ] **Step 2: Correr test (debe fallar)**

Run: `python3 -m pytest tests/test_sensibilidad.py -v`
Expected: FAIL.

- [ ] **Step 3: Implementar `sim/sensibilidad.py`**

```python
from sim.experimento import barrido
import config

def optimo_por_ratio(ratios, S_niveles, n_replicas, h_base):
    out = {}
    for ratio in ratios:
        p = ratio * h_base
        res = barrido(S_niveles, n_replicas, h_base, p, config.K_PEDIDO)
        S_opt = min(res, key=lambda S: res[S]["media_total"])
        out[ratio] = S_opt
    return out
```

- [ ] **Step 4: Correr test (debe pasar)**

Run: `python3 -m pytest tests/test_sensibilidad.py -v`
Expected: PASS. (Si `test_mayor_ratio...` falla por ruido, subir `n_replicas` a 15 — es un test estadístico.)

- [ ] **Step 5: Commit**

```bash
git add sim/sensibilidad.py tests/test_sensibilidad.py
git commit -m "feat: análisis de sensibilidad de la razón p/h"
```

---

### Task 10: CLI `run.py` + figuras + corrida final

**Files:**
- Create: `run.py`

**Interfaces:**
- Consumes: todo lo anterior + `matplotlib`.
- Produces: `results/barrido.csv`, `results/costo_vs_S.png`, salida por consola con `S` óptimo, `N` calculado y resultado de validación.

- [ ] **Step 1: Implementar `run.py`**

```python
import argparse, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import config
from sim.experimento import barrido, correr_replicas, calcular_n
from sim.dataio import exportar_barrido, cargar_ventas, cargar_stock_inicial
from sim.sensibilidad import optimo_por_ratio

def cmd_experimento(args):
    os.makedirs("results", exist_ok=True)
    # 1) piloto + N
    piloto = correr_replicas(config.S_NIVELES[len(config.S_NIVELES)//2],
                             config.PILOTO_REPLICAS, config.H_ALMACEN,
                             config.P_VENTA_PERDIDA, config.K_PEDIDO)
    N = calcular_n([f["total"] for f in piloto], config.PRECISION_REL, config.CONFIANZA)
    print(f"N calculado = {N} réplicas")
    # 2) barrido con N réplicas
    res = barrido(config.S_NIVELES, N, config.H_ALMACEN,
                  config.P_VENTA_PERDIDA, config.K_PEDIDO)
    exportar_barrido(res, "results/barrido.csv")
    S_opt = min(res, key=lambda S: res[S]["media_total"])
    print(f"S óptimo = {S_opt}  (costo medio {res[S_opt]['media_total']:.0f})")
    # 3) figura costo vs S con IC
    Ss = sorted(res)
    ys = [res[S]["media_total"] for S in Ss]
    es = [res[S]["semi_ic"] for S in Ss]
    plt.errorbar(Ss, ys, yerr=es, marker="o", capsize=4)
    plt.axvline(S_opt, color="green", linestyle="--", label=f"S óptimo={S_opt}")
    plt.xlabel("Nivel objetivo S"); plt.ylabel("Costo total medio")
    plt.title("Costo total vs S (IC 95%)"); plt.legend(); plt.grid(True)
    plt.savefig("results/costo_vs_S.png", dpi=130, bbox_inches="tight")
    print("Figura -> results/costo_vs_S.png")

def cmd_validacion(args):
    ventas = cargar_ventas("data/ventas_reales.csv")
    stock0 = cargar_stock_inicial("data/stock_inicial.txt")
    from sim.validacion import comparar_politica_actual
    out = comparar_politica_actual(ventas, stock0, S_actual=380, n_replicas=30)
    print("Validación:", out)

def cmd_sensibilidad(args):
    out = optimo_por_ratio([10, 50, 100], config.S_NIVELES,
                           n_replicas=15, h_base=config.H_ALMACEN)
    print("S óptimo por razón p/h:", out)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(required=True)
    sub.add_parser("experimento").set_defaults(func=cmd_experimento)
    sub.add_parser("validacion").set_defaults(func=cmd_validacion)
    sub.add_parser("sensibilidad").set_defaults(func=cmd_sensibilidad)
    args = ap.parse_args(); args.func(args)
```

- [ ] **Step 2: Correr toda la suite de tests**

Run: `python3 -m pytest -v`
Expected: PASS (todas).

- [ ] **Step 3: Correr el experimento**

Run: `python3 run.py experimento`
Expected: imprime `N calculado`, `S óptimo`, y genera `results/barrido.csv` + `results/costo_vs_S.png`.

- [ ] **Step 4: Correr sensibilidad**

Run: `python3 run.py sensibilidad`
Expected: imprime el `S` óptimo para cada razón p/h.

- [ ] **Step 5: (si hay datos reales) Correr validación**

Run: `python3 run.py validacion`
Expected: imprime comparación real vs simulado.

- [ ] **Step 6: Commit**

```bash
git add run.py results/
git commit -m "feat: CLI run.py con experimento, validación, sensibilidad y figuras"
```

---

## Resultados → informe (post-implementación)

Una vez generadas las salidas, pasar al Word del TP:
- **Formulación del modelo:** copiar la sección "Modelo" del diseño + secuencia diaria.
- **Implementación:** describir el simulador (este plan) y los supuestos.
- **Verificación:** las pruebas degeneradas (Tareas 4/6) y la suite de tests.
- **Validación:** tabla real vs simulado (Tarea 8).
- **Diseño de experimento:** factor S, CRN, cálculo de N (Tarea 6/10).
- **Experimentación:** `results/barrido.csv` + `costo_vs_S.png`.
- **Interpretación:** S óptimo vs práctica actual (≈380) + sensibilidad (Tarea 9).

## Self-review (cubierto)

- **Cobertura del spec:** modelo (T1–T4), costos (T5), CRN/N/IC (T6), verificación (pruebas degeneradas T4/T6 + suite), validación (T8), diseño de experimento (T6/T10), sensibilidad (T9), interpretación/salidas (T10). ✓
- **Pseudoaleatorios:** generación en T3; pruebas explícitamente fuera de alcance (las tiene el grupo). ✓
- **Tipos consistentes:** `EstadisticasReplica` (T4) usada por T5/T6/T8; `barrido`/`correr_replicas`/`calcular_n` (T6) usadas por T9/T10. ✓
