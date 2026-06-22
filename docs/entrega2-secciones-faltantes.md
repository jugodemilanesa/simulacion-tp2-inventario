# ENTREGA 2 — secciones para completar el docx

Contenido para completar las etapas del estudio de simulación que faltan en el PDF
(de "Formulación del modelo" en adelante), más la generación/prueba de los números
pseudoaleatorios, una descripción del algoritmo y las fórmulas. Texto plano (sin LaTeX)
para pegar en Word.

**Base de verdad de los números: 50 réplicas, con redondeo del pedido a cajas de 30.**
Todo se reproduce con `python3 run.py comparacion | experimento | validacion | pruebas`
y `python3 -m pytest`; toda la aleatoriedad deriva de `SEMILLA_BASE = 12345`.

> Nota de encuadre. El objetivo se reorientó (a pedido de la cátedra) de "hallar el S
> óptimo" a **modelar fielmente la situación actual** de reposición y **compararla con un
> modelo de inventario canónico** de la bibliografía. La operación real **no es** un modelo
> óptimo de la teoría: es un criterio "a ojo" de la responsable. Lo modelamos tal cual (sin
> pretender que sea eficiente) y medimos cuánto cuesta frente a la política afinada.

---

# Formulación del modelo

El sistema se representa con un **modelo de inventario dinámico, estocástico y de tiempo
discreto**, simulado por **incremento de tiempo constante (Δt = 1 día)**, terminal, sobre
un horizonte de **245 días** (15/08/2025 → 17/04/2026). La variable de estado es el stock
de Caprese al cierre de cada día. Las entradas aleatorias son la **demanda diaria** (Fisk,
distinta para días hábiles y fin de semana) y la **demora del proveedor** (Uniforme discreta
{3,4}).

## El modelo es una revisión periódica (R, S); los dos escenarios son el mismo modelo a distinto nivel

La operación real ya se comporta como una **política de revisión periódica (R, S)**
(*order-up-to* / "Pedido Variable, Momento Fijo"): cada **R = 7 días** (los lunes) se revisa
el stock y se pide hasta un **nivel objetivo S**. Por eso **la situación actual y el "Modelo A"
no son dos modelos rivales, sino el mismo modelo (R, S) con distinto nivel objetivo**:

| | Política | Nivel objetivo S | Cómo se fija S |
|---|---|---|---|
| **Situación actual** | (R, S) order-up-to | **383** | "a ojo" por la responsable (nivel de-facto observado) |
| **Modelo A (afinado)** | (R, S) order-up-to | **270** | nivel de **costo mínimo** (por simulación; ratio crítico corrobora ≈309) |

Comparar ambos = medir **cuánto cuesta el nivel que se usa hoy frente al nivel de costo
mínimo del mismo modelo**. El "Modelo B" — punto de reorden (s, Q) — queda fuera de alcance
(exigiría monitoreo continuo del stock, que el local no hace).

## El pedido se hace por cajas (múltiplos de 30)

Las empanadas se piden por cajas, y en los datos los pedidos reales son **múltiplos de 30**
(150, 180, ...). El modelo lo respeta redondeando la cantidad a pedir **hacia arriba** al
múltiplo de 30:

   Q_t = 30 · techo( máx(0, S − SA_t) / 30 )

donde SA_t es el stock disponible al emitir la orden. Ambos escenarios piden por cajas
(mismo lote = 30), de modo que la comparación queda en igualdad de condiciones.

## Correspondencia con la bibliografía (Ejemplo de inventario PV-MF)

El modelo sigue la metodología del **modelo de inventario de revisión periódica** de la
bibliografía de la cátedra (sistema con revisión cada T días, política order-up-to, ventas
perdidas y costos de almacenamiento, faltante y pedido):

| Bibliografía (inventario PV-MF) | Nuestro modelo |
|---|---|
| Avance por paso fijo (Δt = 1) | bucle diario, Δt = 1 día |
| Revisión cada T días | pedido los lunes (T = 7) |
| Pide hasta el nivel objetivo (order-up-to) | Q = máx(0, S − stock), redondeado a cajas de 30 |
| Demanda no surtida = venta perdida | venta = mín(D, stock); el resto se pierde |
| Costo = ordenar + mantener + faltante | CT = CEP + CALM + CVP |
| Horizonte finito (terminal) | 245 días (terminal) |

