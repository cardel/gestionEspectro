# Modelo de datos

La sección 5.4.2 del [trabajo de grado](trabajo-de-grado-2012.pdf) fija las reglas del diseño de la base, y el anexo de la página 73 trae el diagrama entidad relación (también en `datos/09-ModeloEntRel.PDF` y `datos/Umbrello/TGDB.png`):

- Los rangos de frecuencia son elementos de las bandas. Cada rango tiene autorizados uno o más servicios.
- Los canales son elementos de los rangos.
- Una asignación es una entidad especializada por tipo: nacional, territorial, departamental y municipal.
- La asignación vigente en una entidad territorial incluye la de las entidades que la contienen, hasta la nacional.
- Los operadores prestan uno o más servicios.

## Correspondencia con Django

Los modelos están en [`app/gestion/models.py`](../app/gestion/models.py). Cada modelo conserva el nombre de tabla y de columna del volcado de PostgreSQL de 2012 (`datos/dump.sql`), así que el volcado se carga sin transformar el esquema.

| Entidad | Tabla de 2012 | Modelo | Relaciones |
|---|---|---|---|
| División territorial | `territorial_divisions` | `DivisionTerritorial` | 1 a N departamentos |
| Departamento | `departaments` | `Departamento` | FK a división; 1 a N municipios |
| Municipio | `cities` | `Municipio` | FK a departamento |
| Banda de frecuencia | `frequency_bands` | `BandaFrecuencia` | 1 a N rangos |
| Rango de frecuencia | `frequency_ranks` | `RangoFrecuencia` | FK a banda; N a N servicios; 1 a N canales; guarda número de canales, separación y tope |
| Canal | `channels` | `Canal` | FK a rango; único por (rango, número); reservado e inutilizable |
| Servicio | `services` | `Servicio` | |
| Servicio por rango | `services_by_frequency_ranks` | `ServicioPorRango` | tabla puente rango y servicio |
| Operador | `operators` | `Operador` | N a N servicios |
| Servicio por operador | `services_by_operator` | `ServicioPorOperador` | tabla puente, única por par |
| Asignación | `channels_assignations` | `Asignacion` | par (operador, canal) |
| Asignación nacional | `channel_assignations_national` | `AsignacionNacional` | uno a uno con la asignación |
| Asignación territorial | `channel_assignations_per_territorialdivision` | `AsignacionTerritorial` | uno a uno; FK a división |
| Asignación departamental | `channel_assignations_per_departament` | `AsignacionDepartamental` | uno a uno; FK a departamento |
| Asignación municipal | `channel_assignations_per_city` | `AsignacionMunicipal` | uno a uno; FK a municipio |

La especialización de la tesis queda como cuatro tablas con relación uno a uno hacia `Asignacion`: cada asignación cuelga de un solo lugar, cosa que la base de 2012 no garantizaba y que la prueba `test_cada_asignacion_tiene_un_solo_lugar` comprueba sobre los datos cargados.

## Cambios respecto del volcado

- Claves primarias en las cuatro tablas de especialización, que no la tenían, y claves foráneas reales en `channels_assignations` y en las especializaciones.
- Identificadores autoincrementales; el comando `cargar_datos` reinicia las secuencias después de cargar, en lugar del `max()+1` del PHP.
- Restricciones de unicidad: canal por (rango, número) y servicio por operador. `services_by_frequency_ranks` trae 24 pares repetidos y se carga tal cual.
- Los textos `character(N)` del volcado se recortan al cargar.

## Datos de la base

El volcado trae: 6 divisiones territoriales, 33 departamentos, 1098 municipios, 8 bandas, 108 rangos, 7386 canales, 76 operadores, 42 servicios, 1106 servicios por rango, 184 servicios por operador y 89 asignaciones (32 nacionales, 16 territoriales, 17 departamentales, 24 municipales), todas en el rango 36, banda de 800 MHz. La tabla 5.7 de la tesis da las fuentes: el cuadro nacional de atribución para bandas, rangos y servicios, y la Biblioteca Luis Ángel Arango para departamentos y municipios; servicios por operador, topes, separaciones y asignación actual no tienen fuente y son datos de prueba. Por eso las asignaciones de la base no deben presentarse como vigentes.

## Entidades nuevas

| Modelo | Para qué |
|---|---|
| `EntradaXML` | una instancia guardada por un usuario (Gestión de entradas XML), en JSON |
| `Ejecucion` | una iteración del aplicativo por restricciones o del genético, con sus parámetros y soluciones (Gestión de salidas XML) |

Reemplazan las carpetas `entradas/<uid>`, `salidas/<uid>` y sus temporales: el acceso queda limitado al dueño por consulta y no por ruta de archivo.

## Roles

La sección 8 define dos roles: usuario normal (consultas y ejecución de los aplicativos) y administrador del espectro (además, edición de la base y actualización desde una salida). El comando `crear_roles` crea el grupo *Administrador del espectro* con los permisos de edición; el administrador de Django no permite borrar operadores, servicios ni rangos, como pide la tabla 8.2.
