"""Modelo A alternativo: nivel objetivo por RESTRICCIÓN DE SERVICIO.

No pone precio al quiebre. Minimiza h·stock + K·pedidos sujeto a que el fill
rate alcance un objetivo. La sustitución de sabor (α) relaja el fill propio
requerido: si el cliente que no encuentra JyQ compra otro sabor, JyQ puede
servir menos y aun así el cliente percibe el servicio objetivo σ.
"""
from sim.experimento import barrido


def fill_requerido(sigma, alpha):
    """Fill propio que JyQ necesita para que el cliente perciba servicio σ.

    El cliente percibe σ_cliente = fill_JyQ + α·(1 − fill_JyQ). Despejando el
    fill propio: (σ − α)/(1 − α), recortado a [0, 1]. A α=0 da σ; a α≥σ da 0
    (la sustitución sola ya cubre el objetivo, no hace falta stockear JyQ).
    """
    if alpha >= 1.0:
        return 0.0
    req = (sigma - alpha) / (1.0 - alpha)
    return min(max(req, 0.0), 1.0)


def nivel_por_servicio(sigma, alpha, S_niveles, n_replicas, h, K, stock0):
    """S más chico que cumple fill ≥ fill_requerido(σ, α), minimizando h+K.

    Corre el barrido con p=0 (la penalización por quiebre se EXCLUYE del
    objetivo: ese es el punto de la formulación por servicio). Con p=0,
    media_total = alm + ped. El fill es físico (no depende de p).
    """
    req = fill_requerido(sigma, alpha)
    res = barrido(S_niveles, n_replicas, h, 0.0, K, stock0)
    cumplen = [S for S in sorted(res) if res[S]["fill_prom"] >= req]
    if cumplen:
        S_serv, alcanzado = cumplen[0], True
    else:
        S_serv, alcanzado = max(res, key=lambda S: res[S]["fill_prom"]), False
    return {
        "fill_requerido": req,
        "S_serv": S_serv,
        "fill_logrado": res[S_serv]["fill_prom"],
        "costo_hk": res[S_serv]["media_total"],
        "alcanzado": alcanzado,
    }
