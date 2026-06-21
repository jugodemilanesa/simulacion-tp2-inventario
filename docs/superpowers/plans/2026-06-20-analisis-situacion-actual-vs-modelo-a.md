# Análisis Situación Actual vs. Modelo A — Plan de Implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (ejecución inline por baches con checkpoints, según preferencia del grupo en CLAUDE.md). Los pasos usan checkbox (`- [ ]`).

**Goal:** Reorientar el TP2 de "optimizar S" a "analizar la situación actual y compararla, con intervalos de confianza, contra el Modelo A canónico (order-up-to)", con código modular, configuración simple, documentación entendible y un reporte HTML final.

**Architecture:** Motor de simulación compartido (`sim/`) con **política de pedido inyectable**; capa de **políticas** (situación actual trace-driven y empírica, Modelo A order-up-to) desacoplada del motor; capa de **comparación** que corre ambos escenarios con CRN y reporta la **diferencia apareada**; salidas en CLI + reporte HTML; documentación en 3 docs.

**Tech Stack:** Python 3 (solo stdlib) para el motor; `matplotlib` (apt) solo para figuras del reporte; `pytest` (apt) para tests.

## Global Constraints

- **Solo stdlib** en el motor (sin numpy/pandas/pip). `matplotlib`/`pytest` por apt.
- **Código y comentarios en español** (dominio del TP).
- **Reproducibilidad total:** ninguna aleatoriedad sin semilla; todo deriva de `SEMILLA_BASE`.
- **CRN entre escenarios; IC 95 %** estilo cátedra: `media ± t·s/√n`, `t = T.INV(α/2, n−1)`.
- **No romper los 24 tests existentes.** Preservar firmas públicas usadas por tests.
- **Modelo A = Pedido Variable, Momento Fijo:** `Q = máx(0, CA − stock)` los lunes.
- **`CA` canónico:** `CA = μ_{T+L} + z·σ_{T+L}`, `T=7`, `L=3.5` (esperada), `nivel servicio 0.95`.
- Spec de referencia: `docs/superpowers/specs/2026-06-20-analisis-situacion-actual-vs-modelo-a.md`.

## File Structure

| Archivo | Responsabilidad |
|---|---|
| `config.py` | (modif) parámetros por secciones comentadas + `PERIODO_REVISION_DIAS`, `NIVEL_SERVICIO` |
| `sim/modelo.py` | (modif) bucle diario con `politica_pedido` inyectable + `registro_stock` opcional |
| `sim/rng.py` | (modif) + `secuencia_pedido` (stream independiente para política empírica) |
| `sim/politicas.py` | (nuevo) `order_up_to`, `traza`, `empirica`, `construir_pmf`, `muestrear_pmf` |
| `sim/nivel_objetivo.py` | (nuevo) `momentos_diarios`, `nivel_objetivo_canonico` |
| `sim/costos.py` | (modif) `metricas_replica` agrega `sobrante_max` |
| `sim/comparacion.py` | (nuevo) `correr_escenario`, `diferencia_apareada`, `comparar_actual_vs_modelo_a` |
| `sim/validacion.py` | (modif) + `validar_trayectoria_stock` (trace-driven vs real) |
| `sim/dataio.py` | (modif) + `cargar_pedidos` |
| `sim/reporte.py` | (nuevo) genera `results/reporte.html` autocontenido |
| `preparar_datos.py` | (modif) emite `data/pedidos_reales.csv` |
| `run.py` | (modif) comandos `comparacion`, `reporte`, `validacion` mejorado |
| `README.md`, `docs/ARQUITECTURA.md`, `docs/TRABAJO-FINAL.md` | documentación (3 docs) |

---

# BACHE A — Fundaciones (config, motor, datos)

### Task 1: Config por secciones

**Files:**
- Modify: `config.py`

**Interfaces:**
- Produces: constantes existentes (sin renombrar) + `PERIODO_REVISION_DIAS: int = 7`, `NIVEL_SERVICIO: float = 0.95`.

- [ ] **Step 1: Reescribir `config.py`** conservando todos los nombres actuales y agregando los nuevos, en bloques comentados:

```python
from datetime import date

# ── Reproducibilidad ────────────────────────────────────────────────
SEMILLA_BASE = 12345          # todo deriva de acá (CRN y réplicas)

# ── Horizonte temporal ──────────────────────────────────────────────
FECHA_INICIO = date(2025, 8, 15)
HORIZONTE_DIAS = 245          # ventana de datos reales 15/08/2025 → 17/04/2026

# ── Demanda diaria (ajustes Fisk del TP1) ───────────────────────────
DEMANDA_LV = dict(c=6.16, beta=35.9, loc=-13.3)   # lunes a viernes
DEMANDA_SD = dict(c=5.48, beta=27.1, loc=-4.4)    # sábado y domingo

# ── Demora del proveedor (Uniforme discreta {3,4}) ──────────────────
DEMORA_MIN, DEMORA_MAX = 3, 4

# ── Política de reposición (Modelo A: Pedido Variable, Momento Fijo) ─
PERIODO_REVISION_DIAS = 7     # se pide una vez por semana (lunes)
NIVEL_SERVICIO = 0.95         # para el CA canónico = μ_{T+L} + z·σ_{T+L}

# ── Costos representativos (se barren por sensibilidad en p/h) ──────
H_ALMACEN = 1.0               # $ por empanada por día en cámara
P_VENTA_PERDIDA = 50.0        # $ por empanada no vendida (margen perdido)
K_PEDIDO = 200.0              # $ fijo por orden

# ── Situación actual / condiciones iniciales ────────────────────────
STOCK_INICIAL_DEFAULT = 380   # se reemplaza por el real (367) en validación
S_ACTUAL = 380                # referencia histórica "a ojo"

# ── Experimento de soporte (barrido de niveles) ─────────────────────
S_NIVELES = list(range(240, 421, 20))   # 240,260,...,420
PILOTO_REPLICAS = 10
PRECISION_REL = 0.05          # semi-amplitud relativa objetivo del IC
CONFIANZA = 0.95
```

