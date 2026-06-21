from statistics import median
from sim.experimento import barrido
from sim.comparacion import correr_escenario, resumen
from sim.politicas import order_up_to
from sim.nivel_objetivo import nivel_objetivo_canonico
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


def sensibilidad_costo_unitario(costos_unitarios, n_replicas=20):
    """Cómo cambia la brecha actual vs Modelo A al variar el costo unitario de
    transferencia `c` (confidencial): la venta perdida es `p = PRECIO_VENTA − c`.

    Devuelve {c: {"actual": costo, "modelo_a": costo}}.
    """
    pedidos = cargar_pedidos("data/pedidos_reales.csv")
    stock0 = cargar_stock_inicial("data/stock_inicial.txt")
    obj_actual = round(median([s + q for _, q, s in pedidos
                               if s + q <= config.UMBRAL_ATIPICO]))  # de-facto JyQ ~664
    CA = nivel_objetivo_canonico()
    h, K = config.H_ALMACEN, config.K_PEDIDO
    out = {}
    for c in costos_unitarios:
        p = config.PRECIO_VENTA - c
        act = correr_escenario(lambda u: order_up_to(obj_actual), n_replicas, stock0, h, p, K)
        mod = correr_escenario(lambda u: order_up_to(CA), n_replicas, stock0, h, p, K)
        out[c] = {"actual": resumen(*act)["costo_medio"],
                  "modelo_a": resumen(*mod)["costo_medio"]}
    return out
