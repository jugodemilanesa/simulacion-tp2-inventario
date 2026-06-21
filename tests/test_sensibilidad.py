from sim.sensibilidad import optimo_por_ratio, sensibilidad_h, optimo_s_por_h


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


def test_sensibilidad_h_estructura():
    out = sensibilidad_h([1, 2], n_replicas=5)
    assert set(out.keys()) == {1, 2}
    for v in out.values():
        assert {"h", "actual", "modelo_a", "dif_media", "semi_ic", "pct"} <= v.keys()


def test_sensibilidad_h_mayor_h_agranda_la_ventaja_del_modelo_a():
    # H como precio sombra: penalizar más el sobre-stock no achica la ventaja del
    # Modelo A (más magro). La brecha apareada (actual − Modelo A) crece con H.
    out = sensibilidad_h([1, 5], n_replicas=10)
    assert out[5]["dif_media"] >= out[1]["dif_media"]


def test_optimo_s_por_h_estructura():
    out = optimo_s_por_h([1, 2], S_niveles=[300, 340, 380], n_replicas=5)
    assert set(out.keys()) == {1, 2}
    for v in out.values():
        assert v["S_opt"] in (300, 340, 380)
        assert {"h", "i_anual", "costo_opt", "fill_opt", "curva"} <= v.keys()


def test_optimo_s_baja_o_se_mantiene_al_subir_h():
    # A mayor precio sombra de H, el nivel objetivo óptimo no debería subir:
    # penalizar más el colchón hace conveniente pedir menos.
    out = optimo_s_por_h([1, 10], S_niveles=[280, 320, 360, 400], n_replicas=10)
    assert out[10]["S_opt"] <= out[1]["S_opt"]
