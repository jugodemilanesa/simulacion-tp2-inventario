"""Modelo A alternativo: nivel objetivo por RESTRICCIÓN DE SERVICIO.

No pone precio al quiebre. Minimiza h·stock + K·pedidos sujeto a que el fill
rate alcance un objetivo. La sustitución de sabor (α) relaja el fill propio
requerido: si el cliente que no encuentra JyQ compra otro sabor, JyQ puede
servir menos y aun así el cliente percibe el servicio objetivo σ.
"""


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
