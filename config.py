from datetime import date

# ── Reproducibilidad ────────────────────────────────────────────────
SEMILLA_BASE = 12345          # todo deriva de acá (CRN y réplicas)

# ── Horizonte temporal ──────────────────────────────────────────────
FECHA_INICIO = date(2025, 8, 15)
HORIZONTE_DIAS = 245          # ventana de datos reales 15/08/2025 → 17/04/2026

# ── Demanda diaria (ajustes Fisk/Loglogística del sabor JyQ) ────────
# Parámetros del header de cada CSV en data/jyq/, orden (loc, c, scale=beta).
# Reproducen las medias reales: L-V 77.5≈76.8 ; S-D 95.0≈93.1.
DEMANDA_LV = dict(c=5.47, beta=116.0, loc=-45.1)  # lunes a viernes
DEMANDA_SD = dict(c=3.64, beta=80.9, loc=3.0)     # sábado y domingo

# ── Demora del proveedor (Uniforme discreta {3,4}) ──────────────────
DEMORA_MIN, DEMORA_MAX = 3, 4

# ── Política de reposición (Modelo A: Pedido Variable, Momento Fijo) ─
PERIODO_REVISION_DIAS = 7     # se pide una vez por semana (lunes)
NIVEL_SERVICIO = 0.99         # CA = μ_{T+L} + z·σ_{T+L}; 99% porque p/h≈985 (óptimo alto)
# JyQ: con esta demanda CA≈1220, MUY por encima del objetivo de-facto ~594 → por eso
# la sucursal quiebra stock (a diferencia de Caprese, que apuntaba cerca del óptimo).

# ── Costos (anclados al precio de venta; la sucursal es FRANQUICIA) ──
# La sucursal NO fabrica: le compra la empanada terminada al proveedor central a
# un precio de transferencia y la revende. Todo deriva de PRECIO_VENTA y COSTO_UNITARIO.
PRECIO_VENTA = 1450.0                       # $ por empanada (PVP)
COSTO_UNITARIO = 800.0                      # $ transferencia que paga al central (~55% PVP)
H_ALMACEN = 0.66                            # $/emp·día ≈ i·c/365 (tasa mantenim. i≈0.30)
P_VENTA_PERDIDA = PRECIO_VENTA - COSTO_UNITARIO   # margen perdido por quiebre = 650
K_PEDIDO = 3000.0                           # $ fijo por emitir/recibir un pedido

# ── Situación actual / condiciones iniciales ────────────────────────
STOCK_INICIAL_DEFAULT = 544   # pedido medio semanal JyQ (arranque "a ojo")
S_ACTUAL = 785                # objetivo de-facto JyQ (mediana order-up-to stock_lunes+pedido, sin atípicos)
UMBRAL_ATIPICO = 1100         # objetivos por encima = picos de fiestas (escala JyQ; Caprese era 500)

# ── Experimento de soporte (barrido de niveles) ─────────────────────
S_NIVELES = list(range(550, 1351, 50))  # 550,600,...,1350 (cubre de-facto 594 → CA 1220)
PILOTO_REPLICAS = 10
PRECISION_REL = 0.05          # semi-amplitud relativa objetivo del IC
CONFIANZA = 0.95
