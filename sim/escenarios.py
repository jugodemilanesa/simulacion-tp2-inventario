"""Orquestación del estudio: corre los escenarios y arma los resultados.

Centraliza el armado del estudio para que el CLI y el reporte HTML compartan
exactamente los mismos números (DRY). Bajo acoplamiento: solo depende de las capas
de políticas, nivel objetivo y comparación.

Los 2 escenarios que compara:
- "actual"  : situación actual = order-up-to ruidoso hacia el objetivo de-facto (~380).
- "modelo_a": Modelo A canónico (order-up-to al CA de fórmula).
"""
from statistics import mean, median, pstdev
import config
from sim.dataio import cargar_pedidos, cargar_stock_inicial
from sim.politicas import order_up_to, construir_pmf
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


def correr_estudio(n_replicas=50, h=None, p=None, K=None, ca=None, umbral_atipico=500):
    """Compara la situación actual contra el Modelo A canónico.

    La situación actual se modela como un **order-up-to al objetivo de-facto** (la
    mediana del nivel que de hecho mantiene la sucursal, ~380, sin atípicos). Como
    Caprese nunca quebró stock (ventas = demanda), este modelo reproduce el 100% de
    servicio real; el Modelo A optimiza el nivel objetivo (CA de fórmula).
    """
    h = config.H_ALMACEN if h is None else h
    p = config.P_VENTA_PERDIDA if p is None else p
    K = config.K_PEDIDO if K is None else K

    pedidos = cargar_pedidos("data/pedidos_reales.csv")
    stock0 = cargar_stock_inicial("data/stock_inicial.txt")
    pmf = construir_pmf([q for _, q, _ in pedidos])       # PMF de cantidades (para la figura)
    defacto = objetivo_defacto(pedidos, umbral_atipico)
    objetivo_actual = round(defacto["mediana_sin_atip"])  # nivel de-facto (~383)
    # Modelo A = nivel objetivo de costo mínimo por SIMULACIÓN (adoptado en config), con el
    # costo de mantenimiento operativo h=H_ALMACEN (incluye el costo sombra de surtido).
    CA = config.CA_MODELO_A if ca is None else ca
    CA_formula = nivel_objetivo_canonico(h=h)             # corroboración por ratio crítico

    def corr(s):
        return correr_escenario(lambda u: order_up_to(s, config.LOTE_PEDIDO),
                                n_replicas, stock0, h, p, K)

    act = corr(objetivo_actual)
    mod = corr(CA)

    return {
        "CA": CA, "CA_formula": CA_formula,
        "objetivo_actual": objetivo_actual, "n_replicas": n_replicas, "h": h,
        "actual": resumen(*act), "modelo_a": resumen(*mod),
        "dif": diferencia_apareada(act[0], mod[0]),
        "pmf": pmf, "pedidos": pedidos, "stock_inicial": stock0, "defacto": defacto,
    }
