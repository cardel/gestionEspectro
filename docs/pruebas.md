# Pruebas

Las pruebas están en [`tests/`](../tests/) y corren con pytest, pytest-django y pytest-cov. La configuración está en `pyproject.toml`: usa `espectro.settings_pruebas` (SQLite en memoria, salvo que `DB_ENGINE=postgresql`), excluye las marcadas `lento` y escribe la cobertura en `coverage.xml`.

## Cómo correrlas

```bash
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
make -C genetico                      # el binario del genético
.venv/bin/python -m pytest            # todo menos lo lento
.venv/bin/python -m pytest -m lento   # entradas de 480 canales de la tesis, unos 60 s
.venv/bin/python -m pytest tests/test_trabajo_de_grado.py   # solo la regresión contra la tesis
```

Necesitan `minizinc` en el `PATH` con Gecode, Chuffed y OR-Tools CP-SAT (el paquete de MiniZinc IDE 2.11.1 los trae) y `g++` con C++17. La sesión de pruebas carga el volcado completo de `datos/dump.sql` una vez y crea los roles; las pruebas que necesitan el binario del genético lo compilan con `make` si falta.

Para correrlas contra PostgreSQL, como en la integración continua:

```bash
DB_ENGINE=postgresql DB_NAME=espectro DB_USER=espectro DB_PASSWORD=... DB_HOST=localhost .venv/bin/python -m pytest
```

## Qué cubre cada grupo

| Archivo | Grupo | Qué comprueba |
|---|---|---|
| `test_solver.py` | unitarias del modelo | el óptimo de `entrada1` según el documento (369); que el modelo encuentra exactamente las soluciones que da una enumeración exhaustiva escrita aparte (`tests/referencia.py`), en `entrada1` y en una instancia que activa todas las restricciones; que las restricciones fijas se cumplen en cada solución; que quitar la separación amplía el conjunto; que las trece estrategias dan el mismo óptimo; que cada motor minimiza su componente; infactibilidad; los tres solvers coinciden |
| `test_trabajo_de_grado.py` | regresión contra la tesis | las entradas del capítulo 9 que se pueden reconstruir del documento, con la cifra que reporta la tesis (ver [validacion.md](validacion.md)) |
| `test_xml_dzn.py` | formatos | lectura y escritura de los XML de entrada y salida de la sección 5, incluidos los de 2012; rechazo de entidades externas; el `.dzn` lleva todos los parámetros |
| `test_genetico.py` | genético | el conversor reproduce byte a byte el formato de 2012; los costos que escribe el binario coinciden con los del modelo para la misma asignación; argumentos en lista y sin intérprete de órdenes; errores de entrada y de parámetros; banderas de 2012 |
| `test_datos.py` | datos | filas por tabla tras `cargar_datos`; datos de referencia; cada asignación cuelga de un solo lugar; carga idempotente y secuencias reiniciadas; lector del volcado |
| `test_construccion.py` | integración con la base | armado de la instancia desde la base para cada nivel geográfico (herencia de asignaciones superiores, subdivisiones, máximo en subdivisiones); actualización de la base desde una solución y vuelta a construir |
| `test_vistas.py` | integración de la aplicación | cada pantalla con y sin sesión; generador de entradas; subir, descargar y borrar entradas; ejecución de los dos aplicativos con iteraciones; comparar salidas; acceso a datos de otro usuario; solo el administrador del espectro actualiza la base |
| `test_ejemplos.py` | soluciones de ejemplo | `cargar_ejemplos` es idempotente y `--rehacer` recalcula solo los ejemplos; la construcción de la cota es factible y cuesta la cota en E9, E10 y E12; distintivos de error de copia en E9 y E10; la vista muestra la comparación con la tesis; la paleta de operadores no repite los colores de estado |
| `test_admin.py` | administración | listados y detalles; no se borran operadores, servicios ni rangos; crear un rango crea sus canales |

Lentas (`-m lento`): E7, E11 y E12 de la tesis con CP-SAT y 20 segundos cada una. Quedan fuera de la integración continua por tiempo.

## Fuera de pytest

| Qué | Cómo | Dónde corre |
|---|---|---|
| Humo del genético | `make -C genetico humo` corre el binario sobre `genetico/ejemplos/input.in` | local y `pruebas.yml` |
| Humo de Docker | `docker compose up -d --build --wait`, respuesta 200 en `/` y `/admin/login/`, y el modelo dentro del contenedor debe dar `costT=369` en `entrada1` | job `docker` de `pruebas.yml` |
| Instancias | `python solver/correr_instancias.py` corre cada instancia de `solver/data/` con los tres solvers y escribe [resultados.md](resultados.md) | a mano |
| Demostraciones en Lean | `lake build` y `scripts/auditar.sh` en `verificacion/lean/cota-banda-vacia/`: sin `sorry` fuera de `Challenge.lean` y solo los axiomas `propext`, `Classical.choice` y `Quot.sound` | job `lean` de `pruebas.yml` |
| Análisis estático | SonarQube Community con cobertura, puerta de calidad y hallazgos en el resumen del job | `sonarqube.yml` |

## Reglas

- Una aserción contra la tesis no se ajusta para que pase. Si el modelo da una cifra distinta de la reportada, se investiga y la diferencia se registra en [validacion.md](validacion.md).
- Las cotas de las entradas que la tesis no resolvió al óptimo se escriben como "no peor que lo reportado": el modelo puede mejorar, pero empeorar indica un error.
- El genético es estocástico: sus pruebas comparan contra el modelo, no contra las tablas.
