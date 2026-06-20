from dataclasses import dataclass, field
from sim.demanda import demanda_dia
from sim.calendario import es_finde, es_lunes
from config import DEMORA_MIN, DEMORA_MAX


@dataclass
class EstadisticasReplica:
    demanda_total: int = 0
    perdidas_total: int = 0
    dias_inventario: int = 0
    sobrantes: list = field(default_factory=list)
    n_pedidos: int = 0
    dias_con_quiebre: int = 0
    n_dias: int = 0
    descartes_total: int = 0   # empanadas tiradas por exceder la capacidad


def _demora(u):
    d = DEMORA_MIN + round(u)          # u in (0,1): ~mitad 3, ~mitad 4
    return min(max(d, DEMORA_MIN), DEMORA_MAX)


def simular_replica(S, fechas, us_demanda, us_demora, stock_inicial,
                    politica_pedido=None, registro_stock=None, capacidad=None):
    """Simula una réplica del inventario sobre el horizonte `fechas`.

    `politica_pedido` es un callable `politica(I, idx) -> Q` que decide cuánto
    pedir cada lunes (I = stock tras vender, idx = nº de pedidos ya emitidos).
    Si es None se usa el **Modelo A canónico** (order-up-to / "Pedido Variable,
    Momento Fijo"): `Q = máx(0, S − I)`, comportamiento histórico del motor.

    Si `registro_stock` es una lista, se le agrega el stock de fin de día de
    cada día (útil para validar la trayectoria de stock contra la realidad).

    Si `capacidad` no es None, al recibir un pedido el stock que la supere se
    descarta (se contabiliza en `descartes_total`): modela el freezer limitado.
    """
    if politica_pedido is None:
        politica_pedido = lambda I, idx: max(0, S - I)
    st = EstadisticasReplica(n_dias=len(fechas))
    I = stock_inicial
    llegadas = {}          # indice_dia -> cantidad que llega ese día
    idx_pedido = 0
    for t, f in enumerate(fechas):
        # 1) Recepción
        if t in llegadas:
            st.sobrantes.append(I)     # lo que sobró justo antes de reponer
            I += llegadas.pop(t)
            if capacidad is not None and I > capacidad:
                st.descartes_total += I - capacidad   # excedente que se tira
                I = capacidad
        # 2) Demanda
        D = demanda_dia(us_demanda[t], es_finde(f))
        st.demanda_total += D
        # 3) Venta (venta perdida)
        V = min(D, I)
        I -= V
        perdidas = D - V
        st.perdidas_total += perdidas
        if perdidas > 0:
            st.dias_con_quiebre += 1
        # 4) Emisión de pedido (lunes, después de vender)
        if es_lunes(f):
            Q = politica_pedido(I, idx_pedido)
            if Q > 0 and idx_pedido < len(us_demora):
                dem = _demora(us_demora[idx_pedido])
                if t + dem < len(fechas):
                    llegadas[t + dem] = llegadas.get(t + dem, 0) + Q
                st.n_pedidos += 1
                idx_pedido += 1
        # acumular almacenamiento (stock al fin del día)
        st.dias_inventario += I
        if registro_stock is not None:
            registro_stock.append(I)
    return st
