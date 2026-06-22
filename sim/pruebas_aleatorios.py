"""Pruebas estadísticas de los números pseudoaleatorios usados en el estudio.

Implementa las cuatro pruebas de la bibliografía de la cátedra (cap. 2 del libro,
§2.4 "Pruebas estadísticas para los números pseudoaleatorios"):

  1. Prueba de medias        (H0: μ = 0,5)
  2. Prueba de varianza      (H0: σ² = 1/12)
  3. Prueba Chi-cuadrada     (uniformidad: H0: r_i ~ U(0,1))
  4. Prueba de corridas      (independencia, arriba y abajo)

El objetivo es **verificar que el generador que realmente usa el motor** —el
Mersenne Twister (MT19937) de `random` de Python, sembrado con SEMILLA_BASE— produce
números r_i en (0,1) que satisfacen uniformidad e independencia, exactamente con el
mismo criterio con que la cátedra probó los `=ALEATORIO()` de Excel. Así los números
quedan "generados Y probados para el estudio" (no se hereda la prueba de otro generador).

Sin dependencias externas: la Chi-cuadrada inversa se calcula con la función gamma
incompleta regularizada (stdlib `math`), validada contra los valores de tabla del libro.
"""
import math
import random
from statistics import mean, NormalDist
import config
from sim.rng import _uniforme_abierto


# ── Chi-cuadrada por gamma incompleta (sin scipy) ───────────────────────────
def _gammp(a, x):
    """Gamma incompleta inferior regularizada P(a, x) (Numerical Recipes)."""
    if x <= 0.0:
        return 0.0
    if x < a + 1.0:                                   # serie
        ap, suma, term = a, 1.0 / a, 1.0 / a
        for _ in range(2000):
            ap += 1.0
            term *= x / ap
            suma += term
            if abs(term) < abs(suma) * 1e-16:
                break
        return suma * math.exp(-x + a * math.log(x) - math.lgamma(a))
    # fracción continua para Q = 1 − P
    b, c, d = x + 1.0 - a, 1e300, 0.0
    d = 1.0 / b
    h = d
    for i in range(1, 2000):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < 1e-300:
            d = 1e-300
        c = b + an / c
        if abs(c) < 1e-300:
            c = 1e-300
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-16:
            break
    return 1.0 - math.exp(-x + a * math.log(x) - math.lgamma(a)) * h


def chi2_cdf(x, k):
    return _gammp(k / 2.0, x / 2.0)


def chi2_ppf(p, k):
    """Cuantil Chi-cuadrada (inversa de la acumulada) por bisección."""
    lo, hi = 0.0, max(1000.0, 10.0 * k)
    while chi2_cdf(hi, k) < p:
        hi *= 2.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if chi2_cdf(mid, k) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# ── Las cuatro pruebas del libro ────────────────────────────────────────────
def prueba_medias(rs, alfa=0.05):
    n = len(rs)
    rbar = mean(rs)
    z = NormalDist().inv_cdf(1 - alfa / 2)
    semi = z / math.sqrt(12 * n)
    li, ls = 0.5 - semi, 0.5 + semi
    return {"prueba": "Medias (μ=0,5)", "n": n, "estadistico": rbar,
            "li": li, "ls": ls, "pasa": li <= rbar <= ls}


def prueba_varianza(rs, alfa=0.05):
    n = len(rs)
    rbar = mean(rs)
    v = sum((r - rbar) ** 2 for r in rs) / (n - 1)
    li = chi2_ppf(alfa / 2, n - 1) / (12 * (n - 1))
    ls = chi2_ppf(1 - alfa / 2, n - 1) / (12 * (n - 1))
    return {"prueba": "Varianza (σ²=1/12)", "n": n, "estadistico": v,
            "li": li, "ls": ls, "pasa": li <= v <= ls}


def prueba_chi_cuadrada(rs, alfa=0.05):
    n = len(rs)
    m = round(math.sqrt(n))                 # nº de subintervalos recomendado: √n
    E = n / m                               # frecuencia esperada por intervalo
    obs = [0] * m
    for r in rs:
        obs[min(int(r * m), m - 1)] += 1
    chi0 = sum((E - o) ** 2 / E for o in obs)
    crit = chi2_ppf(1 - alfa, m - 1)        # χ²_{α, m−1}
    return {"prueba": "Chi-cuadrada (uniformidad)", "n": n, "m_intervalos": m,
            "estadistico": chi0, "critico": crit, "pasa": chi0 < crit}


def prueba_corridas(rs, alfa=0.05):
    """Corridas arriba y abajo (independencia). 1 si r_i > r_{i-1}, si no 0."""
    n = len(rs)
    seq = [1 if rs[i] > rs[i - 1] else 0 for i in range(1, n)]
    corridas = 1 + sum(1 for i in range(1, len(seq)) if seq[i] != seq[i - 1])
    mu = (2 * n - 1) / 3
    var = (16 * n - 29) / 90
    z0 = (corridas - mu) / math.sqrt(var)
    zc = NormalDist().inv_cdf(1 - alfa / 2)
    return {"prueba": "Corridas arriba/abajo (independencia)", "n": n,
            "corridas": corridas, "mu": mu, "z0": z0, "zc": zc,
            "pasa": abs(z0) < zc}


def correr_todas(rs, alfa=0.05):
    return [prueba_medias(rs, alfa), prueba_varianza(rs, alfa),
            prueba_chi_cuadrada(rs, alfa), prueba_corridas(rs, alfa)]


def numeros_del_estudio(n_replicas=50):
    """Secuencia CONTIGUA del MT19937 por cada flujo (demanda y demora), nacida de las
    mismas semillas que usa el motor (`SEMILLA_BASE` para demanda, `+10_000_000` para
    demora — idénticas a `rng.secuencias_replica`), con volumen equivalente al que
    consume el estudio.

    Se prueba un flujo contiguo (no la mezcla de las 50 réplicas) porque la prueba de
    corridas del libro está definida sobre UNA secuencia: concatenar réplicas
    introduce fronteras espurias entre flujos independientes y mal-especifica el
    estadístico. Como las propiedades del MT19937 no dependen de la semilla, certificar
    el generador sobre un flujo contiguo certifica también los flujos por réplica del
    estudio (que con CRN sólo agregan independencia entre escenarios).
    """
    npm = config.HORIZONTE_DIAS // 7 + 2
    rnd_d = random.Random(config.SEMILLA_BASE)
    rnd_dem = random.Random(config.SEMILLA_BASE + 10_000_000)
    demanda = [_uniforme_abierto(rnd_d) for _ in range(n_replicas * config.HORIZONTE_DIAS)]
    demora = [_uniforme_abierto(rnd_dem) for _ in range(n_replicas * npm)]
    return {"demanda": demanda, "demora": demora}