**Extensión propia: demora estocástica del proveedor.** En el ejemplo del libro la entrega
es inmediata (demora L = 0). Nuestro modelo incorpora la **demora del proveedor** (Uniforme
discreta {3,4}); por eso el pedido emitido hoy no está disponible hasta `t + L`, y el nivel
objetivo se dimensiona sobre el **intervalo de protección T + L** (no sólo sobre T). El
ejemplo del libro es el caso particular L = 0. Además usamos demanda **Fisk** (no
exponencial) y un **nivel objetivo optimizado** (no pedir siempre a capacidad).

## Costos del modelo (franquicia, anclados al PVP)

La sucursal **no fabrica**: compra la empanada terminada a la Central a un **precio de
transferencia** y la revende. Toda la estructura se deriva del precio de venta:

| Parámetro | Símbolo | Valor | Fundamento |
|---|---|---:|---|
| Precio de venta | PVP | 1.450 | precio al público |
| Costo de transferencia | c | 800 | ≈55 % del PVP (confidencial → se barre) |
| Venta perdida | p | 650 | margen perdido por quiebre = PVP − c |
| Almacenamiento (operativo) | h | 6,60 | capital + **costo sombra de surtido** (i implícita ≈ 300 %/año) |
| Costo de pedido | K | 3.000 | administrativo/logístico de emitir la orden |

El **h operativo = 6,60** no es sólo el costo financiero del capital (ese piso es
`h_cap = i·c/365 ≈ 0,66`): incorpora como **precio sombra** el costo de oportunidad de
*surtido* — el capital inmovilizado en Caprese (baja rotación) podría rotar en un sabor de
mayor salida. El freezer **no es restricción** (Caprese ≈ 7 % de la ocupación), así que el
costo de mantener de más es de capital/surtido, no de espacio.

El costo total de cada réplica:

   CT = CALM + CEP + CVP
   CALM = h · Σ ST_t      (almacenamiento; suma del stock de fin de día)
   CEP  = K · NP          (NP = nº de pedidos emitidos)
   CVP  = p · DNS         (DNS = demanda total no satisfecha)

---

# Nivel objetivo del Modelo A (cómo se obtiene S = 270)

El nivel objetivo se calcula primero por **fórmula canónica** y luego se **refina por
simulación**.

## Fórmula: CA = μ(T+L) + z · σ(T+L)

- **T = 7 días** (período de revisión, los lunes).
- **L = demora del proveedor = 3 a 4 días** (Uniforme {3,4}); valor esperado L = 3,5.
- **Intervalo de protección T + L = 10,5 días.** *Por qué T+L:* el pedido de hoy debe
  alcanzar hasta que llegue el **siguiente** (que se emite dentro de T y llega L días
  después); recién a T+L ingresa stock nuevo posterior al de hoy.

De los ajustes Fisk se obtienen por Monte Carlo la media y el desvío de la demanda **diaria**:

   μ_LV = 24,18   σ_LV = 11,71   (lunes a viernes)
   μ_SD = 24,23   σ_SD = 10,17   (sábado y domingo)

Prorrateando los 10,5 días según la composición semanal (5/7 hábil, 2/7 fin de semana):

   n_LV = 10,5 · 5/7 = 7,5 días     n_SD = 10,5 · 2/7 = 3,0 días
   μ(T+L) = 7,5·24,18 + 3,0·24,23 = 254,0 empanadas
   σ²(T+L) = 7,5·11,71² + 3,0·10,17² ≈ 1.339   →   σ(T+L) ≈ 36,6

El factor de seguridad z sale del **nivel de servicio óptimo endógeno** (ratio crítico de
Newsvendor), no de un 99 % fijo:

   CR = p / (p + h·T) = 650 / (650 + 6,6·7) = 0,934   →   z = 1,50
   CA = 254,0 + 1,50·36,6 ≈ 309 empanadas

## Refinamiento por simulación: S = 270

