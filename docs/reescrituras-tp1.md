# Reescrituras para el TP1 actualizado (listo para pegar)

Alinean el TP1 con la resolución del repo: el costo de oportunidad es de **capital/surtido**
(no de espacio físico — el freezer no es restricción), y el objetivo de ENTREGA 2 incluye la
comparación contra el Modelo A y el trade-off servicio↔costo. Reemplazar los pasajes resaltados.

---

## 1. Costo de oportunidad — reemplaza el párrafo del freezer/espacio (Escenario)

> Las empanadas se reciben ya preparadas y deben mantenerse congeladas, almacenadas en dos
> congeladores. Si bien el espacio físico es finito, el análisis del stock diario de los 16
> sabores muestra que la Caprese ocupa en promedio ~7 % del freezer y que la ocupación total
> supera el 90 % en muy pocos días del período: **el espacio no es, en la práctica, la
> restricción que limita la operación.** El verdadero costo de sobre-stockear un sabor de baja
> rotación como la Caprese es un **costo de oportunidad de capital (de *surtido*)**: el dinero
> inmovilizado en empanadas que tardan en venderse no puede destinarse a reponer sabores de
> mayor rotación —como Jamón y Queso o Carne a Cuchillo— que sí se agotan y dejan ventas sin
> atender. Mantener un exceso de Caprese, por lo tanto, **no compite tanto por espacio como por
> el capital de compra semanal.**

## 1b. Problema — reemplaza la oración resaltada

> Se observa que la Caprese es uno de los productos con mayor exceso de stock semanal, lo que
> representa un **costo de oportunidad de capital** para el local: ese capital inmovilizado
> podría rotar en sabores de mayor salida.

---

## 2. Objetivo de ENTREGA 2 — reemplaza "Objetivo de la simulación"

> **Objetivo de la simulación.** Analizar cuantitativamente la política actual de
> reaprovisionamiento de Caprese —determinando su **costo total, stock promedio, cantidad
> promedio pedida y nivel de servicio**— y **compararla, con intervalos de confianza, contra un
> modelo de inventario canónico** de la bibliografía de la cátedra (Pedido Variable / Momento
> Fijo: *order-up-to* a un nivel objetivo `CA`). La comparación usa **números aleatorios comunes
> (CRN)** y **diferencia apareada**. El costo de almacenamiento se valúa incorporando el **costo
> de oportunidad de capital** (precio sombra). El estudio decide si conviene **afinar** la
> práctica actual, cuantificando el **trade-off servicio↔costo**: con servicio pleno (la premisa
> por la que se eligió Caprese, que nunca quiebra) la práctica actual (≈ 383) es **near-óptima**;
> valuando el capital a su costo de oportunidad de surtido (`h = 6,6`, tasa implícita ≈ 300 %/año),
> el óptimo de costo baja a ≈ 270 (≈ 29 % menos costo) **a cambio de resignar ≈ 1 % de servicio**.

---

## 3. Ajustes finos (oraciones sueltas para intercalar)

**Nivel de referencia (380 vs 383):**
> El nivel de referencia de la política actual es ≈ 380 (mediana 383 de los pedidos ordinarios,
> excluidos los atípicos de fiestas).

**Por qué Fisk y no Pearson 5 (tras las tablas de autofit):**
> Si bien el autofit ubica a Pearson 5 con el mayor rank, se adopta la **Log-logística (Fisk)**:
> no es rechazada en ninguno de los dos grupos, es de uso habitual para modelar ventas en
> economía y su función generadora por transformada inversa es sencilla y reproducible.

**Aclaración del diagrama (variable DVS — demanda no satisfecha):**
> En la **situación actual** la demanda no satisfecha `DVS_t` es **0** (la Caprese nunca quiebra,
> fill rate 1,000). En el **Modelo A óptimo** `DVS_t > 0` de forma deliberada (≈ 1 % de la
> demanda): es el precio del trade-off servicio↔costo, no un defecto del modelo.
