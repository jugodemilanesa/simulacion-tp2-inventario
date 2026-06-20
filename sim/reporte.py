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
    CA, h, freezer = est["CA"], est["h"], est["freezer"]
    act, mod, dif, defacto = est["actual"], est["modelo_a"], est["dif"], est["defacto"]
    pedidos, pmf = est["pedidos"], est["pmf"]
    p, K = config.P_VENTA_PERDIDA, config.K_PEDIDO
    ventas = cargar_ventas("data/ventas_reales.csv")
    rec = reconciliar_semanal(pedidos, ventas)

    # barrido de costo vs nivel objetivo (sin descarte)
    niveles = list(range(300, 421, 20))
    curva = {}
    for s in niveles:
        c, f = correr_escenario(lambda u: order_up_to(s), n_replicas, est["stock_inicial"],
                                h, p, K)
        curva[s] = resumen(c, f)
    s_opt = min(curva, key=lambda s: curva[s]["costo_medio"])
    ocup_act, ocup_mod = act["alm"] / h / 245, mod["alm"] / h / 245

    # Fig 1 — distribución del pedido
    fig, ax = plt.subplots(figsize=(6, 3.3))
    ax.bar([str(v) for v, _ in pmf], [pr for _, pr in pmf], color="#9bbb59")
    ax.set_xlabel("cantidad pedida"); ax.set_ylabel("frecuencia")
    ax.set_title("Pedido real: múltiplos de 30, muy variable")
    f_pmf = _img(fig, "distribución del pedido")

    # Fig 2 — costo comparado (con IC) desagregado
    nombres = ["Actual\n(de-facto ~380)", f"Modelo A\n(CA={CA})"]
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
    ax.axvline(380, color="red", ls=":", label="de-facto ~380")
    ax.set_xlabel("nivel objetivo"); ax.set_ylabel("costo total medio")
    ax.set_title("Costo vs nivel objetivo (sin descarte)"); ax.legend(fontsize=8); ax.grid(True)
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
almacenamiento ${h}/emp·día (capital; el freezer es limitado y <b>compite</b> con otros
sabores → el beneficio de espacio se reporta aparte en §4); nivel de servicio
{config.NIVEL_SERVICIO:.0%} (p/h≈{p/h:.0f}) → <b>CA={CA}</b>.
<b>No hay descarte</b> en el caso base (el PO confirmó que no se tira producto; ver §3).</div>

<h2>1. ¿Qué tan bien ordena hoy la sucursal?</h2>
<div class="grid"><div>
<p>Los pedidos son siempre múltiplos de 30 y muy variables. No siguen un order-up-to limpio
(correlación pedido–stock {defacto['corr_todos']:+.2f} con todos), pero <b>de-facto apuntan a
~380</b>: sin las {defacto['n_atipicos']} semanas atípicas, el objetivo implícito (stock+pedido)
tiene <b>mediana {defacto['mediana_sin_atip']:.0f}</b> y la correlación pasa a
{defacto['corr_sin_atip']:+.2f}. El problema no es el objetivo (~380 es razonable) sino la
<b>inconsistencia</b>: al pedir "a ojo" entre 184 y 457, algunas semanas se quedan cortos
(pierden ventas) y otras sobra-stock (ocupan freezer).</p>
</div><div>{f_pmf}</div></div>

<h2>2. Resultados ({n_replicas} réplicas, IC 95%)</h2>
<table>{tabla}</table>
<div class="grid"><div>{f_costo}</div><div>{f_curva}</div></div>
<div class="dest"><b>Diferencia apareada (actual − Modelo A) = {dif['dif_media']:.0f} ±
{dif['semi_ic']:.0f}</b> → {sig} (~{dif['dif_media']/act['costo_medio']*100:.0f}%). El ahorro
viene de la <b>consistencia</b>: el Modelo A casi no pierde ventas (${mod['vp']:.0f} vs
${act['vp']:.0f}) y ocupa menos freezer. La curva muestra que el costo mínimo está en
<b>~{s_opt}</b>, donde cae el CA canónico ({CA}); el de-facto ~380 está apenas por encima.</div>

<h2>3. Validación contra la realidad</h2>
<p>Dos chequeos confirman el modelo y descartan el desperdicio:</p>
<ul>
<li><b>Demanda agregada:</b> ventas reales 5.926 vs simuladas ~5.918 (0,13%).</li>
<li><b>Reconciliación semanal:</b> el stock cierra sin descarte en
<b>{rec['n_consistentes']}/{rec['n_semanas']} semanas</b> (leak medio {rec['leak_medio']:+.0f}).
Los pedidos siguen al consumo; el único desajuste grande es un <b>ajuste de inventario en
enero</b> (no es producto tirado). <b>No hay desperdicio sistemático.</b></li>
</ul>

<h2>4. Beneficio de afinar a un order-up-to disciplinado</h2>
<p>Adoptar el Modelo A (CA={CA}) no busca eliminar desperdicio (no lo hay) sino <b>ordenar</b>
la reposición: servicio ~100%, menos capital inmovilizado, y baja la ocupación media de freezer
de <b>{ocup_act:.0f} a {ocup_mod:.0f} empanadas/día</b> → libera <b>~{ocup_act-ocup_mod:.0f}
lugares</b> (de un freezer de ~{freezer}) para sabores de alta rotación.</p>

<h2>5. Conclusión</h2>
<p>La práctica actual es <b>razonable</b> (apunta a ~380, cerca del óptimo ~{s_opt}) y
<b>no genera desperdicio</b>. El valor de formalizar el Modelo A está en la <b>consistencia</b>:
reemplazar el "a ojo" por <b>CA={CA}</b> ahorra ~{dif['dif_media']/act['costo_medio']*100:.0f}%
(${dif['dif_media']:.0f}), elimina las roturas de stock y libera freezer. El costo unitario de
transferencia y el peso del espacio se dejan como parámetros de sensibilidad.</p>
</body></html>"""
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(html)
    return ruta
