#!/bin/bash
# Automated deployment script for OmniTutor backend
# Satisfies hackathon bonus: "Prove you automated your Cloud Deployment"

set -e

# Configuration
PROJECT_ID=${GCP_PROJECT_ID:-"omnitutor-prod"}
REGION=${GCP_REGION:-"us-central1"}

echo "🚀 Deploying OmniTutor to Google Cloud Run..."

# Ensure we're on the right project
gcloud config set project "$PROJECT_ID"

# Enable required services
echo "📦 Enabling required GCP services..."
gcloud services enable run.googleapis.com cloudbuild.googleapis.com

# Submit the build
echo "🔨 Submitting build to Google Cloud Build..."
gcloud builds submit --config cloudbuild.yaml

echo "✅ Deployed! URL:"
gcloud run services describe omnitutor-api --region="$REGION" --format='value(status.url)'
