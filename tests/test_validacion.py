from datetime import date
from sim.validacion import comparar_politica_actual
from sim.validacion import validar_trayectoria_stock


def test_comparacion_estructura():
    ventas = [(date(2025, 8, 15), 20)] * 30
    out = comparar_politica_actual(ventas, stock_inicial=380,
                                   S_actual=380, n_replicas=5)
    assert "real" in out and "sim" in out and "dif_rel" in out
    assert "ventas_totales" in out["sim"]


def test_validar_trayectoria_devuelve_errores_y_series():
    pedidos = [(date(2025, 8, 18), 150, 253), (date(2025, 8, 25), 150, 260),
               (date(2025, 9, 1), 150, 246)]
    out = validar_trayectoria_stock(pedidos, stock_inicial=367, n_replicas=5)
    assert out["error_medio"] >= 0
    assert len(out["stock_sim_lunes"]) == 3
    assert len(out["stock_real_lunes"]) == 3
