# Actualización 2026: de Oz y Drupal a Django y MiniZinc

La aplicación de 2012 nació como trabajo de grado en la Universidad del Valle
([`trabajo-de-grado-2012.pdf`](trabajo-de-grado-2012.pdf)). Su motor estaba en
Oz/Mozart 1.4 y su interfaz en PHP con el tema de Drupal 6; ninguno de los dos
se mantiene hoy. Esta actualización conserva el problema y el modelo de la
tesis y cambia todo lo que los rodea. El código original queda en la rama
`version-2012` y, como referencia, en `legacy/`.

## Qué cambió

| Pieza | 2012 | 2026 |
|---|---|---|
| Interfaz | PHP suelto con tema de Drupal 6 | Django, plantillas responsivas, admin para los datos |
| Base de datos | PostgreSQL con SQL concatenado | PostgreSQL 16 con el ORM de Django; las 4 tablas geográficas ganan clave primaria |
| Motor de restricciones | Oz/Mozart 1.4 (`Restricciones.oz`, `Distribuidores.oz`) | MiniZinc (`solver/asignacion.mzn`), con Gecode, Chuffed y OR-Tools CP-SAT |
| Algoritmo genético | C++ con errores de indexado y de cruce | El mismo C++ corregido, con Makefile y envoltura en Python |
| Despliegue | Manual | `docker compose up` con servicios `db` y `web` |
| Pruebas | Ninguna | 196 pruebas con pytest, cobertura del 96 % |
| Integración continua | Ninguna | GitHub Actions: pruebas, humo de Docker, SonarQube y Lean |

## Ejemplos incluidos

La aplicación trae como ejemplos las 16 corridas de `solver/data` (entrada1 y las
de la tabla 9.1) más una del genético sobre entrada1. Las calcula, con CP-SAT, el comando
`cargar_ejemplos` al primer arranque, sin usuario dueño, así que las ve cualquiera
que inicie sesión. Cada una guarda la tabla de la tesis que reproduce y su costo
para compararlo con el obtenido. Se desactivan con `CARGAR_EJEMPLOS=0`.

## El modelo sigue a la tesis

Donde el código de 2012 se apartaba del documento, manda el documento. Las
diferencias están en el README, sección *Donde el documento y el código de 2012
no coincidían*. Las dos que cambian resultados:

- Restricción (4.4): el documento exige suma igual a cero en canales reservados
  e inutilizables; el código aceptaba uno.
- Costo 1, ecuación (4.9): el documento suma sobre los operadores nuevos; el
  código sumaba sobre todos. Por esto el óptimo de `entrada1` pasa de 402 a 369.

El detalle del modelo, con la correspondencia entre cada ecuación y su línea en
el `.mzn`, está en [`modelo-restricciones.md`](modelo-restricciones.md).

## Validación contra la tesis

Las instancias del capítulo 9 quedaron como archivos `.dzn` en `solver/data/` y
como pruebas de regresión. Lo que se encontró:

- E1 da 429, como la tabla 9.2, y ahora está probado óptimo.
- F1, F2 y F3 coinciden con las tablas 9.29 a 9.31.
- E2, E7, E8, E9 y E12 dan costos menores que los reportados (E2: 1221 frente
  a 1650), con asignaciones que cumplen todas las restricciones del modelo.
- Para banda vacía con al menos $\sum_i k_i + n$ canales hay una cota inferior
  de costo, $33(\sum_i k_i + 3n - 2)$, y una construcción que la alcanza. Con ella
  E2 y E7 a E12 quedan certificados como óptimos. La cota está demostrada en
  Lean 4 (`verificacion/lean/`), y la demostración mostró que sin la condición
  sobre el número de canales la cota es falsa.
- Las tablas 9.14 (E9) y 9.15 (E10) repiten fila por fila la 9.16 (E11). El
  2508 que la tesis da para E10 está por debajo de su cota, 2838, y no puede
  ser su costo; 2508 es el de E11. La prueba de E10 queda como fallo esperado
  con esa razón.

El detalle, instancia por instancia, está en [`validacion.md`](validacion.md),
y la tabla de corridas con los tres solvers en [`resultados.md`](resultados.md).

## Errores corregidos del código original

En el genético: la indexación del costo, el último tramo libre sin contar, el
segundo hijo del cruce con genes desplazados, un desbordamiento de buffer en la
lectura y los pesos que la web pasaba cruzados. En la web: inyección de SQL,
borrado y copia de archivos con rutas tomadas de la petición, separación y
número de canales intercambiados al insertar rangos, y soluciones guardadas sin
transacción. La lista completa está en el README.

## Calidad

SonarQube (edición Community) reporta 0 bugs, 0 vulnerabilidades, 0 code
smells, 0 hotspots y 0 % de duplicación, con 95,4 % de cobertura. La edición
Community no analiza C++, así que el genético queda fuera de ese análisis.
Detalle y cómo reproducirlo en [`calidad.md`](calidad.md).

## Cómo correrlo

```bash
cp .env.example .env
docker compose up -d --build
```

La aplicación queda en el puerto que fije `WEB_PORT`. La imagen publicada es
`cardel87/gestion-espectro` en Docker Hub. Pruebas, instancias lentas y el
script de resultados están en [`pruebas.md`](pruebas.md).

## Pendiente

- Mover las corridas largas del solver a una cola de tareas; hoy corren dentro
  de la petición, con un límite de 300 s.
- Romper la simetría entre solicitantes iguales para acortar las pruebas de
  optimalidad en bandas grandes.
- Reconstruir E3 a E6 y E13 a E15, que la tesis no publica con su asignación
  previa.
- Rotar la contraseña de base de datos que quedó en la historia de git del
  archivo `php/conexionBD.php`.