La fórmula normal **sobre-estima** (ignora la venta perdida, la asimetría de la Fisk y el
redondeo a cajas). El **barrido del nivel objetivo** (ver Experimentación) ubica el mínimo de
costo en **S = 270**, con un plateau estadístico 250–290. Se **adopta CA = 270**. Que la
fórmula (309) y la simulación (270) coincidan en dirección es una **doble validación** (método
analítico ↔ empírico).

---

# Generación y prueba de los números pseudoaleatorios

## Generación

El motor de simulación genera los números pseudoaleatorios `r_i ∈ (0,1)` con el generador
**Mersenne Twister (MT19937)** del módulo `random` de Python, sembrado con `SEMILLA_BASE = 12345`.
Sus propiedades:

- **Período = 2^19937 − 1** (la bibliografía señala que 2^31 es "pequeño"; el MT lo supera por
  un margen enorme), suficiente para todas las réplicas del estudio sin reciclar números.
- Devuelve flotantes en [0,1) con **53 bits** de precisión.
- Es **reproducible** (misma semilla → misma secuencia): sostiene la reproducibilidad total.
- Se usan **flujos independientes** (uno para la demanda, otro para la demora, con *offset* de
  semilla) y **Números Aleatorios Comunes (CRN)** entre escenarios.

A partir de estos `r_i` se generan las variables aleatorias por **transformada inversa**
(Fisk para la demanda, Uniforme {3,4} para la demora; ver TP1 y el apéndice de fórmulas).

## Prueba (las cuatro pruebas de la bibliografía)

Los números que **realmente usa la simulación** se sometieron a las cuatro pruebas del libro
(cap. 2, §2.4), con nivel de aceptación del 95 % (`python3 run.py pruebas`):

| Prueba | Verifica | Demanda (n = 12.250) | Demora (n = 1.850) |
|---|---|---|---|
| Medias (μ = 0,5) | que el promedio sea ½ | 0,4957 ∈ [0,495; 0,505] ✔ | 0,4903 ∈ [0,487; 0,513] ✔ |
| Varianza (σ² = 1/12) | dispersión correcta | 0,0840 ∈ [0,081; 0,085] ✔ | 0,0829 ∈ [0,078; 0,089] ✔ |
| Chi-cuadrada | uniformidad en (0,1) | 92,9 < 135,5 ✔ | 56,6 < 58,1 ✔ |
| Corridas arriba/abajo | independencia | \|Z₀\| = 0,80 < 1,96 ✔ | \|Z₀\| = 0,39 < 1,96 ✔ |

**Las cuatro pruebas se aprueban en ambos flujos** → los números son aptos para la simulación
(uniformidad e independencia). Se prueba una secuencia **contigua** de cada flujo (no la mezcla
de las 50 réplicas): la prueba de corridas está definida sobre una sola secuencia, y como las
propiedades del MT19937 no dependen de la semilla, certificar el generador certifica los flujos
de todas las réplicas. (Los valores críticos Chi-cuadrada se calcularon con la gamma incompleta
y se validaron contra las tablas del propio libro.)

---

# Implementación del modelo en la computadora

Implementado en **Python 3, sólo biblioteca estándar** (sin numpy/pandas, por restricción del
entorno). Módulos principales: generación de demanda Fisk por transformada inversa; generación
de pseudoaleatorios con flujos independientes y CRN; calendario (L–V / S–D, lunes); políticas
de reposición (order-up-to con redondeo a cajas de 30); el bucle diario de la réplica; el
cálculo de costos y métricas; y el armado de escenarios, experimentación, sensibilidad,
validación y las pruebas de pseudoaleatorios. Toda la aleatoriedad deriva de `SEMILLA_BASE = 12345`.

---

# Verificación

*¿El programa hace lo que el modelo dice?* Se verificó con una **suite de pruebas automatizadas**
(`python3 -m pytest`, todas en verde) más controles de coherencia:

- **CRN correcto:** dos escenarios comparten exactamente la misma historia de demanda y demora
  por réplica → las diferencias de costo se deben a la política, no al ruido.
- **Conservación de la masa:** en cada paso venta = mín(D, stock) y el sobrante se traslada
  íntegro al día siguiente (no se descarta stock).
