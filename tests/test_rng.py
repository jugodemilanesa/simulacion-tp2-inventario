from sim.rng import secuencias_replica


def test_reproducible_misma_semilla():
    a = secuencias_replica(7, 10, 4)
    b = secuencias_replica(7, 10, 4)
    assert a == b


def test_distinta_semilla_distinta_secuencia():
    a = secuencias_replica(7, 10, 4)
    b = secuencias_replica(8, 10, 4)
    assert a != b


def test_largos_y_rango():
    us_d, us_dem = secuencias_replica(1, 245, 35)
    assert len(us_d) == 245 and len(us_dem) == 35
    assert all(0.0 < u < 1.0 for u in us_d + us_dem)
