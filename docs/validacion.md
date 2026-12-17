# Validación contra el trabajo de grado

Cada entrada del capítulo 9 del [trabajo de grado](trabajo-de-grado-2012.pdf) que se puede reconstruir a partir del documento es una prueba de regresión en [`tests/test_trabajo_de_grado.py`](../tests/test_trabajo_de_grado.py) y una instancia en [`solver/data/`](../solver/data/). Las condiciones son las de la sección 9.2: pesos de 33 para los tres costos, motor de mejor costo, tope 10, separación 1. La tesis da para cada corrida el mejor costo hallado ($Mc$) y si es óptimo; las cifras de "modelo nuevo" son las de [resultados.md](resultados.md) y las de las pruebas.

## Resultados

| Entrada | Tesis | Modelo nuevo | Prueba |
|---|---|---|---|
| E1: 53 canales, 3 operadores con 2 canales | tabla 9.2: $Mc = 429$ con las 13 estrategias, no óptima, 3 s | 429, óptimo probado en 0,2 s (Gecode); igual con las 13 estrategias y con Chuffed y CP-SAT | `test_e1_tabla_9_2_costo_429_y_optimo`, `test_e1_tabla_9_2_todas_las_estrategias` |
| E1 con motor de número de bloques | tabla 9.5: motor C1, $Mc = 429$ | óptimo con $Cost_1 = 3$ | `test_e1_tabla_9_5_motor_numero_de_bloques` |
| E2: 3 operadores con 10 canales | tabla 9.18: $Mc = 1650$, no óptima, 10 s | 1221 (Gecode y CP-SAT), igual a la cota inferior, luego óptimo | `test_e2_tabla_9_18_no_peor_que_1650`, `test_e1_y_e2_alcanzan_la_cota` |
| F1: 3 × 13 canales, no cumple tope | sin soluciones | infactible, probado al compilar | `test_f1_no_cumple_tope` |
| F1, iteración 1 (sin separación ni tope) | tabla 9.29: $Mc = 1386$ | 1386, que es el mínimo posible: 3 bloques, 39 canales ocupados al inicio y $Cost_3 = 0$ dan $33 \cdot (3 + 39) = 1386$ | `test_f1_tabla_9_29_iteracion_1_costo_1386` |
| F1, iteración 2 (sin tope, $R = 2$) | tabla 9.29: $Mc = 1452$ | entre 759 y 891 según el tiempo | `test_f1_tabla_9_29_iteracion_2_no_peor_que_1452` |
| F2, iteración 1 | tabla 9.30: $Ns = 0$ | infactible | `test_f2_f3_tablas_9_30_y_9_31_iteracion_1_sin_soluciones` |
| F2, iteración 2 | tabla 9.30: S1 1155, SG1 1188 | 1155 | `test_f2_f3_tablas_9_30_y_9_31_iteracion_2` |
| F3, iteración 1 | tabla 9.31: $Ns = 0$ | infactible | ídem iteración 1 |
| F3, iteración 2 | tabla 9.31: S1 1452, SG1 1485 | 1452 | ídem iteración 2 |
| E7: 480 canales, 2 × 8 | tabla 9.3: $Mc = 693$, 10 s | 660 = cota (Gecode y CP-SAT en 20 s) | `test_entradas_grandes_tablas_9_3_y_9_13_a_9_19`, marca `lento` |
| E8: 4 × 8 | tabla 9.13: $Mc = 1419$ | 1386 = cota (Gecode y CP-SAT) | ídem |
| E9: 6 × 8 | tabla 9.14: $Mc = 2508$ | 2112 = cota (Gecode y CP-SAT) | ídem |
| E10: 8 × 8 | tabla 9.15: $Mc = 2508$ | 2838 = cota (Gecode); 2508 es imposible | ídem, `xfail` estricto con la causa |
| E11: 10 operadores | tablas 9.4 y 9.16: $Mc = 2508$ | 2508 = cota | ídem |
| E12: 20 operadores | tabla 9.19: $Mc = 5709$; SG1 a SG3 sin solución | 5676 = cota (Gecode); 5709 (Chuffed y CP-SAT en 20 s) | ídem |

Las cotas de E2, F1 iteración 2, F2, F3 y E7 a E12 se escriben como "no peor que lo reportado": la tesis marca esas corridas como no óptimas, así que un costo menor es una mejora y uno mayor sería un error.

## Cota inferior para banda vacía

Para las entradas sin asignación previa ($CP = BI = CI = CR = 0$), con $R = 1$, $Sep = 1$, $n \ge 2$ solicitantes de $k_1, \dots, k_n$ canales y los tres pesos iguales a 33:

$$Cost_T \ge 33 \left( \sum_{i=1}^{n} k_i + 3n - 2 \right)$$

