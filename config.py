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
NIVEL_SERVICIO = 0.95         # para el CA canónico = μ_{T+L} + z·σ_{T+L}

# ── Costos representativos (se barren por sensibilidad en p/h) ──────
H_ALMACEN = 1.0               # $ por empanada por día en cámara
P_VENTA_PERDIDA = 50.0        # $ por empanada no vendida (margen perdido)
K_PEDIDO = 200.0              # $ fijo por orden

# ── Capacidad de freezer y desperdicio ──────────────────────────────
# Cuando llega un pedido y el stock supera la capacidad, el excedente se
# descarta (empanadas que se tiran). Es el costo de oportunidad del freezer.
FREEZER_CAPACIDAD = 764       # empanadas; ≈ máximo stock real observado
COSTO_DESCARTE = 30.0         # $ por empanada descartada (representativo; sensibilidad)

# ── Situación actual / condiciones iniciales ────────────────────────
STOCK_INICIAL_DEFAULT = 380   # se reemplaza por el real (367) en validación
S_ACTUAL = 380                # referencia histórica "a ojo"

# ── Experimento de soporte (barrido de niveles) ─────────────────────
S_NIVELES = list(range(240, 421, 20))   # 240,260,...,420
PILOTO_REPLICAS = 10
PRECISION_REL = 0.05          # semi-amplitud relativa objetivo del IC
CONFIANZA = 0.95
