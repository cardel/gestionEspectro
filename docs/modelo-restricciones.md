# Asignación de canales de un rango de frecuencia

Ficha del problema con la estructura de CSPLib: especificación, notación, modelo, restricciones implícitas, estrategias de búsqueda, instancias, resultados y referencias. El modelo es el del capítulo 4 del [trabajo de grado de 2012](trabajo-de-grado-2012.pdf); la implementación está en [`solver/asignacion.mzn`](../solver/asignacion.mzn).

## 1. Especificación

Un rango de frecuencia del cuadro nacional de atribución tiene $C$ canales numerados de 1 a $C$. Algunos operadores ya tienen canales del rango en la zona de trabajo (asignación actual) y otros solicitan una cantidad de canales nueva. Hay canales reservados, canales inutilizables y canales ocupados en las subdivisiones de la zona (por ejemplo, en los municipios de un departamento). Se busca una asignación final que:

- conserve lo que ya tienen los operadores que no solicitan, y también lo de quienes solicitan cuando así se pide;
- entregue a cada solicitante exactamente lo que pidió;
- no ponga más de $R$ operadores en un canal ni asigne a un solicitante un canal reservado o inutilizable;
- deje al menos $Sep$ canales entre canales de operadores distintos;
- no lleve a ningún solicitante por encima del tope legal del rango.

Entre las asignaciones válidas se prefieren las que fragmentan poco la banda: pocos bloques por operador, un bloque libre contiguo grande y pocos canales perdidos por la separación.

## 2. Notación (secciones 4.1 y 4.2 de la tesis)

| Símbolo | Significado | En `asignacion.mzn` |
|---|---|---|
| $C$ | número de canales del rango | `C` |
| $OP_p$ | operadores presentes en la banda | `enOPp` |
| $OP_i$ | operadores que solicitan canales | `enOPi` |
| $OP_t = OP_p \cup OP_i$ | operadores de la asignación final, en el orden $OP_i$ y luego $OP_p \setminus OP_i$ | `OPT = 1..nOp`, `opId` |
| $Req_o$ | canales que solicita $o \in OP_i$ | `Req` |
| $B^I_{co} \in \{0,1\}$ | asignación actual | `BI` |
| $CP_c, CI_c, CR_c \in \{0,1\}$ | canal ocupado en subdivisiones, inutilizable, reservado | `CP`, `CI`, `CR` |
| $AP_o$ | máximo de canales de $o$ en una subdivisión de la zona | `AP` |
| $Sep$, $Tope$, $R$ | separación mínima, tope por operador, operadores por canal | `Sep`, `Tope`, `R` |
| $CAC \in \{0,1\}$ | conservar la asignación de quien solicita | `CAC` |
| $peso_1, peso_2, peso_3$ | pesos de los costos, entre 0 y 100 | `peso1`, `peso2`, `peso3` |

Variables de decisión: $B^O_{co} \in \{0,1\}$ para $o \in OP_t$, $1 \le c \le C$ (`BO`, línea 48).

Variables auxiliares (sección 4.2):

- $EC_c = 1 \iff \sum_{o \in OP_t} B^O_{co} + CP_c < 1$: el canal está libre (`EC`, línea 87).
- $CAO_{co}$: vale 1 si $c < C$ y $B^O_{co} \ne B^O_{(c+1)o}$, o si $c = C$ y $B^O_{Co} = 1$ (`CAO`, línea 89).
- $CLM_1 = EC_1$; $CLM_c = CLM_{c-1} + 1$ si $EC_c = 1$ y 0 si no; $CLM_{max} = \max_c CLM_c$ (`CLM`, líneas 93 a 95).
- $CAI_c = 1$ si el canal queda a distancia entre 1 y $Sep$ del final o del inicio de un bloque de algún operador; $CAI_c = 0$ para todo $c$ cuando $R > 1$ o $Sep = 0$ (`CAI`, línea 97).

Los interruptores de debilidad y flexibilidad de cada iteración (sección 6.3) se traducen así: no considerar separación hace $Sep = 0$; no considerar tope hace $Tope = C$; no mantener la asignación hace $CAC = 0$; y con $R > 1$ la separación vale 0 (líneas 40 a 42).

## 3. Modelo

### Restricciones

