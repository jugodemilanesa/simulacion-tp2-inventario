from datetime import date

SEMILLA_BASE = 12345
FECHA_INICIO = date(2025, 8, 15)
HORIZONTE_DIAS = 245

S_NIVELES = list(range(240, 421, 20))   # 240,260,...,420

DEMANDA_LV = dict(c=6.16, beta=35.9, loc=-13.3)
DEMANDA_SD = dict(c=5.48, beta=27.1, loc=-4.4)
DEMORA_MIN, DEMORA_MAX = 3, 4

# Costos representativos (se justifican y se barren por sensibilidad)
H_ALMACEN = 1.0          # $ por empanada por día
P_VENTA_PERDIDA = 50.0   # $ por empanada no vendida (margen perdido)
K_PEDIDO = 200.0         # $ fijo por orden

STOCK_INICIAL_DEFAULT = 380   # se reemplaza por el real para validación
S_ACTUAL = 380                # nivel umbral que usa hoy la sucursal (referencia)

PILOTO_REPLICAS = 10
PRECISION_REL = 0.05     # semi-amplitud relativa del IC objetivo
CONFIANZA = 0.95