- $Cost_1 \ge n$: cada operador ocupa al menos un bloque; cada bloque aporta dos marcas a $CAO$ salvo el que empieza en el canal 1, que aporta una; $\lceil (2n - 1)/2 \rceil = n$.
- $Cost_2 \ge \sum k_i + n - 2$: el mayor bloque libre parte la banda en un lado izquierdo y uno derecho; si en ellos hay $a$ y $b$ operadores distintos, con $a + b \ge n$, (4.7) exige al menos $(a - 1) + (b - 1)$ canales libres entre bloques de operadores distintos, todos fuera del mayor bloque libre.
- $Cost_3 \ge n$: cada uno de esos canales de separación queda junto a un bloque y está marcado, y cada lado no vacío aporta además el canal que lo separa del mayor bloque libre: $(a - 1) + 1 + (b - 1) + 1 \ge n$; con un solo lado, $(n - 1) + 1$.

La cota se alcanza: dos cadenas de bloques separadas por un canal, una desde el canal 1 y otra desde el canal $C$, cumplen todas las restricciones y cuestan exactamente eso (`test_cota_inferior_se_alcanza`, para E1, E2 y E7 a E12). Así se certifica el óptimo de E2 (1221), E7 (660), E8 (1386), E9 (2112), E10 (2838), E11 (2508) y E12 (5676) aunque el solver no agote la búsqueda en el tiempo dado. Este argumento es a mano; ningún solver lo probó: CP-SAT no decide en 300 s si E10 admite $Cost_T \le 2508$.

## Diferencias y su explicación

- **E1 es óptima.** La tesis no logra probarlo en 3 segundos con Mozart; MiniZinc lo prueba en menos de un segundo con los tres solvers.
- **E2, E7, E8, E9, E12 y F1 iteración 2 mejoran lo reportado.** Con la misma función de costo, los solvers actuales encuentran asignaciones de menor costo en el tiempo dado; la tesis se detuvo antes (10 s con Mozart 1.4). No es una diferencia de modelo: los costos de cada solución se recalculan aparte en Python (`gestion/servicios/costos.py`) y coinciden.
- **F1 no cumple tope.** La tesis la presenta en la tabla 9.1 como entrada que no cumple los requerimientos; el modelo la declara infactible gracias a la restricción implícita de tope (ver [modelo-restricciones.md](modelo-restricciones.md), sección 4). Sin ella Gecode no lo prueba en 30 s.
- **E9 y E10 en la tesis.** Las tablas 9.14 (E9) y 9.15 (E10) son idénticas fila por fila a la 9.16 (E11), con los mismos nodos, propagadores y costo 2508, que además repiten los de la tabla 9.4. Para E10 ese costo está por debajo de la cota 2838, así que no puede venir de una corrida sobre E10: es un error de copia del documento. La prueba de E10 queda marcada `xfail` estricto con esa razón; no se cambió la cifra.
- **E3 a E6 y E13 a E15 no se reconstruyen.** La tabla 9.1 describe la asignación previa en palabras (al inicio, al final, en la mitad, aleatoria; para E13 a E15, 140 canales en la banda y 11 en divisiones) sin dar operadores ni canales. Inventarlas no compararía nada.
- **Tiempos, propagadores y memoria** de las tablas no se comparan: dependen de Mozart y de la máquina de 2012.
- **Genético.** Las tablas 9.32 a 9.37 reportan corridas estocásticas, ninguna marcada como óptima. La prueba `test_genetico_no_mejora_el_optimo_de_e1` comprueba que ninguna solución sin violaciones del genético en E1 cuesta menos que 429 y que sus costos coinciden con los del modelo.

## Diferencias entre el documento y el código de 2012

La tesis manda cuando el código de 2012 dice otra cosa. Las diferencias encontradas, y que esta versión sigue el documento:

| Punto | Documento | Código de 2012 | Efecto medido |
|---|---|---|---|
| (4.4) reservados e inutilizables | ningún solicitante en esos canales: $\sum_{o \in OP_i} B^O_{co} = 0$ | permitía uno ($\le 1$) | en `entrada1` el conjunto de soluciones cambia |
| (4.9) $Cost_1$ | suma sobre $OP_i$ | suma sobre $OP_t$ | el óptimo de `entrada1` pasa de 402 a 369 |
| Estrategias 5 y 6 | primero quienes no tienen asignación | idénticas a 3 y 4 | ninguno en el óptimo; cambia el orden |
| Estrategia 13 | prueba primero el valor 1 | división de dominio estándar | ídem |
| Aptitud del genético | $10000 \cdot T \cdot C \cdot NRe + Cost_T$ | $C \cdot 1000 \cdot (NRe + 1) + Cost$ | ver [modelo-genetico.md](modelo-genetico.md) |
| Selección del genético | corte y ruleta con punteros | solo corte | ídem |

## Verificación formal

<!-- Sección reservada para la verificación en Lean que agrega la sesión principal. -->
