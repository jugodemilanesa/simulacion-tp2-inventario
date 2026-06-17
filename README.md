# TP2 Simulación — Inventario de empanadas de Caprese

Trabajo Práctico Integrador N°2 de **Simulación** — UTN FRRe, 2026.
Cátedra Vecchi / Aquino. Grupo *Farming Simulator 2008*. Continúa el caso del TP1.

---

## 1. El problema

Una sucursal de "Central de Pizzas y Empanadas" (Resistencia) vende empanadas de
Caprese, un producto de **baja rotación**. El local repone stock **una vez por
semana**; cuando llega el pedido siguiente todavía le sobran empanadas viejas, que
ocupan un freezer limitado (**costo de oportunidad**). Si se queda corto, pierde
ventas (no hay backorder: el cliente que no encuentra la empanada se va).

**Objetivo del estudio:** encontrar el **nivel objetivo de stock `S`** (política
*order-up-to*) que **minimiza el costo total** = almacenamiento + venta perdida +
costo de pedido.

> Hoy la sucursal trabaja con un umbral implícito de **S = 380** empanadas. Ese
> valor se usa como **referencia** en todo el estudio: medimos cuánto cuesta la
> política actual y cuánto se ahorraría con el `S` óptimo.

---

## 2. Modelo de simulación

Simulación **terminal** (horizonte finito), eventos a paso fijo `Δt = 1 día`.

| Elemento | Decisión |
|---|---|
| Horizonte | **245 días** (15/08/2025 → 17/04/2026, ventana de datos del TP1) |
| Política | Revisión periódica semanal. **Lunes** se pide `Q = máx(0, S − stock)` |
| Recepción | El pedido llega en `t + demora` |
| Venta | **Venta perdida**: `venta = mín(demanda, stock)` |
| Demanda L–V | Fisk (log-logística) `c=6.16, β=35.9, loc=−13.3` |
| Demanda S–D | Fisk `c=5.48, β=27.1, loc=−4.4` |
| Demora de entrega | Uniforme discreta `{3, 4}` días |

Las distribuciones provienen de los **ajustes del TP1** (no se recalculan). La Fisk
se muestrea por **transformada inversa**: `x = loc + β·(u/(1−u))^(1/c)`.

### Secuencia diaria (`sim/modelo.py`)
1. **Recepción** de pedidos que vencen hoy (se registra el sobrante previo a reponer).
2. **Demanda** del día (según sea finde o día de semana).
3. **Venta** = mín(demanda, stock); el faltante es venta perdida.
4. **Emisión** de pedido si es lunes (después de vender).
5. **Acumulación** del inventario de fin de día (para el costo de almacenamiento).

### Costos (`sim/costos.py`)
```
costo_total = h · Σ(stock diario) + p · Σ(perdidas) + K · nº_pedidos
```
Valores representativos: `h = 1.0` $/empanada/día, `p = 50.0` $/empanada perdida,
`K = 200.0` $/pedido. La razón `p/h` se explora por sensibilidad (sección 6).

---

## 3. Reproducibilidad y CRN

Toda la aleatoriedad deriva de `SEMILLA_BASE = 12345` (`config.py`). Cada réplica `r`
usa la semilla `SEMILLA_BASE + r`, con **dos streams independientes**: demanda y
demora (`sim/rng.py`). Esto da **Números Aleatorios Comunes (CRN)**: dos niveles de
`S` distintos comparten exactamente la misma historia de demanda/demora por réplica,
de modo que las diferencias de costo entre niveles son atribuibles a `S` y no al
ruido. El test `test_crn_misma_historia_distinto_S` lo verifica.

---

## 4. Diseño experimental y tamaño de muestra N

El experimento barre `S ∈ {240, 260, …, 420}` y elige el de menor costo medio. Para
que las comparaciones sean confiables se exige una **semi-amplitud relativa del IC
95% ≤ 5%** en cada nivel.

### Cálculo afinado de N (`sim/experimento.py`)

El tamaño de muestra se obtiene con la fórmula clásica a partir de un **piloto**:

```
N = ( t(n0−1, 0.95) · s / (precisión_rel · x̄) )²
```

**Refinamiento clave:** en vez de pilotear un único nivel central, se corre un
piloto de `PILOTO_REPLICAS = 10` en **todos** los niveles (`piloto_por_nivel`) y se
calcula el `N` requerido en cada uno (`calcular_n_por_nivel`). Se adopta el
**máximo** (escenario de peor varianza).

> **Por qué importa:** la varianza del costo es muy heterogénea. Los niveles de `S`
> alto nunca quiebran → costo casi determinista (varianza baja). Los niveles de `S`
> bajo sí quiebran → costo muy disperso. Pilotear solo el centro (S=340, varianza
> atípicamente baja) **subestima** el N. El piloto por nivel detecta que **S=240
> necesita N=21** mientras al resto le alcanza N=10, y adopta **N=21**. Así la
> precisión ≤5% se cumple en *todo* el barrido, no solo en el nivel piloteado.

---

## 5. Resultados

Salida de `python3 run.py experimento` (semilla 12345, N=21):

| S | Costo medio | ±IC 95% | Fill rate | % días sin quiebre | Sobrante prom. |
|---:|---:|---:|---:|---:|---:|
| 240 | 43.272 | ±1.700 | 0,959 | 0,943 | 26,8 |
| **260** | **40.734** | ±1.170 | 0,980 | 0,970 | 38,9 |
| 280 | 41.345 | ±742 | 0,991 | 0,985 | 55,7 |
| 300 | 44.236 | ±507 | 0,997 | 0,994 | 76,4 |
| 320 | 48.179 | ±512 | 0,999 | 0,998 | 95,6 |
| 340 | 52.725 | ±569 | 1,000 | 1,000 | 115,0 |
| 360 | 57.481 | ±574 | 1,000 | 1,000 | 134,4 |
| **380** | **62.252** | ±573 | 1,000 | 1,000 | 153,8 |
| 400 | 67.023 | ±572 | 1,000 | 1,000 | 173,2 |
| 420 | 71.795 | ±572 | 1,000 | 1,000 | 192,7 |

