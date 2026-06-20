from sim.experimento import barrido
from sim.comparacion import correr_escenario, resumen
from sim.politicas import order_up_to, objetivo_ruidoso, construir_pmf
from sim.nivel_objetivo import nivel_objetivo_canonico
from sim.dataio import cargar_pedidos, cargar_stock_inicial
import config


def optimo_por_ratio(ratios, S_niveles, n_replicas, h_base):
    out = {}
    for ratio in ratios:
        p = ratio * h_base
        res = barrido(S_niveles, n_replicas, h_base, p, config.K_PEDIDO)
        S_opt = min(res, key=lambda S: res[S]["media_total"])
        out[ratio] = S_opt
    return out


def sensibilidad_descarte(capacidades, costos_descarte, n_replicas=20):
    """Evalúa cómo cambian los costos del actual y del Modelo A al variar las
    DECISIONES DELIBERADAS de capacidad de freezer y costo de descarte.

    Devuelve {(capacidad, costo_descarte): {"actual": costo, "modelo_a": costo}}.
    El Modelo A no depende de estos parámetros (nunca descarta) → sirve de control.
    """
    pedidos = cargar_pedidos("data/pedidos_reales.csv")
    stock0 = cargar_stock_inicial("data/stock_inicial.txt")
    pmf_obj = construir_pmf([s + q for _, q, s in pedidos])   # objetivos (order-up-to ruidoso)
    CA = nivel_objetivo_canonico()
    h, p, K = config.H_ALMACEN, config.P_VENTA_PERDIDA, config.K_PEDIDO
    out = {}
    for cap in capacidades:
        for cd in costos_descarte:
            emp = correr_escenario(lambda u: objetivo_ruidoso(u, pmf_obj), n_replicas, stock0,
                                   h, p, K, capacidad=cap, c_desc=cd)
            mod = correr_escenario(lambda u: order_up_to(CA), n_replicas, stock0,
                                   h, p, K, capacidad=cap, c_desc=cd)
            out[(cap, cd)] = {"actual": resumen(*emp)["costo_medio"],
                              "modelo_a": resumen(*mod)["costo_medio"]}
    return out
