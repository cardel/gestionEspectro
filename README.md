# Gestión del espectro radioeléctrico

Aplicación web para asignar canales de un rango de frecuencia a operadores con programación por restricciones, a partir del trabajo de grado *Diseño e implementación de una aplicación prototipo para la gestión del espectro radioeléctrico usando programación por restricciones* (Universidad del Valle, 2012; [PDF](docs/trabajo-de-grado-2012.pdf)). Esta versión reescribe el prototipo de 2012 (Drupal, PHP, Mozart Oz y C++) en Django, MiniZinc y C++17, conservando el modelo, los formatos XML y las pantallas que define el documento.

**Para probar el modelo sin instalar nada:** <https://cardel.github.io/gestionEspectro/>. La página resuelve las entradas de la tesis o una propia con MiniZinc en el navegador, y compara el costo con la cota inferior demostrada en Lean 4.

[![Asignación de la entrada E2 en la página](docs/pagina.png)](https://cardel.github.io/gestionEspectro/)

## Qué hace

- **Datos**: bandas, rangos, canales, servicios, operadores y la asignación actual por zona geográfica (nacional, división territorial, departamento, municipio), cargados del volcado de 2012. El administrador del espectro los edita desde la administración.
- **Instancias**: el generador arma una entrada desde la base para un rango, una zona y unos requerimientos; también se sube un XML de entrada con el formato de la sección 5.1 de la tesis.
- **Ejecución**: el aplicativo por restricciones (modelo MiniZinc, cinco motores, trece estrategias y hasta seis iteraciones con restricciones relajadas) y el algoritmo genético.
- **Soluciones**: tabla de soluciones con sus costos, franja de canales coloreada por operador, comparación entre iteraciones, descarga del XML de salida y, para el administrador, actualización de la base con la solución elegida.

## Arquitectura

```
app/                Django 5.2: proyecto espectro y aplicación gestion
  gestion/servicios instancia, costos, construcción desde la base, MiniZinc, genético, XML
solver/             modelo MiniZinc: asignacion.mzn, satisfacer.mzn, optimizar.mzn
  data/             instancias .dzn (entrada1 y las de la tesis)
  correr_instancias.py   corre todas las instancias y escribe docs/resultados.md
genetico/           algoritmo genético en C++17 con Makefile
datos/              volcado de PostgreSQL de 2012 y diagramas de la base
web/                página que resuelve el modelo en el navegador
scripts/            armar-pagina.sh, desplegar-demo.sh
tests/              pytest
docker/, Dockerfile, docker-compose.yml
legacy/             el prototipo de 2012 (PHP, Oz, C++), sin credenciales
docs/               documentación
```

La aplicación llama a MiniZinc con la biblioteca `minizinc` de Python y al genético con `subprocess` y argumentos en lista, nunca a través de un intérprete de órdenes. Las consultas pasan por el ORM. La configuración llega por variables de entorno (ver `.env.example`).

## Arranque con Docker

```bash
cp .env.example .env        # cambiar claves
docker compose up -d --build
```

El contenedor `web` espera a PostgreSQL, aplica migraciones, crea los roles, carga `datos/dump.sql` si la base está vacía, y sirve en `http://localhost:8000` (puerto en `WEB_PORT`). Si `.env` trae `DJANGO_SUPERUSER_USERNAME` y `DJANGO_SUPERUSER_PASSWORD`, crea ese superusuario. Para bajarlo y borrar los datos: `docker compose down -v`.

Al primer arranque, en segundo plano, `cargar_ejemplos` resuelve las instancias de `solver/data` (entrada1 y las de la tabla 9.1) con OR-Tools CP-SAT, 20 s por instancia, y corre el genético sobre entrada1. Quedan como ejemplos visibles para todos en la página principal y en Salidas, con la tabla del capítulo 9 que reproducen y el costo de la tesis frente al obtenido. `CARGAR_EJEMPLOS=0` en `.env` lo desactiva; `python manage.py cargar_ejemplos --rehacer` los vuelve a calcular.

La imagen parte de `minizinc/minizinc:2.10.0-noble`, que trae Gecode, Chuffed y OR-Tools CP-SAT.

## Desarrollo local

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
make -C genetico
cd app
DJANGO_DEBUG=1 DB_ENGINE=sqlite ../.venv/bin/python manage.py migrate
DJANGO_DEBUG=1 DB_ENGINE=sqlite ../.venv/bin/python manage.py crear_roles
DJANGO_DEBUG=1 DB_ENGINE=sqlite ../.venv/bin/python manage.py cargar_datos
DJANGO_DEBUG=1 DB_ENGINE=sqlite ../.venv/bin/python manage.py runserver
```

Requiere MiniZinc 2.10 o posterior en el `PATH`.

## Pruebas

```bash
.venv/bin/python -m pytest            # cobertura en coverage.xml
.venv/bin/python -m pytest -m lento   # entradas de 480 canales de la tesis
python solver/correr_instancias.py    # tabla de resultados por instancia y solver
(cd verificacion/lean/cota-banda-vacia && lake build && bash scripts/auditar.sh)  # demostraciones en Lean
```

Qué cubre cada grupo: [docs/pruebas.md](docs/pruebas.md). La integración continua (`.github/workflows/pruebas.yml`) instala MiniZinc, compila el genético, corre pytest contra PostgreSQL y levanta `docker compose` con una prueba de humo; `sonarqube.yml` analiza el código con SonarQube Community y publica la puerta de calidad y los hallazgos en el resumen del job. El job `lean` compila las demostraciones de `verificacion/lean/` y falla si alguna usa `sorry` o un axioma fuera de los tres estándar.

## El modelo en palabras

Cada canal del rango y cada operador tienen una variable que vale 1 si el canal queda asignado al operador. Los operadores que no piden canales conservan lo que tienen; los que piden reciben exactamente su requerimiento y, si así se indica, conservan su asignación. Ningún canal tiene más de $R$ operadores, ningún solicitante recibe un canal reservado o inutilizable, canales de operadores distintos quedan separados por al menos $Sep$ canales y nadie supera el tope legal. Entre las asignaciones válidas se minimiza una suma ponderada de tres costos: número de bloques de los solicitantes, lo que le falta al mayor bloque libre para cubrir la banda y canales que se pierden por la separación. Las iteraciones permiten relajar separación, tope, conservación de lo asignado o el máximo de operadores por canal cuando la entrada no tiene solución.

Detalle: [docs/modelo-restricciones.md](docs/modelo-restricciones.md) (modelo y estrategias), [docs/modelo-genetico.md](docs/modelo-genetico.md), [docs/modelo-datos.md](docs/modelo-datos.md).

## Validación contra la tesis

Las entradas del capítulo 9 que el documento describe por completo son pruebas de regresión. E1 da 429, igual que la tabla 9.2, y ahora se prueba óptima; F1 iteración 1 da 1386 y F2 y F3 iteración 2 dan 1155 y 1452, como las tablas 9.29 a 9.31; F1 y la primera iteración de F2 y F3 son infactibles, como en la tesis. En E2, E7, E8, E9 y E12 el modelo encuentra costos menores que los reportados, que una cota inferior cerrada certifica como óptimos. Las tablas 9.14 y 9.15 (E9 y E10) repiten la de E11, y el valor de E10 queda por debajo de esa cota. Todo en [docs/validacion.md](docs/validacion.md); los números por solver en [docs/resultados.md](docs/resultados.md).

## Donde el documento y el código de 2012 no coincidían

La tesis define el modelo; donde el código de 2012 hacía otra cosa, esta versión sigue el documento:

- Restricción (4.4): el código dejaba asignar un canal reservado o inutilizable a un solicitante; el documento lo prohíbe.
- Costo (4.9): el código contaba los bloques de todos los operadores; el documento, solo los de quienes solicitan. En `entrada1` el óptimo pasa de 402 a 369.
- Estrategias 5 y 6: en el código eran iguales a 3 y 4; ahora ordenan primero a quienes no tienen asignación.
- Estrategia 13: prueba primero el valor 1, como dice la tabla 6.1.
- Genético: aptitud $10000 \cdot T \cdot C \cdot NRe + Cost_T$ (7.1) y selección por ruleta después del corte, en lugar de la aptitud y la selección del código.

Además se corrigieron errores del código que el documento no menciona: el genético indexaba el cromosoma con `(i+1)*j`, no contaba el último tramo libre, desplazaba los genes del segundo hijo del cruce y rotulaba al revés dos costos en la salida; la web pasaba cruzados dos pesos al genético; el PHP intercambiaba separación y número de canales al crear un rango, concatenaba SQL con datos del formulario, borraba archivos con rutas armadas desde la petición y guardaba la clave de la base en el repositorio. La lista completa está en [docs/modelo-genetico.md](docs/modelo-genetico.md) y [docs/validacion.md](docs/validacion.md).

## Página

`scripts/armar-pagina.sh` reúne en `build/pagina` la carpeta `web/`, el modelo de `solver/` sin cambios y MiniZinc para navegador, que baja de npm en una versión fija y comprueba con su suma SHA-512. `.github/workflows/pages.yml` la publica cuando pasan las pruebas en `main`. Para verla en local:

```bash
scripts/armar-pagina.sh && python3 -m http.server -d build/pagina
```

Usa Gecode con un límite de 5 a 60 s. Ofrece entradas de hasta 480 canales y 10 operadores; E12 (20 operadores) no está porque tarda 24 s en dar la primera asignación. `tests/test_pagina.py` comprueba que la lectura de los `.dzn`, los costos y la cota den lo mismo que en la aplicación, y necesita Node.

## Demostración en Cloud Run

`docker build --target demo .` arma una imagen con SQLite, los datos de 2012 y los ejemplos ya resueltos. Cada visitante entra con un usuario propio, sin contraseña ni permisos, y lo que guarda se pierde cuando la instancia se apaga. La imagen fija estos límites, que se cambian por variables de entorno:

| Variable | Demostración | Aplicación normal |
|---|---|---|
| `MAX_TIEMPO_MS`, tiempo por corrida | 10.000 | 600.000 |
| `MAX_ITERACIONES` por petición | 2 | 6 |
| `MAX_EJECUCIONES` del genético | 1 | 20 |
| `MAX_CELDAS`, operadores por canales de una entrada nueva | 5.000 | sin límite |
| `MAX_PETICIONES_MIN`, peticiones por dirección y minuto | 300 | sin límite |
| `MAX_ENVIOS_MIN`, formularios por dirección y minuto | 20 | sin límite |
| `MAX_CALCULOS`, cálculos a la vez en todo el servidor | 2 | sin límite |

`scripts/desplegar-demo.sh <proyecto>` la publica con una instancia como máximo, ninguna en reposo, 1 CPU, 1 GB y 60 s por petición. El máximo de instancias limita la velocidad del gasto. El total lo limita un presupuesto con tope de gasto (*spend cap*) para Cloud Run, que se crea en la consola antes del primer despliegue.

## Documentación

| Documento | Contenido |
|---|---|
| [docs/ACTUALIZACION.md](docs/ACTUALIZACION.md) | qué cambió de la versión de 2012 a esta |
| [docs/tesis.md](docs/tesis.md) | resumen del trabajo de grado |
| [docs/modelo-restricciones.md](docs/modelo-restricciones.md) | ficha del problema: especificación, notación, modelo, estrategias, instancias, referencias |
| [docs/modelo-genetico.md](docs/modelo-genetico.md) | algoritmo genético y cambios respecto de 2012 |
| [docs/modelo-datos.md](docs/modelo-datos.md) | entidades de la tesis y modelos de Django |
| [docs/validacion.md](docs/validacion.md) | comparación con los resultados de la tesis |
| [docs/resultados.md](docs/resultados.md) | tabla por instancia y solver |
| [docs/pruebas.md](docs/pruebas.md) | grupos de pruebas y cómo correrlas |
| [verificacion/lean/cota-banda-vacia/Statement.lean](verificacion/lean/cota-banda-vacia/Statement.lean) | enunciados de la cota inferior demostrada en Lean 4 |
| [docs/calidad.md](docs/calidad.md) | análisis de SonarQube y cómo reproducirlo |
| [docs/trabajo-de-grado-2012.pdf](docs/trabajo-de-grado-2012.pdf) | el documento original |

## Plan

- Ejecutar los aplicativos en una cola de tareas en vez de dentro de la petición web, para corridas de más de unos segundos.
- Romper la simetría entre solicitantes con el mismo requerimiento, que hoy impide probar optimalidad en las entradas de 480 canales.
- Reconstruir E3 a E6 y E13 a E15 si aparecen los XML de entrada originales.
- Datos reales de asignación: los de la base son de prueba (tabla 5.7 de la tesis).
- Las claves que el repositorio de 2012 tenía en `php/conexionBD.php` siguen en la historia de git y deben cambiarse en cualquier servidor donde se hayan usado.