- **S óptimo = 260** → costo medio **40.734**, con fill rate 98,0% y 97,0% de días
  sin quiebre.
- **Política actual S = 380** → costo medio **62.252** con 100% de servicio, pero a
  costa de un sobrante medio de ~154 empanadas inmovilizadas. El óptimo **ahorra
  ≈34,6%** sacrificando solo ~2% de fill rate.

Figura con barras de error y ambas marcas (óptimo y política actual):
`results/costo_vs_S.png`. Datos crudos: `results/barrido.csv`.

---

## 6. Análisis de sensibilidad

El `S` óptimo depende de la razón `p/h` (cuánto pesa una venta perdida frente al
almacenamiento). `python3 run.py sensibilidad` recorre `p/h ∈ {10, 50, 100}`:

| p/h | S óptimo |
|---:|---:|
| 10 | 240 |
| 50 | 260 |
| 100 | 280 |

Patrón **monótono y robusto**: cuanto más caro es quedarse sin stock, más conviene
subir `S`. Aun en el caso más penalizado (p/h=100) el óptimo (280) queda **muy por
debajo** del umbral actual de 380, lo que confirma el sobre-stock.

---

## 7. Validación

Datos reales del local (Caprese, 15/08/2025 → 17/04/2026). Los Excel originales
(`data/*.xlsx`) se convierten a CSV con `python3 preparar_datos.py`, que genera:

- `ventas_reales.csv` (`fecha,vendidas`) — 246 días, 5.926 uds vendidas
- `demoras_reales.csv` (`fecha_pedido,dias_demora`) — 43 pedidos
- `stock_inicial.txt` — stock al 15/08/2025 = **367** (stock del primer lunes +
  ventas de los días previos 15–17/08)

### 7.1 Validación de la demanda

`python3 run.py validacion` simula la política actual (S=380) y contrasta las ventas
totales contra la realidad:

| | Real | Simulado (S=380, 30 réplicas) |
|---|---:|---:|
| Ventas totales | **5.926** | **5.918** (rango 5.622–6.302) |
| Diferencia relativa | — | **0,13 %** |

El total real cae **dentro del rango simulado** y a 0,13 % de la media → el modelo de
demanda (Fisk del TP1) reproduce la realidad. *Matiz:* con S=380 el modelo no quiebra,
así que la comparación valida sobre todo la demanda total agregada.

### 7.2 Validación de la demora — observación y decisión

La demora real observada (43 pedidos) fue:

| Demora | Frecuencia real | Modelo `Uniforme{3,4}` |
|---:|---:|---:|
| 3 días | 18 (41,9 %) | 50 % |
| 4 días | 21 (48,8 %) | 50 % |
| 5 días | 4 (9,3 %) | — |

**Observación:** aparece una cola de 5 días que el modelo no contempla. Los **4 casos**
de 5 días se concentran en **Navidad/Año Nuevo** (07, 19 y 26/12/2025 y 12/01/2026),
es decir, son **atípicos** por el cierre logístico de las fiestas. Se decide
**dejarlos de lado** y mantener la `Uniforme{3,4}`: excluida esa cola, la distribución
real es **46,2 % / 53,8 %**, prácticamente la uniforme supuesta. La demora queda así
**validada** para la operación normal.

> Las **pruebas de números pseudoaleatorios** ya están hechas por el grupo en Excel y
> no se reimplementan acá.

---

## 8. Cómo correr

```bash
# Dependencias (no hay pip en el entorno → solo stdlib + apt):
apt-get install -y python3-pytest python3-matplotlib

# Tests:
python3 -m pytest -v

# Preparar datos reales (Excel -> CSV) antes de validar:
python3 preparar_datos.py

# Experimentos:
python3 run.py experimento     # piloto por nivel + barrido + figura
python3 run.py sensibilidad    # S óptimo por razón p/h
python3 run.py validacion      # contra datos reales (requiere data/*.csv)
```

---

## 9. Estructura del proyecto

```
config.py              parámetros del modelo, costos, semilla, S_ACTUAL=380
run.py                 CLI: experimento | sensibilidad | validacion
preparar_datos.py      conversor de los Excel reales a CSV (stdlib)
sim/
  rng.py               streams pseudoaleatorios (CRN, dos streams)
  demanda.py           Fisk por transformada inversa
  calendario.py        finde / lunes / horizonte de fechas
  modelo.py            simulación de una réplica (paso diario)
  costos.py            costos y métricas (fill rate, % días OK, sobrante)
  experimento.py       réplicas, cálculo de N por nivel, barrido, IC
  sensibilidad.py      S óptimo por razón p/h
  validacion.py        comparación contra datos reales
  dataio.py            carga de CSV reales y export de resultados
tests/                 22+ tests (pytest)
results/               barrido.csv + costo_vs_S.png + diagrama_replica.png
docs/                  producción del grupo (entregables, borradores, diagramas)
bibliografia/          material de referencia (libros, consigna, extractos)
```

---

## 10. Decisiones de modelado (cerradas)

- Δt = 1 día; simulación terminal de 245 días.
- Venta perdida (no backorder); pedidos los lunes.
- Distribuciones del TP1 (no se recalculan).
- CRN entre escenarios; N por réplicas con semi-amplitud relativa ≤5% (95%).
- Costos representativos + sensibilidad en `p/h`.
- No se usa ProModel (el libro es solo referencia metodológica).