- **Política order-up-to con cajas:** se verifica que el pedido es máx(0, S − stock) redondeado
  hacia arriba al múltiplo de 30, y que la situación actual (S = 383) reproduce los 0 quiebres
  reales (fill 1,000).
- **Pruebas unitarias** de demanda (Fisk), costos, nivel objetivo, calendario, carga de datos,
  comparación apareada, tamaño de muestra y pruebas de pseudoaleatorios.

---

# Validación

*¿El modelo representa la realidad?* (`python3 run.py validacion`). Se valida en tres niveles:

1. **Ventas = demanda (dato no censurado).** La Caprese **nunca quebró** (stock diario mínimo
   29, nunca 0), de modo que venta = mín(demanda, stock) = demanda todos los días: las ventas
   registradas **son** la demanda real, sin censura. Esto valida que el ajuste de la f.d.p. del
   TP1 (hecho sobre esas ventas) sea correcto, y es la razón por la que se eligió la Caprese.
2. **Demanda agregada.** Venta total real **5.926** vs simulada **≈ 5.918** en 245 días →
   **0,13 %** de diferencia.
3. **Reconciliación semanal del balance de stock.** Cerrando el balance semana a semana
   (stock al pedir + pedido − ventas − stock siguiente), el stock cierra en **29 de 33 semanas**;
   las anomalías se concentran en un **ajuste de inventario de enero** (puntual, no sistemático).
   A nivel global, Σpedidos ≈ Σventas → los pedidos siguen al consumo.

Las pruebas de los números pseudoaleatorios (sección anterior) completan la validación de las
entradas aleatorias.

---

# Diseño de experimento

## Escenarios

Se comparan dos políticas sobre el mismo sistema, horizonte y números aleatorios (CRN):

- **Situación actual** — (R, S) al nivel de-facto: cada lunes pide hasta **S = 383**
  (`Q = 30·techo(máx(0, 383 − stock)/30)`). Reproduce la operación real (100 % de servicio).
- **Modelo A (afinado)** — el mismo (R, S) al **nivel de costo mínimo S = 270** (la fórmula del
  ratio crítico corrobora ≈ 309).

El nivel de-facto **383** sale de reconstruir el **objetivo implícito** de cada pedido
(`stock + pedido`): mediana **388** (todos los pedidos) / **383** sin los 5 atípicos (picos de
fiestas + ajuste de enero), desvío **59**. Todos los pedidos son múltiplos de 30.

Con **CRN** cada réplica usa la misma secuencia de demanda y demora en ambos escenarios, lo que
habilita comparar por **diferencia apareada** (más precisa que comparar intervalos por separado).

## Justificación de la cantidad de réplicas

La cantidad de réplicas no se fija a ojo: se **calcula** para garantizar una **precisión relativa**
del intervalo de confianza:

1. **Piloto:** n₀ = 10 réplicas en cada nivel candidato del barrido.
2. **Tamaño de muestra:** N = techo( ( t(n₀−1, 0,975) · s / (ε · x̄) )² ), con ε = 0,05 (5 %) y
   confianza 95 %.
3. **Criterio conservador:** se toma el **máximo N sobre todos los niveles** — el de mayor
   varianza (stock bajo, con quiebres) manda. Con estos datos el criterio exige **N ≥ 22**.
4. **Se adopta N = 50** en todo el estudio (comparación y barrido): un valor holgado por encima
   del mínimo requerido, que da un solo N consistente en todas las corridas.

## Variable de respuesta e intervalos de confianza

La variable de respuesta principal es el **costo total** del horizonte, complementada por el
**nivel de servicio** (fill rate), el stock medio diario y la cantidad pedida. El IC de cada
media: IC95 = x̄ ± t(n−1, 0,975) · s/√n (idéntico al procedimiento de la planilla de la cátedra,
T.INV). Para la comparación se usa la **diferencia apareada** Δ_r = costo_actual,r −
costo_ModeloA,r; es significativa cuando su IC no contiene el cero.

---

# Experimentación

## Resultado principal (50 réplicas, CRN, IC 95 %)

