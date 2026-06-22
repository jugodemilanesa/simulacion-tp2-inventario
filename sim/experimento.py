import math
from statistics import mean, stdev
from sim.rng import secuencias_replica
from sim.modelo import simular_replica
from sim.costos import costos_replica, metricas_replica
from sim.calendario import fechas_horizonte
from sim.politicas import order_up_to
import config

# t de Student aprox (95%) por gl; fallback 1.96 para gl grande
_T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365,
        8: 2.306, 9: 2.262, 10: 2.228, 15: 2.131, 20: 2.086, 30: 2.042,
        60: 2.000, 120: 1.980}


def _t(gl, confianza=0.95):
    if confianza != 0.95:
        return 1.96
    if gl in _T95:
        return _T95[gl]
    for k in sorted(_T95):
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
        st = simular_replica(None, fechas, us_d, us_dem, stock_inicial,
                             politica_pedido=order_up_to(S, config.LOTE_PEDIDO))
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


def piloto_por_nivel(S_niveles, n_piloto, h, p, K, stock_inicial=None):
    """Corre n_piloto réplicas en CADA nivel S y devuelve {S: [costos_totales]}.

    A diferencia de pilotear un único nivel, esto expone la heterogeneidad de
    varianza del barrido: los niveles de S bajo (con quiebres) son mucho más
    dispersos que los de S alto (sin quiebres), y son los que mandan en el N.
    """
    return {S: [f["total"] for f in correr_replicas(S, n_piloto, h, p, K,
                                                     stock_inicial)]
            for S in S_niveles}


def calcular_n_por_nivel(costos_por_nivel, precision_rel, confianza=0.95):
    """N requerido por nivel + N global conservador (el máximo sobre niveles).

    Tomar el máximo garantiza la semi-amplitud relativa objetivo en TODOS los
    niveles, no solo en el piloteado: el escenario de peor varianza fija el N.
    """
    n_por_nivel = {S: calcular_n(cs, precision_rel, confianza)
                   for S, cs in costos_por_nivel.items()}
    return n_por_nivel, max(n_por_nivel.values())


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
