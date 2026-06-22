from datetime import date

# ── Reproducibilidad ────────────────────────────────────────────────
SEMILLA_BASE = 12345          # todo deriva de acá (CRN y réplicas)

# ── Horizonte temporal ──────────────────────────────────────────────
FECHA_INICIO = date(2025, 8, 15)
HORIZONTE_DIAS = 245          # ventana de datos reales 15/08/2025 → 17/04/2026

# ── Demanda diaria (ajustes Fisk del TP1) ───────────────────────────
DEMANDA_LV = dict(c=6.16, beta=35.9, loc=-13.3)   # lunes a viernes
DEMANDA_SD = dict(c=5.48, beta=27.1, loc=-4.4)    # sábado y domingo

# ── Demora del proveedor (Uniforme discreta {3,4}) ──────────────────
DEMORA_MIN, DEMORA_MAX = 3, 4

# ── Política de reposición (Modelo A: Pedido Variable, Momento Fijo) ─
PERIODO_REVISION_DIAS = 7     # se pide una vez por semana (lunes)
# Nivel de servicio: ya NO es un 99% fijo. El servicio óptimo es endógeno (ratio crítico
# newsvendor CR = p/(p+h·T) en nivel_objetivo_canonico). Esta constante queda solo como
# override opcional / referencia para los tests.
NIVEL_SERVICIO = 0.99
# Nivel objetivo adoptado para el Modelo A = óptimo de costo por SIMULACIÓN a h=H_ALMACEN
# (barrido reproducible en `run.py experimento` con lote=30: plateau 260–280, mínimo en 270).
# La fórmula del ratio crítico corrobora la dirección (≈309); la simulación la refina por
# venta perdida + redondeo a cajas. Adoptado con 50 réplicas (base de verdad del estudio).
CA_MODELO_A = 270
# Tamaño de caja del pedido: las empanadas se piden por cajas y en los datos los pedidos
# son múltiplos de 30 (150, 180, ...). El pedido se redondea HACIA ARRIBA a este múltiplo
# (tanto la situación actual como el Modelo A piden por cajas → comparación en igualdad).
LOTE_PEDIDO = 30

# ── Costos (anclados al precio de venta; la sucursal es FRANQUICIA) ──
# La sucursal NO fabrica: le compra la empanada terminada al proveedor central a
# un precio de transferencia y la revende. Todo deriva de PRECIO_VENTA y COSTO_UNITARIO.
PRECIO_VENTA = 1450.0                       # $ por empanada (PVP)
COSTO_UNITARIO = 800.0                      # $ transferencia que paga al central (~55% PVP)
H_CAPITAL = 0.66                            # solo capital inmovilizado ≈ i·c/365 (i≈0.30)
# Costo de mantenimiento OPERATIVO adoptado = capital + costo SOMBRA de oportunidad de surtido:
# el capital metido en Caprese sobrante podría rotar en un sabor de mayor salida. Tasa implícita
# i = h·365/c ≈ 300%/año. La sensibilidad (anclada a H_CAPITAL) justifica este valor.
H_ALMACEN = 6.6
P_VENTA_PERDIDA = PRECIO_VENTA - COSTO_UNITARIO   # margen perdido por quiebre = 650
K_PEDIDO = 3000.0                           # $ fijo por emitir/recibir un pedido

# ── Situación actual / condiciones iniciales ────────────────────────
STOCK_INICIAL_DEFAULT = 380   # se reemplaza por el real (367) en validación
S_ACTUAL = 380                # referencia histórica "a ojo"

# ── Experimento de soporte (barrido de niveles) ─────────────────────
S_NIVELES = list(range(240, 421, 10))   # 240,250,...,420 (paso fino para el óptimo)
PILOTO_REPLICAS = 10
PRECISION_REL = 0.05          # semi-amplitud relativa objetivo del IC
CONFIANZA = 0.95
