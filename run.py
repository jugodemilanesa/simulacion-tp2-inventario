import argparse
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import config
from sim.experimento import (barrido, piloto_por_nivel, calcular_n_por_nivel)
from sim.dataio import exportar_barrido, cargar_ventas, cargar_stock_inicial, cargar_pedidos
from sim.sensibilidad import optimo_por_ratio, sensibilidad_descarte


def cmd_comparacion(args):
    """Compara la situación actual (order-up-to ~380, errático) contra el Modelo A."""
    from sim.escenarios import correr_estudio
    est = correr_estudio(n_replicas=args.replicas)
    CA, h = est["CA"], est["h"]
    print(f"CA canónico (servicio {config.NIVEL_SERVICIO:.0%}) = {CA} | sin descarte "
          f"(no hay desperdicio sistemático) | freezer={est['freezer']}")
    fmt = "{:24}{:>10}{:>9}{:>10}{:>7}{:>9}"
    print(fmt.format("escenario", "costo", "almac", "vtaPerd", "fill", "stk/día"))
    for nm, k in [("Actual (de-facto ~380)", "actual"), (f"Modelo A (CA={CA})", "modelo_a")]:
        r = est[k]
        print(fmt.format(nm, f"{r['costo_medio']:.0f}", f"{r['alm']:.0f}",
                         f"{r['vp']:.0f}", f"{r['fill']:.3f}", f"{r['alm']/h/245:.0f}"))
    d = est["dif"]
    a, m = est["actual"], est["modelo_a"]
    print(f"\nDiferencia apareada (actual − Modelo A) = {d['dif_media']:.0f} ±{d['semi_ic']:.0f} "
          f"-> {'SIGNIFICATIVA' if d['significativa'] else 'no significativa'} "
          f"(~{d['dif_media']/a['costo_medio']*100:.0f}%)")
    print(f"Libera ~{(a['alm']-m['alm'])/h/245:.0f} lugares de freezer/día.")


def cmd_reporte(args):
    from sim.reporte import generar_html
    ruta = generar_html(n_replicas=args.replicas)
    print(f"Reporte -> {ruta}")


def cmd_validacion(args):
    from sim.validacion import comparar_politica_actual, reconciliar_semanal
    ventas = cargar_ventas("data/ventas_reales.csv")
    stock0 = cargar_stock_inicial("data/stock_inicial.txt")
    pedidos = cargar_pedidos("data/pedidos_reales.csv")
    print("Demanda agregada:", comparar_politica_actual(ventas, stock0))
    rec = reconciliar_semanal(pedidos, ventas)
    print(f"\nReconciliación semanal (stock cierra sin descarte): "
          f"{rec['n_consistentes']}/{rec['n_semanas']} semanas con leak ≈ 0 "
          f"(media {rec['leak_medio']:+.0f}).")
    print("Anomalías (|leak|>80):", [(f.isoformat(), l) for f, l in rec["anomalias"]])
    print("→ Los pedidos siguen al consumo; el gap global se concentra en el ajuste de inventario de enero.")


def cmd_sensibilidad(args):
    print("S óptimo por razón p/h:",
          optimo_por_ratio([10, 50, 100], config.S_NIVELES, 15, config.H_ALMACEN))
    cap, cd = config.FREEZER_CAPACIDAD, config.COSTO_DESCARTE
    print("\nSensibilidad capacidad × costo_descarte (costo del actual empírico):")
    sens = sensibilidad_descarte([int(cap * 0.75), cap, int(cap * 1.25)],
                                 [cd * 0.5, cd, cd * 2], n_replicas=15)
    for (c, d), v in sorted(sens.items()):
        print(f"  cap={c:4} desc=${d:5.0f} -> actual={v['actual']:.0f} "
              f"| ModeloA={v['modelo_a']:.0f}")


def cmd_experimento(args):
    os.makedirs("results", exist_ok=True)
    piloto = piloto_por_nivel(config.S_NIVELES, config.PILOTO_REPLICAS,
                              config.H_ALMACEN, config.P_VENTA_PERDIDA, config.K_PEDIDO)
    n_por_nivel, N = calcular_n_por_nivel(piloto, config.PRECISION_REL, config.CONFIANZA)
    print(f"N adoptado = {N} réplicas (máximo sobre niveles)")
    res = barrido(config.S_NIVELES, N, config.H_ALMACEN,
                  config.P_VENTA_PERDIDA, config.K_PEDIDO)
    exportar_barrido(res, "results/barrido.csv")
    S_opt = min(res, key=lambda S: res[S]["media_total"])
    print(f"S de costo mínimo = {S_opt}  (costo medio {res[S_opt]['media_total']:.0f})")
    Ss = sorted(res)
    plt.errorbar(Ss, [res[S]["media_total"] for S in Ss],
                 yerr=[res[S]["semi_ic"] for S in Ss], marker="o", capsize=4)
    plt.xlabel("Nivel objetivo S"); plt.ylabel("Costo total medio")
    plt.title("Costo total vs S (IC 95%)"); plt.grid(True)
    plt.savefig("results/costo_vs_S.png", dpi=130, bbox_inches="tight")
    print("Figura -> results/costo_vs_S.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Estudio de inventario de empanadas Caprese")
    sub = ap.add_subparsers(required=True)
    pc = sub.add_parser("comparacion", help="situación actual vs Modelo A")
    pc.add_argument("--replicas", type=int, default=50)
    pc.set_defaults(func=cmd_comparacion)
    pr = sub.add_parser("reporte", help="genera results/reporte.html")
    pr.add_argument("--replicas", type=int, default=50)
    pr.set_defaults(func=cmd_reporte)
    sub.add_parser("validacion").set_defaults(func=cmd_validacion)
    sub.add_parser("sensibilidad").set_defaults(func=cmd_sensibilidad)
    sub.add_parser("experimento").set_defaults(func=cmd_experimento)
    args = ap.parse_args()
    args.func(args)
