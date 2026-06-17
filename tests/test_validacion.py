from datetime import date
from sim.validacion import comparar_politica_actual


def test_comparacion_estructura():
    ventas = [(date(2025, 8, 15), 20)] * 30
    out = comparar_politica_actual(ventas, stock_inicial=380,
                                   S_actual=380, n_replicas=5)
    assert "real" in out and "sim" in out and "dif_rel" in out
    assert "ventas_totales" in out["sim"]
