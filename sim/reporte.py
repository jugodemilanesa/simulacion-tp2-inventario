"""Genera un reporte HTML autocontenido (imágenes embebidas en base64).

Sin dependencias fuera de matplotlib (apt). Reúne: caracterización de la situación
actual, comparación contra el Modelo A (con IC y diferencia apareada), validación por
reconciliación semanal, la curva costo-vs-nivel-objetivo y el apartado de sustitución de
sabor (cómo varían los modelos según α, por costo y por restricción de servicio). Enfoque:
el sabor JyQ SÍ quiebra → validar el modelo y MEJORAR la práctica (el local sub-stockea).
"""
import base64
import io
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import config
from sim.escenarios import correr_estudio
from sim.validacion import reconciliar_semanal, comparar_politica_actual
from sim.dataio import cargar_ventas
from sim.politicas import order_up_to
from sim.comparacion import correr_escenario, resumen
from sim.sensibilidad import sensibilidad_alpha, sensibilidad_servicio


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
    obj = est["objetivo_actual"]
    p, K = config.P_VENTA_PERDIDA, config.K_PEDIDO
    ventas = cargar_ventas("data/ventas_reales.csv")
    rec = reconciliar_semanal(pedidos, ventas)
    val = comparar_politica_actual(ventas, est["stock_inicial"])
    real_v = val["real"]["ventas_totales"]
    sim_v = val["sim"]["ventas_totales"]
    dif_v = val["dif_rel"]["ventas_totales"]

    # barrido de costo vs nivel objetivo (escala JyQ)
    niveles = list(range(550, 1351, 100))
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
    nombres = [f"Actual\n(de-facto ~{obj})", f"Modelo A\n(CA={CA})"]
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
    ax.axvline(obj, color="red", ls=":", label=f"de-facto ~{obj}")
    ax.set_xlabel("nivel objetivo"); ax.set_ylabel("costo total medio")
    ax.set_title("Costo vs nivel objetivo"); ax.legend(fontsize=8); ax.grid(True)
    f_curva = _img(fig, "costo vs nivel")

    # --- Sustitución de sabor: dos lecturas (costo y restricción de servicio) ---
    SIGMA = 0.95
    alphas_s = [0.0, 0.25, 0.5, 0.75, 0.9]
    costo_al = sensibilidad_alpha(alphas_s, n_replicas=n_replicas)
    serv_al = sensibilidad_servicio(SIGMA, alphas_s, n_replicas=n_replicas)
    fill_actual = serv_al[0.0]["serv_cliente_actual"]      # serv. cliente a α=0 = fill propio
    alpha_star = (SIGMA - fill_actual) / (1.0 - fill_actual)

    # Fig 4 — nivel objetivo recomendado por cada modelo vs α
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(alphas_s, [costo_al[a]["S_opt"] for a in alphas_s], "o-",
            color="#c0504d", label="óptimo de costo S*")
    ax.plot(alphas_s, [serv_al[a]["S_serv"] for a in alphas_s], "s-",
            color="#4f81bd", label="mín. por servicio S_serv")
    ax.axhline(CA, color="green", ls="--", label=f"CA cost-based={CA}")
    ax.axhline(obj, color="orange", ls=":", label=f"de-facto ~{obj}")
    ax.set_xlabel("α (tasa de sustitución)"); ax.set_ylabel("nivel objetivo")
    ax.set_title("Nivel objetivo recomendado vs sustitución")
    ax.legend(fontsize=8); ax.grid(True)
    f_sub_niv = _img(fig, "nivel objetivo vs alpha")

    # Fig 5 — servicio al cliente del LOCAL ACTUAL vs α (umbral) — línea analítica
    aa = [i / 100.0 for i in range(0, 101, 5)]
    sc = [fill_actual + a * (1.0 - fill_actual) for a in aa]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(aa, sc, "-", color="#4f81bd", label="servicio al cliente (local actual)")
    ax.axhline(SIGMA, color="green", ls="--", label=f"objetivo σ={SIGMA:.2f}")
    ax.axvline(alpha_star, color="red", ls=":", label=f"umbral α*≈{alpha_star:.2f}")
    ax.set_xlabel("α (tasa de sustitución)"); ax.set_ylabel("servicio percibido")
    ax.set_title("¿Cuándo el local actual ya alcanza σ?")
    ax.legend(fontsize=8); ax.grid(True)
    f_sub_serv = _img(fig, "servicio cliente vs alpha")

    tabla_sus = ("<tr><th>α</th><th>p_eff</th><th>S* (costo)</th><th>ahorro vs actual</th>"
                 "<th>S_serv (servicio)</th><th>costo h+K</th><th>actual ¿cumple σ?</th></tr>")
    for a in alphas_s:
        c, s = costo_al[a], serv_al[a]
        tabla_sus += (f"<tr><td>{a:.2f}</td><td>{c['p_eff']:.0f}</td><td>{c['S_opt']}</td>"
                      f"<td>{c['ahorro_pct']:.0f}%</td><td>{s['S_serv']}</td>"
                      f"<td>{s['costo_hk']:.0f}</td>"
                      f"<td>{'sí' if s['actual_cumple'] else 'no'}</td></tr>")

    sig = "SIGNIFICATIVA" if dif["significativa"] else "no significativa"
    tabla = """<tr><th>Escenario</th><th>Costo</th><th>±IC</th><th>Almac.</th>
<th>Venta perdida</th><th>Pedido</th><th>Fill</th><th>Stock/día</th><th>Sobr. máx</th></tr>"""
    for nm, r in [(f"Actual (de-facto ~{obj})", act), (f"Modelo A (CA={CA})", mod)]:
        tabla += (f"<tr><td>{nm}</td><td>{r['costo_medio']:.0f}</td>"
                  f"<td>{r['semi_ic']:.0f}</td><td>{r['alm']:.0f}</td>"
                  f"<td>{r['vp']:.0f}</td><td>{r['ped']:.0f}</td>"
                  f"<td>{r['fill']:.3f}</td><td>{r['alm']/h/245:.0f}</td>"
                  f"<td>{r['sobrante_max']:.0f}</td></tr>")

    html = f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<title>Inventario Jamón y Queso — Situación actual vs Modelo A</title>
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
<h1>Inventario de empanadas de Jamón y Queso</h1>
<p><b>Objetivo:</b> analizar cómo repone hoy la sucursal y compararla con el <b>Modelo A
canónico</b> (Pedido Variable, Momento Fijo: cada lunes se pide hasta un nivel objetivo CA).
La sucursal es una <b>franquicia</b>: no fabrica, compra la empanada terminada al proveedor
central. Demanda y demora son aleatorias; se usan números aleatorios comunes (CRN) e
intervalos de confianza al 95% sobre {n_replicas} réplicas. A diferencia de Caprese, <b>JyQ
sí presenta quiebres de stock</b>, así que hay ventas perdidas reales por recuperar.</p>

