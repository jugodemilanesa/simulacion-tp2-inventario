# Diagrama del algoritmo — una réplica (corrida de 245 días)

Una **réplica** simula toda la ventana de 245 días con una "historia de azar" fija
(las secuencias `us_demanda` y `us_demora` que salen de la semilla de esa réplica).
El bucle recorre día por día (`t = 0 … 244`) ejecutando los 5 pasos diarios; al
terminar calcula los costos y métricas. Implementado en `sim/modelo.py`.

## Versión PNG (para la entrega)

Imagen renderizada: `results/diagrama_replica.png`
Se regenera con `python3 docs/diagrama_replica.py` (solo usa matplotlib).

![Algoritmo de una réplica](../results/diagrama_replica.png)

## Diagrama de flujo (Mermaid)

```mermaid
flowchart TD
    A([Inicio réplica r]) --> B[/"Entradas:<br/>S, stock_inicial<br/>us_demanda, us_demora<br/>(semilla = SEMILLA_BASE + r)"/]
    B --> C["Estado inicial:<br/>I = stock_inicial<br/>llegadas = {}<br/>acumuladores = 0<br/>t = 0"]
    C --> D{¿t < 245?}

    D -->|No| Z1

    D -->|Sí| E["Fecha f del día t"]

    E --> F{"¿Llega un pedido hoy?<br/>(t en llegadas)"}
    F -->|Sí| G["Registrar SOBRANTE = I<br/>(lo viejo que quedó)<br/>I += cantidad que llega"]
    F -->|No| H
    G --> H["① DEMANDA<br/>D = demanda_dia(us_demanda[t], finde)<br/>(Fisk inversa)"]

    H --> I["② VENTA (venta perdida)<br/>V = mín(D, I)<br/>I -= V<br/>perdidas += D − V"]
    I --> J{"¿perdidas > 0?"}
    J -->|Sí| K["dias_con_quiebre += 1"]
    J -->|No| L
    K --> L{"③ ¿Es lunes?"}

    L -->|No| P
    L -->|Sí| M["Q = máx(0, S − I)<br/>redondeo a cajas de 30:<br/>Q = 30·⌈Q/30⌉"]
    M --> N{"¿Q > 0?"}
    N -->|No| P
    N -->|Sí| O["demora = 3 + round(us_demora[k])<br/>llegadas[t + demora] = Q<br/>n_pedidos += 1"]
    O --> P["④ ACUMULAR almacenamiento<br/>dias_inventario += I<br/>(stock al cierre del día)"]

    P --> Q["t += 1"]
    Q --> D

    Z1["⑤ Cierre de la réplica"] --> Z2["COSTOS:<br/>alm = h · dias_inventario<br/>vp  = p · perdidas<br/>ped = K · n_pedidos<br/>total = alm + vp + ped"]
    Z2 --> Z3["MÉTRICAS:<br/>fill_rate = 1 − perdidas/demanda<br/>%días_sin_quiebre<br/>sobrante_prom"]
    Z3 --> Z4([Devuelve resultados de la réplica])
```

## Lectura rápida

- **El orden importa:** primero entra el pedido (recepción), después vende la gente,
  recién entonces el local mira el estante y decide si pide (solo los lunes).
- **Pedido por cajas:** la cantidad a pedir se redondea **hacia arriba al múltiplo de
  30** (`Q = 30·⌈máx(0, S − I)/30⌉`): las empanadas se piden por cajas y en los datos los
  pedidos reales son múltiplos de 30. Tanto la situación actual como el Modelo A piden
  por cajas (`sim/politicas.py: order_up_to(CA, lote=30)`), de modo que la comparación
  queda en igualdad de condiciones.
- **Venta perdida:** `V = mín(D, I)`. Lo que no hay stock para cubrir se pierde — no
  queda como deuda (no hay backorder).
- **Sobrante:** se mide *justo antes* de reponer (`I` que quedó) → es el inventario
  viejo inmovilizado, el costo de oportunidad del freezer.
- **Pedido pendiente:** `llegadas[t + demora] = Q` agenda la recepción futura; por eso
  el paso ① de un día puede gatillarse por un pedido hecho varios días antes.
- **Almacenamiento:** se acumula el stock de *fin de día* cada día → `h · Σ stock`.

## Dónde encaja una réplica en el experimento

```mermaid
flowchart LR
    subgraph EXP["run.py experimento"]
      P1["PILOTO<br/>10 réplicas × cada S"] --> P2["N = máx N_por_nivel<br/>(peor varianza manda)"]
      P2 --> P3["BARRIDO<br/>N réplicas × cada S"]
      P3 --> P4["S óptimo = mín costo medio<br/>+ figura (óptimo vs S=380)"]
    end
    R(["UNA RÉPLICA<br/>(este diagrama)"]) -.->|"se ejecuta<br/>10·niveles + N·niveles veces"| P1
    R -.-> P3
```
