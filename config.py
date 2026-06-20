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
NIVEL_SERVICIO = 0.99         # CA = μ_{T+L} + z·σ_{T+L}; 99% porque p/h≈985 (óptimo alto)

# ── Costos (anclados al precio de venta; la sucursal es FRANQUICIA) ──
# La sucursal NO fabrica: le compra la empanada terminada al proveedor central a
# un precio de transferencia y la revende. Todo deriva de PRECIO_VENTA y COSTO_UNITARIO.
PRECIO_VENTA = 1450.0                       # $ por empanada (PVP)
COSTO_UNITARIO = 800.0                      # $ transferencia que paga al central (~55% PVP)
H_ALMACEN = 0.66                            # $/emp·día ≈ i·c/365 (tasa mantenim. i≈0.30)
P_VENTA_PERDIDA = PRECIO_VENTA - COSTO_UNITARIO   # margen perdido por quiebre = 650
K_PEDIDO = 3000.0                           # $ fijo por emitir/recibir un pedido

# ── Freezer y descarte ──────────────────────────────────────────────
# El PO confirmó que NO hay desperdicio sistemático (la reconciliación semanal lo
# respalda) → el caso base corre SIN descarte. Estos dos parámetros se usan solo en
# la sensibilidad opcional "¿y si tiraran el excedente?". El freezer es limitado y
# compite por espacio: el beneficio se reporta como "lugares liberados", no como descarte.
FREEZER_CAPACIDAD = 764       # empanadas; ≈ máximo stock real observado (tamaño físico)
COSTO_DESCARTE = COSTO_UNITARIO   # solo para la sensibilidad opcional de descarte

# ── Situación actual / condiciones iniciales ────────────────────────
STOCK_INICIAL_DEFAULT = 380   # se reemplaza por el real (367) en validación
S_ACTUAL = 380                # referencia histórica "a ojo"

# ── Experimento de soporte (barrido de niveles) ─────────────────────
S_NIVELES = list(range(240, 421, 20))   # 240,260,...,420
PILOTO_REPLICAS = 10
PRECISION_REL = 0.05          # semi-amplitud relativa objetivo del IC
CONFIANZA = 0.95
