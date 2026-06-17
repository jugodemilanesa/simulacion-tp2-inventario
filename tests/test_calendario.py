from datetime import date
from sim.calendario import es_finde, es_lunes, fechas_horizonte


def test_es_finde():
    assert es_finde(date(2025, 8, 16))      # sábado
    assert es_finde(date(2025, 8, 17))      # domingo
    assert not es_finde(date(2025, 8, 18))  # lunes


def test_es_lunes():
    assert es_lunes(date(2025, 8, 18))
    assert not es_lunes(date(2025, 8, 19))


def test_fechas_horizonte_largo_y_orden():
    fs = fechas_horizonte(date(2025, 8, 15), 245)
    assert len(fs) == 245
    assert fs[0] == date(2025, 8, 15)
    assert fs[1] == date(2025, 8, 16)