- [ ] **Step 2: Verificar que nada se rompió**
Run: `python3 -m pytest -q`
Expected: 24 passed.

- [ ] **Step 3: Commit**
```bash
git add config.py
git commit -m "refactor: config.py por secciones + PERIODO_REVISION_DIAS y NIVEL_SERVICIO"
```

---

### Task 2: Motor con política de pedido inyectable

**Files:**
- Modify: `sim/modelo.py` (ya aplicado parcialmente en el árbol de trabajo)
- Test: `tests/test_modelo.py`

**Interfaces:**
- Produces: `simular_replica(S, fechas, us_demanda, us_demora, stock_inicial, politica_pedido=None, registro_stock=None)`. Si `politica_pedido is None` ⇒ order-up-to `S` (comportamiento histórico). Si `registro_stock` es una lista, se appendea el stock de fin de día.

- [ ] **Step 1: Confirmar la firma con política** (ya editada). El bloque de pedido debe ser:
```python
        # 4) Emisión de pedido (lunes, después de vender)
        if es_lunes(f):
            Q = politica_pedido(I, idx_pedido)
            if Q > 0 and idx_pedido < len(us_demora):
                dem = _demora(us_demora[idx_pedido])
                if t + dem < len(fechas):
                    llegadas[t + dem] = llegadas.get(t + dem, 0) + Q
                st.n_pedidos += 1
                idx_pedido += 1
        # acumular almacenamiento (stock al fin del día)
        st.dias_inventario += I
        if registro_stock is not None:
            registro_stock.append(I)
```
Y la cabecera con `politica_pedido=None, registro_stock=None`; al inicio:
```python
    if politica_pedido is None:
        politica_pedido = lambda I, idx: max(0, S - I)
```

- [ ] **Step 2: Escribir test que el default ≡ order-up-to explícito**
```python
# tests/test_modelo.py (agregar)
from sim.politicas import order_up_to   # se crea en Task 4; ver nota

def test_default_equivale_a_order_up_to_explicito():
    fechas = fechas_horizonte(FECHA_INICIO, 90)
    ud, udem = _us(90, 0.5), _us(20, 0.5)
    a = simular_replica(300, fechas, ud, udem, 380)
    b = simular_replica(None, fechas, ud, udem, 380,
                        politica_pedido=order_up_to(300))
    assert a.dias_inventario == b.dias_inventario
    assert a.perdidas_total == b.perdidas_total
    assert a.n_pedidos == b.n_pedidos

def test_registro_stock_tiene_un_valor_por_dia():
    fechas = fechas_horizonte(FECHA_INICIO, 40)
    reg = []
    simular_replica(380, fechas, _us(40, 0.5), _us(10, 0.5), 380, registro_stock=reg)
    assert len(reg) == 40
    assert all(s >= 0 for s in reg)
```
> Nota: este test importa `order_up_to`, que se crea en Task 4. Ejecutar este test recién al cerrar Task 4 (mismo Bache). El `test_registro_stock` ya puede correr ahora.

- [ ] **Step 3: Correr el test independiente del registro**
Run: `python3 -m pytest tests/test_modelo.py::test_registro_stock_tiene_un_valor_por_dia -q`
Expected: PASS.

- [ ] **Step 4: Commit**
```bash
git add sim/modelo.py tests/test_modelo.py
git commit -m "feat: política de pedido inyectable y registro de stock en el motor"
```

---

### Task 3: Datos de pedidos reales

**Files:**
- Modify: `preparar_datos.py`, `sim/dataio.py`
- Create: `data/pedidos_reales.csv` (generado)
- Test: `tests/test_dataio.py`

**Interfaces:**
- Produces: `dataio.cargar_pedidos(path) -> list[tuple[date, int, int]]` (fecha_lunes, cantidad, stock_ese_dia); `preparar_datos.pedidos_semanales(path) -> list[tuple[date,int,int]]`.

- [ ] **Step 1: Agregar `pedidos_semanales` a `preparar_datos.py`**
```python
def pedidos_semanales(path="data/Pedidos_Capresse.xlsx"):
    """Lista [(fecha_lunes, cantidad_pedida, stock_ese_dia)] ordenada.

    Columnas (0-based): 0=fecha (serial), 1=cantidad pedida, 3=stock ese día.
    """
    filas = leer_hoja(path, "xl/worksheets/sheet1.xml")
    out = []
    for fi in sorted(filas):
        if fi == 1:                      # encabezado
            continue
        f, q, s = filas[fi].get(0), filas[fi].get(1), filas[fi].get(3)
        if f and q not in (None, ""):
            out.append((_serial(f), int(float(q)),
                        int(float(s)) if s not in (None, "") else 0))
    out.sort()
    return out
```

- [ ] **Step 2: Escribir el CSV en `main()`** (agregar antes del `print` final):
```python
    ped = pedidos_semanales()
    with open("data/pedidos_reales.csv", "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo)
        w.writerow(["fecha_lunes", "cantidad", "stock_ese_dia"])
        for d, q, s in ped:
            w.writerow([d.isoformat(), q, s])
    print(f"data/pedidos_reales.csv -> {len(ped)} filas")
```

- [ ] **Step 3: Agregar `cargar_pedidos` a `sim/dataio.py`**
```python
def cargar_pedidos(path):
    out = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out.append((_fecha(row["fecha_lunes"]), int(row["cantidad"]),
                        int(row["stock_ese_dia"])))
    return out
```

- [ ] **Step 4: Test de `cargar_pedidos`**
```python
# tests/test_dataio.py (agregar)
from sim.dataio import cargar_pedidos

def test_cargar_pedidos(tmp_path):
    p = tmp_path / "ped.csv"
    p.write_text("fecha_lunes,cantidad,stock_ese_dia\n2025-08-18,150,253\n")
    datos = cargar_pedidos(str(p))
    assert datos == [(date(2025, 8, 18), 150, 253)]
```

