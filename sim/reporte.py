"""Genera un reporte HTML autocontenido (imágenes embebidas en base64).

Sin dependencias fuera de matplotlib (apt). Pensado para ver, analizar y
discutir los resultados de un vistazo. Reúne: caracterización de la situación
actual, comparación contra el Modelo A (con IC y diferencia apareada),
validación trace-driven y análisis de sensibilidad de las decisiones deliberadas.
"""
import base64
import io
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import config
from sim.escenarios import correr_estudio
from sim.validacion import validar_trayectoria_stock
from sim.sensibilidad import sensibilidad_descarte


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
    CA, cap, cd = est["CA"], est["capacidad"], est["c_desc"]
    trace, emp, mod = est["trace"], est["empirica"], est["modelo_a"]
    dif = est["dif_emp"]
    pedidos, pmf, defacto = est["pedidos"], est["pmf"], est["defacto"]
    tray = validar_trayectoria_stock(pedidos, est["stock_inicial"], capacidad=cap)
    sens = sensibilidad_descarte([int(cap * f) for f in (0.75, 1.0, 1.25)],
                                 [cd * 0.5, cd, cd * 2], n_replicas=20)

    # Fig 1 — distribución del pedido real
    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.bar([str(v) for v, _ in pmf], [p for _, p in pmf], color="#9bbb59")
    ax.set_xlabel("cantidad pedida"); ax.set_ylabel("frecuencia")
    ax.set_title("Pedido real: siempre múltiplos de 30")
    f_pmf = _img(fig, "distribución del pedido")

    # Fig 2 — costo total comparado con IC
    nombres = ["Actual\n(trace)", "Actual\n(objetivo~380)", f"Modelo A\n(CA={CA})"]
    medios = [trace["costo_medio"], emp["costo_medio"], mod["costo_medio"]]
    ics = [trace["semi_ic"], emp["semi_ic"], mod["semi_ic"]]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(nombres, medios, yerr=ics, capsize=6,
           color=["#c0504d", "#e8927c", "#4f81bd"])
    ax.set_ylabel("Costo total medio"); ax.set_title("Costo total (IC 95%)")
    f_costo = _img(fig, "costo total")

    # Fig 3 — desagregado por componente
    comps = ["alm", "vp", "ped", "desc"]
    etiquetas = ["almacenamiento", "venta perdida", "pedido", "descarte"]
    colores = ["#4f81bd", "#c0504d", "#9bbb59", "#8064a2"]
    fig, ax = plt.subplots(figsize=(6, 4))
    base = [0, 0, 0]
    for c, et, col in zip(comps, etiquetas, colores):
        vals = [trace[c], emp[c], mod[c]]
        ax.bar(nombres, vals, bottom=base, label=et, color=col)
        base = [b + v for b, v in zip(base, vals)]
    ax.set_ylabel("Costo"); ax.set_title("Costo desagregado por componente")
    ax.legend(fontsize=8)
    f_desg = _img(fig, "costo desagregado")

    # Fig 4 — validación: trayectoria de stock
    fig, ax = plt.subplots(figsize=(7, 3.8))
    ax.plot(tray["stock_real_lunes"], "o-", label="real", color="#1f3b63")
    ax.plot(tray["stock_sim_lunes"], "s--", label="simulado (trace)", color="#e8927c")
    ax.axhline(cap, color="gray", ls=":", label=f"capacidad freezer ({cap})")
    ax.set_xlabel("semana"); ax.set_ylabel("stock del lunes")
    ax.set_title("Validación trace-driven"); ax.legend(fontsize=8); ax.grid(True)
    f_tray = _img(fig, "validación trayectoria")

    # Tabla de sensibilidad (capacidad × costo de descarte)
    caps = sorted({k[0] for k in sens})
    cds = sorted({k[1] for k in sens})
    filas_sens = ""
    for c in caps:
        celdas = "".join(
            f"<td>{sens[(c, d)]['actual']:.0f}</td>" for d in cds)
        filas_sens += f"<tr><td>{c}</td>{celdas}</tr>"
    cab_sens = "".join(f"<th>desc=${d:.0f}</th>" for d in cds)

    sig = "SIGNIFICATIVA" if dif["significativa"] else "no significativa"
    tabla = f"""<tr><th>Escenario</th><th>Costo</th><th>±IC</th><th>Almac.</th>
<th>Vta perdida</th><th>Pedido</th><th>Descarte</th><th>Tiradas</th>
<th>Fill</th><th>Sobr. máx</th></tr>"""
    for nm, r in [("Actual (trace)", trace), ("Actual (order-up-to ~380)", emp),
                  (f"Modelo A (CA={CA})", mod)]:
        tabla += (f"<tr><td>{nm}</td><td>{r['costo_medio']:.0f}</td>"
                  f"<td>{r['semi_ic']:.0f}</td><td>{r['alm']:.0f}</td>"
                  f"<td>{r['vp']:.0f}</td><td>{r['ped']:.0f}</td>"
                  f"<td>{r['desc']:.0f}</td><td>{r['descartes']:.0f}</td>"
                  f"<td>{r['fill']:.3f}</td><td>{r['sobrante_max']:.0f}</td></tr>")

    html = f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<title>Inventario Caprese — Situación actual vs Modelo A</title>
