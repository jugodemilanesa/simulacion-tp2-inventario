from statistics import median
from sim.experimento import barrido
from sim.comparacion import correr_escenario, resumen, diferencia_apareada
from sim.politicas import order_up_to
from sim.nivel_objetivo import nivel_objetivo_canonico
from sim.nivel_servicio import nivel_por_servicio
from sim.dataio import cargar_pedidos, cargar_stock_inicial
import config

# Grilla de S para el barrido de α: arranca en 0 (nunca stockear) para que el
# óptimo pueda colapsar cuando la sustitución abarata el quiebre, y llega hasta
# el CA actual (~1220). Más fina y más baja que S_NIVELES (que asume p alto).
_S_NIVELES_ALPHA = list(range(0, 1351, 50))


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


def sensibilidad_alpha(alphas, n_replicas=15, S_niveles=None):
    """Sensibilidad a la TASA DE SUSTITUCIÓN α.

    Si el cliente que no encuentra JyQ reemplaza por otro sabor (todos cuestan
    igual → Δmargen=0), el quiebre no es venta perdida pura: solo se pierde la
    fracción (1−α) que se va sin comprar. Entonces la penalización efectiva es

        p_eff = (1 − α) · (PVP − c)         # con α=0 recupera el caso base (650)

    Para cada α se vuelve a buscar el óptimo del Modelo A como el S de COSTO
    MÍNIMO del barrido (empírico, no por fórmula normal), porque al bajar p el
    nivel objetivo racional baja. El objetivo de-facto "actual" NO depende de α
    (el local stockea igual), así que la comparación muestra cómo se erosiona —
    o se invierte — la ventaja del Modelo A a medida que sustituir abarata el
    quiebre. Comparación con CRN + diferencia apareada (la correcta).

    Devuelve {α: {p_eff, S_opt, fill_opt, servicio_formula, CA_formula,
                  actual, modelo_a, ahorro_pct, dif, significativa}}.
    """
    niveles = _S_NIVELES_ALPHA if S_niveles is None else S_niveles
    pedidos = cargar_pedidos("data/pedidos_reales.csv")
    stock0 = cargar_stock_inicial("data/stock_inicial.txt")
    obj_actual = round(median([s + q for _, q, s in pedidos
                               if s + q <= config.UMBRAL_ATIPICO]))  # de-facto 785
    h, K = config.H_ALMACEN, config.K_PEDIDO
    out = {}
    for a in alphas:
        p_eff = (1.0 - a) * config.P_VENTA_PERDIDA
        # Óptimo empírico del Modelo A para este p_eff.
        res = barrido(niveles, n_replicas, h, p_eff, K, stock0)
        S_opt = min(res, key=lambda S: res[S]["media_total"])
        # Fractil crítico (cross-check por fórmula, mismo criterio que el base).
        serv = p_eff / (p_eff + h) if p_eff + h > 0 else 0.0
        serv_c = min(max(serv, 1e-4), 0.9999)
        CA_f = nivel_objetivo_canonico(nivel_servicio=serv_c)
        # Actual (fijo) vs Modelo A (S_opt), apareado con CRN.
        act = correr_escenario(lambda u: order_up_to(obj_actual),
                               n_replicas, stock0, h, p_eff, K)
        mod = correr_escenario(lambda u: order_up_to(S_opt),
                               n_replicas, stock0, h, p_eff, K)
        r_act, r_mod = resumen(*act), resumen(*mod)
        dif = diferencia_apareada(act[0], mod[0])
        ahorro = (100.0 * (r_act["costo_medio"] - r_mod["costo_medio"])
                  / r_act["costo_medio"]) if r_act["costo_medio"] else 0.0
        out[a] = {
            "p_eff": p_eff, "S_opt": S_opt,
            "fill_opt": res[S_opt]["fill_prom"],
            "servicio_formula": serv_c, "CA_formula": CA_f,
            "actual": r_act["costo_medio"], "modelo_a": r_mod["costo_medio"],
            "ahorro_pct": ahorro,
            "dif": dif["dif_media"], "significativa": dif["significativa"],
        }
    return out


def sensibilidad_servicio(sigma, alphas, n_replicas=15, S_niveles=None):
    """Modelo A por restricción de servicio, barriendo la tasa de sustitución α.

    Para cada α: el fill propio requerido es fill_requerido(σ, α), y S_serv es el
    mínimo S que lo cumple (minimizando h+K, sin precio del quiebre). Se compara
    contra el escenario ACTUAL de-facto (785), que también se beneficia de la
    sustitución: su servicio de cara al cliente es fill_actual + α·(1−fill_actual).
    Por encima del α umbral, el actual ya cumple σ y el stock extra no compra
    servicio. fill_actual se mide una sola vez (es físico, no depende de α).

    Devuelve {α: {fill_requerido, S_serv, fill_logrado, costo_hk, alcanzado,
                  serv_cliente_actual, actual_cumple}}.
    """
    niveles = _S_NIVELES_ALPHA if S_niveles is None else S_niveles
    pedidos = cargar_pedidos("data/pedidos_reales.csv")
    stock0 = cargar_stock_inicial("data/stock_inicial.txt")
    obj_actual = round(median([s + q for _, q, s in pedidos
                               if s + q <= config.UMBRAL_ATIPICO]))  # 785
    h, K = config.H_ALMACEN, config.K_PEDIDO
    # Fill físico del actual, una sola vez (con p=0: el fill no depende de p).
    act = correr_escenario(lambda u: order_up_to(obj_actual),
                           n_replicas, stock0, h, 0.0, K)
    fill_actual = resumen(*act)["fill"]
    out = {}
    for a in alphas:
        nv = nivel_por_servicio(sigma, a, niveles, n_replicas, h, K, stock0)
        serv_cliente = fill_actual + a * (1.0 - fill_actual)
        nv["serv_cliente_actual"] = serv_cliente
        nv["actual_cumple"] = serv_cliente >= sigma
        out[a] = nv
    return out
