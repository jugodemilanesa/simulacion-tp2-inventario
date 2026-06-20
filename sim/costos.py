from statistics import mean


def costos_replica(st, h, p, K, c_desc=0.0):
    alm = h * st.dias_inventario
    vp = p * st.perdidas_total
    ped = K * st.n_pedidos
    desc = c_desc * st.descartes_total
    return {"alm": alm, "vp": vp, "ped": ped, "desc": desc,
            "total": alm + vp + ped + desc}


def metricas_replica(st):
    fill = 1.0 - (st.perdidas_total / st.demanda_total) if st.demanda_total else 1.0
    pct = (st.n_dias - st.dias_con_quiebre) / st.n_dias if st.n_dias else 1.0
    sob = mean(st.sobrantes) if st.sobrantes else 0.0
    sob_max = max(st.sobrantes) if st.sobrantes else 0
    return {"fill_rate": fill, "pct_dias_sin_quiebre": pct,
            "sobrante_prom": sob, "sobrante_max": sob_max}
