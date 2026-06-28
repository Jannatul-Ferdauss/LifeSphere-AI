#!/bin/bash
# ─── LifeSphere AI — Cloud Run Deployment Script ─────────────────────────────
# Run this script from the backend/ directory after setting the variables below.
# Prerequisites: gcloud CLI installed and authenticated

set -e  # Exit immediately on error

# ─── CONFIGURE THESE ─────────────────────────────────────────────────────────
PROJECT_ID="your-gcp-project-id"       # GCP Project ID
REGION="us-central1"                   # Cloud Run region
SERVICE_NAME="lifesphere-ai-backend"   # Cloud Run service name
IMAGE_NAME="gcr.io/$PROJECT_ID/$SERVICE_NAME"

# ─── BUILD & PUSH ─────────────────────────────────────────────────────────────
echo "🔨 Building Docker image..."
gcloud builds submit \
    --tag "$IMAGE_NAME" \
    --project "$PROJECT_ID"

# ─── DEPLOY TO CLOUD RUN ──────────────────────────────────────────────────────
echo "🚀 Deploying to Cloud Run..."
gcloud run deploy "$SERVICE_NAME" \
    --image "$IMAGE_NAME" \
    --platform managed \
    --region "$REGION" \
    --project "$PROJECT_ID" \
    --allow-unauthenticated \
    --memory 512Mi \
    --cpu 1 \
    --timeout 120 \
    --max-instances 10 \
    --min-instances 0 \
    --set-env-vars "ENVIRONMENT=production" \
    --set-env-vars "GEMINI_MODEL=gemini-1.5-flash" \
    --set-secrets "GEMINI_API_KEY=lifesphere-gemini-key:latest" \
    --set-secrets "FIREBASE_PROJECT_ID=lifesphere-firebase-project:latest"

echo ""
echo "✅ Deployment complete!"
echo "   Service URL: $(gcloud run services describe $SERVICE_NAME --region $REGION --format 'value(status.url)')"
