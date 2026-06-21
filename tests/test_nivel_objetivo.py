from sim.nivel_objetivo import nivel_objetivo_canonico


def test_ca_positivo_y_razonable():
    ca = nivel_objetivo_canonico(0.95)
    assert 900 < ca < 1400          # escala JyQ (demanda ~82/día; CA 99% ≈ 1219)


def test_ca_crece_con_el_nivel_de_servicio():
    assert nivel_objetivo_canonico(0.99) > nivel_objetivo_canonico(0.80)


def test_ca_crece_con_la_demora():
    assert nivel_objetivo_canonico(0.95, demora=6) > nivel_objetivo_canonico(0.95, demora=3)
