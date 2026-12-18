#!/usr/bin/env bash
# Construye la demostración y la despliega en Cloud Run con gasto acotado.
# Antes de la primera vez: presupuesto con tope de gasto (spend cap) para el proyecto y Cloud Run.
# Uso: scripts/desplegar-demo.sh <proyecto> [región]
set -euo pipefail
cd "$(dirname "$0")/.."
proyecto="${1:?Uso: scripts/desplegar-demo.sh <proyecto> [región]}"
region="${2:-us-central1}"
servicio=espectro-demo
cuenta="$servicio@$proyecto.iam.gserviceaccount.com"
imagen="$region-docker.pkg.dev/$proyecto/$servicio/app:$(git rev-parse --short HEAD)"
[ -z "$(git status --porcelain)" ] || { echo "Hay cambios sin confirmar." >&2; exit 1; }

gcloud services enable run.googleapis.com artifactregistry.googleapis.com --project "$proyecto"

if ! gcloud artifacts repositories describe "$servicio" --location "$region" --project "$proyecto" >/dev/null 2>&1; then
  gcloud artifacts repositories create "$servicio" --repository-format docker --location "$region" --project "$proyecto"
fi
# Se conserva solo la última imagen: el almacenamiento gratuito es de 0,5 GB.
politica="$(mktemp)"
trap 'rm -f "$politica"' EXIT
cat > "$politica" <<'JSON'
[{"name": "borrar", "action": {"type": "Delete"}, "condition": {"tagState": "any"}},
 {"name": "ultima", "action": {"type": "Keep"}, "mostRecentVersions": {"keepCount": 1}}]
JSON
gcloud artifacts repositories set-cleanup-policies "$servicio" --location "$region" --project "$proyecto" \
  --policy "$politica" --no-dry-run

# Cuenta de servicio sin ningún rol: la aplicación no necesita nada de Google Cloud.
if ! gcloud iam service-accounts describe "$cuenta" --project "$proyecto" >/dev/null 2>&1; then
  gcloud iam service-accounts create "$servicio" --project "$proyecto" --display-name "Demostración del espectro, sin roles"
fi

# Sin procedencia la imagen es una sola pieza; con ella, la limpieza podría borrar una parte en uso.
docker build --provenance=false --target demo -t "$imagen" .
gcloud auth print-access-token | docker login -u oauth2accesstoken --password-stdin "https://$region-docker.pkg.dev"
docker push "$imagen"
docker logout "https://$region-docker.pkg.dev"

gcloud run deploy "$servicio" --project "$proyecto" --region "$region" --image "$imagen" \
  --service-account "$cuenta" --allow-unauthenticated \
  --cpu 1 --memory 1Gi --min-instances 0 --max-instances 1 --concurrency 8 --timeout 60 --cpu-throttling \
  --set-env-vars "DJANGO_ALLOWED_HOSTS=.run.app,DJANGO_CSRF_TRUSTED_ORIGINS=https://*.run.app,DJANGO_SECURE_COOKIES=1"
