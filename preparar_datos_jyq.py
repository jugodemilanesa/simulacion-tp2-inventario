"""Convierte los CSV del sabor Jamón y Queso (JyQ / EJQ) a los CSV de validación.

A diferencia de Caprese (Excel), JyQ ya viene exportado a CSV en data/jyq/:
  data/jyq/Pedidos JyQ - Ventas Diarias.csv   (combinado: fecha, stock, ingreso, vendida, , dia)
  data/jyq/Pedidos JyQ - Lunes a Viernes.csv  (solo L-V, ya SIN negativos; base del ajuste Fisk)
  data/jyq/Pedidos JyQ - Fin de Semana.csv    (solo S-D, ya SIN negativos; base del ajuste Fisk)
  data/jyq/Pedidos JyQ - Valores Restock.csv  (cantidades pedidas)

Escribe (mismos nombres que usa el motor, esta rama es del sabor JyQ):
  data/ventas_reales.csv   (fecha,vendidas)
  data/pedidos_reales.csv  (fecha_lunes,cantidad,stock_ese_dia)  -- stock del LUNES del pedido
  data/stock_inicial.txt   (stock al 2025-08-15)

LIMPIEZA: en JyQ la columna 'vendida' es DERIVADA (vendida = stock_ayer + ingreso − stock_hoy),
así que los recuentos físicos de inventario producen valores imposibles. Se descartan como
artefactos (no son demanda medible):
  - negativos: 19/12, 05/02, 20/02, 03/04  (ajuste de stock hacia arriba sin ingreso)
  - picos espejo >250: 07/01 (357), 21/02 (599), 20/03 (416)
Los archivos L-V y Fin de Semana ya vienen sin negativos (de ahí salió el ajuste Fisk).

Solo stdlib. Uso: python3 preparar_datos_jyq.py
"""
import csv
from datetime import date, timedelta

DIR = "data/jyq"
COMB = f"{DIR}/Pedidos JyQ - Ventas Diarias.csv"
UMBRAL_PICO = 250          # vendidas por encima = artefacto de recuento


def _fecha(s):
    d, m, y = s.strip().split("/")
    return date(int(y), int(m), int(d))


def _num(x):
    x = (x or "").strip()
    if x == "":
        return None
    try:
        return float(x)
    except ValueError:
        return None


def leer_combinado(path=COMB):
    """[(fecha, stock, ingreso, vendida)] del archivo combinado, ordenado."""
    out = []
    with open(path, encoding="utf-8-sig") as f:
        r = csv.reader(f)
        next(r)                       # encabezado
        for row in r:
            if len(row) < 4 or not row[0].strip():
                continue
            out.append((_fecha(row[0]), _num(row[1]), _num(row[2]), _num(row[3])))
    out.sort()
    return out


def es_atipico(v):
    """True si la venta diaria es un artefacto de recuento (negativo o pico)."""
    return v is None or v < 0 or v > UMBRAL_PICO


def main():
    filas = leer_combinado()

    # ── ventas_reales.csv: demanda diaria limpia (sin artefactos de recuento) ──
    ventas = [(f, int(v)) for f, s, i, v in filas if v is not None and not es_atipico(v)]
    descartados = [(f, v) for f, s, i, v in filas if v is not None and es_atipico(v)]
    with open("data/ventas_reales.csv", "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo)
        w.writerow(["fecha", "vendidas"])
        for f, v in ventas:
            w.writerow([f.isoformat(), v])

    # ── pedidos_reales.csv: el pedido semanal (se pide los LUNES) ──────────────
    # El local pide todos los lunes; el pedido llega 3-4 días hábiles después (jue/vie).
    # cantidad = lo que ingresó esa semana; stock_ese_dia = stock del LUNES (día del
    # pedido). objetivo de-facto = stock_ese_dia + cantidad = nivel order-up-to al que
    # apunta el local. OJO: hay que tomar el stock del lunes, NO el de la víspera de la
    # entrega (ese ya viene comido por las ventas lun→jue y subestima el objetivo).
    stockmap = {f: s for f, s, i, v in filas}
    pedidos = []
    for k in range(len(filas)):
        f, s, i, v = filas[k]
        if i and i > 0:
            lunes = f - timedelta(days=f.weekday())   # lunes de esa semana ISO
            s_lun = stockmap.get(lunes)
            if s_lun is not None:
                pedidos.append((lunes, int(i), int(s_lun)))
    pedidos.sort()
    with open("data/pedidos_reales.csv", "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo)
        w.writerow(["fecha_lunes", "cantidad", "stock_ese_dia"])
        for f, q, s in pedidos:
            w.writerow([f.isoformat(), q, s])

    # ── stock_inicial.txt: pedido medio semanal (arranque "a ojo" del local) ──
    s0 = round(sum(q for _, q, _ in pedidos) / len(pedidos))
    with open("data/stock_inicial.txt", "w", encoding="utf-8") as fo:
        fo.write(f"{s0}\n")

    print(f"data/ventas_reales.csv  -> {len(ventas)} filas "
          f"({ventas[0][0]} a {ventas[-1][0]}); descartados {len(descartados)} atípicos: "
          f"{[(f.isoformat(), int(v)) for f, v in descartados]}")
    print(f"data/pedidos_reales.csv -> {len(pedidos)} recepciones, total {sum(q for _,q,_ in pedidos)}")
    print(f"data/stock_inicial.txt  -> {s0} (pedido medio semanal)")


if __name__ == "__main__":
    main()
