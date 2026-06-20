from sim.modelo import EstadisticasReplica
from sim.costos import costos_replica, metricas_replica


def test_costos_arithmetic():
    st = EstadisticasReplica(demanda_total=100, perdidas_total=10,
                             dias_inventario=200, sobrantes=[5, 15],
                             n_pedidos=4, dias_con_quiebre=3, n_dias=30)
    c = costos_replica(st, h=1.0, p=50.0, K=200.0)
    assert c["alm"] == 200.0
    assert c["vp"] == 500.0
    assert c["ped"] == 800.0
    assert c["total"] == 1500.0


def test_costo_descarte():
    st = EstadisticasReplica(demanda_total=100, perdidas_total=10,
                             dias_inventario=200, sobrantes=[5, 15],
                             n_pedidos=4, dias_con_quiebre=3, n_dias=30,
                             descartes_total=20)
    c = costos_replica(st, h=1.0, p=50.0, K=200.0, c_desc=30.0)
    assert c["desc"] == 600.0
    assert c["total"] == 200.0 + 500.0 + 800.0 + 600.0


def test_metricas():
    st = EstadisticasReplica(demanda_total=100, perdidas_total=10,
                             dias_inventario=200, sobrantes=[5, 15],
                             n_pedidos=4, dias_con_quiebre=3, n_dias=30)
    m = metricas_replica(st)
    assert abs(m["fill_rate"] - 0.9) < 1e-9
    assert abs(m["pct_dias_sin_quiebre"] - 27/30) < 1e-9
    assert m["sobrante_prom"] == 10.0
    assert m["sobrante_max"] == 15