- [ ] **Step 5: Generar el CSV real y correr tests**
Run: `python3 preparar_datos.py && python3 -m pytest tests/test_dataio.py -q`
Expected: imprime `data/pedidos_reales.csv -> 34 filas`; tests PASS.

- [ ] **Step 6: Commit**
```bash
git add preparar_datos.py sim/dataio.py tests/test_dataio.py data/pedidos_reales.csv
git commit -m "feat: extracción y carga de pedidos reales semanales"
```

**🔲 CHECKPOINT BACHE A** — revisar con el grupo antes de seguir.

---

# BACHE B — Modelos (políticas, nivel objetivo, métricas)

### Task 4: Políticas de pedido

**Files:**
- Create: `sim/politicas.py`, `tests/test_politicas.py`
- Modify: `sim/rng.py`

**Interfaces:**
- Produces:
  - `order_up_to(CA) -> (I, idx) -> int`
  - `traza(pedidos: list[int]) -> (I, idx) -> int`
  - `construir_pmf(cantidades: list[int]) -> list[tuple[int, float]]`
  - `muestrear_pmf(u: float, pmf) -> int`
  - `empirica(uniformes: list[float], pmf) -> (I, idx) -> int`
  - `rng.secuencia_pedido(semilla, n_pedidos) -> list[float]`

- [ ] **Step 1: Crear `sim/politicas.py`**
```python
"""Políticas de emisión de pedido (cuánto pedir cada lunes).

Cada política es un callable `politica(I, idx) -> Q`:
  I   = stock a mano al pedir (después de vender).
  idx = nº de pedidos ya emitidos en la réplica (0-based).
Esto desacopla el MOTOR (que no sabe de modelos) de los MODELOS de reposición.
"""
from collections import Counter


def order_up_to(CA):
    """Modelo A (Pedido Variable, Momento Fijo): pide hasta el nivel CA."""
    return lambda I, idx: max(0, CA - I)


def traza(pedidos):
    """Situación actual trace-driven: emite el pedido real histórico idx."""
    return lambda I, idx: pedidos[idx] if idx < len(pedidos) else 0


def construir_pmf(cantidades):
    """PMF empírica [(valor, prob)] ordenada por valor."""
    n = len(cantidades)
    cont = Counter(cantidades)
    return [(v, cont[v] / n) for v in sorted(cont)]


def muestrear_pmf(u, pmf):
    """Transformada inversa sobre la PMF acumulada (u en (0,1))."""
    acc = 0.0
    for v, p in pmf:
        acc += p
        if u <= acc:
            return v
    return pmf[-1][0]


def empirica(uniformes, pmf):
    """Situación actual estocástica: muestrea el pedido de la PMF empírica."""
    return lambda I, idx: muestrear_pmf(uniformes[idx], pmf) if idx < len(uniformes) else 0
```

- [ ] **Step 2: Agregar `secuencia_pedido` a `sim/rng.py`**
```python
def secuencia_pedido(semilla, n_pedidos):
    """Stream independiente para la política empírica (offset 20M)."""
    rnd = random.Random(semilla + 20_000_000)
    return [_uniforme_abierto(rnd) for _ in range(n_pedidos)]
```

- [ ] **Step 3: Tests de políticas**
```python
# tests/test_politicas.py
from sim.politicas import (order_up_to, traza, construir_pmf, muestrear_pmf,
                           empirica)


def test_order_up_to_pide_la_diferencia():
    pol = order_up_to(300)
    assert pol(120, 0) == 180
    assert pol(300, 5) == 0
    assert pol(350, 1) == 0          # nunca negativo


def test_traza_reproduce_los_pedidos():
    pol = traza([150, 60, 210])
    assert [pol(0, i) for i in range(3)] == [150, 60, 210]
    assert pol(0, 3) == 0            # fuera de rango -> 0


def test_pmf_suma_uno_y_respeta_frecuencias():
    pmf = construir_pmf([30, 30, 60, 60, 60, 90])
    assert abs(sum(p for _, p in pmf) - 1.0) < 1e-9
    assert dict(pmf)[60] == 0.5


def test_muestrear_pmf_inversa():
    pmf = [(30, 0.5), (60, 0.5)]
    assert muestrear_pmf(0.25, pmf) == 30
    assert muestrear_pmf(0.75, pmf) == 60


def test_empirica_usa_uniformes_por_indice():
    pmf = [(30, 0.5), (60, 0.5)]
    pol = empirica([0.1, 0.9], pmf)
    assert pol(0, 0) == 30
    assert pol(0, 1) == 60
```

- [ ] **Step 4: Correr tests del Bache (incluye el test diferido de Task 2)**
Run: `python3 -m pytest tests/test_politicas.py tests/test_modelo.py -q`
Expected: PASS (incluye `test_default_equivale_a_order_up_to_explicito`).

- [ ] **Step 5: Commit**
```bash
git add sim/politicas.py sim/rng.py tests/test_politicas.py
git commit -m "feat: políticas de pedido (order-up-to, traza, empírica) + stream pedido"
```

---

### Task 5: Nivel objetivo canónico (CA)

**Files:**
- Create: `sim/nivel_objetivo.py`, `tests/test_nivel_objetivo.py`

**Interfaces:**
- Produces:
  - `momentos_diarios(semilla) -> ((mu_lv, sd_lv), (mu_sd, sd_sd))`
  - `nivel_objetivo_canonico(nivel_servicio=None, periodo=None, demora=None, semilla=None) -> int`

