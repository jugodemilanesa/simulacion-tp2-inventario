"""Convierte los Excel de la sucursal a los CSV que usa la validación.

Lee  data/DatosCapresse.xlsx   (hoja 'Ventas diarias')
     data/Pedidos_Capresse.xlsx (hoja 'Pedidos_Capresse')
     data/DatosDemora.xlsx      (hoja 'Restock')
Escribe data/ventas_reales.csv  (fecha,vendidas)
        data/demoras_reales.csv (fecha_pedido,dias_demora)
        data/stock_inicial.txt   (stock estimado al 2025-08-15)

Solo stdlib: un .xlsx es un ZIP de XML, lo parseamos con zipfile + ElementTree.
Uso: python3 preparar_datos.py
"""
import zipfile
import re
import csv
from xml.etree import ElementTree as ET
from datetime import date, timedelta

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def _serial(n):
    """Serial de fecha de Excel -> date (epoch 1899-12-30)."""
    return date(1899, 12, 30) + timedelta(days=int(float(n)))


def _col(ref):
    """Letra(s) de columna de una referencia tipo 'B7' -> índice 0-based."""
    letras = re.match(r"([A-Z]+)", ref).group(1)
    n = 0
    for ch in letras:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def leer_hoja(path, sheet_path):
    """Devuelve {fila: {col: valor}} resolviendo cadenas compartidas."""
    z = zipfile.ZipFile(path)
    compartidas = []
    if "xl/sharedStrings.xml" in z.namelist():
        t = ET.fromstring(z.read("xl/sharedStrings.xml"))
        for si in t.findall(f"{NS}si"):
            compartidas.append("".join(n.text or "" for n in si.iter(f"{NS}t")))
    t = ET.fromstring(z.read(sheet_path))
    filas = {}
    for c in t.iter(f"{NS}c"):
        ref = c.get("r")
        fila = int(re.search(r"\d+", ref).group())
        col = _col(ref)
        v = c.find(f"{NS}v")
        if v is None:
            val = ""
        elif c.get("t") == "s":
            val = compartidas[int(v.text)]
        else:
            val = v.text
        filas.setdefault(fila, {})[col] = val
    return filas


def ventas_diarias(path="data/DatosCapresse.xlsx"):
    """Lista [(fecha, vendidas)] ordenada por fecha."""
    filas = leer_hoja(path, "xl/worksheets/sheet1.xml")
    ventas = []
    for fi in sorted(filas):
        if fi == 1:                      # encabezado
            continue
        f, v = filas[fi].get(1), filas[fi].get(2)
        if f and v:
            ventas.append((_serial(f), int(float(v))))
    ventas.sort()
    return ventas


def stock_inicial(ventas, path="data/Pedidos_Capresse.xlsx"):
    """Estima el stock al 2025-08-15.

    El primer lunes (18/08) la planilla registra 'STOCK ESE DIA' ANTES de pedir.
    Como entre el 15 y el 18 no hubo recepción (los pedidos llegan después),
    el stock inicial = stock del lunes 18 + ventas del 15, 16 y 17.
    """
    ped = leer_hoja(path, "xl/worksheets/sheet1.xml")
    stock_primer_lunes = float(ped[2].get(3))
    vmap = dict(ventas)
    previas = sum(vmap[date(2025, 8, d)] for d in (15, 16, 17))
    return int(stock_primer_lunes + previas)


def demoras(path="data/DatosDemora.xlsx"):
    """Lista [(fecha_pedido, dias_demora)] ordenada por fecha (hoja 'Restock').

    Se conservan TODAS las demoras observadas (incluidas las de 5 días). El
    descarte de la cola de 5 días —atípica y concentrada en Navidad/Año Nuevo—
    es una decisión de modelado documentada, no un filtro sobre el dato crudo.
    """
    filas = leer_hoja(path, "xl/worksheets/sheet1.xml")
    out = []
    for fi in sorted(filas):
        if fi == 1:                      # encabezado
            continue
        fp, dm = filas[fi].get(1), filas[fi].get(3)
        if fp and dm not in (None, ""):
            out.append((_serial(fp), int(float(dm))))
    out.sort()
    return out


def pedidos_semanales(path="data/Pedidos_Capresse.xlsx"):
    """Lista [(fecha_lunes, cantidad_pedida, stock_ese_dia)] ordenada.

    Columnas (0-based): 0=fecha (serial), 1=cantidad pedida, 3=stock ese día.
    """
    filas = leer_hoja(path, "xl/worksheets/sheet1.xml")
    out = []
    for fi in sorted(filas):
        if fi == 1:                      # encabezado
            continue
        f, q, s = filas[fi].get(0), filas[fi].get(1), filas[fi].get(3)
        if f and q not in (None, ""):
            out.append((_serial(f), int(float(q)),
                        int(float(s)) if s not in (None, "") else 0))
    out.sort()
    return out


def main():
    ventas = ventas_diarias()
    with open("data/ventas_reales.csv", "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo)
        w.writerow(["fecha", "vendidas"])
        for d, v in ventas:
            w.writerow([d.isoformat(), v])

    dem = demoras()
    with open("data/demoras_reales.csv", "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo)
        w.writerow(["fecha_pedido", "dias_demora"])
        for d, dd in dem:
            w.writerow([d.isoformat(), dd])

    s0 = stock_inicial(ventas)
    with open("data/stock_inicial.txt", "w", encoding="utf-8") as fo:
        fo.write(f"{s0}\n")

    ped = pedidos_semanales()
    with open("data/pedidos_reales.csv", "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo)
        w.writerow(["fecha_lunes", "cantidad", "stock_ese_dia"])
        for d, q, s in ped:
            w.writerow([d.isoformat(), q, s])
    print(f"data/pedidos_reales.csv -> {len(ped)} filas")
    print(f"data/ventas_reales.csv  -> {len(ventas)} filas "
          f"({ventas[0][0]} a {ventas[-1][0]})")
    print(f"data/demoras_reales.csv -> {len(dem)} filas")
    print(f"data/stock_inicial.txt  -> {s0}")


if __name__ == "__main__":
    main()
