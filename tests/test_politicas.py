from sim.politicas import (order_up_to, traza, construir_pmf, muestrear_pmf,
                           empirica, objetivo_ruidoso)


def test_order_up_to_pide_la_diferencia():
    pol = order_up_to(300)
    assert pol(120, 0) == 180
    assert pol(300, 5) == 0
    assert pol(350, 1) == 0


def test_traza_reproduce_los_pedidos():
    pol = traza([150, 60, 210])
    assert [pol(0, i) for i in range(3)] == [150, 60, 210]
    assert pol(0, 3) == 0


def test_pmf_suma_uno_y_respeta_frecuencias():
    pmf = construir_pmf([30, 30, 60, 60, 60, 90])
    assert abs(sum(p for _, p in pmf) - 1.0) < 1e-9
    assert dict(pmf)[60] == 0.5


def test_muestrear_pmf_inversa():
    pmf = [(30, 0.5), (60, 0.5)]
    assert muestrear_pmf(0.25, pmf) == 30
    assert muestrear_pmf(0.75, pmf) == 60


def test_empirica_usa_uniformes_por_indice():
    pmf = [(30, 0.5), (60, 0.5)]
    pol = empirica([0.1, 0.9], pmf)
    assert pol(0, 0) == 30
    assert pol(0, 1) == 60


def test_objetivo_ruidoso_pide_hasta_el_objetivo_sorteado():
    # objetivos posibles {300, 400}; con u bajo sortea 300, con u alto 400
    pmf_obj = [(300, 0.5), (400, 0.5)]
    pol = objetivo_ruidoso([0.1, 0.9], pmf_obj)
    assert pol(100, 0) == 200      # objetivo 300 − stock 100
    assert pol(100, 1) == 300      # objetivo 400 − stock 100
    assert pol(450, 1) == 0        # ya por encima del objetivo → no pide