- [ ] **Step 1: Crear `sim/nivel_objetivo.py`**
```python
"""Cálculo del nivel objetivo CA del Modelo A por fórmula canónica:

    CA = μ_{T+L} + z · σ_{T+L}

donde T = período de revisión, L = demora esperada, y μ/σ son la media y el
desvío de la demanda acumulada en el intervalo de protección T+L. Se asume
demanda i.i.d. por día y composición semanal 5/7 L–V, 2/7 S–D.
"""
import random
from math import sqrt
from statistics import mean, pstdev, NormalDist
from sim.demanda import demanda_dia
from sim.rng import _uniforme_abierto
import config

_N_MUESTRAS = 100_000


def momentos_diarios(semilla):
    """(media, desvío) de la demanda diaria para L–V y para S–D, por Monte Carlo."""
    rnd = random.Random(semilla)
    lv = [demanda_dia(_uniforme_abierto(rnd), False) for _ in range(_N_MUESTRAS)]
    sd = [demanda_dia(_uniforme_abierto(rnd), True) for _ in range(_N_MUESTRAS)]
    return (mean(lv), pstdev(lv)), (mean(sd), pstdev(sd))


def nivel_objetivo_canonico(nivel_servicio=None, periodo=None, demora=None,
                            semilla=None):
    ns = config.NIVEL_SERVICIO if nivel_servicio is None else nivel_servicio
    T = config.PERIODO_REVISION_DIAS if periodo is None else periodo
    L = (config.DEMORA_MIN + config.DEMORA_MAX) / 2 if demora is None else demora
    sem = config.SEMILLA_BASE if semilla is None else semilla
    (mu_lv, sd_lv), (mu_sd, sd_sd) = momentos_diarios(sem)
    proteccion = T + L                          # intervalo de protección
    n_lv = proteccion * 5 / 7                    # composición semanal
    n_sd = proteccion * 2 / 7
    mu = n_lv * mu_lv + n_sd * mu_sd
    var = n_lv * sd_lv ** 2 + n_sd * sd_sd ** 2
    z = NormalDist().inv_cdf(ns)
    return round(mu + z * sqrt(var))
```

- [ ] **Step 2: Tests**
```python
# tests/test_nivel_objetivo.py
from sim.nivel_objetivo import nivel_objetivo_canonico


def test_ca_positivo_y_razonable():
    ca = nivel_objetivo_canonico(0.95)
    assert 150 < ca < 400        # demanda ~24/día × ~10.5 días + seguridad


def test_ca_crece_con_el_nivel_de_servicio():
    assert nivel_objetivo_canonico(0.99) > nivel_objetivo_canonico(0.80)


def test_ca_crece_con_la_demora():
    assert nivel_objetivo_canonico(0.95, demora=6) > nivel_objetivo_canonico(0.95, demora=3)
```

- [ ] **Step 3: Correr y ver el CA elegido**
Run: `python3 -m pytest tests/test_nivel_objetivo.py -q && python3 -c "from sim.nivel_objetivo import nivel_objetivo_canonico as f; print('CA(0.95)=', f(0.95))"`
Expected: PASS; imprime un `CA` (~260–300). **Anotar el valor para el reporte.**

- [ ] **Step 4: Commit**
```bash
git add sim/nivel_objetivo.py tests/test_nivel_objetivo.py
git commit -m "feat: nivel objetivo CA canónico (μ_{T+L} + z·σ_{T+L})"
```

---

### Task 6: Métrica `sobrante_max`

**Files:**
- Modify: `sim/costos.py`
- Test: `tests/test_costos.py`

**Interfaces:**
- Produces: `metricas_replica(st)` ahora incluye `"sobrante_max"`.

- [ ] **Step 1: Modificar `metricas_replica`**
```python
def metricas_replica(st):
    fill = 1.0 - (st.perdidas_total / st.demanda_total) if st.demanda_total else 1.0
    pct = (st.n_dias - st.dias_con_quiebre) / st.n_dias if st.n_dias else 1.0
    sob = mean(st.sobrantes) if st.sobrantes else 0.0
    sob_max = max(st.sobrantes) if st.sobrantes else 0
    return {"fill_rate": fill, "pct_dias_sin_quiebre": pct,
            "sobrante_prom": sob, "sobrante_max": sob_max}
```

- [ ] **Step 2: Extender el test existente**
```python
# tests/test_costos.py::test_metricas (agregar al final)
    assert m["sobrante_max"] == 15      # max([5, 15])
```

- [ ] **Step 3: Correr**
Run: `python3 -m pytest tests/test_costos.py -q`
Expected: PASS.

- [ ] **Step 4: Commit**
```bash
git add sim/costos.py tests/test_costos.py
git commit -m "feat: métrica sobrante_max (pico de cámara)"
```

**🔲 CHECKPOINT BACHE B**

---

# BACHE C — Comparación y validación

### Task 7: Comparación situación actual vs Modelo A (diferencia apareada)

**Files:**
- Create: `sim/comparacion.py`, `tests/test_comparacion.py`

**Interfaces:**
- Consumes: `simular_replica` (Task 2), `politicas.*` (Task 4), `rng.secuencias_replica`, `rng.secuencia_pedido`, `costos_replica`, `metricas_replica`, `experimento._t`.
- Produces:
  - `correr_escenario(construir_politica, n_replicas, stock_inicial, h, p, K) -> (costos_tot: list[float], filas: list[dict])`
  - `resumen(costos_tot, filas) -> dict`
  - `diferencia_apareada(costos_a, costos_b) -> dict` con claves `dif_media`, `semi_ic`, `significativa`.

