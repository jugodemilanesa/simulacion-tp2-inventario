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
