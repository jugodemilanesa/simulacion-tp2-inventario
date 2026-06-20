"""Políticas de emisión de pedido (cuánto pedir cada lunes).

Cada política es un callable `politica(I, idx) -> Q`:
  I   = stock a mano al pedir (después de vender).
  idx = nº de pedidos ya emitidos en la réplica (0-based).
Esto desacopla el MOTOR (que no sabe de modelos) de los MODELOS de reposición.
"""
from collections import Counter


def order_up_to(CA):
    """Modelo A (Pedido Variable, Momento Fijo): pide hasta el nivel CA."""
    return lambda I, idx: max(0, CA - I)


def traza(pedidos):
    """Situación actual trace-driven: emite el pedido real histórico idx."""
    return lambda I, idx: pedidos[idx] if idx < len(pedidos) else 0


def construir_pmf(cantidades):
    """PMF empírica [(valor, prob)] ordenada por valor."""
    n = len(cantidades)
    cont = Counter(cantidades)
    return [(v, cont[v] / n) for v in sorted(cont)]


def muestrear_pmf(u, pmf):
    """Transformada inversa sobre la PMF acumulada (u en (0,1))."""
    acc = 0.0
    for v, p in pmf:
        acc += p
        if u <= acc:
            return v
    return pmf[-1][0]


def empirica(uniformes, pmf):
    """Situación actual estocástica: muestrea el pedido de la PMF empírica."""
    return lambda I, idx: muestrear_pmf(uniformes[idx], pmf) if idx < len(uniformes) else 0
