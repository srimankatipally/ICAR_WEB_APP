#!/bin/bash
set -e

PROJECT_ID=$(gcloud config get-value project)
REGION="us-central1"
GCS_BUCKET="farm-kb"

echo "============================================"
echo "  FarmAI Deployment to Google Cloud"
echo "  Project: $PROJECT_ID"
echo "  Region:  $REGION"
echo "============================================"

echo ""
echo "[1/7] Enabling APIs..."
gcloud services enable \
  compute.googleapis.com \
  artifactregistry.googleapis.com \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  aiplatform.googleapis.com \
  storage.googleapis.com \
  iam.googleapis.com

echo ""
echo "[2/7] Creating GCS bucket..."
gsutil mb -l $REGION gs://$GCS_BUCKET 2>/dev/null || echo "  Bucket already exists"

echo ""
echo "[3/7] Uploading knowledge base to GCS..."
cd "$(dirname "$0")/.."
python scripts/upload_to_gcs.py --bucket $GCS_BUCKET --knowledge-dir ./knowledge_base --project $PROJECT_ID

echo ""
echo "[4/7] Building and deploying Vision Agent..."
export VISION_IMAGE="gcr.io/$PROJECT_ID/farmai-vision"
gcloud builds submit ./backend/vision_agent --tag $VISION_IMAGE
gcloud run deploy farmai-vision \
  --image=$VISION_IMAGE \
  --platform=managed \
  --region=$REGION \
  --port=8081 \
  --allow-unauthenticated \
  --set-env-vars="GOOGLE_CLOUD_PROJECT=$PROJECT_ID,GOOGLE_CLOUD_LOCATION=$REGION,GOOGLE_GENAI_USE_VERTEXAI=True,GCS_BUCKET=$GCS_BUCKET"

VISION_URL=$(gcloud run services describe farmai-vision --region=$REGION --format='value(status.url)')
echo "  Vision Agent: $VISION_URL"

echo ""
echo "[5/7] Building and deploying Knowledge Agent..."
export KNOWLEDGE_IMAGE="gcr.io/$PROJECT_ID/farmai-knowledge"
gcloud builds submit ./backend/knowledge_agent --tag $KNOWLEDGE_IMAGE
gcloud run deploy farmai-knowledge \
  --image=$KNOWLEDGE_IMAGE \
  --platform=managed \
  --region=$REGION \
  --port=8082 \
  --allow-unauthenticated \
  --set-env-vars="GOOGLE_CLOUD_PROJECT=$PROJECT_ID,GOOGLE_CLOUD_LOCATION=$REGION,GOOGLE_GENAI_USE_VERTEXAI=True,GCS_BUCKET=$GCS_BUCKET"

KNOWLEDGE_URL=$(gcloud run services describe farmai-knowledge --region=$REGION --format='value(status.url)')
echo "  Knowledge Agent: $KNOWLEDGE_URL"

echo ""
echo "[6/7] Building frontend..."
cd frontend && npm install && npm run build && cd ..

echo ""
echo "[7/7] Building and deploying Dispatch (main app)..."
export DISPATCH_IMAGE="gcr.io/$PROJECT_ID/farmai-dispatch"
gcloud builds submit . --tag $DISPATCH_IMAGE
gcloud run deploy farmai-dispatch \
  --image=$DISPATCH_IMAGE \
  --platform=managed \
  --region=$REGION \
  --port=8080 \
  --allow-unauthenticated \
  --set-env-vars="GOOGLE_CLOUD_PROJECT=$PROJECT_ID,GOOGLE_CLOUD_LOCATION=$REGION,GOOGLE_GENAI_USE_VERTEXAI=True,VISION_AGENT_URL=$VISION_URL,KNOWLEDGE_AGENT_URL=$KNOWLEDGE_URL,GCS_BUCKET=$GCS_BUCKET"

DISPATCH_URL=$(gcloud run services describe farmai-dispatch --region=$REGION --format='value(status.url)')

echo ""
echo "============================================"
echo "  DEPLOYMENT COMPLETE!"
echo "============================================"
echo ""
echo "  FarmAI URL: $DISPATCH_URL"
echo "  Vision Agent: $VISION_URL"
echo "  Knowledge Agent: $KNOWLEDGE_URL"
echo "  GCS Bucket: gs://$GCS_BUCKET"
echo ""
