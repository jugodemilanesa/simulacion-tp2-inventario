"""Renderiza el diagrama de flujo de UNA réplica (245 días) a PNG.

Genera: results/diagrama_replica.png
Uso:    python3 docs/diagrama_replica.py
Solo usa matplotlib (instalable por apt). No modifica el motor de simulación.
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon

# Paleta por tipo de nodo
C_IO      = "#E8EAF6"   # entrada/salida de datos
C_INIT    = "#E0F2F1"   # inicialización
C_PROC    = "#E3F2FD"   # proceso (paso diario)
C_DEC     = "#FFF9C4"   # decisión
C_SIDE    = "#FFE0B2"   # recepción / pedido (ramas laterales)
C_END     = "#C8E6C9"   # inicio / fin
C_CLOSE   = "#FFCDD2"   # cierre / costos
BORDE     = "#37474F"

fig, ax = plt.subplots(figsize=(11, 17))
ax.set_xlim(0, 100)
ax.set_ylim(0, 200)
ax.axis("off")

XM = 38          # columna principal (x del centro de las cajas)
W = 44           # ancho caja principal
XR = 80          # columna lateral derecha (ramas Sí)
WR = 34


def caja(cx, cy, w, h, texto, color, redonda=False, fs=10, bold=False):
    estilo = "round,pad=0.3,rounding_size=6" if redonda else "round,pad=0.3,rounding_size=1.5"
    p = FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                       boxstyle=estilo, linewidth=1.4,
                       edgecolor=BORDE, facecolor=color, zorder=2)
    ax.add_patch(p)
    ax.text(cx, cy, texto, ha="center", va="center", fontsize=fs,
            zorder=3, fontweight="bold" if bold else "normal")
    return (cx, cy, w, h)


def diamante(cx, cy, w, h, texto, color=C_DEC, fs=9.5):
    pts = [(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)]
    ax.add_patch(Polygon(pts, closed=True, linewidth=1.4,
                         edgecolor=BORDE, facecolor=color, zorder=2))
    ax.text(cx, cy, texto, ha="center", va="center", fontsize=fs, zorder=3)
    return (cx, cy, w, h)


def flecha(p1, p2, texto="", color=BORDE, rad=0.0, fs=9):
    a = FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=16,
                        linewidth=1.4, color=color, zorder=1,
                        connectionstyle=f"arc3,rad={rad}")
    ax.add_patch(a)
    if texto:
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        ax.text(mx + 1.5, my, texto, ha="left", va="center", fontsize=fs,
                color=color, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))


def borde(c, lado):
    cx, cy, w, h = c
    return {"top": (cx, cy + h / 2), "bot": (cx, cy - h / 2),
            "left": (cx - w / 2, cy), "right": (cx + w / 2, cy)}[lado]


# ---- Nodos de la columna principal (de arriba hacia abajo) ----
n_start = caja(XM, 192, 36, 7, "INICIO réplica r", C_END, redonda=True, bold=True)
n_in    = caja(XM, 180, W, 9,
               "Entradas: S, stock_inicial,\n"
               "us_demanda, us_demora\n(semilla = SEMILLA_BASE + r)", C_IO, fs=9)
n_init  = caja(XM, 168, W, 9,
               "I = stock_inicial ;  llegadas = {}\n"
               "acumuladores = 0 ;  t = 0", C_INIT, fs=9)
d_loop  = diamante(XM, 156, 30, 11, "¿t < 245?")
d_rec   = diamante(XM, 140, 34, 12, "¿Llega pedido\nhoy? (t∈llegadas)")
n_demanda = caja(XM, 124, W, 8,
                 "① DEMANDA\nD = demanda_dia(us_demanda[t], finde)", C_PROC, fs=9)
n_venta = caja(XM, 110, W, 11,
               "② VENTA (venta perdida)\n"
               "V = mín(D, I) ;  I −= V\n"
               "perdidas += D − V\nsi perdidas>0 → quiebre += 1", C_PROC, fs=9)
d_lun   = diamante(XM, 92, 28, 11, "③ ¿Es lunes?")
n_acum  = caja(XM, 76, W, 8,
               "④ ACUMULAR almacenamiento\n"
               "dias_inventario += I  (stock al cierre)", C_PROC, fs=9)
n_inc   = caja(XM, 66, 24, 6, "t += 1", C_INIT, fs=9)

# ---- Ramas laterales derechas ----
n_recep = caja(XR, 140, WR, 9,
               "SOBRANTE = I\n(viejo inmovilizado)\nI += cantidad que llega", C_SIDE, fs=8.5)
n_pedido = caja(XR, 92, WR, 13,
                "Q = máx(0, S − I)\nredondeo ↑ a cajas de 30\nsi Q>0:\n  demora = 3+round(u)\n"
                "  llegadas[t+demora] = Q\n  n_pedidos += 1", C_SIDE, fs=8)

# ---- Cierre ----
n_close = caja(XM, 50, W, 7, "⑤ CIERRE de la réplica", C_CLOSE, bold=True, fs=10)
n_cost  = caja(XM, 38, W, 9,
               "COSTOS\ntotal = h·dias_inventario\n + p·perdidas + K·n_pedidos", C_CLOSE, fs=9)
n_met   = caja(XM, 26, W, 9,
               "MÉTRICAS\nfill_rate, %días_sin_quiebre,\nsobrante_prom", C_CLOSE, fs=9)
n_end   = caja(XM, 15, 40, 7, "Devuelve resultados", C_END, redonda=True, bold=True)

# ---- Flechas columna principal ----
flecha(borde(n_start, "bot"), borde(n_in, "top"))
flecha(borde(n_in, "bot"), borde(n_init, "top"))
flecha(borde(n_init, "bot"), borde(d_loop, "top"))
flecha(borde(d_loop, "bot"), borde(d_rec, "top"), "Sí")
flecha(borde(d_rec, "bot"), borde(n_demanda, "top"), "No")
flecha(borde(n_demanda, "bot"), borde(n_venta, "top"))
flecha(borde(n_venta, "bot"), borde(d_lun, "top"))
flecha(borde(d_lun, "bot"), borde(n_acum, "top"), "No / hecho")
flecha(borde(n_acum, "bot"), borde(n_inc, "top"))

# ---- Ramas laterales: ida y vuelta ----
flecha(borde(d_rec, "right"), borde(n_recep, "left"), "Sí")
flecha(borde(n_recep, "bot"), (XR, 124), "")           # baja
flecha((XR, 124), borde(n_demanda, "right"), "")        # entra a DEMANDA

flecha(borde(d_lun, "right"), borde(n_pedido, "left"), "Sí")
flecha(borde(n_pedido, "bot"), (XR, 76), "")            # baja
flecha((XR, 76), borde(n_acum, "right"), "")            # entra a ACUMULAR

# ---- Loop de vuelta (t+=1 -> ¿t<245?) ----
flecha(borde(n_inc, "left"), (8, 66))                   # sale a la izquierda
flecha((8, 66), (8, 156), "")                           # sube por el margen
flecha((8, 156), borde(d_loop, "left"), "siguiente día")

# ---- Salida del loop -> cierre ----
flecha(borde(d_loop, "right"), (60, 156))
flecha((60, 156), (60, 50))
flecha((60, 50), borde(n_close, "right"), "No (fin)")
flecha(borde(n_close, "bot"), borde(n_cost, "top"))
flecha(borde(n_cost, "bot"), borde(n_met, "top"))
flecha(borde(n_met, "bot"), borde(n_end, "top"))

ax.set_title("Algoritmo de una réplica — corrida de 245 días (sim/modelo.py)",
             fontsize=13, fontweight="bold", pad=12)

os.makedirs("results", exist_ok=True)
out = "results/diagrama_replica.png"
plt.savefig(out, dpi=150, bbox_inches="tight", facecolor="white")
print(f"Figura -> {out}")
