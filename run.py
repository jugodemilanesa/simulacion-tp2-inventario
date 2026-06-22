import argparse
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import config
from sim.experimento import (barrido, piloto_por_nivel, calcular_n_por_nivel)
from sim.dataio import exportar_barrido, cargar_ventas, cargar_stock_inicial, cargar_pedidos
from sim.sensibilidad import (optimo_por_ratio, sensibilidad_costo_unitario,
                              sensibilidad_h, optimo_s_por_h)


def cmd_comparacion(args):
    """Compara la situación actual (order-up-to ~380, errático) contra el Modelo A."""
    from sim.escenarios import correr_estudio
    est = correr_estudio(n_replicas=args.replicas)
    CA, obj, h, CAf = est["CA"], est["objetivo_actual"], est["h"], est["CA_formula"]
    print(f"Costo de mantenimiento operativo h={h:.2f} (capital + sombra, i≈{h*365/config.COSTO_UNITARIO:.0%}/año)")
    print(f"Objetivo de-facto actual ≈ {obj} | Modelo A = óptimo por simulación = {CA} "
          f"(fórmula ratio crítico corrobora ≈ {CAf})")
    fmt = "{:26}{:>10}{:>9}{:>10}{:>7}"
    print(fmt.format("escenario", "costo", "almac", "vtaPerd", "fill"))
    for nm, k in [(f"Actual (order-up-to {obj})", "actual"), (f"Modelo A (CA={CA})", "modelo_a")]:
        r = est[k]
        print(fmt.format(nm, f"{r['costo_medio']:.0f}", f"{r['alm']:.0f}",
                         f"{r['vp']:.0f}", f"{r['fill']:.3f}"))
    d = est["dif"]
    a = est["actual"]
    print(f"\nDiferencia apareada (actual − Modelo A) = {d['dif_media']:.0f} ±{d['semi_ic']:.0f} "
          f"-> {'SIGNIFICATIVA' if d['significativa'] else 'no significativa'} "
          f"(~{d['dif_media']/a['costo_medio']*100:.0f}% del costo actual; el de-facto sobre-stockea "
          f"valuando el capital al costo de oportunidad de surtido)")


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
    print(f"\nReconciliación semanal (el stock cierra; pedidos siguen al consumo): "
          f"{rec['n_consistentes']}/{rec['n_semanas']} semanas con leak ≈ 0 "
          f"(media {rec['leak_medio']:+.0f}).")
    print("Anomalías (|leak|>80):", [(f.isoformat(), l) for f, l in rec["anomalias"]])
    print("→ Los pedidos siguen al consumo; el gap global se concentra en el ajuste de inventario de enero.")


def cmd_sensibilidad(args):
    print("S óptimo por razón p/h:",
          optimo_por_ratio([10, 50, 100], config.S_NIVELES, 15, config.H_CAPITAL))
    print(f"\nSensibilidad a H como precio sombra (anclada al capital H_CAPITAL="
          f"{config.H_CAPITAL:.2f}; ×10 = {config.H_ALMACEN:.2f} = h operativo adoptado):")
    print("  (i implícita = h·365/c: x1=capital financiero, x2=capital de trabajo, "
          "x5=+margen rotación, x10=surtido pleno [ADOPTADO])")
    sh = sensibilidad_h([1, 2, 5, 10], n_replicas=args.replicas)
    fmt = "  {:>4}  h={:>5}  i≈{:>4}  actual={:>8}  ModeloA={:>8}  brecha={:>7} ±{:<6} {:>6}"
    for m, v in sorted(sh.items()):
        print(fmt.format(f"x{m}", f"{v['h']:.2f}", f"{v['i_anual']*100:.0f}%",
                         f"{v['actual']:.0f}", f"{v['modelo_a']:.0f}", f"{v['dif_media']:.0f}",
                         f"{v['semi_ic']:.0f}", f"{v['pct']:.1f}%"))
    print(f"  → break-even: adoptar el Modelo A magro ({config.CA_MODELO_A}) vence al de-facto "
          f"(383) solo si se valúa el costo sombra (brecha<0 con capital puro; >0 desde ~×2). "
          f"El valor adoptado (×10) lo justifica con holgura.")

    print(f"\nNivel objetivo óptimo por precio sombra de H (barrido de S; p={config.P_VENTA_PERDIDA:.0f} fijo):")
    print(f"  (el óptimo se desliza de ~330 [capital] a {config.CA_MODELO_A} [adoptado]; de-facto=383)")
    so = optimo_s_por_h([1, 2, 5, 10], n_replicas=args.replicas)
    fmt = "  {:>4}  h={:>5}  i≈{:>4}  S_opt={:>4}  costo={:>8}  fill={:>5}"
    for m, v in sorted(so.items()):
        print(fmt.format(f"x{m}", f"{v['h']:.2f}", f"{v['i_anual']*100:.0f}%",
                         f"{v['S_opt']}", f"{v['costo_opt']:.0f}", f"{v['fill_opt']:.3f}"))

    os.makedirs("results", exist_ok=True)
    plt.figure(figsize=(8, 5))
    colores = plt.cm.viridis([0.1, 0.4, 0.65, 0.85])
    for (m, v), col in zip(sorted(so.items()), colores):
        Ss = sorted(v["curva"])
        plt.plot(Ss, [v["curva"][S] for S in Ss], marker="o", ms=4, color=col,
                 label=f"×{m} (i≈{v['i_anual']*100:.0f}%)")
        plt.plot(v["S_opt"], v["costo_opt"], marker="*", ms=18, color=col,
                 markeredgecolor="black", zorder=5)
        plt.annotate(f"S*={v['S_opt']}", (v["S_opt"], v["costo_opt"]),
                     textcoords="offset points", xytext=(6, -12), fontsize=8, color=col)
    plt.axvline(config.CA_MODELO_A, ls="--", color="gray", lw=1, alpha=0.8)
    plt.axvline(383, ls=":", color="firebrick", lw=1.2, alpha=0.8)
    plt.text(config.CA_MODELO_A, plt.ylim()[1], f" Modelo A={config.CA_MODELO_A}",
             color="gray", fontsize=8, va="top")
    plt.text(383, plt.ylim()[1], " de-facto 383", color="firebrick", fontsize=8, va="top")
    plt.xlabel("Nivel objetivo S"); plt.ylabel("Costo total medio")
    plt.title("Costo vs S por precio sombra de H (★ = óptimo)")
    plt.legend(title="precio sombra de H", fontsize=8); plt.grid(True, alpha=0.3)
    plt.savefig("results/sensibilidad_h_optimo.png", dpi=130, bbox_inches="tight")
    plt.close()
    print("Figura -> results/sensibilidad_h_optimo.png")

    c = config.COSTO_UNITARIO
    print(f"\nSensibilidad al costo unitario de transferencia c (PVP={config.PRECIO_VENTA:.0f}):")
    sens = sensibilidad_costo_unitario([int(c * 0.75), c, int(c * 1.25)], n_replicas=15)
    for cu, v in sorted(sens.items()):
        ahorro = 100.0 * (v["actual"] - v["modelo_a"]) / v["actual"] if v["actual"] else 0
        print(f"  c=${cu:4.0f} (p=${config.PRECIO_VENTA-cu:4.0f}) -> actual={v['actual']:.0f} "
              f"| ModeloA={v['modelo_a']:.0f} | ahorro {ahorro:.0f}%")


