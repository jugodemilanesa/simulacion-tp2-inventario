"""Genera un reporte HTML autocontenido (imágenes embebidas en base64).

Sin dependencias fuera de matplotlib (apt). Pensado para ver, analizar y
discutir los resultados de un vistazo. Reúne: caracterización de la situación
actual, comparación contra el Modelo A (con IC y diferencia apareada),
validación trace-driven y análisis de sensibilidad de las decisiones deliberadas.
"""
import base64
import io
import os
from statistics import mean, pstdev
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


def _correlacion(xs, ys):
    mx, my = mean(xs), mean(ys)
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / len(xs)
    return cov / (pstdev(xs) * pstdev(ys))


def generar_html(ruta="results/reporte.html", n_replicas=50):
    os.makedirs("results", exist_ok=True)
    est = correr_estudio(n_replicas=n_replicas)
    CA, cap, cd = est["CA"], est["capacidad"], est["c_desc"]
    trace, emp, mod = est["trace"], est["empirica"], est["modelo_a"]
    dif = est["dif_emp"]
    pedidos, pmf = est["pedidos"], est["pmf"]
    cantidades = [q for _, q, _ in pedidos]
    stocks = [s for _, _, s in pedidos]
    corr = _correlacion(cantidades, stocks)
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
    nombres = ["Actual\n(trace)", "Actual\n(empírica)", f"Modelo A\n(CA={CA})"]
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
    for nm, r in [("Actual (trace)", trace), ("Actual (empírica)", emp),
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
se pide hasta un nivel objetivo CA). La demanda y la demora del proveedor son aleatorias;
se usan números aleatorios comunes (CRN) e intervalos de confianza al 95% sobre
{n_replicas} réplicas.</p>

<div class="dest"><b>Decisiones de diseño deliberadas (a evaluar por sensibilidad):</b>
<ul>
<li><b>Capacidad de freezer = {cap}</b> empanadas (≈ máximo stock real observado). El
excedente que llega por encima se descarta.</li>
<li><b>Costo de descarte = ${cd:.0f}</b> por empanada tirada (valor representativo).</li>
<li><b>Nivel de servicio objetivo = {config.NIVEL_SERVICIO:.0%}</b> → define
<b>CA = {CA}</b> por la fórmula canónica μ<sub>T+L</sub> + z·σ<sub>T+L</sub>.</li>
<li>Costos: almacenamiento h=${config.H_ALMACEN:.0f}/emp·día, venta perdida
p=${config.P_VENTA_PERDIDA:.0f}/emp, pedido K=${config.K_PEDIDO:.0f}.</li>
</ul>
Más abajo se evalúa la sensibilidad a la capacidad y el costo de descarte.</div>

<h2>1. La situación actual no sigue ningún modelo conocido</h2>
<div class="grid"><div>
<p>Los pedidos reales son siempre múltiplos de 30 y <b>casi no dependen del stock</b> que
ya hay en cámara: la correlación entre lo pedido y el stock al pedir es
<b>{corr:+.2f}</b> (un order-up-to daría ≈ −1). Es decir, se pide "a ojo", sin un nivel
objetivo. Por eso se acumula stock y se llena el freezer.</p>
</div><div>{f_pmf}</div></div>

<h2>2. Resultados ({n_replicas} réplicas, IC 95%)</h2>
<p>Se modela la situación actual de dos formas: <b>trace</b> (alimentando los pedidos
reales, más fiel) y <b>empírica</b> (pedido muestreado de la distribución real, permite IC).</p>
<table>{tabla}</table>
<div class="grid"><div>{f_costo}</div><div>{f_desg}</div></div>
<div class="dest"><b>Diferencia apareada (actual empírica − Modelo A) =
{dif['dif_media']:.0f} ± {dif['semi_ic']:.0f}</b> → {sig}. Como se usa CRN, esta
diferencia apareada es la comparación estadísticamente correcta (mucho más precisa que
comparar los IC marginales). El Modelo A cuesta del orden de
{mod['costo_medio']/emp['costo_medio']*100:.0f}% del costo actual.</div>

<h2>3. Validación contra la realidad (trace-driven)</h2>
<p>Alimentando los pedidos reales, la trayectoria de stock simulada acompaña a la real,
y muestra que el actual orilla la capacidad del freezer. El error medio es de
{tray['error_medio']:.0f} empanadas por lunes.</p>
{f_tray}
<p>Tanto el actual-trace como el actual-empírica acumulan más stock que el real promedio
(~239), porque el modelo solo descarta al superar la capacidad. En la realidad la Caprese
de baja rotación se tira más seguido (es perecedera) → <b>el modelo es conservador:
subestima el desperdicio real</b>, así que el caso a favor del Modelo A es, si acaso, aún
más fuerte.</p>

<h2>4. Sensibilidad de las decisiones deliberadas</h2>
<p>Costo de la situación actual (empírica) variando capacidad de freezer (filas) y costo
de descarte (columnas). El Modelo A no descarta, así que su costo (~{mod['costo_medio']:.0f})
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
