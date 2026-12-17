# Calidad del código con SonarQube

El análisis estático corre con SonarQube Community sobre `app/`, `solver/` y
`genetico/`, con las pruebas en `tests/`. La configuración está en
`sonar-project.properties` y el flujo automático en
`.github/workflows/sonarqube.yml`.

## Resultado

Análisis del 16 de diciembre de 2026, SonarQube 26.12, perfil Sonar way, una
sola vuelta (no hubo nada que corregir):

| Medida | Valor |
|---|---|
| Puerta de calidad | OK |
| Bugs | 0 |
| Vulnerabilidades | 0 |
| Code smells | 0 |
| Puntos sensibles de seguridad | 0 |
| Duplicación | 0,0 % |
| Cobertura (Python) | 95,4 % |
| Líneas de código analizadas | 2344 |
| Pruebas | 196 aprobadas, 6 marcadas como lentas y excluidas |

Cobertura más baja por archivo: `franjas.py` 87,0 %, `cargar_datos.py` 89,1 %,
`solver.py` 89,8 %, `settings.py` 90,2 %. El script `gestion/static/gestion/lugar.js`
(23 líneas) no tiene pruebas de navegador y queda en 0 %.

## Alcance y límites

- La edición Community no analiza C++. `genetico/genetico.cpp` se compila con
  `-Wall -Wextra` en `make -C genetico genetico` y se prueba por sus salidas,
  pero SonarQube no emite hallazgos sobre él.
- `solver/` y `genetico/` están excluidos de la cobertura porque el modelo
  MiniZinc y el genético se validan con las pruebas de regresión, no con
  cobertura de líneas.
- Las migraciones, los recursos de terceros y `staticfiles` están excluidos
  del análisis.

## Reproducir el análisis

Requisitos: Docker, el entorno `.venv` con `requirements-dev.txt` y MiniZinc.

```bash
docker run -d --name sonar-ge -p 9000:9000 sonarqube:community
# esperar a que http://localhost:9000/api/system/status diga UP

.venv/bin/python -m pytest          # genera coverage.xml

# cambiar la clave inicial de admin y crear un token (clave aleatoria, fuera del repositorio)
clave="Ci-$(openssl rand -hex 12)-9a!"
curl -fsS -u admin:admin -X POST localhost:9000/api/users/change_password \
  --data-urlencode login=admin --data-urlencode previousPassword=admin \
  --data-urlencode "password=$clave"
export SONAR_TOKEN=$(curl -fsS -u "admin:$clave" -X POST localhost:9000/api/user_tokens/generate \
  --data-urlencode name=local | jq -r .token)

docker run --rm --network host --user "$(id -u):$(id -g)" \
  -e SONAR_HOST_URL=http://localhost:9000 -e SONAR_TOKEN \
  -v "$PWD:/usr/src" sonarsource/sonar-scanner-cli:latest -Dsonar.projectBaseDir=/usr/src
```

Los resultados se leen en `http://localhost:9000` (proyecto `gestion-espectro`)
o por la API: `api/issues/search`, `api/hotspots/search?project=...`,
`api/qualitygates/project_status` y `api/measures/component`. Al terminar,
`docker rm -f sonar-ge`.
