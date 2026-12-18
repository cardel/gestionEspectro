# Estado

Actualizado el 18 de diciembre de 2026.

## En qué está

- `main`: versión nueva (Django, MiniZinc, genético C++ corregido, Docker,
  pruebas, SonarQube y Lean). `version-2012`: el código original intacto.
- CI en verde en `16632c8`: `pruebas` (pytest, humo de Docker, Lean) y
  `sonarqube`.
- 226 pruebas, cobertura del 96 %. SonarQube: 0 hallazgos, puerta OK.
- Imagen en Docker Hub: `cardel87/gestion-espectro`, etiquetas por commit y
  `latest`.
- Dependabot: las 3 alertas de `grunt` en `legacy/` se descartaron como no
  usadas el 17 de diciembre (no entra a la imagen); 0 abiertas.
- Página en <https://cardel.github.io/gestionEspectro/> (`web/`): el modelo con
  MiniZinc en el navegador. La publica `pages.yml` cuando pasan las pruebas;
  `tests/test_pagina.py` la compara con los servicios de la app.
- 17 soluciones de ejemplo del capítulo 9 de la tesis, cargadas al primer
  arranque (`cargar_ejemplos`; `--rehacer` las recalcula).
- Lean: cota inferior de banda vacía demostrada con la hipótesis
  $C \ge \sum k_i + n$; sin ella es falsa (contraejemplo en `docs/validacion.md`).

## Qué espera a quién

- Carlos: leer `verificacion/lean/cota-banda-vacia/Statement.lean` junto al
  capítulo 4 de la tesis y `solver/asignacion.mzn`. Es lo único que Lean no
  comprueba.
- Carlos: decidir si la app completa va a Cloud Run con tope de gasto de 5 USD.
  Antes hay que acotar el tiempo del solver (hoy admite 10 horas) y dejar los
  ejemplos calculados en la imagen. La página no depende de esto.
- Carlos: cambiar la contraseña de base de datos que el archivo
  `php/conexionBD.php` dejó en la historia de git, donde se haya usado.

## Paso que sigue

Lo que está en el *Plan* del README: cola de tareas para corridas largas,
ruptura de simetría entre solicitantes iguales y reconstruir E3 a E6 y E13
a E15 si aparecen sus XML de entrada.