| Escenario | Costo total | ± IC | Almac. | Vta perdida | Pedido | Fill | Stock/día |
|---|---:|---:|---:|---:|---:|---:|---:|
| Actual (de-facto 383) | **496.264** | 2.341 | 391.264 | 0 | 105.000 | **1,0000** | 242 |
| Modelo A (CA = 270) | **350.517** | 6.503 | 215.677 | 31.460 | 103.380 | **0,9919** | 133 |

**Diferencia apareada (Actual − Modelo A) = 145.747 ± 7.646** (IC 95 %). Como el intervalo no
contiene el cero, es **estadísticamente significativa** (≈ **29 %** de menor costo). El Modelo A
recorta el capital inmovilizado casi a la mitad (stock medio 242 → 133 empanadas/día), pero
**resigna ≈ 1 % de servicio** (fill 1,000 → 0,992; ≈ 31.460 $ de venta perdida/año). El costo de
pedido es casi idéntico (no discrimina).

## Barrido del nivel objetivo (50 réplicas, cajas de 30)

Se barren 21 niveles (S = 240 … 420, paso 10). El costo total dibuja una U con **mínimo en
S = 270** y un **plateau estadístico 250–290** (IC solapados):

| Nivel S | Costo total | Fill | |
|---:|---:|---:|---|
| 270 | **350.517** | 0,992 | **← óptimo (plateau 250–290)** |
| 309 | 384.912 | 0,999 | fórmula del ratio crítico |
| 383 (de-facto) | 496.264 | 1,000 | **+42 % sobre el óptimo** |

El óptimo de simulación (270) y la fórmula del ratio crítico (309) **coinciden en dirección**
(doble validación); la fórmula normal sobre-estima porque ignora la venta perdida y el redondeo.
El de-facto 383 queda **fuera del plateau** → su sobre-stock es estadísticamente significativo.
(Figura: `results/costo_vs_S.png`.)

## Sensibilidad (robustez de la conclusión)

- **Costo de mantenimiento h (precio sombra del capital):** variando h desde el piso de capital
  financiero hasta el operativo adoptado, el nivel óptimo se mantiene siempre por debajo del
  de-facto 383; el ahorro existe sólo si el costo de oportunidad de surtido es real (con capital
  puro no conviene afinar).
- **Costo unitario de transferencia c (confidencial):** el ordenamiento y la dirección del óptimo
  se mantienen en todo el rango de c explorado.

---

# Interpretación (conclusiones y recomendaciones)

El estudio arroja un **trade-off entre nivel de servicio y costo**, no un veredicto único:

- **Con servicio pleno como prioridad** (la premisa por la que se eligió la Caprese, que nunca
  quiebra): el de-facto ≈ 383 es **near-óptimo** dentro de esa restricción — el nivel que
  garantiza 0 quiebres ronda ese valor, así que casi no hay margen para bajar sin resignar
  servicio.
- **Valuando el capital a su costo de oportunidad de surtido** (h = 6,6): el óptimo baja a
  **S = 270**, que cuesta **≈ 29 % menos** (145.747 apareado, significativo) y baja el stock medio
  de **242 a 133** empanadas/día. **Ese 29 % es el precio del servicio pleno:** se obtiene
  resignando ≈ 1 % de servicio (fill 0,992).

**Recomendación.** Es una **decisión estratégica de la gerencia**, no un error a corregir. Si el
mandato es no quebrar nunca, la práctica actual es adecuada. Si se acepta un servicio del ≈ 99 %,
conviene **adoptar el Modelo A** (pedir cada lunes `30·techo(máx(0, 270 − stock)/30)`) y liberar
≈ 29 % de costo / casi la mitad del capital inmovilizado. Conviene **recalibrar S periódicamente**
con la demanda, la demora y el costo de capital observados (el nivel de servicio óptimo es
endógeno y se mueve con h).

**Limitaciones y trabajo futuro.** El estudio asume sin descarte (respaldado por la reconciliación
semanal); si apareciera perecibilidad habría que modelar vencimientos por lote. El Modelo B (s, Q)
quedó fuera de alcance. El costo de oportunidad de surtido se incorpora como precio sombra en h;
cuantificar la demanda del sabor de mayor rotación permitiría estimarlo directamente.