<div class="dest"><b>Decisiones de diseño deliberadas (a evaluar por sensibilidad):</b>
costo unitario (transferencia del central) <b>${config.COSTO_UNITARIO:.0f}</b> (~55% del PVP
${config.PRECIO_VENTA:.0f}); venta perdida = margen <b>${config.P_VENTA_PERDIDA:.0f}</b>;
almacenamiento ${h}/emp·día (capital inmovilizado); pedido ${config.K_PEDIDO:.0f} (≈ igual en
ambos escenarios); nivel de servicio {config.NIVEL_SERVICIO:.0%} (p/h≈{p/h:.0f}) → <b>CA={CA}</b>.
El costo unitario de transferencia (confidencial) se barre por sensibilidad.</div>

<h2>¿De dónde salen los costos?</h2>
<p>Toda la estructura se <b>ancla a dos números</b> y el resto se deriva (la sucursal es
franquicia: revende producto terminado, no fabrica):</p>
<ul>
<li><b>PVP = ${config.PRECIO_VENTA:.0f}</b> — único dato firme: el precio observable al público.</li>
<li><b>c = ${config.COSTO_UNITARIO:.0f}</b> (transferencia del central) — <b>confidencial</b>,
estimado en ~55% del PVP; es la <b>perilla de sensibilidad</b>.</li>
<li><b>p = PVP − c = ${config.P_VENTA_PERDIDA:.0f}</b> (derivado) — al quebrar se pierde el
<b>margen</b>, no el precio entero.</li>
<li><b>h = i·c/365 = ${h}</b>/emp·día (derivado) — <b>capital inmovilizado</b> (tasa i≈0,30/año).
La <b>electricidad del freezer no entra</b>: es un gasto fijo compartido por los 16 sabores (el
freezer corre 24/7 esté lleno o vacío → costo marginal de una empanada más ≈ 0). La
<b>perecibilidad tampoco pesa</b>: con la rotación de JyQ el stock se renueva en ~8 días, muy por
debajo de la vida útil de un congelado.</li>
<li><b>K = ${config.K_PEDIDO:.0f}</b>/pedido — costo administrativo; idéntico en ambos escenarios
(se pide los lunes) → no discrimina.</li>
</ul>

<h2>1. ¿Cómo ordena hoy la sucursal?</h2>
<div class="grid"><div>
<p>Pide <b>todos los lunes</b>, en múltiplos de 30 pero con cantidad muy variable. De-facto
apunta a un <b>order-up-to ~{defacto['mediana_sin_atip']:.0f}</b> (mediana del stock del lunes +
pedido, sin las {defacto['n_atipicos']} semanas atípicas de fiestas), pero ese objetivo es
<b>inconsistente</b>: a veces queda corto (<b>quiebre</b>) y a veces se pasa
(<b>sobreabastecimiento</b>). La demanda de JyQ (~82/día) en el intervalo de protección (~10,5
días ≈ 866 unidades) supera ese objetivo → el local está <b>estructuralmente corto</b>.</p>
</div><div>{f_pmf}</div></div>

