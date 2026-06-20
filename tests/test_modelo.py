from sim.calendario import fechas_horizonte
from sim.modelo import simular_replica
from config import FECHA_INICIO


def _us(n, v):  # secuencia constante
    return [v] * n


def test_S_enorme_sin_ventas_perdidas():
    fechas = fechas_horizonte(FECHA_INICIO, 30)
    st = simular_replica(100000, fechas, _us(30, 0.5), _us(10, 0.5), 100000)
    assert st.perdidas_total == 0
    assert st.dias_con_quiebre == 0


def test_S_cero_y_stock_inicial_cero_todo_perdido():
    fechas = fechas_horizonte(FECHA_INICIO, 30)
    st = simular_replica(0, fechas, _us(30, 0.5), _us(10, 0.5), 0)
    assert st.perdidas_total == st.demanda_total
    assert st.demanda_total > 0


def test_inventario_nunca_negativo_y_demanda_positiva():
    fechas = fechas_horizonte(FECHA_INICIO, 60)
    st = simular_replica(380, fechas, _us(60, 0.5), _us(10, 0.5), 380)
    assert st.dias_inventario >= 0
    assert st.n_dias == 60
    # con S=380 y demanda mediana ~23, no debería haber quiebres frecuentes
    assert st.dias_con_quiebre <= 5


def test_registro_stock_tiene_un_valor_por_dia():
    fechas = fechas_horizonte(FECHA_INICIO, 40)
    reg = []
    simular_replica(380, fechas, _us(40, 0.5), _us(10, 0.5), 380, registro_stock=reg)
    assert len(reg) == 40
    assert all(s >= 0 for s in reg)
