from statistics import median
from sim.experimento import barrido
from sim.comparacion import correr_escenario, resumen
from sim.politicas import order_up_to
from sim.dataio import cargar_pedidos, cargar_stock_inicial
import config


def optimo_por_ratio(ratios, S_niveles, n_replicas, h_base):
    """S de costo mínimo para distintas razones p/h (robustez del nivel objetivo)."""
    out = {}
    for ratio in ratios:
        p = ratio * h_base
        res = barrido(S_niveles, n_replicas, h_base, p, config.K_PEDIDO)
        out[ratio] = min(res, key=lambda S: res[S]["media_total"])
    return out


def sensibilidad_h(multiplicadores, n_replicas=50):
    """Sensibilidad al costo de mantenimiento `h` leído como **precio sombra**.

    Se ancla a `H_CAPITAL` (0.66, solo capital). ×1 = capital puro; ×10 = 6.6 = el
    costo operativo ADOPTADO (capital + sombra de surtido). Re-costea la comparación
    actual (~383) vs Modelo A (óptimo adoptado 280) para `H_CAPITAL × multiplicador`,
    documentando el camino que justifica adoptar h=6.6.

    Cada multiplicador equivale a una **tasa anual implícita** `i = h·365/c`, que
    le da nombre económico al escenario: x1≈30% (capital financiero, el piso), x2≈60%
    (capital de trabajo de un comercio), x5≈150% y x10≈300% = el valor adoptado (van
    incorporando el margen de rotación que ese capital dejó de ganar en otro sabor).

    Como ambas políticas dan 100% de servicio, la diferencia es puro capital
    inmovilizado: muestra si la conclusión (Modelo A más magro) aguanta o se
    amplifica al penalizar más el sobre-stock.

    Devuelve {mult: {...}} con `i_anual` por escenario.
    """
    from sim.escenarios import correr_estudio
    out = {}
    for m in multiplicadores:
        h = config.H_CAPITAL * m
        est = correr_estudio(n_replicas=n_replicas, h=h)
        act, mod, dif = est["actual"], est["modelo_a"], est["dif"]
        out[m] = {
            "h": h,
            "i_anual": h * 365 / config.COSTO_UNITARIO,   # tasa implícita: h = i·c/365
            "actual": act["costo_medio"], "alm_actual": act["alm"],
            "modelo_a": mod["costo_medio"], "alm_modelo": mod["alm"],
            "dif_media": dif["dif_media"], "semi_ic": dif["semi_ic"],
            "significativa": dif["significativa"],
            "pct": 100.0 * dif["dif_media"] / act["costo_medio"] if act["costo_medio"] else 0.0,
        }
    return out


def optimo_s_por_h(multiplicadores, S_niveles=None, n_replicas=50):
    """Nivel objetivo de costo mínimo barriendo una grilla fina de S, para cada
    precio sombra de H (= `H_CAPITAL × multiplicador`; ×1=0.66 capital, ×10=6.6 adoptado).

    Se deja que el óptimo se mueva libremente: a mayor H, el óptimo se corre hacia
    abajo (penalizar más el colchón abarata pedir menos) — de 330 (capital) a 280
    (operativo adoptado). La venta perdida `p` se mantiene fija (PVP−c=650); el
    barrido usa CRN entre niveles (mismas semillas).

    Devuelve {mult: {h, i_anual, S_opt, costo_opt, fill_opt, semi_opt, curva}}.
    """
    if S_niveles is None:
        S_niveles = list(range(260, 401, 10))
    stock0 = cargar_stock_inicial("data/stock_inicial.txt")
    p, K = config.P_VENTA_PERDIDA, config.K_PEDIDO
    out = {}
    for m in multiplicadores:
        h = config.H_CAPITAL * m
        res = barrido(S_niveles, n_replicas, h, p, K, stock_inicial=stock0)
        S_opt = min(res, key=lambda S: res[S]["media_total"])
        out[m] = {
            "h": h, "i_anual": h * 365 / config.COSTO_UNITARIO,
            "S_opt": S_opt, "costo_opt": res[S_opt]["media_total"],
            "fill_opt": res[S_opt]["fill_prom"], "semi_opt": res[S_opt]["semi_ic"],
            "curva": {S: res[S]["media_total"] for S in S_niveles},
        }
    return out


def sensibilidad_costo_unitario(costos_unitarios, n_replicas=20):
    """Cómo cambia la brecha actual vs Modelo A al variar el costo unitario de
    transferencia `c` (confidencial): la venta perdida es `p = PRECIO_VENTA − c`.

    Devuelve {c: {"actual": costo, "modelo_a": costo}}.
    """
    pedidos = cargar_pedidos("data/pedidos_reales.csv")
    stock0 = cargar_stock_inicial("data/stock_inicial.txt")
    obj_actual = round(median([s + q for _, q, s in pedidos if s + q <= 500]))  # de-facto ~383
    CA = config.CA_MODELO_A
    h, K = config.H_ALMACEN, config.K_PEDIDO
    out = {}
    for c in costos_unitarios:
        p = config.PRECIO_VENTA - c
        act = correr_escenario(lambda u: order_up_to(obj_actual, config.LOTE_PEDIDO), n_replicas, stock0, h, p, K)
        mod = correr_escenario(lambda u: order_up_to(CA, config.LOTE_PEDIDO), n_replicas, stock0, h, p, K)
        out[c] = {"actual": resumen(*act)["costo_medio"],
                  "modelo_a": resumen(*mod)["costo_medio"]}
    return out