- [ ] **Step 1: Crear `sim/comparacion.py`**
```python
"""Compara dos escenarios de reposición con CRN y diferencia apareada.

La diferencia apareada Δ_r = costo_A,r − costo_B,r aprovecha la correlación
que induce el CRN: su IC es mucho más preciso que comparar IC marginales.
"""
import math
from statistics import mean, stdev
from sim.rng import secuencias_replica, secuencia_pedido
from sim.modelo import simular_replica
from sim.costos import costos_replica, metricas_replica
from sim.calendario import fechas_horizonte
from sim.experimento import _t
import config


def correr_escenario(construir_politica, n_replicas, stock_inicial, h, p, K):
    """Corre n réplicas con CRN. `construir_politica(us_pedido) -> politica`."""
    fechas = fechas_horizonte(config.FECHA_INICIO, config.HORIZONTE_DIAS)
    npm = config.HORIZONTE_DIAS // 7 + 2
    costos_tot, filas = [], []
    for r in range(n_replicas):
        us_d, us_dem = secuencias_replica(config.SEMILLA_BASE + r,
                                          config.HORIZONTE_DIAS, npm)
        us_ped = secuencia_pedido(config.SEMILLA_BASE + r, npm)
        politica = construir_politica(us_ped)
        st = simular_replica(None, fechas, us_d, us_dem, stock_inicial,
                             politica_pedido=politica)
        fila = costos_replica(st, h, p, K)
        fila.update(metricas_replica(st))
        fila["demanda_total"] = st.demanda_total
        costos_tot.append(fila["total"])
        filas.append(fila)
    return costos_tot, filas


def resumen(costos_tot, filas):
    x = mean(costos_tot)
    s = stdev(costos_tot) if len(costos_tot) > 1 else 0.0
    semi = _t(len(costos_tot) - 1) * s / math.sqrt(len(costos_tot)) \
        if len(costos_tot) > 1 else 0.0
    return {
        "costo_medio": x, "semi_ic": semi,
        "alm": mean(f["alm"] for f in filas),
        "vp": mean(f["vp"] for f in filas),
        "ped": mean(f["ped"] for f in filas),
        "fill": mean(f["fill_rate"] for f in filas),
        "pct_dias": mean(f["pct_dias_sin_quiebre"] for f in filas),
        "sobrante_prom": mean(f["sobrante_prom"] for f in filas),
        "sobrante_max": max(f["sobrante_max"] for f in filas),
    }


def diferencia_apareada(costos_a, costos_b):
    dif = [a - b for a, b in zip(costos_a, costos_b)]
    md = mean(dif)
    semi = _t(len(dif) - 1) * stdev(dif) / math.sqrt(len(dif)) if len(dif) > 1 else 0.0
    return {"dif_media": md, "semi_ic": semi,
            "significativa": (md - semi > 0 or md + semi < 0)}
```

- [ ] **Step 2: Tests**
```python
# tests/test_comparacion.py
from sim.comparacion import correr_escenario, resumen, diferencia_apareada
from sim.politicas import order_up_to, traza
from config import H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO


def test_crn_misma_demanda_entre_escenarios():
    a = correr_escenario(lambda u: order_up_to(260), 5, 367,
                         H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO)
    b = correr_escenario(lambda u: order_up_to(380), 5, 367,
                         H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO)
    assert [f["demanda_total"] for f in a[1]] == [f["demanda_total"] for f in b[1]]


def test_resumen_tiene_componentes():
    costos, filas = correr_escenario(lambda u: order_up_to(300), 5, 367,
                                     H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO)
    r = resumen(costos, filas)
    assert {"costo_medio", "alm", "vp", "ped", "sobrante_max"} <= set(r)


def test_diferencia_apareada_detecta_signo():
    # order-up-to 380 (sobre-stock) cuesta más que 260 -> dif (260-380) negativa
    a = correr_escenario(lambda u: order_up_to(260), 10, 367,
                         H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO)[0]
    b = correr_escenario(lambda u: order_up_to(380), 10, 367,
                         H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO)[0]
    d = diferencia_apareada(a, b)
    assert d["dif_media"] < 0 and d["significativa"]
```

- [ ] **Step 3: Correr**
Run: `python3 -m pytest tests/test_comparacion.py -q`
Expected: PASS.

- [ ] **Step 4: Commit**
```bash
git add sim/comparacion.py tests/test_comparacion.py
git commit -m "feat: comparación de escenarios con CRN y diferencia apareada"
```

---

### Task 8: Validación trace-driven de la trayectoria de stock

**Files:**
- Modify: `sim/validacion.py`
- Test: `tests/test_validacion.py`

**Interfaces:**
- Consumes: `simular_replica(..., politica_pedido, registro_stock)`, `politicas.traza`, `dataio.cargar_pedidos`.
- Produces: `validar_trayectoria_stock(pedidos_reales, stock_inicial, n_replicas=30) -> dict` con `error_medio`, `error_max`, `stock_sim_lunes`, `stock_real_lunes`.

- [ ] **Step 1: Agregar a `sim/validacion.py`**
```python
from sim.politicas import traza
from sim.calendario import es_lunes


def validar_trayectoria_stock(pedidos_reales, stock_inicial, n_replicas=30):
    """Corre la política trace-driven (pedidos reales) y compara el stock de
    los lunes simulado (promedio sobre réplicas) contra el stock real."""
    fechas = fechas_horizonte(config.FECHA_INICIO, len(pedidos_reales) * 7 + 14)
    cantidades = [q for _, q, _ in pedidos_reales]
    stock_real = [s for _, _, s in pedidos_reales]
    idx_lunes = [t for t, f in enumerate(fechas) if es_lunes(f)][:len(stock_real)]
    n_ped_max = len(cantidades) + 2
    acum = [0.0] * len(idx_lunes)
    for r in range(n_replicas):
        us_d, us_dem = secuencias_replica(config.SEMILLA_BASE + r, len(fechas), n_ped_max)
        reg = []
        simular_replica(None, fechas, us_d, us_dem, stock_inicial,
                        politica_pedido=traza(cantidades), registro_stock=reg)
        for i, t in enumerate(idx_lunes):
            acum[i] += reg[t]
    stock_sim = [a / n_replicas for a in acum]
    errores = [abs(stock_sim[i] - stock_real[i]) for i in range(len(stock_real))]
    return {"error_medio": mean(errores), "error_max": max(errores),
            "stock_sim_lunes": stock_sim, "stock_real_lunes": stock_real}
```
> Asegurar que `validacion.py` ya importa `secuencias_replica`, `simular_replica`, `fechas_horizonte`, `mean`, `config` (ya están). Agregar `from sim.calendario import es_lunes`.