| Tesis | Restricción | `asignacion.mzn` |
|---|---|---|
| (4.1) | $CAC = 1 \rightarrow \forall c, \forall o \in OP_p \cap OP_i: B^I_{co} = 1 \rightarrow B^O_{co} = 1$ | línea 50 |
| (4.2) | $\forall c, \forall o \in OP_p \setminus OP_i: B^O_{co} = B^I_{co}$ | línea 53 |
| (4.3) | $\forall c: \sum_{o \in OP_t} B^O_{co} + CP_c \le R$ | línea 56 |
| (4.4) | $\forall c: CI_c + CR_c \ge 1 \rightarrow \sum_{o \in OP_i} B^O_{co} = 0$ | línea 70 |
| (4.5) | $\forall o \in OP_i \setminus OP_p: \sum_c B^O_{co} = Req_o$ | línea 73 |
| (4.6) | $\forall o \in OP_i \cap OP_p: \sum_c B^O_{co} = \sum_c B^I_{co} + Req_o$ | línea 73 |
| (4.7) | $R = 1 \rightarrow \forall o \in OP_i, o' \in OP_t, o \ne o', s \in 1..Sep, c: B^O_{co} + B^O_{(c \pm s)o'} \le 1$ | línea 78 |
| (4.8) | $\forall o \in OP_i: \sum_c B^O_{co} + AP_o \le Tope$ | línea 83 |

### Función de costo

$$Cost_1 = \left\lceil \tfrac{1}{2} \sum_{o \in OP_i} \sum_{c=1}^{C} CAO_{co} \right\rceil \qquad (4.9)$$

$$Cost_2 = C - CLM_{max} \qquad (4.10)$$

$$Cost_3 = \sum_{c=1}^{C} CAI_c \qquad (4.11)$$

$$Cost_T = peso_1 \cdot Cost_1 + peso_2 \cdot Cost_2 + peso_3 \cdot Cost_3 \qquad (4.12)$$

En el archivo: líneas 105 a 108. $Cost_1$ cuenta bloques: cada bloque aporta su inicio y su final a $CAO$, salvo el que empieza en el canal 1, que aporta solo su final; por eso el techo de la mitad. Los pesos por defecto son 33, 34 y 33 (la interfaz web y la línea de órdenes de 2012); las pruebas del capítulo 9 usan 33 para los tres.

### Motores de búsqueda (tabla 6.2)

| Motor | Objetivo | Archivo |
|---|---|---|
| 1 | ninguno: enumera soluciones | `satisfacer.mzn` |
| 2 | $\min Cost_T$ | `optimizar.mzn`, `objetivo` línea 110 |
| 3 | $\min Cost_2$ | ídem |
| 4 | $\min Cost_1$ | ídem |
| 5 | $\min Cost_3$ | ídem |

La numeración es la de la línea de órdenes de 2012. Con un motor de optimización el solver devuelve cada mejora; la última es la mejor y, si el solver agota la búsqueda, se marca como óptima (en el XML, `head solution="Optima"`). El límite de tiempo reemplaza al temporizador de `ProcedimientosMejorSolucion.oz`.

## 4. Restricciones implícitas y simetría

Dos restricciones sobre parámetros, implícitas en el modelo, que el solver evalúa al compilar (líneas 59 a 68):

- La demanda total (lo que conservan quienes no solicitan más lo que deben recibir quienes solicitan) no supera la capacidad libre $\sum_c (R - CP_c)$. Implícita de (4.2), (4.3), (4.5) y (4.6).
- Para cada solicitante, $Req_o$ más lo que ya tiene más $AP_o$ no supera $Tope$. Implícita de (4.5), (4.6) y (4.8).

Sin ellas, Gecode no prueba en 30 segundos que F2 y F3 (iteración 1) y F1 son infactibles; con ellas lo prueba al compilar. No cambian el conjunto de soluciones: la prueba `test_modelo_igual_a_enumeracion_en_instancia_con_todo` compara el número de soluciones contra una enumeración exhaustiva.

Simetría: dos solicitantes nuevos con el mismo requerimiento son intercambiables y producen soluciones con el mismo costo. El modelo no rompe esa simetría, para conservar el conjunto de soluciones que enumera el motor 1 y que la tesis describe; romperla acortaría la prueba de optimalidad en E11 y E12.

## 5. Estrategias de distribución (tabla 6.1)

$Req$ en orden de llegada; $ReqA$ son los solicitantes con asignación actual y $NReqA$ los que no la tienen; $MayorReq$ y $MenorReq$ ordenan por requerimiento. Las estrategias propias ramifican fila por fila sobre $B^O$ de los solicitantes, probando primero el valor 1.

| `es` | Tabla 6.1 | Anotación (línea 132) |
|---|---|---|
| 1, 2 | asignar primero al inicio o al final de la banda | `int_search` por operador en orden de llegada, canales 1..C o C..1, `indomain_max` |
| 3, 4 | operadores con asignación primero | $ReqA$ y luego $NReqA$ |
| 5, 6 | operadores sin asignación primero | $NReqA$ y luego $ReqA$ |
| 7, 8 | requerimientos más grandes primero | orden por $Req$ descendente |
| 9, 10 | requerimientos más pequeños primero | orden por $Req$ ascendente |
| 11 | genérica naive | `int_search(todas, input_order, indomain_min)` |
| 12 | genérica ff | `int_search(todas, first_fail, indomain_min)` |
| 13 | genérica split, que según la tesis prueba primero el 1 | `int_search(todas, input_order, indomain_reverse_split)` |

En el código Oz de 2012 las estrategias 5 y 6 llamaban al distribuidor con la misma lista que 3 y 4, así que eran idénticas a ellas; aquí siguen lo que dice la tesis. La estrategia no cambia el conjunto de soluciones ni el óptimo, solo el orden de exploración: `test_estrategias_no_cambian_el_optimo` lo comprueba para las trece.

## 6. Instancias

Están en [`solver/data/`](../solver/data/), una por archivo, con el modelo aparte, como en los MiniZinc Benchmarks.

| Archivo | Origen | Canales | Solicitudes |
|---|---|---|---|
| `entrada1.dzn` | `TGAplicacion/Entradas/entrada1.xml` del repositorio de 2012 | 10 | 2 operadores (uno presente), 3 presentes |
| `tg-e1.dzn`, `tg-e2.dzn` | tabla 9.1, E1 y E2 | 53 | 3 × 2 y 3 × 10 |
| `tg-f1.dzn`, `tg-f1-it1.dzn`, `tg-f1-it2.dzn` | tabla 9.1, F1, y las dos iteraciones de la sección 9.2.7 | 53 | 3 × 13 |
| `tg-f2-it1.dzn`, `tg-f2-it2.dzn` | F2 | 53 | 6 × 10 |
| `tg-f3-it1.dzn`, `tg-f3-it2.dzn` | F3 | 53 | 6 × 13 |
| `tg-e7.dzn` a `tg-e10.dzn` | E7 a E10 | 480 | 2, 4, 6 y 8 operadores con 8 canales |
| `tg-e11.dzn`, `tg-e12.dzn` | E11 y E12 | 480 | 10 y 20 operadores con requerimientos distintos |

E3 a E6 y E13 a E15 no se reconstruyen: la tesis describe su asignación previa en palabras (al inicio, al final, en la mitad, aleatoria; 140 canales en la banda y 11 en divisiones) sin dar los canales ni los operadores.

Para correrlas:

```bash
minizinc solver/optimizar.mzn solver/data/tg-e1.dzn
python solver/correr_instancias.py --tiempo-ms 20000
```

## 7. Resultados

La tabla completa por instancia y solver está en [resultados.md](resultados.md); la comparación con lo que reporta la tesis, en [validacion.md](validacion.md). En resumen: `entrada1` y E1 se resuelven al óptimo en menos de un segundo; F1 y la primera iteración de F2 y F3 se prueban infactibles al compilar; para las entradas de banda vacía hay una cota inferior cerrada, $33 (\sum k_i + 3n - 2)$, que los solvers alcanzan en E1, E2, E7 a E9 y E11, y Gecode también en E10 y E12 (detalle en [validacion.md](validacion.md)). Sin esa cota, los solvers no prueban optimalidad en 20 s en las de 480 canales: la simetría entre solicitantes con el mismo requerimiento (sección 4) multiplica las ramas equivalentes.

## 8. Referencias

- C. A. Delgado Saavedra. *Diseño e implementación de una aplicación prototipo para la gestión del espectro radioeléctrico usando programación por restricciones*. Trabajo de grado, Ingeniería de Sistemas, Universidad del Valle, 2012. Director: J. F. Díaz Frías. [PDF](trabajo-de-grado-2012.pdf).
- Ministerio de Tecnologías de la Información y las Comunicaciones de Colombia. Cuadro Nacional de Atribución de Bandas de Frecuencias, fuente de bandas, rangos y servicios de la base de datos (tesis, tabla 5.7).
- N. Nethercote, P. J. Stuckey, R. Becket, S. Brand, G. J. Duck y G. Tack. MiniZinc: Towards a standard CP modelling language. *Principles and Practice of Constraint Programming (CP 2007)*, LNCS 4741, 529 a 543.
- CSPLib, biblioteca de problemas de restricciones, usada aquí como guía de estructura de la ficha: https://www.csplib.org
- La bibliografía de la tesis sobre el problema de asignación de canales (*channel assignment*) y sobre programación por restricciones en Oz está en el capítulo de referencias del PDF.