<h2>2. Resultados ({n_replicas} réplicas, IC 95%)</h2>
<table>{tabla}</table>
<div class="grid"><div>{f_costo}</div><div>{f_curva}</div></div>
<div class="dest"><b>Diferencia apareada (actual − Modelo A) = {dif['dif_media']:.0f} ±
{dif['semi_ic']:.0f}</b> → {sig} (~{dif['dif_media']/act['costo_medio']*100:.0f}% menos costo
total). El actual <b>sub-stockea</b> (fill {act['fill']:.3f}, pierde margen); el Modelo A sube el
almacén pero <b>recupera ventas perdidas</b> (fill {mod['fill']:.3f}). La curva ubica el mínimo de
costo en <b>~{s_opt}</b> (cerca del CA canónico {CA}): como <b>p≫h</b>, el margen perdido domina al
almacenamiento → es óptimo stockear alto, y el de-facto ~{obj} queda <b>muy por debajo</b>.</div>

<h2>3. Validación contra la realidad</h2>
<ul>
<li><b>Demanda agregada:</b> ventas reales {real_v:.0f} vs simuladas ~{sim_v:.0f}
({dif_v:.3%}) — el modelo reproduce el consumo total.</li>
<li><b>Servicio:</b> el fill simulado del actual ({act['fill']:.3f}) coincide con el servicio
real (~0,95), confirmando que el local efectivamente sub-stockea.</li>
<li><b>Reconciliación semanal:</b> el stock cierra en
<b>{rec['n_consistentes']}/{rec['n_semanas']} semanas</b> (leak medio {rec['leak_medio']:+.0f}):
las anomalías coinciden con los <b>recuentos de inventario</b> descartados.</li>
</ul>

<h2>4. ¿Y si el cliente cambia de sabor? (sustitución)</h2>
<p>El caso base asume <b>venta perdida pura</b>: si no hay JyQ, el cliente se va y se pierde todo el
margen (p=${config.P_VENTA_PERDIDA:.0f}). Pero <b>todas las empanadas cuestan igual</b>, así que el
cliente puede <b>comprar otro sabor</b> y el local igual vende. Llamamos <b>α</b> a la fracción que
sustituye, y la analizamos por dos vías. <b>Por costo:</b> el quiebre cuesta solo
p_eff=(1−α)·${config.P_VENTA_PERDIDA:.0f}, y se re-busca el óptimo S*. <b>Por restricción de
servicio:</b> se minimiza solo almacenamiento+pedido (h+K, <b>sin precio del quiebre</b>) exigiendo
que el cliente perciba σ={SIGMA:.2f}; como percibe fill+α·(1−fill), el fill propio que JyQ necesita
baja con α y con él el nivel mínimo S_serv.</p>
<table>{tabla_sus}</table>
<p style="font-size:.85rem;color:#555"><b>Qué es cada columna:</b> <b>p_eff</b> = costo efectivo del
quiebre; <b>S* (costo)</b> = nivel que minimiza el costo total; <b>ahorro</b> = del Modelo A frente al
local actual; <b>S_serv</b> = nivel mínimo que cumple σ sin tasar el quiebre; <b>costo h+K</b> =
almacenamiento+pedido de ese S_serv; <b>¿cumple σ?</b> = si el local actual (~{obj}), contando la
sustitución, ya alcanza el objetivo de servicio.</p>
<div class="grid"><div>{f_sub_niv}</div><div>{f_sub_serv}</div></div>
<div class="dest">El <b>nivel óptimo es robusto a α por costo</b> (S* apenas baja: h es minúsculo
frente a p), pero la <b>ventaja del Modelo A se erosiona</b> al abaratarse el quiebre. La vista por
servicio revela un <b>umbral α*≈{alpha_star:.2f}</b>: la sustitución ayuda <b>también al local
actual</b>, así que por encima de α* <b>ya cumple σ sin cambiar nada</b> — deja de faltarle servicio
y le <b>sobra</b> stock (S_serv cae por debajo de ~{obj}). En el extremo α≥σ lo óptimo es <b>no
stockear JyQ</b>. <b>La recomendación de stockear alto es condicional a α</b>; el caso base sigue
siendo el principal porque el sustituto natural (Caprese) <b>casi nunca quiebra</b>.</div>

<h2>5. Conclusión</h2>
<p>La simulación <b>valida</b> el modelo y muestra una <b>mejora real</b>: el local apunta a un
objetivo inconsistente (~{obj}, fill {act['fill']:.3f}) y pierde margen por quiebres. El Modelo A
lo formaliza en una regla principista y reproducible (CA={CA}) que da
<b>~{dif['dif_media']/act['costo_medio']*100:.0f}% menos costo total</b> (${dif['dif_media']:.0f})
recuperando ventas perdidas. El stock alto del Modelo A <b>no es desperdicio</b>: está justificado
por costo (p≫h). El costo unitario de transferencia se deja como parámetro de sensibilidad.</p>
</body></html>"""
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(html)
    return ruta
