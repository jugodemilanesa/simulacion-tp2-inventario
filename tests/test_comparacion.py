from sim.comparacion import correr_escenario, resumen, diferencia_apareada
from sim.politicas import order_up_to
from config import H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO


def test_crn_misma_demanda_entre_escenarios():
    a = correr_escenario(lambda u: order_up_to(260), 5, 367,
                         H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO)
    b = correr_escenario(lambda u: order_up_to(380), 5, 367,
                         H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO)
    assert [f["demanda_total"] for f in a[1]] == [f["demanda_total"] for f in b[1]]


def test_resumen_tiene_componentes():
    costos, filas = correr_escenario(lambda u: order_up_to(300), 5, 367,
                                     H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO)
    r = resumen(costos, filas)
    assert {"costo_medio", "alm", "vp", "ped", "sobrante_max"} <= set(r)


def test_diferencia_apareada_detecta_signo():
    a = correr_escenario(lambda u: order_up_to(260), 10, 367,
                         H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO)[0]
    b = correr_escenario(lambda u: order_up_to(380), 10, 367,
                         H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO)[0]
    d = diferencia_apareada(a, b)
    assert d["dif_media"] < 0 and d["significativa"]
