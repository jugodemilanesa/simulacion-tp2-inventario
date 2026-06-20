from statistics import mean
from sim.rng import secuencias_replica
from sim.modelo import simular_replica
from sim.calendario import fechas_horizonte
from sim.politicas import traza
from sim.calendario import es_lunes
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


def validar_trayectoria_stock(pedidos_reales, stock_inicial, n_replicas=30,
                              capacidad=None):
    """Corre la política trace-driven (pedidos reales) y compara el stock de
    los lunes simulado (promedio sobre réplicas) contra el stock real.

    `pedidos_reales` = lista [(fecha_lunes, cantidad, stock_ese_dia)].
    `capacidad` = capacidad de freezer (descarte del excedente); None = sin tope.
    """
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
                        politica_pedido=traza(cantidades), registro_stock=reg,
                        capacidad=capacidad)
        for i, t in enumerate(idx_lunes):
            acum[i] += reg[t]
    stock_sim = [a / n_replicas for a in acum]
    errores = [abs(stock_sim[i] - stock_real[i]) for i in range(len(stock_real))]
    return {"error_medio": mean(errores), "error_max": max(errores),
            "stock_sim_lunes": stock_sim, "stock_real_lunes": stock_real}
