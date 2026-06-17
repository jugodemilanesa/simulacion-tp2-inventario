from datetime import timedelta


def es_finde(f):
    return f.weekday() >= 5   # 5=sábado, 6=domingo


def es_lunes(f):
    return f.weekday() == 0


def fechas_horizonte(inicio, n):
    return [inicio + timedelta(days=i) for i in range(n)]
