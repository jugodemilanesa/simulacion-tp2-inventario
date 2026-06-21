"""Cálculo del nivel objetivo CA del Modelo A por fórmula canónica:

    CA = μ_{T+L} + z · σ_{T+L}

donde T = período de revisión, L = demora esperada, y μ/σ son la media y el
desvío de la demanda acumulada en el intervalo de protección T+L. Se asume
demanda i.i.d. por día y composición semanal 5/7 L–V, 2/7 S–D.
"""
import random
from math import sqrt
from statistics import mean, pstdev, NormalDist
from sim.demanda import demanda_dia
from sim.rng import _uniforme_abierto
import config

_N_MUESTRAS = 100_000


def momentos_diarios(semilla):
    """(media, desvío) de la demanda diaria para L–V y para S–D, por Monte Carlo."""
    rnd = random.Random(semilla)
    lv = [demanda_dia(_uniforme_abierto(rnd), False) for _ in range(_N_MUESTRAS)]
    sd = [demanda_dia(_uniforme_abierto(rnd), True) for _ in range(_N_MUESTRAS)]
    return (mean(lv), pstdev(lv)), (mean(sd), pstdev(sd))


def nivel_objetivo_canonico(nivel_servicio=None, periodo=None, demora=None,
                            semilla=None, h=None, p=None):
    """CA por fórmula. Si no se fija `nivel_servicio`, se usa el servicio ÓPTIMO
    endógeno por ratio crítico (newsvendor): CR = p / (p + h·T), el costo de faltar
    contra el de mantener un ciclo de revisión. Así el nivel se ajusta solo al costo
    de mantenimiento: con h alto (costo sombra) el servicio óptimo y el CA bajan.
    """
    T = config.PERIODO_REVISION_DIAS if periodo is None else periodo
    if nivel_servicio is None:
        h_ = config.H_ALMACEN if h is None else h
        p_ = config.P_VENTA_PERDIDA if p is None else p
        ns = p_ / (p_ + h_ * T)
    else:
        ns = nivel_servicio
    L = (config.DEMORA_MIN + config.DEMORA_MAX) / 2 if demora is None else demora
    sem = config.SEMILLA_BASE if semilla is None else semilla
    (mu_lv, sd_lv), (mu_sd, sd_sd) = momentos_diarios(sem)
    proteccion = T + L                          # intervalo de protección
    n_lv = proteccion * 5 / 7                    # composición semanal
    n_sd = proteccion * 2 / 7
    mu = n_lv * mu_lv + n_sd * mu_sd
    var = n_lv * sd_lv ** 2 + n_sd * sd_sd ** 2
    z = NormalDist().inv_cdf(ns)
    return round(mu + z * sqrt(var))
