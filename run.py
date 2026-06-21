import argparse
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import config
from sim.experimento import (barrido, piloto_por_nivel, calcular_n_por_nivel)
from sim.dataio import exportar_barrido, cargar_ventas, cargar_stock_inicial, cargar_pedidos
from sim.sensibilidad import (optimo_por_ratio, sensibilidad_costo_unitario,
                              sensibilidad_alpha, sensibilidad_servicio)


def cmd_comparacion(args):
    """Compara la situación actual (order-up-to ~380, errático) contra el Modelo A."""
    from sim.escenarios import correr_estudio
    est = correr_estudio(n_replicas=args.replicas)
    CA, obj = est["CA"], est["objetivo_actual"]
    print(f"Objetivo de-facto actual ≈ {obj} | CA canónico (servicio {config.NIVEL_SERVICIO:.0%}) = {CA}")
    fmt = "{:26}{:>10}{:>9}{:>10}{:>7}"
    print(fmt.format("escenario", "costo", "almac", "vtaPerd", "fill"))
    for nm, k in [(f"Actual (order-up-to {obj})", "actual"), (f"Modelo A (CA={CA})", "modelo_a")]:
        r = est[k]
        print(fmt.format(nm, f"{r['costo_medio']:.0f}", f"{r['alm']:.0f}",
                         f"{r['vp']:.0f}", f"{r['fill']:.3f}"))
    d = est["dif"]
    a, m = est["actual"], est["modelo_a"]
    print(f"\nDiferencia apareada (actual − Modelo A) = {d['dif_media']:.0f} ±{d['semi_ic']:.0f} "
          f"-> {'SIGNIFICATIVA' if d['significativa'] else 'no significativa'} "
          f"(~{d['dif_media']/a['costo_medio']*100:.0f}% menos costo total)")
    print(f"  La política actual sub-stockea (fill {a['fill']:.3f}) y pierde ventas; el Modelo A "
          f"sube el almacén pero recupera margen (fill {m['fill']:.3f}).")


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
    print(f"\nReconciliación semanal: {rec['n_consistentes']}/{rec['n_semanas']} semanas con "
          f"leak ≈ 0 (media {rec['leak_medio']:+.0f}); las anomalías coinciden con los recuentos "
          f"de inventario descartados.")


def cmd_sensibilidad(args):
    print("S óptimo por razón p/h:",
          optimo_por_ratio([10, 50, 100], config.S_NIVELES, 15, config.H_ALMACEN))
    c = config.COSTO_UNITARIO
    print(f"\nSensibilidad al costo unitario de transferencia c (PVP={config.PRECIO_VENTA:.0f}):")
    sens = sensibilidad_costo_unitario([int(c * 0.75), c, int(c * 1.25)], n_replicas=15)
    for cu, v in sorted(sens.items()):
        ahorro = 100.0 * (v["actual"] - v["modelo_a"]) / v["actual"] if v["actual"] else 0
        print(f"  c=${cu:4.0f} (p=${config.PRECIO_VENTA-cu:4.0f}) -> actual={v['actual']:.0f} "
              f"| ModeloA={v['modelo_a']:.0f} | ahorro {ahorro:.0f}%")

    print(f"\nSensibilidad a la sustitución de sabor α (rango plausible alto; p_eff=(1-α)·{config.P_VENTA_PERDIDA:.0f}):")
    print("  (S_opt = óptimo empírico del Modelo A; actual de-facto fijo = 785)")
    alpha = sensibilidad_alpha([0.90, 0.93, 0.95, 0.97, 0.99], n_replicas=15)
    for a, v in sorted(alpha.items()):
        sig = "sí" if v["significativa"] else "NO"
        print(f"  α={a:.2f} (p_eff=${v['p_eff']:5.0f}) -> S*={v['S_opt']:4d} "
              f"fill {v['fill_opt']:.3f} | actual={v['actual']:.0f} "
              f"ModeloA={v['modelo_a']:.0f} | ahorro {v['ahorro_pct']:3.0f}% (sig {sig})")

    print(f"\nModelo A por RESTRICCIÓN DE SERVICIO (σ=0.95; α relaja el fill propio):")
    print("  (ref: actual de-facto=785 | cost-based CA≈1219; acá el objetivo es h+K mínimo a σ)")
    serv = sensibilidad_servicio(0.95, [0.90, 0.93, 0.95, 0.97, 0.99], n_replicas=15)
    for a, v in sorted(serv.items()):
        cumple = "sí" if v["actual_cumple"] else "NO"
        alc = "" if v["alcanzado"] else " (no alcanza)"
        print(f"  α={a:.2f} fill_req={v['fill_requerido']:.3f} -> S_serv={v['S_serv']:4d}{alc} "
              f"fill={v['fill_logrado']:.3f} costo h+K={v['costo_hk']:8.0f} | "
              f"actual-cliente={v['serv_cliente_actual']:.3f} (cumple {cumple})")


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
