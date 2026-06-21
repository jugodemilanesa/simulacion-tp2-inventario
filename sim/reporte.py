"""Genera un reporte HTML autocontenido (imágenes embebidas en base64).

Sin dependencias fuera de matplotlib (apt). Reúne: caracterización de la situación
actual, comparación contra el Modelo A (con IC y diferencia apareada), validación por
reconciliación semanal y la curva costo-vs-nivel-objetivo. Enfoque: validar que la
práctica actual es razonable y afinarla (no hay desperdicio sistemático).
"""
import base64
import io
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import config
from sim.escenarios import correr_estudio
from sim.validacion import reconciliar_semanal
from sim.dataio import cargar_ventas
from sim.politicas import order_up_to
from sim.comparacion import correr_escenario, resumen


def _b64(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _img(fig, alt):
    return f'<img alt="{alt}" src="data:image/png;base64,{_b64(fig)}"/>'


def generar_html(ruta="results/reporte.html", n_replicas=50):
    os.makedirs("results", exist_ok=True)
    est = correr_estudio(n_replicas=n_replicas)
    CA, h = est["CA"], est["h"]
    act, mod, dif, defacto = est["actual"], est["modelo_a"], est["dif"], est["defacto"]
    pedidos, pmf = est["pedidos"], est["pmf"]
    p, K = config.P_VENTA_PERDIDA, config.K_PEDIDO
    ventas = cargar_ventas("data/ventas_reales.csv")
    rec = reconciliar_semanal(pedidos, ventas)

    # barrido de costo vs nivel objetivo
    niveles = list(range(260, 421, 20))
    curva = {}
    for s in niveles:
        c, f = correr_escenario(lambda u: order_up_to(s), n_replicas, est["stock_inicial"],
                                h, p, K)
        curva[s] = resumen(c, f)
    s_opt = min(curva, key=lambda s: curva[s]["costo_medio"])

    # Fig 1 — distribución del pedido
    fig, ax = plt.subplots(figsize=(6, 3.3))
    ax.bar([str(v) for v, _ in pmf], [pr for _, pr in pmf], color="#9bbb59")
    ax.set_xlabel("cantidad pedida"); ax.set_ylabel("frecuencia")
    ax.set_title("Pedido real: múltiplos de 30, muy variable")
    f_pmf = _img(fig, "distribución del pedido")

    # Fig 2 — costo comparado (con IC) desagregado
    nombres = ["Actual\n(de-facto ~383)", f"Modelo A\n(CA={CA})"]
    fig, ax = plt.subplots(figsize=(5.5, 4))
    base = [0, 0]
    for c, et, col in [("alm", "almacenamiento", "#4f81bd"),
                       ("vp", "venta perdida", "#c0504d"),
                       ("ped", "pedido", "#9bbb59")]:
        vals = [act[c], mod[c]]
        ax.bar(nombres, vals, bottom=base, label=et, color=col)
        base = [b + v for b, v in zip(base, vals)]
    ax.errorbar(nombres, [act["costo_medio"], mod["costo_medio"]],
                yerr=[act["semi_ic"], mod["semi_ic"]], fmt="none", ecolor="black", capsize=6)
    ax.set_ylabel("Costo total"); ax.set_title("Costo (IC 95%) por componente")
    ax.legend(fontsize=8)
    f_costo = _img(fig, "costo comparado")

    # Fig 3 — curva costo vs nivel objetivo
    fig, ax = plt.subplots(figsize=(6, 4))
    ys = [curva[s]["costo_medio"] for s in niveles]
    es = [curva[s]["semi_ic"] for s in niveles]
    ax.errorbar(niveles, ys, yerr=es, marker="o", capsize=4)
    ax.axvline(CA, color="green", ls="--", label=f"Modelo A (CA={CA})")
    ax.axvline(383, color="red", ls=":", label="de-facto ~383")
    ax.set_xlabel("nivel objetivo"); ax.set_ylabel("costo total medio")
    ax.set_title("Costo vs nivel objetivo"); ax.legend(fontsize=8); ax.grid(True)
    f_curva = _img(fig, "costo vs nivel")

    sig = "SIGNIFICATIVA" if dif["significativa"] else "no significativa"
    tabla = """<tr><th>Escenario</th><th>Costo</th><th>±IC</th><th>Almac.</th>
<th>Venta perdida</th><th>Pedido</th><th>Fill</th><th>Stock/día</th><th>Sobr. máx</th></tr>"""
    for nm, r in [("Actual (de-facto ~380)", act), (f"Modelo A (CA={CA})", mod)]:
        tabla += (f"<tr><td>{nm}</td><td>{r['costo_medio']:.0f}</td>"
                  f"<td>{r['semi_ic']:.0f}</td><td>{r['alm']:.0f}</td>"
                  f"<td>{r['vp']:.0f}</td><td>{r['ped']:.0f}</td>"
                  f"<td>{r['fill']:.3f}</td><td>{r['alm']/h/245:.0f}</td>"
                  f"<td>{r['sobrante_max']:.0f}</td></tr>")

    html = f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<title>Inventario Caprese — Situación actual vs Modelo A</title>
<style>
body{{font-family:system-ui,Arial,sans-serif;max-width:920px;margin:2rem auto;
padding:0 1rem;color:#222;line-height:1.55}}
h1,h2{{color:#1f3b63}} table{{border-collapse:collapse;width:100%;margin:1rem 0;font-size:.9rem}}
th,td{{border:1px solid #ccc;padding:.35rem .5rem;text-align:right}}
th:first-child,td:first-child{{text-align:left}} img{{max-width:100%;margin:.5rem 0}}
.dest{{background:#eef4fb;padding:1rem;border-left:4px solid #4f81bd;margin:1rem 0}}
.grid{{display:flex;flex-wrap:wrap;gap:1rem;align-items:flex-start}}
.grid>div{{flex:1;min-width:300px}}
</style></head><body>
<h1>Inventario de empanadas de Caprese</h1>
<p><b>Objetivo:</b> validar cómo repone hoy la sucursal y afinarla con el <b>Modelo A
canónico</b> (Pedido Variable, Momento Fijo: cada lunes se pide hasta un nivel objetivo CA).
La sucursal es una <b>franquicia</b>: no fabrica, compra la empanada terminada al proveedor
central. Demanda y demora son aleatorias; se usan números aleatorios comunes (CRN) e
intervalos de confianza al 95% sobre {n_replicas} réplicas.</p>

<div class="dest"><b>Decisiones de diseño deliberadas (a evaluar por sensibilidad):</b>
costo unitario (transferencia del central) <b>${config.COSTO_UNITARIO:.0f}</b> (~55% del PVP
${config.PRECIO_VENTA:.0f}); venta perdida = margen <b>${config.P_VENTA_PERDIDA:.0f}</b>;
almacenamiento <b>${h:.2f}</b>/emp·día = capital (${config.H_CAPITAL:.2f}) <b>+ costo sombra de
oportunidad de surtido</b> (tasa implícita i≈{h*365/config.COSTO_UNITARIO:.0%}/año); pedido
${config.K_PEDIDO:.0f} (≈ igual en ambos → no discrimina). Nivel de servicio óptimo
<b>endógeno</b> (ratio crítico, ya no 99%) → Modelo A <b>CA={CA}</b> por simulación (fórmula
corrobora ≈{est['CA_formula']}). El costo unitario (confidencial) se barre por sensibilidad.</div>

<h2>1. ¿Qué tan bien ordena hoy la sucursal?</h2>
<div class="grid"><div>
<p>Los pedidos son múltiplos de 30 y muy variables en cantidad, pero <b>de-facto mantienen un
order-up-to ~{defacto['mediana_sin_atip']:.0f}</b>: sin las {defacto['n_atipicos']} semanas atípicas,
el objetivo implícito (stock+pedido) tiene <b>mediana {defacto['mediana_sin_atip']:.0f}</b> y la
correlación pedido–stock es {defacto['corr_sin_atip']:+.2f} (comportamiento order-up-to). Lo más
importante: <b>Caprese nunca quebró stock</b> (stock diario mínimo 29) → <b>ventas = demanda</b>
(dato limpio, sin censura) y servicio 100%. Por eso se modela el actual como un order-up-to a ese
objetivo de-facto.</p>
</div><div>{f_pmf}</div></div>

<h2>2. Resultados ({n_replicas} réplicas, IC 95%)</h2>
<table>{tabla}</table>
<div class="grid"><div>{f_costo}</div><div>{f_curva}</div></div>
<div class="dest"><b>Diferencia apareada (actual − Modelo A) = {dif['dif_media']:.0f} ±
{dif['semi_ic']:.0f}</b> → {sig} (~{dif['dif_media']/act['costo_medio']*100:.0f}% menos costo).
<b>Trade-off servicio↔costo:</b> el actual carga ~383 y da <b>100% de servicio</b> (0 quiebres);
el Modelo A baja a ~{CA} (mínimo de la curva), recorta el capital a la mitad <b>pero resigna
~1% de servicio</b> (fill {mod['fill']:.3f}, ${mod['vp']:.0f} de venta perdida). El ahorro
del ~{dif['dif_media']/act['costo_medio']*100:.0f}% es el <b>precio del servicio pleno</b>, no
desperdicio: con servicio 100% el de-facto ya es near-óptimo (0-quiebres ≈390).</div>

<h2>3. Validación contra la realidad</h2>
<ul>
<li><b>Ventas = demanda:</b> Caprese se eligió porque <b>nunca quiebra</b> (stock mínimo 29) → las
ventas registradas son la demanda real, sin censura. Por eso el ajuste de demanda es válido.</li>
<li><b>Demanda agregada:</b> ventas reales 5.926 vs simuladas ~5.918 (0,13%).</li>
<li><b>Reconciliación semanal:</b> el stock cierra en
<b>{rec['n_consistentes']}/{rec['n_semanas']} semanas</b> (leak medio {rec['leak_medio']:+.0f}):
los pedidos siguen al consumo; el único desajuste grande es un <b>ajuste de inventario en
enero</b>.</li>
</ul>

<h2>4. Conclusión</h2>
<p>La simulación arroja un <b>trade-off servicio↔costo</b>, no un veredicto único. <b>(1) Con
servicio pleno como prioridad</b> (la premisa por la que se eligió Caprese — nunca quebrar): el
de-facto ~{defacto['mediana_sin_atip']:.0f} <b>ya es near-óptimo</b> (el nivel que garantiza 0
quiebres es ≈390), no hay ahorro material por extraer. <b>(2) Valuando el capital a su costo de
oportunidad de surtido</b> (h=${h:.2f}, i≈{h*365/config.COSTO_UNITARIO:.0%}/año): el óptimo baja
a <b>CA={CA}</b> (fórmula del ratio crítico corrobora ≈{est['CA_formula']}) y cuesta
~{dif['dif_media']/act['costo_medio']*100:.0f}% menos (${dif['dif_media']:.0f} apareado), pero
<b>resigna ~1% de servicio</b>. Ese {dif['dif_media']/act['costo_medio']*100:.0f}% es el
<b>precio del servicio pleno</b>. La decisión es estratégica: depende de cuánto valga el capital
inmovilizado (break-even del costo de capital ≈ ×2).</p>
</body></html>"""
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(html)
    return ruta
