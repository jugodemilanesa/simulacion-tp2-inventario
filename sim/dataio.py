import csv
from datetime import date


def _fecha(s):
    y, m, d = map(int, s.split("-"))
    return date(y, m, d)


def cargar_ventas(path):
    out = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out.append((_fecha(row["fecha"]), int(row["vendidas"])))
    return out


def cargar_demoras(path):
    out = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out.append(int(row["dias_demora"]))
    return out


def cargar_pedidos(path):
    out = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out.append((_fecha(row["fecha_lunes"]), int(row["cantidad"]),
                        int(row["stock_ese_dia"])))
    return out


def cargar_stock_inicial(path):
    with open(path, encoding="utf-8") as f:
        return int(f.read().strip())


def exportar_barrido(res, path):
    cols = ["S", "media_total", "semi_ic", "fill_prom", "pct_prom", "sobrante_prom"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for S in sorted(res):
            v = res[S]
            w.writerow([S, v["media_total"], v["semi_ic"], v["fill_prom"],
                        v["pct_prom"], v["sobrante_prom"]])