- [ ] **Step 2: Test**
```python
# tests/test_validacion.py
from datetime import date
from sim.validacion import validar_trayectoria_stock


def test_validar_trayectoria_devuelve_errores_y_series():
    pedidos = [(date(2025, 8, 18), 150, 253), (date(2025, 8, 25), 150, 260),
               (date(2025, 9, 1), 150, 246)]
    out = validar_trayectoria_stock(pedidos, stock_inicial=367, n_replicas=5)
    assert out["error_medio"] >= 0
    assert len(out["stock_sim_lunes"]) == 3
    assert len(out["stock_real_lunes"]) == 3
```

- [ ] **Step 3: Correr**
Run: `python3 -m pytest tests/test_validacion.py -q`
Expected: PASS.

- [ ] **Step 4: Commit**
```bash
git add sim/validacion.py tests/test_validacion.py
git commit -m "feat: validación trace-driven de la trayectoria de stock"
```

**🔲 CHECKPOINT BACHE C** — correr `python3 -m pytest -q` completo (debe seguir todo verde).

---

# BACHE D — Salidas y documentación

### Task 9: CLI `comparacion` y `validacion` mejorado

**Files:**
- Modify: `run.py`

**Interfaces:**
- Consumes: `comparacion.*`, `nivel_objetivo.nivel_objetivo_canonico`, `politicas.*`, `dataio.cargar_pedidos`, `validacion.validar_trayectoria_stock`.

- [ ] **Step 1: Agregar `cmd_comparacion` a `run.py`**
```python
def cmd_comparacion(args):
    import config
    from sim.dataio import cargar_pedidos, cargar_stock_inicial
    from sim.politicas import order_up_to, traza, empirica, construir_pmf
    from sim.nivel_objetivo import nivel_objetivo_canonico
    from sim.comparacion import correr_escenario, resumen, diferencia_apareada
    pedidos = cargar_pedidos("data/pedidos_reales.csv")
    stock0 = cargar_stock_inicial("data/stock_inicial.txt")
    cantidades = [q for _, q, _ in pedidos]
    pmf = construir_pmf(cantidades)
    CA = nivel_objetivo_canonico()
    N = 50
    h, p, K = config.H_ALMACEN, config.P_VENTA_PERDIDA, config.K_PEDIDO
    actual = correr_escenario(lambda u: empirica(u, pmf), N, stock0, h, p, K)
    modeloA = correr_escenario(lambda u: order_up_to(CA), N, stock0, h, p, K)
    r_act, r_mod = resumen(*actual), resumen(*modeloA)
    dif = diferencia_apareada(actual[0], modeloA[0])
    print(f"CA canónico (servicio {config.NIVEL_SERVICIO}) = {CA}")
    print(f"Situación actual: costo {r_act['costo_medio']:.0f} ±{r_act['semi_ic']:.0f} "
          f"| fill {r_act['fill']:.3f} | sobrante prom {r_act['sobrante_prom']:.0f} "
          f"max {r_act['sobrante_max']:.0f}")
    print(f"Modelo A (CA={CA}): costo {r_mod['costo_medio']:.0f} ±{r_mod['semi_ic']:.0f} "
          f"| fill {r_mod['fill']:.3f} | sobrante prom {r_mod['sobrante_prom']:.0f} "
          f"max {r_mod['sobrante_max']:.0f}")
    print(f"Diferencia apareada (actual − Modelo A) = {dif['dif_media']:.0f} "
          f"±{dif['semi_ic']:.0f} -> {'SIGNIFICATIVA' if dif['significativa'] else 'no significativa'}")
```

- [ ] **Step 2: Reemplazar `cmd_validacion`** para incluir la trayectoria:
```python
def cmd_validacion(args):
    from sim.dataio import cargar_ventas, cargar_stock_inicial, cargar_pedidos
    from sim.validacion import comparar_politica_actual, validar_trayectoria_stock
    ventas = cargar_ventas("data/ventas_reales.csv")
    stock0 = cargar_stock_inicial("data/stock_inicial.txt")
    pedidos = cargar_pedidos("data/pedidos_reales.csv")
    print("Demanda agregada:", comparar_politica_actual(ventas, stock0))
    tray = validar_trayectoria_stock(pedidos, stock0)
    print(f"Trayectoria de stock (trace-driven): error medio "
          f"{tray['error_medio']:.0f} | error máx {tray['error_max']:.0f} empanadas")
```

- [ ] **Step 3: Registrar los subcomandos** (en el bloque `__main__`):
```python
    sub.add_parser("comparacion").set_defaults(func=cmd_comparacion)
    sub.add_parser("reporte").set_defaults(func=cmd_reporte)   # se crea en Task 10
```
> `cmd_reporte` se importa en Task 10; agregar esa línea recién al cerrar Task 10, o dejarla comentada hasta entonces.

- [ ] **Step 4: Correr de punta a punta**
Run: `python3 run.py comparacion`
Expected: imprime `CA canónico`, las dos líneas de escenario y la diferencia apareada (significativa).

- [ ] **Step 5: Commit**
```bash
git add run.py
git commit -m "feat: CLI comparacion (actual vs Modelo A) y validacion con trayectoria"
```

---

### Task 10: Reporte HTML autocontenido

**Files:**
- Create: `sim/reporte.py`
- Modify: `run.py` (`cmd_reporte`)

**Interfaces:**
- Consumes: `comparacion.*`, `nivel_objetivo`, `politicas`, `validacion`, `dataio`, `matplotlib`.
- Produces: `reporte.generar_html(ruta="results/reporte.html") -> str` (ruta escrita).

