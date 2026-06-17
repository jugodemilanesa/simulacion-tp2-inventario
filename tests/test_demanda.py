import math
from sim.demanda import fisk_inversa, demanda_dia
from config import DEMANDA_LV


def test_fisk_mediana_en_u_05():
    # En u=0.5, (u/(1-u))=1 => x = loc + beta
    x = fisk_inversa(0.5, **DEMANDA_LV)
    assert math.isclose(x, DEMANDA_LV["loc"] + DEMANDA_LV["beta"], rel_tol=1e-9)


def test_fisk_monotona_creciente():
    assert fisk_inversa(0.2, **DEMANDA_LV) < fisk_inversa(0.8, **DEMANDA_LV)


def test_demanda_dia_no_negativa_y_entera():
    d = demanda_dia(0.001, es_finde=False)  # u chico + loc negativo -> clamp a 0
    assert isinstance(d, int) and d >= 0
