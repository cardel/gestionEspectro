# Resultados de las instancias

Tabla generada por `solver/correr_instancias.py` con el modelo `solver/optimizar.mzn` (motor de mejor costo).
Fecha: 2026-12-16. MiniZinc to FlatZinc converter, version 2.11.1, build 49448929352. Límite de tiempo por corrida: 20000 ms.
Estado: óptimo si el solver agotó la búsqueda, factible si halló soluciones sin probar optimalidad,
infactible si probó que no hay solución. Los tiempos incluyen la compilación del modelo.

| Instancia | Descripción | Solver | Estado | CostT | Cost1 | Cost2 | Cost3 | Tiempo (s) |
|---|---|---|---|---|---|---|---|---|
| entrada1 | Instancia TGAplicacion/Entradas/entrada1.xml del repositorio de 2012 (10 canales, departamento 13), pesos 33, 34 y 33. | gecode | óptimo | 369 | 2 | 6 | 3 | 0.09 |
| entrada1 | Instancia TGAplicacion/Entradas/entrada1.xml del repositorio de 2012 (10 canales, departamento 13), pesos 33, 34 y 33. | chuffed | óptimo | 369 | 2 | 6 | 3 | 0.08 |
| entrada1 | Instancia TGAplicacion/Entradas/entrada1.xml del repositorio de 2012 (10 canales, departamento 13), pesos 33, 34 y 33. | cp-sat | óptimo | 369 | 2 | 6 | 3 | 0.09 |
| tg-e1 | Tabla 9.1 E1: 53 canales, 3 operadores con 2 canales | gecode | óptimo | 429 | 3 | 7 | 3 | 0.2 |
| tg-e1 | Tabla 9.1 E1: 53 canales, 3 operadores con 2 canales | chuffed | óptimo | 429 | 3 | 7 | 3 | 6.93 |
| tg-e1 | Tabla 9.1 E1: 53 canales, 3 operadores con 2 canales | cp-sat | óptimo | 429 | 3 | 7 | 3 | 0.32 |
| tg-e10 | Tabla 9.1 E10: 480 canales, 8 operadores con 8 canales | gecode | factible | 2838 | 8 | 70 | 8 | 20.25 |
| tg-e10 | Tabla 9.1 E10: 480 canales, 8 operadores con 8 canales | chuffed | factible | 2871 | 8 | 71 | 8 | 20.44 |
| tg-e10 | Tabla 9.1 E10: 480 canales, 8 operadores con 8 canales | cp-sat | factible | 2871 | 8 | 71 | 8 | 20.16 |
| tg-e11 | Tabla 9.1 E11: 480 canales, 10 operadores | gecode | factible | 2508 | 10 | 56 | 10 | 20.33 |
| tg-e11 | Tabla 9.1 E11: 480 canales, 10 operadores | chuffed | factible | 2508 | 10 | 56 | 10 | 20.55 |
| tg-e11 | Tabla 9.1 E11: 480 canales, 10 operadores | cp-sat | factible | 2508 | 10 | 56 | 10 | 20.15 |
| tg-e12 | Tabla 9.1 E12: 480 canales, 20 operadores | gecode | factible | 5676 | 20 | 132 | 20 | 20.9 |
| tg-e12 | Tabla 9.1 E12: 480 canales, 20 operadores | chuffed | factible | 5709 | 20 | 133 | 20 | 21.24 |
| tg-e12 | Tabla 9.1 E12: 480 canales, 20 operadores | cp-sat | factible | 5709 | 20 | 133 | 20 | 20.35 |
| tg-e2 | Tabla 9.1 E2: 53 canales, 3 operadores con 10 canales | gecode | factible | 1221 | 3 | 31 | 3 | 20.02 |
| tg-e2 | Tabla 9.1 E2: 53 canales, 3 operadores con 10 canales | chuffed | factible | 1254 | 3 | 32 | 3 | 20.03 |
| tg-e2 | Tabla 9.1 E2: 53 canales, 3 operadores con 10 canales | cp-sat | factible | 1221 | 3 | 31 | 3 | 20.09 |
| tg-e7 | Tabla 9.1 E7: 480 canales, 2 operadores con 8 canales | gecode | factible | 660 | 2 | 16 | 2 | 20.06 |
| tg-e7 | Tabla 9.1 E7: 480 canales, 2 operadores con 8 canales | chuffed | factible | 693 | 2 | 17 | 2 | 20.21 |
| tg-e7 | Tabla 9.1 E7: 480 canales, 2 operadores con 8 canales | cp-sat | factible | 660 | 2 | 16 | 2 | 20.11 |
| tg-e8 | Tabla 9.1 E8: 480 canales, 4 operadores con 8 canales | gecode | factible | 1386 | 4 | 34 | 4 | 20.11 |
| tg-e8 | Tabla 9.1 E8: 480 canales, 4 operadores con 8 canales | chuffed | factible | 1419 | 4 | 35 | 4 | 20.27 |
| tg-e8 | Tabla 9.1 E8: 480 canales, 4 operadores con 8 canales | cp-sat | factible | 1386 | 4 | 34 | 4 | 20.08 |
| tg-e9 | Tabla 9.1 E9: 480 canales, 6 operadores con 8 canales | gecode | factible | 2112 | 6 | 52 | 6 | 20.17 |
| tg-e9 | Tabla 9.1 E9: 480 canales, 6 operadores con 8 canales | chuffed | factible | 2145 | 6 | 53 | 6 | 20.35 |
| tg-e9 | Tabla 9.1 E9: 480 canales, 6 operadores con 8 canales | cp-sat | factible | 2112 | 6 | 52 | 6 | 20.1 |
| tg-f1-it1 | F1, iteración 1 de la sección 9.2.7: sin separación ni tope | gecode | factible | 1386 | 3 | 39 | 0 | 20.02 |
| tg-f1-it1 | F1, iteración 1 de la sección 9.2.7: sin separación ni tope | chuffed | factible | 1386 | 3 | 39 | 0 | 20.02 |
| tg-f1-it1 | F1, iteración 1 de la sección 9.2.7: sin separación ni tope | cp-sat | factible | 1386 | 3 | 39 | 0 | 20.11 |
| tg-f1-it2 | F1, iteración 2 de la sección 9.2.7: sin tope, R = 2 | gecode | factible | 759 | 3 | 20 | 0 | 20.02 |
| tg-f1-it2 | F1, iteración 2 de la sección 9.2.7: sin tope, R = 2 | chuffed | factible | 924 | 2 | 26 | 0 | 20.02 |
| tg-f1-it2 | F1, iteración 2 de la sección 9.2.7: sin tope, R = 2 | cp-sat | factible | 759 | 3 | 20 | 0 | 20.02 |
| tg-f1 | Tabla 9.1 F1: 3 operadores con 13 canales, no cumple tope | gecode | infactible |  |  |  |  | 0.07 |
| tg-f1 | Tabla 9.1 F1: 3 operadores con 13 canales, no cumple tope | chuffed | infactible |  |  |  |  | 0.07 |
| tg-f1 | Tabla 9.1 F1: 3 operadores con 13 canales, no cumple tope | cp-sat | infactible |  |  |  |  | 0.06 |
| tg-f2-it1 | F2, iteración 1: sin separación ni tope | gecode | infactible |  |  |  |  | 0.07 |
| tg-f2-it1 | F2, iteración 1: sin separación ni tope | chuffed | infactible |  |  |  |  | 0.07 |
| tg-f2-it1 | F2, iteración 1: sin separación ni tope | cp-sat | infactible |  |  |  |  | 0.07 |
| tg-f2-it2 | F2, iteración 2: sin tope, R = 2 | gecode | factible | 1155 | 5 | 30 | 0 | 20.02 |
| tg-f2-it2 | F2, iteración 2: sin tope, R = 2 | chuffed | factible | 1155 | 5 | 30 | 0 | 20.03 |
| tg-f2-it2 | F2, iteración 2: sin tope, R = 2 | cp-sat | factible | 1155 | 5 | 30 | 0 | 20.09 |
| tg-f3-it1 | F3, iteración 1: sin separación ni tope | gecode | infactible |  |  |  |  | 0.07 |
| tg-f3-it1 | F3, iteración 1: sin separación ni tope | chuffed | infactible |  |  |  |  | 0.07 |
| tg-f3-it1 | F3, iteración 1: sin separación ni tope | cp-sat | infactible |  |  |  |  | 0.07 |
| tg-f3-it2 | F3, iteración 2: sin tope, R = 2 | gecode | factible | 1452 | 5 | 39 | 0 | 20.02 |
| tg-f3-it2 | F3, iteración 2: sin tope, R = 2 | chuffed | factible | 1452 | 5 | 39 | 0 | 20.03 |
| tg-f3-it2 | F3, iteración 2: sin tope, R = 2 | cp-sat | factible | 1452 | 5 | 39 | 0 | 20.11 |