- [ ] **Step 1: Crear `sim/reporte.py`** (figuras matplotlib → base64 → un solo HTML):
```python
"""Genera un reporte HTML autocontenido (imágenes embebidas en base64).

Sin dependencias fuera de matplotlib (apt). Pensado para ver, analizar y
discutir los resultados de un vistazo.
"""
import base64
import io
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import config
from sim.dataio import cargar_pedidos, cargar_stock_inicial
from sim.politicas import order_up_to, empirica, traza, construir_pmf
from sim.nivel_objetivo import nivel_objetivo_canonico
from sim.comparacion import correr_escenario, resumen, diferencia_apareada
from sim.validacion import validar_trayectoria_stock


def _fig_a_base64(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _img(b64, alt):
    return f'<img alt="{alt}" src="data:image/png;base64,{b64}"/>'


def generar_html(ruta="results/reporte.html", n_replicas=50):
    os.makedirs("results", exist_ok=True)
    pedidos = cargar_pedidos("data/pedidos_reales.csv")
    stock0 = cargar_stock_inicial("data/stock_inicial.txt")
    cantidades = [q for _, q, _ in pedidos]
    pmf = construir_pmf(cantidades)
    CA = nivel_objetivo_canonico()
    h, p, K = config.H_ALMACEN, config.P_VENTA_PERDIDA, config.K_PEDIDO
    actual = correr_escenario(lambda u: empirica(u, pmf), n_replicas, stock0, h, p, K)
    modeloA = correr_escenario(lambda u: order_up_to(CA), n_replicas, stock0, h, p, K)
    r_act, r_mod = resumen(*actual), resumen(*modeloA)
    dif = diferencia_apareada(actual[0], modeloA[0])
    tray = validar_trayectoria_stock(pedidos, stock0)

    # Fig 1: costo comparado con IC
    fig1, ax1 = plt.subplots(figsize=(5, 4))
    ax1.bar(["Situación actual", f"Modelo A (CA={CA})"],
            [r_act["costo_medio"], r_mod["costo_medio"]],
            yerr=[r_act["semi_ic"], r_mod["semi_ic"]], capsize=6,
            color=["#c0504d", "#4f81bd"])
    ax1.set_ylabel("Costo total medio")
    ax1.set_title("Costo: actual vs Modelo A (IC 95%)")
    img_costo = _fig_a_base64(fig1)

    # Fig 2: validación trayectoria de stock
    fig2, ax2 = plt.subplots(figsize=(7, 4))
    ax2.plot(tray["stock_real_lunes"], "o-", label="real")
    ax2.plot(tray["stock_sim_lunes"], "s--", label="simulado (trace-driven)")
    ax2.set_xlabel("semana"); ax2.set_ylabel("stock del lunes")
    ax2.set_title("Validación: trayectoria de stock"); ax2.legend(); ax2.grid(True)
    img_tray = _fig_a_base64(fig2)

    # Fig 3: distribución del pedido actual
    fig3, ax3 = plt.subplots(figsize=(6, 4))
    vals = [v for v, _ in pmf]; probs = [pr for _, pr in pmf]
    ax3.bar([str(v) for v in vals], probs, color="#9bbb59")
    ax3.set_xlabel("cantidad pedida"); ax3.set_ylabel("frecuencia")
    ax3.set_title("Pedido real: múltiplos de 30, sin nivel objetivo")
    img_pmf = _fig_a_base64(fig3)

    sig = "SIGNIFICATIVA" if dif["significativa"] else "no significativa"
    html = f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<title>Inventario Caprese — Situación actual vs Modelo A</title>
<style>
body{{font-family:system-ui,Arial,sans-serif;max-width:900px;margin:2rem auto;
padding:0 1rem;color:#222;line-height:1.5}}
h1,h2{{color:#1f3b63}} table{{border-collapse:collapse;width:100%;margin:1rem 0}}
th,td{{border:1px solid #ccc;padding:.4rem .6rem;text-align:right}}
th:first-child,td:first-child{{text-align:left}} img{{max-width:100%;margin:1rem 0}}
.dest{{background:#eef4fb;padding:1rem;border-left:4px solid #4f81bd}}
</style></head><body>
<h1>Inventario de empanadas de Caprese</h1>
<p><b>Objetivo:</b> analizar cómo repone hoy la sucursal (heurística semanal, "a ojo")
y compararla con el <b>Modelo A canónico</b> (Pedido Variable, Momento Fijo: cada lunes
se pide hasta un nivel objetivo CA). Demanda y demora son aleatorias; se usan números
aleatorios comunes (CRN) e intervalos de confianza al 95%.</p>

<h2>La situación actual no sigue ningún modelo conocido</h2>
<p>Los pedidos reales son siempre múltiplos de 30 y casi no dependen del stock que ya hay
en cámara (correlación ≈ 0). Un order-up-to daría correlación ≈ −1. Por eso se acumula
stock y se satura el freezer.</p>
{_img(img_pmf, "distribución del pedido")}

<h2>Resultados ({n_replicas} réplicas, IC 95%)</h2>
<table>
<tr><th>Escenario</th><th>Costo medio</th><th>± IC</th><th>Almac.</th><th>Venta perdida</th>
<th>Pedido</th><th>Fill</th><th>Sobrante prom</th><th>Sobrante máx</th></tr>
<tr><td>Situación actual</td><td>{r_act['costo_medio']:.0f}</td><td>{r_act['semi_ic']:.0f}</td>
<td>{r_act['alm']:.0f}</td><td>{r_act['vp']:.0f}</td><td>{r_act['ped']:.0f}</td>
<td>{r_act['fill']:.3f}</td><td>{r_act['sobrante_prom']:.0f}</td><td>{r_act['sobrante_max']:.0f}</td></tr>
<tr><td>Modelo A (CA={CA})</td><td>{r_mod['costo_medio']:.0f}</td><td>{r_mod['semi_ic']:.0f}</td>
<td>{r_mod['alm']:.0f}</td><td>{r_mod['vp']:.0f}</td><td>{r_mod['ped']:.0f}</td>
<td>{r_mod['fill']:.3f}</td><td>{r_mod['sobrante_prom']:.0f}</td><td>{r_mod['sobrante_max']:.0f}</td></tr>
</table>
{_img(img_costo, "costo comparado")}
<p class="dest"><b>Diferencia apareada (actual − Modelo A): {dif['dif_media']:.0f} ± {dif['semi_ic']:.0f}</b>
— {sig}. Como se usa CRN, esta diferencia es la comparación estadísticamente correcta.</p>

<h2>Validación contra la realidad</h2>
<p>Alimentando los pedidos reales (trace-driven), la trayectoria de stock simulada sigue a
la real con un error medio de {tray['error_medio']:.0f} empanadas. Esto valida la dinámica
del inventario, no solo la demanda agregada.</p>
{_img(img_tray, "validación trayectoria")}

<h2>Conclusión</h2>
<p>El Modelo A con CA={CA} (nivel de servicio {config.NIVEL_SERVICIO:.0%}) ordena la
reposición y reduce el sobrante de cámara, manteniendo el servicio. Reemplazar el criterio
"a ojo" por un order-up-to fijo libera freezer para los sabores de alta rotación.</p>
</body></html>"""
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(html)
    return ruta
```

