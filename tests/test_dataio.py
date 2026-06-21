from datetime import date
from sim.dataio import cargar_ventas, exportar_barrido
from sim.dataio import cargar_pedidos


def test_cargar_pedidos(tmp_path):
    p = tmp_path / "ped.csv"
    p.write_text("fecha_lunes,cantidad,stock_ese_dia\n2025-08-18,150,253\n")
    datos = cargar_pedidos(str(p))
    assert datos == [(date(2025, 8, 18), 150, 253)]


def test_cargar_ventas(tmp_path):
    p = tmp_path / "v.csv"
    p.write_text("fecha,vendidas\n2025-08-15,20\n2025-08-16,15\n")
    datos = cargar_ventas(str(p))
    assert datos == [(date(2025, 8, 15), 20), (date(2025, 8, 16), 15)]


def test_exportar_barrido(tmp_path):
    p = tmp_path / "out.csv"
    res = {300: {"media_total": 1000.0, "semi_ic": 20.0, "fill_prom": 0.9,
                 "pct_prom": 0.95, "sobrante_prom": 12.0}}
    exportar_barrido(res, str(p))
    txt = p.read_text()
    assert "S,media_total" in txt and "300" in txt
