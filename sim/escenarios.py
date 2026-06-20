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
from statistics import mean, median, pstdev
import config
from sim.dataio import cargar_pedidos, cargar_stock_inicial
from sim.politicas import order_up_to, objetivo_ruidoso, construir_pmf
from sim.nivel_objetivo import nivel_objetivo_canonico
from sim.comparacion import correr_escenario, resumen, diferencia_apareada


def objetivo_defacto(pedidos, umbral_atipico=500):
    """Caracteriza el 'objetivo implícito' real (stock + pedido) de cada semana.

    Devuelve mediana/media/desvío con y sin atípicos (picos de fiestas), y la
    correlación pedido-stock. Sustenta modelar el actual como order-up-to ~380.
    """
    ordenes = [q for _, q, _ in pedidos]
    stock = [s for _, _, s in pedidos]
    objetivos = [s + q for q, s in zip(ordenes, stock)]
    norm = [o for o in objetivos if o <= umbral_atipico]

    def corr(a, b):
        ma, mb = mean(a), mean(b)
        return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (len(a) * pstdev(a) * pstdev(b))

    on = [q for q, o in zip(ordenes, objetivos) if o <= umbral_atipico]
    sn = [s for s, o in zip(stock, objetivos) if o <= umbral_atipico]
    return {
        "objetivos": objetivos,
        "mediana": median(objetivos), "media": mean(objetivos),
        "mediana_sin_atip": median(norm), "media_sin_atip": mean(norm),
        "desvio_sin_atip": pstdev(norm), "n_atipicos": len(objetivos) - len(norm),
        "corr_todos": corr(ordenes, stock), "corr_sin_atip": corr(on, sn),
    }


def correr_estudio(n_replicas=50, capacidad=None, c_desc=None,
                   h=None, p=None, K=None, ca=None, umbral_atipico=500):
    """Compara la situación actual (order-up-to ruidoso hacia el objetivo de-facto)
    contra el Modelo A canónico.

    `capacidad=None` ⇒ **sin descarte** (caso base): el PO confirmó que no hay
    desperdicio sistemático y la reconciliación semanal lo respalda (los pedidos
    siguen al consumo). Para el escenario hipotético "¿y si tiraran el excedente?"
    se pasa una capacidad. Los objetivos atípicos (picos de fiestas + el ajuste de
    inventario de enero) se excluyen de la distribución por defecto.
    """
    cd = config.COSTO_DESCARTE if c_desc is None else c_desc
    h = config.H_ALMACEN if h is None else h
    p = config.P_VENTA_PERDIDA if p is None else p
    K = config.K_PEDIDO if K is None else K

    pedidos = cargar_pedidos("data/pedidos_reales.csv")
    stock0 = cargar_stock_inicial("data/stock_inicial.txt")
    pmf = construir_pmf([q for _, q, _ in pedidos])       # PMF de cantidades (para la figura)
    defacto = objetivo_defacto(pedidos, umbral_atipico)
    objetivos_norm = [o for o in defacto["objetivos"] if o <= umbral_atipico]
    pmf_obj = construir_pmf(objetivos_norm)               # objetivos sin atípicos
    CA = nivel_objetivo_canonico() if ca is None else ca

    def corr(construir):
        return correr_escenario(construir, n_replicas, stock0, h, p, K,
                                capacidad=capacidad, c_desc=cd)

    act = corr(lambda u: objetivo_ruidoso(u, pmf_obj))    # actual de-facto ~380, errático
    mod = corr(lambda u: order_up_to(CA))

    return {
        "CA": CA, "freezer": config.FREEZER_CAPACIDAD, "capacidad": capacidad,
        "n_replicas": n_replicas, "h": h,
        "actual": resumen(*act), "modelo_a": resumen(*mod),
        "dif": diferencia_apareada(act[0], mod[0]),
        "pmf": pmf, "pedidos": pedidos, "stock_inicial": stock0, "defacto": defacto,
    }