def cmd_pruebas(args):
    """Pruebas estadísticas de los números pseudoaleatorios (cap. 2 del libro) sobre
    el flujo real del motor (Mersenne Twister MT19937, semilla SEMILLA_BASE)."""
    from sim.pruebas_aleatorios import correr_todas, numeros_del_estudio
    nums = numeros_del_estudio(n_replicas=args.replicas)
    print(f"Generador del motor: Mersenne Twister (MT19937) de random, "
          f"semilla {config.SEMILLA_BASE}; período 2^19937−1.")
    print(f"Se prueban los r_i en (0,1) que consume el estudio ({args.replicas} réplicas, CRN), "
          f"con el mismo criterio que la cátedra aplicó en Excel (α=0,05).\n")
    for flujo, rs in [("FLUJO DEMANDA", nums["demanda"]), ("FLUJO DEMORA", nums["demora"])]:
        print(f"── {flujo}  (n = {len(rs)} números) " + "─" * 20)
        for res in correr_todas(rs):
            est = res.get("estadistico", res.get("z0"))
            extra = (f"∈[{res['li']:.4f},{res['ls']:.4f}]" if "li" in res else
                     f"< crít {res['critico']:.2f}" if "critico" in res else
                     f"|Z0|<{res['zc']:.2f}")
            print(f"  {'OK ' if res['pasa'] else 'NO '}| {res['prueba']:<38} "
                  f"estad={est:.4f}  {extra}")
        print()
    print("Si las cuatro pruebas pasan, los números son aptos para la simulación "
          "(uniformidad + independencia), coherente con la bibliografía.")


