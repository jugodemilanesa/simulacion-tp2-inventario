from sim.experimento import (correr_replicas, calcular_n, barrido,
                             piloto_por_nivel, calcular_n_por_nivel)
from config import H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO


def test_crn_misma_historia_distinto_S():
    # Con CRN, dos S distintos comparten secuencias por réplica:
    # la demanda_total de la réplica r debe ser idéntica entre S=300 y S=400.
    a = correr_replicas(300, 5, H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO)
    b = correr_replicas(400, 5, H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO)
    assert [r["demanda_total"] for r in a] == [r["demanda_total"] for r in b]


def test_calcular_n_positivo():
    costos = [1000, 1100, 950, 1050, 1200, 980, 1020, 1090, 1010, 1005]
    n = calcular_n(costos, precision_rel=0.05, confianza=0.95)
    assert isinstance(n, int) and n >= 1


def test_piloto_por_nivel_cubre_todos_los_niveles():
    niveles = [240, 340, 420]
    cs = piloto_por_nivel(niveles, 5, H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO)
    assert set(cs.keys()) == set(niveles)
    assert all(len(v) == 5 for v in cs.values())


def test_calcular_n_por_nivel_toma_el_maximo():
    # El nivel de mayor varianza debe imponer el N global (es el máximo).
    costos_por_nivel = {
        240: [40000, 47000, 38000, 49000, 41000],   # alta dispersión
        340: [52000, 52100, 51900, 52050, 52000],   # baja dispersión
    }
    n_por_nivel, n_global = calcular_n_por_nivel(
        costos_por_nivel, precision_rel=0.05, confianza=0.95)
    assert set(n_por_nivel.keys()) == {240, 340}
    assert n_global == max(n_por_nivel.values())
    assert n_por_nivel[240] > n_por_nivel[340]


def test_barrido_devuelve_todos_los_niveles():
    res = barrido([300, 340, 380], 5, H_ALMACEN, P_VENTA_PERDIDA, K_PEDIDO)
    assert set(res.keys()) == {300, 340, 380}
    assert all("media_total" in v and "semi_ic" in v for v in res.values())