- [ ] **Step 2: Agregar `cmd_reporte` a `run.py`**
```python
def cmd_reporte(args):
    from sim.reporte import generar_html
    ruta = generar_html()
    print(f"Reporte -> {ruta}")
```
Y descomentar/añadir `sub.add_parser("reporte").set_defaults(func=cmd_reporte)`.

- [ ] **Step 3: Generar el reporte**
Run: `python3 run.py reporte && test -f results/reporte.html && echo OK`
Expected: imprime `Reporte -> results/reporte.html` y `OK`.

- [ ] **Step 4: Commit**
```bash
git add sim/reporte.py run.py
git commit -m "feat: reporte HTML autocontenido (actual vs Modelo A)"
```

**🔲 CHECKPOINT** — abrir `results/reporte.html` y revisar visualmente con el grupo.

---

### Task 11: Documentación (3 docs) y limpieza

**Files:**
- Create: `docs/ARQUITECTURA.md`
- Rewrite: `README.md`, `docs/TRABAJO-FINAL.md`
- Delete: `docs/ENTREGA-2-desarrollo.md`, `docs/PROXIMOS-PASOS.md`, `docs/UTN-Simulación-TPI1-Grupo_Farming Simulator 2008.md`

- [ ] **Step 1: `README.md`** — explicación simple para cualquiera: el problema del freezer; qué hace la simulación; los dos modelos (cómo piden hoy vs Modelo A); cómo correrlo (`preparar_datos`, `comparacion`, `validacion`, `reporte`, `pytest`); qué significan costo/fill/sobrante; cómo cambiar parámetros (apuntar a `config.py`). Lenguaje accesible, sin jerga sin explicar.

- [ ] **Step 2: `docs/ARQUITECTURA.md`** — mapa técnico: tabla de módulos (qué hace / cómo se usa / de qué depende), el bucle diario (recepción→demanda→venta→pedido), el flujo de datos (Excel→CSV→simulación→reporte), la inyección de políticas, y dónde tocar para cambiar cada cosa. Incorporar el diagrama de `docs/diagrama-replica.md`.

- [ ] **Step 3: `docs/TRABAJO-FINAL.md`** — reescribir las etapas afectadas:
  - Etapa 1 (objetivo): nuevo objetivo descriptivo/comparativo + evidencia de que la operación real no sigue ningún modelo (múltiplos de 30, corr≈0, picos de stock).
  - Etapa 3 (datos): agregar pedidos reales.
  - Etapa 6 (validación): trace-driven de la trayectoria de stock.
  - Etapa 8 (escenarios): situación actual vs Modelo A (CA canónico) con IC + diferencia apareada (reemplaza el barrido como protagonista; el barrido pasa a soporte).
  - Etapa 10 (conclusión): recomendación de migrar al Modelo A; el barrido queda como sensibilidad del costo vs CA.

- [ ] **Step 4: Borrar los .md duplicados**
```bash
git rm "docs/ENTREGA-2-desarrollo.md" "docs/PROXIMOS-PASOS.md" \
       "docs/UTN-Simulación-TPI1-Grupo_Farming Simulator 2008.md"
```
> Confirmar con el grupo que el `UTN-…` no es el nombre formal de entrega antes de borrar (su contenido ya está en `TRABAJO-FINAL.md`).

- [ ] **Step 5: Actualizar `CLAUDE.md`** (sección "Documentos clave" y "Correr") para reflejar los 3 docs, el comando `comparacion`/`reporte` y el nuevo objetivo.

- [ ] **Step 6: Suite completa + commit**
Run: `python3 -m pytest -q`
Expected: todo verde.
```bash
git add README.md docs/ARQUITECTURA.md docs/TRABAJO-FINAL.md CLAUDE.md
git commit -m "docs: README simple, ARQUITECTURA técnica y TRABAJO-FINAL reescrito; limpieza de borradores"
```

**🔲 CHECKPOINT BACHE D / FINAL** — revisión integral con el grupo; decidir merge a `main`.

---

## Self-Review (cobertura del spec)

- §3 dos modelos → Tasks 4 (políticas), 5 (CA), 7 (comparación). ✓
- §4 arquitectura/módulos → Tasks 1–10. ✓
- §5 config → Task 1. ✓
- §6 datos → Task 3. ✓
- §7 metodología (CRN, IC, diferencia apareada) → Task 7. ✓
- §8 CA canónico → Task 5. ✓
- §9 métricas (sobrante_max, componentes) → Task 6 + `resumen` en Task 7. ✓
- §10 validación trace-driven → Task 8. ✓
- §11 reporte HTML → Task 10. ✓
- §12 docs (3 + borrados) → Task 11. ✓
- §13 tests → cada task incluye sus tests. ✓
- §14 YAGNI (Modelo B fuera) → no se implementa. ✓