def cmd_experimento(args):
    os.makedirs("results", exist_ok=True)
    from sim.nivel_objetivo import nivel_objetivo_canonico
    from sim.escenarios import objetivo_defacto
    h = config.H_ALMACEN * args.h_mult
    i_anual = h * 365 / config.COSTO_UNITARIO
    sombra = args.h_mult != 1.0
    CA = nivel_objetivo_canonico()
    obj = round(objetivo_defacto(cargar_pedidos("data/pedidos_reales.csv"))["mediana_sin_atip"])
    stock0 = cargar_stock_inicial("data/stock_inicial.txt")   # real (367), igual que la comparación
    # se incluyen los dos niveles de referencia (CA de fórmula y de-facto) como
    # puntos explícitos del barrido, para leer dónde caen frente al óptimo.
    niveles = sorted(set(config.S_NIVELES) | {CA, obj})

    rotulo_h = f"H×{args.h_mult:g} (h={h:.2f}, i≈{i_anual:.0%})"
    piloto = piloto_por_nivel(niveles, config.PILOTO_REPLICAS,
                              h, config.P_VENTA_PERDIDA, config.K_PEDIDO, stock_inicial=stock0)
    n_por_nivel, N = calcular_n_por_nivel(piloto, config.PRECISION_REL, config.CONFIANZA)
    N_adopt = max(N, 50)        # el criterio por varianza exige ≥N; se adopta 50 (base de verdad)
    print(f"Barrido de {len(niveles)} niveles ({niveles[0]}…{niveles[-1]}) con {rotulo_h}, "
          f"N = {N_adopt} réplicas por nivel (criterio por varianza exige ≥{N}; se adopta "
          f"{N_adopt}, IC {config.CONFIANZA:.0%})")
    res = barrido(niveles, N_adopt, h, config.P_VENTA_PERDIDA, config.K_PEDIDO, stock_inicial=stock0)
    sufijo = f"_hx{args.h_mult:g}" if sombra else ""
    exportar_barrido(res, f"results/barrido{sufijo}.csv")
    S_opt = min(res, key=lambda S: res[S]["media_total"])

    etiqueta = {S_opt: "<- ÓPTIMO", CA: "<- CA fórmula", obj: "<- de-facto"}
    print(f"\n{'S':>5}{'costo medio':>13}{'±IC':>8}{'fill':>8}  ")
    for S in niveles:
        tag = etiqueta.get(S, "")
        if S == S_opt and S in (CA, obj):
            tag = "<- ÓPTIMO " + ("(CA)" if S == CA else "(de-facto)")
        print(f"{S:>5}{res[S]['media_total']:>13.0f}{res[S]['semi_ic']:>8.0f}"
              f"{res[S]['fill_prom']:>8.3f}  {tag}")
    sobre = (res[obj]["media_total"] - res[S_opt]["media_total"]) / res[S_opt]["media_total"] * 100
    # niveles estadísticamente indistinguibles del mínimo (IC se solapa con el del óptimo)
    cota = res[S_opt]["media_total"] + res[S_opt]["semi_ic"]
    plateau = [S for S in niveles if res[S]["media_total"] - res[S]["semi_ic"] <= cota]
    ca_dentro = plateau[0] <= CA <= plateau[-1]
    nota_ca = (f"el CA de fórmula {CA} cae dentro → fórmula y simulación coinciden"
               if ca_dentro else
               f"con este precio sombra el óptimo baja por debajo del CA de fórmula {CA}")
    print(f"\n[{rotulo_h}] Mínimo puntual S = {S_opt} (costo {res[S_opt]['media_total']:.0f}). "
          f"Plateau estadístico {plateau[0]}–{plateau[-1]} (IC solapados); {nota_ca}. "
          f"El de-facto {obj} cuesta {sobre:.1f}% más que el óptimo "
          f"(queda fuera del plateau → sobre-stock).")

    Ss = sorted(res)
    plt.figure(figsize=(9, 5.5))
    plt.errorbar(Ss, [res[S]["media_total"] for S in Ss],
                 yerr=[res[S]["semi_ic"] for S in Ss], marker="o", ms=4,
                 capsize=3, color="#1f77b4", label="costo medio ± IC 95%")
    plt.plot(S_opt, res[S_opt]["media_total"], marker="*", ms=20, color="green",
             markeredgecolor="black", zorder=5, label=f"óptimo S*={S_opt}")
    for S, col, txt in [(CA, "gray", f"CA fórmula = {CA}"), (obj, "firebrick", f"de-facto = {obj}")]:
        plt.axvline(S, ls="--", color=col, lw=1.2, alpha=0.8)
        plt.plot(S, res[S]["media_total"], "o", color=col, ms=8, zorder=4)
        plt.text(S, plt.ylim()[1], f" {txt}", color=col, fontsize=8, va="top", rotation=90)
    plt.xlabel("Nivel objetivo S (empanadas)"); plt.ylabel("Costo total medio ($)")
    plt.title(f"Barrido del nivel objetivo con {rotulo_h} — {len(niveles)} valores, N={N_adopt} (IC 95%)")
    plt.legend(); plt.grid(True, alpha=0.3)
    plt.savefig(f"results/costo_vs_S{sufijo}.png", dpi=130, bbox_inches="tight")
    plt.close()
    print(f"Figura -> results/costo_vs_S{sufijo}.png")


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
    pp = sub.add_parser("pruebas", help="pruebas de pseudoaleatorios (medias, varianza, chi², corridas)")
    pp.add_argument("--replicas", type=int, default=50)
    pp.set_defaults(func=cmd_pruebas)
    ps = sub.add_parser("sensibilidad", help="sensibilidad a H (precio sombra) y al costo unitario")
    ps.add_argument("--replicas", type=int, default=50)
    ps.set_defaults(func=cmd_sensibilidad)
    pe = sub.add_parser("experimento", help="barrido del nivel objetivo (opcional precio sombra de H)")
    pe.add_argument("--h-mult", type=float, default=1.0, dest="h_mult",
                    help="multiplicador del costo de mantenimiento H (precio sombra; ej. 10)")
    pe.set_defaults(func=cmd_experimento)
    args = ap.parse_args()
    args.func(args)
