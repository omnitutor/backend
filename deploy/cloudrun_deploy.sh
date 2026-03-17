#!/usr/bin/env bash
set -euo pipefail

# Simple helper script to build and deploy the backend to Cloud Run.
# Usage:
#   PROJECT_ID=your-gcp-project REGION=us-central1 SERVICE_NAME=omnitutor-backend ./deploy/cloudrun_deploy.sh

PROJECT_ID="${PROJECT_ID:-}"
REGION="${REGION:-us-central1}"
SERVICE_NAME="${SERVICE_NAME:-omnitutor-backend}"
IMAGE_NAME="gcr.io/${PROJECT_ID}/${SERVICE_NAME}"

if [[ -z "${PROJECT_ID}" ]]; then
  echo "PROJECT_ID env var is required" >&2
  exit 1
fi

echo "Building image ${IMAGE_NAME}..."
gcloud builds submit --tag "${IMAGE_NAME}" .

echo "Deploying Cloud Run service ${SERVICE_NAME} in ${REGION}..."
gcloud run deploy "${SERVICE_NAME}" \
  --image "${IMAGE_NAME}" \
  --region "${REGION}" \
  --platform managed \
  --allow-unauthenticated \
  --set-env-vars "APP_ENV=production" \
  --set-env-vars "GCP_PROJECT_ID=${PROJECT_ID}" \
  --set-env-vars "GEMINI_API_KEY=${GEMINI_API_KEY:-}" \
  --set-env-vars "SUPABASE_URL=${SUPABASE_URL:-}" \
  --set-env-vars "SUPABASE_ANON_KEY=${SUPABASE_ANON_KEY:-}" \
  --set-env-vars "WS_BASE_URL="

echo "Deployment complete."