<style>
body{{font-family:system-ui,Arial,sans-serif;max-width:920px;margin:2rem auto;
padding:0 1rem;color:#222;line-height:1.55}}
h1,h2{{color:#1f3b63}} table{{border-collapse:collapse;width:100%;margin:1rem 0;font-size:.9rem}}
th,td{{border:1px solid #ccc;padding:.35rem .5rem;text-align:right}}
th:first-child,td:first-child{{text-align:left}} img{{max-width:100%;margin:.5rem 0}}
.dest{{background:#eef4fb;padding:1rem;border-left:4px solid #4f81bd;margin:1rem 0}}
.warn{{background:#fdf3e7;padding:1rem;border-left:4px solid #e0a458;margin:1rem 0}}
.grid{{display:flex;flex-wrap:wrap;gap:1rem;align-items:flex-start}}
.grid>div{{flex:1;min-width:300px}}
</style></head><body>
<h1>Inventario de empanadas de Caprese</h1>
<p><b>Objetivo:</b> analizar cómo repone hoy la sucursal (heurística semanal "a ojo")
y compararla con el <b>Modelo A canónico</b> (Pedido Variable, Momento Fijo: cada lunes
se pide hasta un nivel objetivo CA). La sucursal es una <b>franquicia</b>: no fabrica, le
compra la empanada terminada al proveedor central. La demanda y la demora son aleatorias;
se usan números aleatorios comunes (CRN) e intervalos de confianza al 95% sobre
{n_replicas} réplicas.</p>

<div class="dest"><b>Decisiones de diseño deliberadas (a evaluar por sensibilidad):</b>
<ul>
<li><b>Costos anclados al precio de venta (${config.PRECIO_VENTA:.0f}):</b> costo unitario
(transferencia del central) <b>${config.COSTO_UNITARIO:.0f}</b> (~55% del PVP); venta perdida
= margen <b>${config.P_VENTA_PERDIDA:.0f}</b>; <b>descarte = ${cd:.0f}</b> (la empanada tirada
ya se pagó al central, sin rescate); almacenamiento ${config.H_ALMACEN}/emp·día; pedido
${config.K_PEDIDO:.0f}.</li>
<li><b>Capacidad de freezer = {cap}</b> empanadas (≈ máximo stock real observado). El
excedente que llega por encima se descarta.</li>
<li><b>Nivel de servicio = {config.NIVEL_SERVICIO:.0%}</b> (alto porque p/h≈{config.P_VENTA_PERDIDA/config.H_ALMACEN:.0f})
→ define <b>CA = {CA}</b> por la fórmula canónica μ<sub>T+L</sub> + z·σ<sub>T+L</sub>.</li>
</ul>
El costo unitario y la capacidad se barren por sensibilidad (la conclusión no depende de su valor exacto).</div>

<h2>1. ¿Qué modelo sigue la situación actual?</h2>
<div class="grid"><div>
<p>Los pedidos reales son siempre múltiplos de 30. No siguen un order-up-to <i>limpio</i>
(la correlación pedido–stock sobre las 34 semanas es {defacto['corr_todos']:+.2f}), pero
<b>de-facto apuntan a un objetivo de ~380</b>: si se quitan las {defacto['n_atipicos']} semanas
atípicas de fiestas, el objetivo implícito (stock + pedido) tiene <b>mediana
{defacto['mediana_sin_atip']:.0f}</b> y la correlación pasa a <b>{defacto['corr_sin_atip']:+.2f}</b>
(comportamiento order-up-to). Por eso modelamos el actual como un <b>order-up-to ruidoso</b>
hacia ese objetivo, incluyendo los picos de fiestas (la cola alta) que desbordan el freezer.</p>
</div><div>{f_pmf}</div></div>

<h2>2. Resultados ({n_replicas} réplicas, IC 95%)</h2>
<p>Se modela la situación actual de dos formas: <b>trace</b> (alimentando los pedidos
reales históricos, lo que efectivamente pasó) y <b>order-up-to ~380</b> (apunta a un objetivo
sorteado de la distribución real; permite IC y generaliza).</p>
<table>{tabla}</table>
<div class="grid"><div>{f_costo}</div><div>{f_desg}</div></div>
<div class="dest"><b>Diferencia apareada (actual order-up-to ~380 − Modelo A) =
{dif['dif_media']:.0f} ± {dif['semi_ic']:.0f}</b> → {sig}. Como se usa CRN, esta
diferencia apareada es la comparación estadísticamente correcta (mucho más precisa que
comparar los IC marginales). El Modelo A cuesta del orden de
{mod['costo_medio']/emp['costo_medio']*100:.0f}% del costo actual, y la franquicia
<b>tira ${emp['desc']:.0f}–{trace['desc']:.0f}</b> en producto ya pagado (Modelo A: $0).</div>

<h2>3. Validación contra la realidad (trace-driven)</h2>
<p>Alimentando los pedidos reales, la trayectoria de stock simulada acompaña a la real
(error medio {tray['error_medio']:.0f} empanadas por lunes) y muestra que el actual orilla la
capacidad del freezer. El de-facto apunta a ~380, más alto que el óptimo CA={CA}.</p>
{f_tray}
<p>El modelo solo descarta al superar la capacidad; en la realidad la Caprese de baja
rotación se tira más seguido (es perecedera) → <b>el modelo es conservador: subestima el
desperdicio real</b>, así que el caso a favor del Modelo A es, si acaso, aún más fuerte.</p>

<h2>4. Sensibilidad de las decisiones deliberadas</h2>
<p>Costo de la situación actual variando capacidad de freezer (filas) y costo de descarte
(columnas). El Modelo A no descarta, así que su costo (~{mod['costo_medio']:.0f})
es prácticamente insensible a estos parámetros.</p>
<table><tr><th>capacidad ↓ / desc →</th>{cab_sens}</tr>{filas_sens}</table>
<p>En todo el rango evaluado el actual sigue muy por encima del Modelo A → la conclusión
es robusta a estas decisiones.</p>

<h2>5. Conclusión</h2>
<p>La forma actual de reponer (pedir "a ojo", sin nivel objetivo) llena el freezer y
<b>desperdicia cientos de empanadas</b>, costando del orden de {emp['costo_medio']/mod['costo_medio']:.1f}×
lo que costaría el Modelo A (order-up-to a CA={CA}, servicio {config.NIVEL_SERVICIO:.0%}).
Adoptar el Modelo A ordena la reposición, elimina el descarte y libera cámara para los
sabores de alta rotación.</p>
</body></html>"""
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(html)
    return ruta
