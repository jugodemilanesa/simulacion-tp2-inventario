import random


def _uniforme_abierto(rnd):
    # evita exactamente 0 o 1 (la inversa Fisk diverge en 0 y 1)
    u = rnd.random()
    while u <= 0.0 or u >= 1.0:
        u = rnd.random()
    return u


def secuencias_replica(semilla, n_dias, n_pedidos):
    rnd_d = random.Random(semilla)                  # stream demanda
    rnd_dem = random.Random(semilla + 10_000_000)   # stream demora (independiente)
    us_demanda = [_uniforme_abierto(rnd_d) for _ in range(n_dias)]
    us_demora = [_uniforme_abierto(rnd_dem) for _ in range(n_pedidos)]
    return us_demanda, us_demora


def secuencia_pedido(semilla, n_pedidos):
    """Stream independiente para la política empírica (offset 20M)."""
    rnd = random.Random(semilla + 20_000_000)
    return [_uniforme_abierto(rnd) for _ in range(n_pedidos)]
