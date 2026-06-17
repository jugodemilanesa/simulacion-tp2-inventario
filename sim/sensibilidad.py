from sim.experimento import barrido
import config


def optimo_por_ratio(ratios, S_niveles, n_replicas, h_base):
    out = {}
    for ratio in ratios:
        p = ratio * h_base
        res = barrido(S_niveles, n_replicas, h_base, p, config.K_PEDIDO)
        S_opt = min(res, key=lambda S: res[S]["media_total"])
        out[ratio] = S_opt
    return out
