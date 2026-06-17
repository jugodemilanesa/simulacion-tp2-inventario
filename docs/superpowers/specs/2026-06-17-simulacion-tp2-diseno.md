# Diseño — TP2 Simulación: modelo de inventario de empanadas Caprese

**Fecha:** 2026-06-17
**Caso:** Central de Pizzas y Empanadas (sucursal Resistencia) — stock de empanadas de Caprese.
**Grupo:** Farming Simulator 2008.

## Contexto

El TP1 dejó resueltas las etapas iniciales de un estudio de simulación (formulación del problema, definición del sistema, colección de datos, ajuste de distribuciones y generación de variables aleatorias). Para el TP2 hay que desarrollar la **mitad de atrás de la metodología**: formulación del modelo, implementación, verificación, validación, diseño de experimento, experimentación e interpretación.

El problema real: el espacio de freezer es limitado y, aun así, cuando llega el siguiente pedido semanal sobran empanadas de Caprese sin vender (costo de oportunidad). Se quiere encontrar el **nivel de stock objetivo `S` óptimo** que minimice el costo total, en lugar del criterio actual "a ojo" (≈ pedir hasta tener 380).

Las **pruebas de números pseudoaleatorios NO se desarrollan acá** — el grupo ya las tiene resueltas en un Excel aparte.

## Variables aleatorias (del TP1, ya ajustadas)

- Demanda diaria **L–V** ~ Log-logística (Fisk): `c=6.16, β=35.9, loc=−13.3`.
- Demanda diaria **S–D** ~ Log-logística (Fisk): `c=5.48, β=27.1, loc=−4.4`.
- Demora del proveedor ~ Uniforme discreta `{3, 4}` días.
- Generación por **transformada inversa** (fórmulas ya derivadas en el TP1):
  - Ventas: `x = loc + β · (u/(1−u))^(1/c)`
  - Demora: `x = u + 3` (discretizada → 3 ó 4)

## Modelo de simulación

**Tipo:** eventos discretos con **incremento de tiempo constante Δt = 1 día**. Simulación **terminal**, horizonte fijo de **245 días (~35 semanas)**, igual a la ventana de datos reales (15/08/2025 → 17/04/2026). El calendario sigue los días reales (distingue L–V vs S–D; el pedido se emite los lunes).

**Variables de estado:**
- `I` = stock a mano de Caprese al inicio del día (antes de ventas).
- Día de calendario (define distribución de demanda y si es lunes).
- Pedido en tránsito: cantidad `Q` y día de llegada (a lo sumo uno — ver nota).

**Política de inventario:** revisión periódica semanal con nivel objetivo `S` (order-up-to). Cada lunes se pide hasta llevar la posición de inventario a `S`.

**Nota (simplificación justificada):** como se pide solo los lunes y la demora (3–4 días) es < 7, el pedido anterior siempre llega antes del próximo lunes → nunca hay dos pedidos en tránsito → la posición de inventario del lunes coincide con el stock a mano.

**Secuencia diaria (el orden importa):**
1. **Recepción:** si hay pedido programado para hoy → `I += Q` (al inicio, antes de vender).
2. **Demanda:** generar `D` según el día (L–V o S–D) por transformada inversa.
3. **Ventas (venta perdida):** `V = mín(D, I)`; `I −= V`; `perdidas = D − V` (lo no satisfecho se pierde, no se difiere).
4. **Emisión de pedido:** si es lunes (después de vender) → `Q = máx(0, S − I)`; programar llegada en `hoy + demora`.

## Capa de costos

Se acumulan durante la corrida y se totalizan por réplica. **Objetivo: minimizar el costo total esperado.**

| Costo | Fórmula | Penaliza |
|---|---|---|
| Almacenamiento | `h · Σ stock_a_mano_fin_de_día` | sobrante / S alto |
| Venta perdida | `p · Σ perdidas` | quiebres / S bajo |
| Pedido | `K · (nº de pedidos con Q>0)` | (casi constante acá) |

