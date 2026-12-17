# Algoritmo genético

Segundo aplicativo del [trabajo de grado](trabajo-de-grado-2012.pdf), capítulo 7. Resuelve el mismo modelo del capítulo 4 ([modelo-restricciones.md](modelo-restricciones.md)) penalizando las restricciones en lugar de imponerlas. Implementación: [`genetico/genetico.cpp`](../genetico/genetico.cpp); envoltura en Python: [`app/gestion/servicios/genetico.py`](../app/gestion/servicios/genetico.py).

## Diseño según la tesis y su implementación

| Paso (sección 7.1.1) | Tesis | `genetico.cpp` |
|---|---|---|
| Individuo | cadena de ceros y unos de tamaño $C \times T$, $T = \lvert OP_t \rvert$; un bloque de $C$ bits por operador | `Problema::longitud` y `bit` (líneas 118 y 130) |
| Aptitud | $CostGen_T = 10000 \cdot T \cdot C \cdot NRe + Cost_T$ (7.1), con $NRe$ el número de restricciones infringidas y $Cost_T$ de (4.12) | `evaluar`, línea 210 |
| Costos | (4.9) a (4.12), los mismos del modelo de restricciones | `costos`, línea 132 |
| Infracciones | conteo de violaciones de (4.1) a (4.8) | `violaciones`, línea 165 |
| Normalización y corte | aptitud normalizada; corte por *sigma truncation* a 1,5 desviaciones | `truncar`, línea 225 |
| Selección | ruleta con $P$ punteros $r_j = (r + j - 1)/P$, tantos individuos como la población inicial | `ruleta`, línea 242 |
| Cruce | con la probabilidad del usuario; dos hijos por pareja, intercambiando una parte de cada padre | `ejecutar`, líneas 284 a 290 |
| Mutación | con la probabilidad del usuario se invierte un bit elegido al azar | `ejecutar`, línea 291 |
| Siguiente generación | los hijos más los mejores padres hasta completar la población | `ejecutar`, líneas 298 a 301 |
| Parada | tiempo de ejecución dado por el usuario | `ejecutar`, línea 302 |
| Varias ejecuciones | el usuario decide cuántas veces correr el algoritmo para salir de mínimos locales (sección 7.1.2) | `main`, parámetro `--n` |

La ruleta minimiza: el peso de cada individuo es la diferencia con el peor de los que pasaron el corte, más uno. La tesis describe la ruleta para maximizar y no dice cómo se invierte; esta es la elección de la implementación.

## Parámetros

Tablas 5.6 y 7.2 de la tesis; valores recomendados de la tabla 7.1.

| Parámetro | Significado | Recomendado |
|---|---|---|
| `--file`, `--o` | entrada en el formato de la sección 7.2.2 y salida XML de la sección 5.2 | |
| `--tm` | tiempo máximo por ejecución, en milisegundos | |
| `--ns` | soluciones que se escriben | |
| `--pnb`, `--psm`, `--pnc` | pesos de $Cost_1$, $Cost_2$ y $Cost_3$ | 33, 34, 33 |
| `--n` | número de ejecuciones independientes | |
| `--p` | población inicial | 20 a 40 |
| `--ec` | probabilidad de cruce, de 0 a 100 | 90 |
| `--em` | probabilidad de mutación, de 0 a 100 | 2 |
| `--seed` | semilla, para repetir una corrida (nuevo) | |

El ejecutable acepta también las banderas de 2012 (`-i`, `-o`, `-t` en segundos, `-s`, `-pb`, `-pn`, `-pd`, `-n`, `-p`, `-ec`, `-em`), con el significado que tenían en el código C++: `-pn` es el peso de los canales inutilizados y `-pd` el del mayor bloque libre.

## Formato de entrada

Sección 7.2.2: un valor o una lista por línea (canales, número de operadores de cada clase, listas $OP_p$, $OP_i$, $Req$, $OP_t$, $OP_p \setminus OP_i$, $OP_p \cap OP_i$, $OP_i \setminus OP_p$, asignación actual, canales en subdivisiones, reservados, inutilizables, banda, rango, separación, tope, tipo y lugar). Una lista vacía se escribe como `0`. Lo genera `entrada_genetico` en Python, que reemplaza al conversor Oz `LeerXMLEvolutivo`; la prueba `test_conversor_reproduce_el_formato_de_2012` comprueba que produce, byte a byte, el archivo que generaba el conversor de 2012 para `entrada.xml`.

## Lo que cambió respecto del código de 2012

| Código de 2012 (`legacy/genetico/genetico-2012.cpp`) | Ahora, según la tesis |
|---|---|
| La aptitud era $C \cdot 1000 \cdot (NRe + 1) + Cost_T$ | (7.1): $10000 \cdot T \cdot C \cdot NRe + Cost_T$, en enteros de 64 bits |
| Los costos indexaban el cromosoma con `(i+1)*j` en vez de `i*C+j`, así que no medían las filas de cada operador | se indexa por operador y canal |
| $Cost_1$ sumaba sobre todos los operadores y $Cost_3$ sumaba tramos con un ajuste dividido por el número de operadores | (4.9) suma sobre $OP_i$; (4.11) cuenta canales marcados distintos |
| $Cost_2$ no contaba el último tramo libre ni los canales ocupados en subdivisiones | (4.10) con $EC_c$, que incluye $CP_c$ |
| La salida rotulaba el costo de inutilizados como diferencia de bloque libre y al revés | cada etiqueta lleva su costo |
| Selección por corte sin ruleta | corte y luego ruleta (sección 7.1.1) |
| El segundo hijo del cruce desplazaba los genes (`A[k:] + B[:k]`) | cruce de un punto: `A[:k] + B[k:]` y `B[:k] + A[k:]` |
| La restricción (4.4) no se contaba y la lectura nunca cargaba los inutilizables | (4.4) se cuenta; la lectura valida cada cadena de bits |
| Buffers de C sin espacio para el terminador y desbordamiento con $P = 0$; `-s` mayor que la población abortaba | lectura con `std::ifstream`; `--ns` se acota a los individuos que hay |
| La web pasaba el peso de canales libres en `-pn` y el de inutilizados en `-pd`, cruzados respecto del C++ | la envoltura usa `--pnb`, `--psm` y `--pnc` por nombre |
| `srand(time(NULL))` | `std::mt19937`, con `--seed` opcional |
| Los `channel ID` de la salida empezaban en 0 | empiezan en 1, como en la salida del aplicativo por restricciones |

Limitación que se mantiene de la tesis: la entrada del genético no trae $AP_o$, así que (4.8) se evalúa sin el máximo en subdivisiones.

## Comportamiento esperado

La tesis (sección 7.1.2 y conclusiones 4 y 5) reporta convergencia lenta y mínimos locales, y ningún resultado del genético marcado como óptimo (tablas 9.32 a 9.37). Por eso las pruebas no fijan costos del genético: comprueban que los costos que escribe coinciden con los del modelo para la misma asignación, que una solución sin violaciones cumple las restricciones, y que ninguna solución sin violaciones de E1 cuesta menos que el óptimo 429 que prueba MiniZinc.