---

# Apéndice — Descripción del algoritmo y fórmulas

## Descripción del algoritmo (una réplica)

Simulación **terminal, a paso fijo Δt = 1 día**, sobre 245 días. Una "réplica" es una corrida
completa con su propia semilla. Cada día t ejecuta cinco pasos (ver `results/diagrama_replica.png`):

1. **Recepción.** Si para el día t estaba programada la llegada de un pedido, ingresa al stock
   (antes se registra el sobrante: el stock viejo que quedó).
2. **Demanda.** Se genera la demanda del día con la Fisk correspondiente (L–V o S–D), por
   transformada inversa.
3. **Venta y venta perdida.** Se vende el mínimo entre demanda y stock; lo no atendido se pierde
   (no hay backorder).
4. **Emisión del pedido (sólo los lunes).** Order-up-to: se pide `máx(0, S − stock)` redondeado
   hacia arriba a cajas de 30; si es positivo, se sortea la demora (3 o 4 días) y se agenda la
   llegada para t + demora.
5. **Acumulación.** Se suma el stock de fin de día (base del costo de almacenamiento).

Al terminar se calculan costos y métricas. Se repiten N = 50 réplicas variando la semilla, se
promedian y se arman los IC. Entre escenarios se usan CRN (misma semilla por réplica) para
comparar por diferencia apareada.

## Fórmulas

**1. Demanda diaria (Fisk, transformada inversa).** Para u ∈ (0,1):
   x = loc + β · ( u/(1−u) )^(1/c) ;   D = máx(0, redondeo(x))
   L–V: c = 6,16 ; β = 35,9 ; loc = −13,3      S–D: c = 5,48 ; β = 27,1 ; loc = −4,4

**2. Demora del proveedor (Uniforme {3,4}).**   L = 3 + redondeo(u)  →  L ∈ {3,4}

**3. Venta y demanda no satisfecha.**
   V_t = mín(D_t, ST_t) ;   ST_t ← ST_t − V_t ;   DNS_t = D_t − V_t

**4. Política order-up-to con cajas (los lunes).**
   Q_t = 30 · techo( máx(0, S − ST_t) / 30 )      Actual: S = 383   Modelo A: S = 270

**5. Costo total.**
   CT = CALM + CEP + CVP ;   CALM = h·Σ ST_t ;   CEP = K·NP ;   CVP = p·Σ DNS_t
   h = 6,6   p = 650   K = 3.000

**6. Nivel de servicio.**   fill = 1 − ( Σ DNS_t / Σ D_t )

**7. Intervalo de confianza (95 %).**   IC95 = x̄ ± t(n−1, 0,975) · s/√n

**8. Tamaño de muestra por precisión relativa.**
   N = techo( ( t(n₀−1, 0,975) · s / (ε·x̄) )² )   con ε = 0,05

**9. Diferencia apareada (con CRN).**
   Δ_r = costo_actual,r − costo_ModeloA,r ;   IC95(Δ) = Δ̄ ± t(n−1,0,975)·s_Δ/√n
   Significativa si el IC no contiene 0.

**10. Nivel objetivo por fórmula (ratio crítico / Newsvendor).**
   CR = p/(p + h·T) ;   z = inversa de la normal estándar en CR ;   CA = μ(T+L) + z·σ(T+L)

**11. Pruebas de pseudoaleatorios (cap. 2 del libro).**
   Medias:   LI/LS = 0,5 ± z_{α/2}·√(1/12n)
   Varianza: LI/LS = χ²_{α/2 ó 1−α/2, n−1} / (12(n−1)),   V(r) = Σ(r_i − r̄)²/(n−1)
   Chi-cuadrada (uniformidad): χ²₀ = Σ (E_i − O_i)²/E_i  con m = √n intervalos, E = n/m;
     se acepta si χ²₀ < χ²_{α, m−1}
   Corridas arriba/abajo (independencia): Z₀ = (C₀ − μ_C)/σ_C, con μ_C = (2n−1)/3,
     σ²_C = (16n−29)/90; se acepta si |Z₀| < z_{α/2}
