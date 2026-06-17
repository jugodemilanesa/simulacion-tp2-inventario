from sim.sensibilidad import optimo_por_ratio


def test_optimo_por_ratio_devuelve_S_valido():
    S_niveles = [300, 340, 380]
    out = optimo_por_ratio([10, 50, 100], S_niveles, n_replicas=5, h_base=1.0)
    assert set(out.keys()) == {10, 50, 100}
    assert all(s in S_niveles for s in out.values())


def test_mayor_ratio_no_baja_el_S_optimo():
    # Penalizar más la venta perdida no debería empujar a un S más chico.
    S_niveles = [260, 300, 340, 380, 420]
    out = optimo_por_ratio([5, 200], S_niveles, n_replicas=8, h_base=1.0)
    assert out[200] >= out[5]
