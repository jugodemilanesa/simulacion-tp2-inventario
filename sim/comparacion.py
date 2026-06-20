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


def correr_escenario(construir_politica, n_replicas, stock_inicial, h, p, K,
                     capacidad=None, c_desc=0.0):
    """Corre n réplicas con CRN. `construir_politica(us_pedido) -> politica`.

    `capacidad` (freezer) y `c_desc` (costo por empanada descartada) modelan el
    desperdicio del excedente; con `capacidad=None` no hay descarte.
    """
    fechas = fechas_horizonte(config.FECHA_INICIO, config.HORIZONTE_DIAS)
    npm = config.HORIZONTE_DIAS // 7 + 2
    costos_tot, filas = [], []
    for r in range(n_replicas):
        us_d, us_dem = secuencias_replica(config.SEMILLA_BASE + r,
                                          config.HORIZONTE_DIAS, npm)
        us_ped = secuencia_pedido(config.SEMILLA_BASE + r, npm)
        politica = construir_politica(us_ped)
        st = simular_replica(None, fechas, us_d, us_dem, stock_inicial,
                             politica_pedido=politica, capacidad=capacidad)
        fila = costos_replica(st, h, p, K, c_desc)
        fila.update(metricas_replica(st))
        fila["demanda_total"] = st.demanda_total
        fila["descartes"] = st.descartes_total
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
        "desc": mean(f["desc"] for f in filas),
        "descartes": mean(f.get("descartes", 0) for f in filas),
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
