from sim.nivel_servicio import fill_requerido, nivel_por_servicio
from sim.sensibilidad import sensibilidad_servicio
from sim.experimento import barrido
from sim.dataio import cargar_stock_inicial
import config

_GRID = list(range(0, 1351, 50))
_N = 10


def _stock0():
    return cargar_stock_inicial("data/stock_inicial.txt")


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


def test_nivel_por_servicio_devuelve_el_minimo_S_que_cumple():
    h, K = config.H_ALMACEN, config.K_PEDIDO
    s0 = _stock0()
    res = nivel_por_servicio(0.95, 0.0, _GRID, _N, h, K, s0)
    assert res["alcanzado"] is True
    assert res["fill_logrado"] >= res["fill_requerido"]
    # El nivel inmediato inferior de la grilla NO cumple (es el mínimo).
    idx = _GRID.index(res["S_serv"])
    if idx > 0:
        b = barrido(_GRID, _N, h, 0.0, K, s0)
        assert b[_GRID[idx - 1]]["fill_prom"] < res["fill_requerido"]


def test_nivel_por_servicio_S_no_creciente_en_alpha():
    h, K = config.H_ALMACEN, config.K_PEDIDO
    s0 = _stock0()
    serv = [nivel_por_servicio(0.95, a, _GRID, _N, h, K, s0)["S_serv"]
            for a in (0.0, 0.5, 0.9)]
    assert serv[0] >= serv[1] >= serv[2]


def test_nivel_por_servicio_costo_excluye_penalizacion():
    # Con p=0, costo_hk = alm+ped del S elegido: coincide con barrido(p=0).
    h, K = config.H_ALMACEN, config.K_PEDIDO
    s0 = _stock0()
    res = nivel_por_servicio(0.95, 0.0, _GRID, _N, h, K, s0)
    b = barrido(_GRID, _N, h, 0.0, K, s0)
    assert abs(res["costo_hk"] - b[res["S_serv"]]["media_total"]) < 1e-6


def test_sensibilidad_servicio_marca_umbral_de_alpha():
    out = sensibilidad_servicio(0.95, [0.0, 0.75], n_replicas=10)
    # A α=0 el local actual (fill≈0.94) NO cumple σ=0.95; a α alto sí.
    assert out[0.0]["actual_cumple"] is False
    assert out[0.75]["actual_cumple"] is True
    # serv_cliente_actual crece con α.
    assert out[0.75]["serv_cliente_actual"] > out[0.0]["serv_cliente_actual"]
    # Cada fila trae los campos del nivel por servicio.
    assert "S_serv" in out[0.0] and "fill_requerido" in out[0.0]
