#!/bin/bash
# Quantum Mind - Deploy to Google Cloud Run

set -e

PROJECT_ID="quantum-mind-498105"
SERVICE_NAME="quantum-mind-web"
REGION="us-central1"

echo "================================================"
echo "Quantum Mind - Deploy to Google Cloud Run"
echo "================================================"

# Check if gcloud is installed
if ! command -v gcloud &> /dev/null; then
    echo "Error: gcloud CLI is not installed."
    echo "Install from: https://cloud.google.com/sdk/docs/install"
    exit 1
fi

# Check if authenticated
if ! gcloud auth list --filter=status:ACTIVE --format="value(account)" &> /dev/null; then
    echo "Error: Not authenticated with gcloud."
    echo "Run: gcloud auth login"
    exit 1
fi

echo ""
echo "[1/5] Setting project to $PROJECT_ID..."
gcloud config set project $PROJECT_ID

echo ""
echo "[2/5] Enabling required APIs..."
gcloud services enable cloudbuild.googleapis.com run.googleapis.com containerregistry.googleapis.com

echo ""
echo "[3/5] Deploying to Cloud Run..."
gcloud run deploy $SERVICE_NAME \
    --source . \
    --region $REGION \
    --platform managed \
    --allow-unauthenticated \
    --memory 512Mi \
    --cpu 1 \
    --max-instances 2 \
    --port 8080 \
    --quiet

echo ""
echo "[4/5] Getting service URL..."
SERVICE_URL=$(gcloud run services describe $SERVICE_NAME --region $REGION --format="value(status.url)")
echo ""
echo "================================================"
echo "Deployment Complete!"
echo "================================================"
echo ""
echo "Service URL: $SERVICE_URL"
echo ""
echo "Local testing: python web_app/app.py"
echo ""
echo "================================================"
