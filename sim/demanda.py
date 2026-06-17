from config import DEMANDA_LV, DEMANDA_SD


def fisk_inversa(u, c, beta, loc):
    # x = loc + beta * (u/(1-u))^(1/c)
    return loc + beta * (u / (1.0 - u)) ** (1.0 / c)


def demanda_dia(u, es_finde):
    params = DEMANDA_SD if es_finde else DEMANDA_LV
    x = fisk_inversa(u, **params)
    return max(0, round(x))
