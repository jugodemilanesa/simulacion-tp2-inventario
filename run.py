import argparse
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import config
from sim.experimento import (barrido, piloto_por_nivel, calcular_n_por_nivel)
from sim.dataio import exportar_barrido, cargar_ventas, cargar_stock_inicial
from sim.sensibilidad import optimo_por_ratio


def cmd_experimento(args):
    os.makedirs("results", exist_ok=True)
    # 1) piloto en TODOS los niveles + N conservador (peor varianza manda)
    piloto = piloto_por_nivel(config.S_NIVELES, config.PILOTO_REPLICAS,
                              config.H_ALMACEN, config.P_VENTA_PERDIDA,
                              config.K_PEDIDO)
    n_por_nivel, N = calcular_n_por_nivel(piloto, config.PRECISION_REL,
                                          config.CONFIANZA)
    print("N requerido por nivel (piloto):")
    for S in sorted(n_por_nivel):
        print(f"  S={S}: N={n_por_nivel[S]}")
    print(f"N adoptado = {N} réplicas (máximo sobre niveles)")
    # 2) barrido con N réplicas
    res = barrido(config.S_NIVELES, N, config.H_ALMACEN,
                  config.P_VENTA_PERDIDA, config.K_PEDIDO)
    exportar_barrido(res, "results/barrido.csv")
    S_opt = min(res, key=lambda S: res[S]["media_total"])
    print(f"S óptimo = {S_opt}  (costo medio {res[S_opt]['media_total']:.0f})")
    if config.S_ACTUAL in res:
        c_opt = res[S_opt]["media_total"]
        c_act = res[config.S_ACTUAL]["media_total"]
        ahorro = 100.0 * (c_act - c_opt) / c_act if c_act else 0.0
        print(f"Política actual S={config.S_ACTUAL}: costo medio {c_act:.0f} "
              f"-> el óptimo ahorra {ahorro:.1f}%")
    for S in sorted(res):
        v = res[S]
        print(f"  S={S}: costo={v['media_total']:.0f} ±{v['semi_ic']:.0f} "
              f"| fill={v['fill_prom']:.3f} | %díasOK={v['pct_prom']:.3f} "
              f"| sobrante={v['sobrante_prom']:.1f}")
    # 3) figura costo vs S con IC
    Ss = sorted(res)
    ys = [res[S]["media_total"] for S in Ss]
    es = [res[S]["semi_ic"] for S in Ss]
    plt.errorbar(Ss, ys, yerr=es, marker="o", capsize=4)
    plt.axvline(S_opt, color="green", linestyle="--", label=f"S óptimo={S_opt}")
    plt.axvline(config.S_ACTUAL, color="red", linestyle=":",
                label=f"política actual (S={config.S_ACTUAL})")
    plt.xlabel("Nivel objetivo S")
    plt.ylabel("Costo total medio")
    plt.title("Costo total vs S (IC 95%)")
    plt.legend()
    plt.grid(True)
    plt.savefig("results/costo_vs_S.png", dpi=130, bbox_inches="tight")
    print("Figura -> results/costo_vs_S.png")


def cmd_validacion(args):
    ventas = cargar_ventas("data/ventas_reales.csv")
    stock0 = cargar_stock_inicial("data/stock_inicial.txt")
    from sim.validacion import comparar_politica_actual
    out = comparar_politica_actual(ventas, stock0, S_actual=380, n_replicas=30)
    print("Validación:", out)


def cmd_sensibilidad(args):
    out = optimo_por_ratio([10, 50, 100], config.S_NIVELES,
                           n_replicas=15, h_base=config.H_ALMACEN)
    print("S óptimo por razón p/h:", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(required=True)
    sub.add_parser("experimento").set_defaults(func=cmd_experimento)
    sub.add_parser("validacion").set_defaults(func=cmd_validacion)
    sub.add_parser("sensibilidad").set_defaults(func=cmd_sensibilidad)
    args = ap.parse_args()
    args.func(args)