`Costo_total = Cost_alm + Cost_vp + Cost_ped`.

**Valores representativos** (se fijan y justifican; no hay cifras reales exactas):
- `p` (venta perdida) = margen de ganancia perdido por empanada (el más alto).
- `h` (almacenamiento) = fracción chica por empanada/día (electricidad freezer + oportunidad del espacio).
- `K` (pedido) = costo fijo administrativo/flete por orden.

Lo que gobierna el óptimo es la **razón `p/h`** → se analiza por sensibilidad.

## Variables de respuesta

- **Costo total** (primaria, a minimizar).
- Apoyo para interpretación: **fill rate** `β = 1 − (Σ perdidas / Σ demanda)`, **% de días sin quiebre**, **sobrante promedio** (stock justo antes de cada recepción).

## Diseño del experimento

1. **Factor único `S`**, barrido en dos etapas:
   - Grueso: `S ∈ {240,260,280,300,320,340,360,380,400,420}` (paso 20).
   - Fino: refinar paso 10 alrededor de los dos mejores. (El actual ≈380 entra como nivel.)
2. **Números aleatorios comunes (CRN):** por réplica `r` se pre-generan las secuencias de demanda y demora con semillas fijas y se reutilizan idénticas en todos los `S`. La diferencia de costo entre escenarios se debe a `S`, no al ruido.
3. **Número de réplicas (justificado):** piloto de 10 réplicas → media `x̄` y desvío `s` del costo total → `N = (t · s / (ε·x̄))²` apuntando a semi-amplitud relativa ≤ 5% al 95%. Se reporta el cálculo.
4. **Condición inicial:** todas las réplicas/escenarios arrancan del **stock real del 15/08/2025** (consistente con la validación).
5. **Verificación** (lógica interna): trazas a mano de unos días; stock nunca negativo; pedido solo los lunes y llegada en `t+demora`; pruebas degeneradas (S enorme → 0 ventas perdidas; S minúsculo → fill rate muy bajo); distribuciones generadas reproducen media/forma de los datos de entrada.
6. **Validación** (usa el Excel de datos reales): correr el modelo con la política actual (`S≈380`) desde el stock real del 15/08 y comparar contra la historia real (ventas totales, trayectoria de stock, cantidad/momento de quiebres). Validado si pega dentro de tolerancia.
7. **Análisis de sensibilidad:** barrer la razón `p/h` (3 niveles: bajo/medio/alto) y re-encontrar el `S` óptimo en cada uno → evaluar robustez.
8. **Salida / interpretación:** curva de costo total vs `S` (componentes desagregados) con bandas de confianza; tabla de fill rate y % días sin quiebre por escenario; recomendación de `S` óptimo vs. práctica actual.

## Cobertura de la consigna (10 etapas)

| Etapa | Dónde se cubre |
|---|---|
| Formulación del problema / objetivos | TP1 (heredado) |
| Definición del sistema | TP1 (heredado) |
| Formulación del modelo | Este diseño — secciones Modelo + Costos |
| Colección de datos | TP1 (heredado) |
| Implementación en computadora | Plan de implementación |
| Verificación | Exp. punto 5 |
| Validación | Exp. punto 6 |
| Diseño de experimento | Exp. puntos 1–4, 7 |
| Experimentación | Corridas del barrido + sensibilidad |
| Interpretación | Exp. punto 8 |

Números pseudoaleatorios (gen + pruebas): generación incluida; **pruebas ya resueltas por el grupo en Excel**.

## Fuera de alcance (YAGNI)

- Política (s,S) o cantidad fija Q (se eligió order-up-to `S`).
- Costo de compra/adquisición (no discrimina el óptimo).
- Demanda diferida / backorder (se eligió venta perdida).
- Otros sabores de empanada (foco en Caprese).
- No se usa ProModel para simular (el libro es solo referencia metodológica).
