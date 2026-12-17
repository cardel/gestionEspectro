# El trabajo de grado de 2012

Carlos Andrés Delgado Saavedra. *Diseño e implementación de una aplicación prototipo para la gestión del espectro radioeléctrico usando programación por restricciones*. Trabajo de grado de Ingeniería de Sistemas, Escuela de Ingeniería de Sistemas y Computación, Universidad del Valle, Cali, 2012. Director: Juan Francisco Díaz Frías, Ph.D. Documento completo: [trabajo-de-grado-2012.pdf](trabajo-de-grado-2012.pdf).

## Problema

El espectro radioeléctrico se reparte en bandas, las bandas en rangos y los rangos en canales. El Estado asigna canales a los operadores por zona geográfica (nación, división territorial, departamento, municipio), sujeto al cuadro nacional de atribución de frecuencias, a la separación entre canales de operadores distintos que evita interferencia y a topes legales por operador. Cuando un operador nuevo o uno existente pide canales, hay que encontrar una asignación que respete lo vigente y además use bien la banda: pocos bloques, un bloque libre grande para solicitudes futuras y pocos canales perdidos por la separación.

## Preguntas y objetivos

La tesis se pregunta si la programación por restricciones sirve para la gestión del espectro, si existe un modelo de satisfacción de restricciones para el problema, qué impacto tienen sus restricciones y si la propuesta mejora la gestión.

Objetivo general: diseñar y construir una aplicación prototipo para la asignación del espectro radioeléctrico en Colombia usando técnicas de programación por restricciones.

Objetivos específicos:

1. Modelar la asignación del espectro como un problema de satisfacción de restricciones.
2. Diseñar e implementar una aplicación web siguiendo la metodología del grupo AVISPA.
3. Permitir al usuario fijar niveles de fortaleza y debilidad de las restricciones.
4. Mostrar los costos de las soluciones desde varias perspectivas.
5. Evaluar el modelo y el contexto real en que su desempeño es adecuado.

## Enfoque

- **Modelo** (capítulo 4): variables binarias canal por operador, ocho restricciones lineales y tres costos que se combinan con pesos. Detalle en [modelo-restricciones.md](modelo-restricciones.md).
- **Formatos** (capítulo 5): entradas XML con forma de XCSP 2.1 y salidas XML con cabecera de ejecución, costos y asignación por operador.
- **Aplicativo por restricciones** (capítulo 6): Mozart Oz 1.4, trece estrategias de distribución, cinco motores de búsqueda y hasta seis iteraciones con restricciones relajadas.
- **Aplicativo genético** (capítulo 7): C++, penalización de restricciones en la aptitud. Detalle en [modelo-genetico.md](modelo-genetico.md).
- **Aplicación web** (capítulo 8): Drupal 6, PHP y PostgreSQL; consultas, edición de la base, generador de entradas, ejecución de los dos aplicativos y actualización de la base desde una solución. Modelo de datos en [modelo-datos.md](modelo-datos.md).

## Resultados

El capítulo 9 define 18 entradas (tabla 9.1): E1 a E6 sobre el rango de 22 MHz con 53 canales, E7 a E12 sobre el de 254 a 260 MHz con 480 canales, E13 a E15 sobre la banda de 800 MHz con 813 canales, y F1 a F3, entradas que no cumplen tope o capacidad. Con pesos de 33 y el motor de mejor costo, el aplicativo halla soluciones válidas en segundos para las entradas consistentes; en E13, con 813 canales, las estrategias genéricas SG1, SG2 y SG3 fallan por memoria virtual excedida (sección 9.2.5). Las iteraciones con restricciones relajadas recuperan soluciones para F1 a F3. El genético nunca llega a soluciones marcadas como óptimas y converge despacio. La comparación con este repositorio está en [validacion.md](validacion.md).

## Conclusiones

Resumidas de la sección 10.1: el modelo lineal recoge las restricciones más importantes de la asignación en Colombia y se pudo resolver con dos métodos; la programación por restricciones es el método más apropiado para instancias que cumplen las restricciones, porque halla rápido una solución válida con costo cercano al óptimo, mientras el genético converge lentamente; las estrategias propias aceleran la búsqueda frente a las genéricas pero gastan más recursos; los motores de búsqueda multiplican propagadores y variables y en entradas grandes la optimalidad es el punto débil; la restricción de asignación es la que más pesa en el rendimiento.

Trabajo futuro (sección 10.2): llevar el modelo a detalle de municipio, ubicación y propagación de transmisores y límites de radiación de la norma ITU K.52; usar bibliotecas sin máquina virtual como Gecode en C++; trabajar con datos reales, que no son públicos; y distribuir el cómputo. La reescritura en MiniZinc sigue esa recomendación: el modelo corre sobre Gecode, Chuffed y OR-Tools CP-SAT sin cambios.
