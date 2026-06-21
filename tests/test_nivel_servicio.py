from sim.nivel_servicio import fill_requerido


def test_fill_requerido_sin_sustitucion_es_sigma():
    assert fill_requerido(0.95, 0.0) == 0.95


def test_fill_requerido_alpha_igual_sigma_es_cero():
    assert fill_requerido(0.95, 0.95) == 0.0


def test_fill_requerido_relaja_con_alpha():
    # (0.95 - 0.5) / (1 - 0.5) = 0.9
    assert abs(fill_requerido(0.95, 0.5) - 0.9) < 1e-9


def test_fill_requerido_clamp_a_cero_si_alpha_supera_sigma():
    assert fill_requerido(0.95, 0.97) == 0.0


def test_fill_requerido_monotona_decreciente_en_alpha():
    vals = [fill_requerido(0.95, a) for a in (0.0, 0.25, 0.5, 0.75, 0.95)]
    assert all(vals[i] >= vals[i + 1] for i in range(len(vals) - 1))
