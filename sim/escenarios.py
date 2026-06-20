"""Orquestación del estudio: corre los escenarios y arma los resultados.

Centraliza el armado del estudio (CA canónico + 3 escenarios) para que el CLI y
el reporte HTML compartan exactamente los mismos números (DRY). Bajo acoplamiento:
solo depende de las capas de políticas, nivel objetivo y comparación.

Los 3 escenarios:
- "trace"   : situación actual con los pedidos reales (más fiel; valida dinámica).
- "empirica": situación actual estocástica (pedido ~ distribución empírica) → IC.
- "modelo_a": Modelo A canónico (order-up-to al CA de fórmula).

DECISIONES DELIBERADAS (a evaluar por sensibilidad): la capacidad de freezer y el
costo de descarte (config.FREEZER_CAPACIDAD, config.COSTO_DESCARTE). Modelan el
desperdicio del excedente; el Modelo A nunca supera la capacidad, así que no descarta.
"""
import config
from sim.dataio import cargar_pedidos, cargar_stock_inicial
from sim.politicas import order_up_to, empirica, traza, construir_pmf
from sim.nivel_objetivo import nivel_objetivo_canonico
from sim.comparacion import correr_escenario, resumen, diferencia_apareada


def correr_estudio(n_replicas=50, capacidad=None, c_desc=None,
                   h=None, p=None, K=None, ca=None):
    cap = config.FREEZER_CAPACIDAD if capacidad is None else capacidad
    cd = config.COSTO_DESCARTE if c_desc is None else c_desc
    h = config.H_ALMACEN if h is None else h
    p = config.P_VENTA_PERDIDA if p is None else p
    K = config.K_PEDIDO if K is None else K

    pedidos = cargar_pedidos("data/pedidos_reales.csv")
    stock0 = cargar_stock_inicial("data/stock_inicial.txt")
    cantidades = [q for _, q, _ in pedidos]
    pmf = construir_pmf(cantidades)
    CA = nivel_objetivo_canonico() if ca is None else ca

    def corr(construir):
        return correr_escenario(construir, n_replicas, stock0, h, p, K,
                                capacidad=cap, c_desc=cd)

    trace = corr(lambda u: traza(cantidades))
    emp = corr(lambda u: empirica(u, pmf))
    mod = corr(lambda u: order_up_to(CA))

    return {
        "CA": CA, "capacidad": cap, "c_desc": cd, "n_replicas": n_replicas,
        "trace": resumen(*trace), "empirica": resumen(*emp), "modelo_a": resumen(*mod),
        "dif_emp": diferencia_apareada(emp[0], mod[0]),
        "dif_trace": diferencia_apareada(trace[0], mod[0]),
        "pmf": pmf, "pedidos": pedidos, "stock_inicial": stock0,
    }
