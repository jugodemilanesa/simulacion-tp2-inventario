from sim.comparacion import correr_escenario, resumen, diferencia_apareada
from sim.politicas import order_up_to

# Costos fijos para los tests (independientes de config.py: testean el mecanismo,
# no los valores del negocio, que cambian con el escenario de costos).
H, P, K = 1.0, 50.0, 200.0


def test_crn_misma_demanda_entre_escenarios():
    a = correr_escenario(lambda u: order_up_to(260), 5, 367, H, P, K)
    b = correr_escenario(lambda u: order_up_to(380), 5, 367, H, P, K)
    assert [f["demanda_total"] for f in a[1]] == [f["demanda_total"] for f in b[1]]


def test_resumen_tiene_componentes():
    costos, filas = correr_escenario(lambda u: order_up_to(300), 5, 367, H, P, K)
    r = resumen(costos, filas)
    assert {"costo_medio", "alm", "vp", "ped", "sobrante_max"} <= set(r)


def test_diferencia_apareada_detecta_signo():
    # con demanda JyQ (~82/día) el sub-stock S=400 pierde muchas ventas y cuesta
    # más que S=900 (cerca del óptimo): dif(400 − 900) > 0 y significativa.
    a = correr_escenario(lambda u: order_up_to(400), 10, 367, H, P, K)[0]
    b = correr_escenario(lambda u: order_up_to(900), 10, 367, H, P, K)[0]
    d = diferencia_apareada(a, b)
    assert d["dif_media"] > 0 and d["significativa"]
