# Quantum Mind Web UI - Deployment Guide

## Free Deployment on Google Cloud Run

This guide explains how to deploy the Quantum Mind web UI to Google Cloud Run for FREE.

### Prerequisites

1. Google Cloud account (free tier available)
2. Google Cloud SDK installed (`gcloud`)
3. Docker installed locally (optional, for local testing)

---

## Option 1: Deploy via Cloud Shell (Recommended - Easiest)

### Step 1: Open Google Cloud Shell

1. Go to https://console.cloud.google.com
2. Click the **Cloud Shell** button (>_) in the top right
3. Wait for the terminal to load

### Step 2: Clone/Upload Project

```bash
# If your project is on GitHub
git clone YOUR_REPO_URL
cd YOUR_PROJECT

# Or upload the files via Cloud Shell editor
```

### Step 3: Deploy to Cloud Run

```bash
# Set your project
gcloud config set project quantum-mind-498105

# Enable required APIs
gcloud services enable cloudbuild.googleapis.com run.googleapis.com

# Deploy (the --free-tier flag uses the free tier)
gcloud run deploy quantum-mind-web \
    --source . \
    --region us-central1 \
    --platform managed \
    --allow-unauthenticated \
    --memory 512Mi \
    --cpu 1 \
    --max-instances 2 \
    --port 8080
```

### Step 4: Get Your URL

After deployment, you'll see:
```
Service URL: https://quantum-mind-web-xxxx-uc.a.run.app
```

---

## Option 2: Deploy via GitHub Actions (CI/CD)

### Step 1: Create GitHub Repository

Push your code to GitHub.

### Step 2: Set Up Google Cloud Service Account

```bash
# Create service account
gcloud iam service-accounts create github-actions \
    --display-name="GitHub Actions"

# Grant permissions
gcloud projects add-iam-policy-binding quantum-mind-498105 \
    --member="serviceAccount:github-actions@quantum-mind-498105.iam.gserviceaccount.com" \
    --role="roles/run.admin"

gcloud projects add-iam-policy-binding quantum-mind-498105 \
    --member="serviceAccount:github-actions@quantum-mind-498105.iam.gserviceaccount.com" \
    --role="roles/iam.serviceAccountUser"
```

### Step 3: Create Key and Add to GitHub

```bash
# Create key
gcloud iam service-accounts keys create key.json \
    --iam-account=github-actions@quantum-mind-498105.iam.gserviceaccount.com

# Encode for GitHub
base64 key.json | tr -d '\n'
```

In GitHub: Settings → Secrets → Actions → Add:
- `GCP_SA_KEY`: The base64 encoded key

### Step 4: Create GitHub Actions Workflow

Create `.github/workflows/deploy.yml`:

```yaml
name: Deploy to Cloud Run

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - id: auth
        uses: google-github-actions/auth@v2
        with:
          credentials_json: ${{ secrets.GCP_SA_KEY }}

      - name: Deploy to Cloud Run
        uses: google-github-actions/deploy-cloudrun@v2
        with:
          service: quantum-mind-web
          region: us-central1
          source_folder: .
          allow_unauthenticated: true
```

---

## Local Development

### Run Locally

```bash
cd web_app
pip install -r requirements.txt
python app.py
```

Visit: http://localhost:8080

### Run with Docker

```bash
# Build
docker build -t quantum-mind-web .

# Run
docker run -p 8080:8080 quantum-mind-web
```

---

## Free Tier Limits (Cloud Run)

| Resource | Free Limit |
|----------|------------|
| Requests | 2 million/month |
| Compute time | 360,000 vCPU-seconds |
| Memory | 360,000 GiB-seconds |
| Instances | 2 max (scales to 0 when idle) |

**This is MORE than enough for a personal project/demo!**

---

## Custom Domain (Optional)

To add a custom domain:

```bash
gcloud run domain-mappings create --service quantum-mind-web --domain your-domain.com
```

---

## Troubleshooting

### Check Logs
```bash
gcloud run services describe quantum-mind-web --region us-central1
gcloud logs read --service=quantum-mind-web --limit=50
```

### Update/Redeploy
```bash
gcloud run deploy quantum-mind-web --source . --region us-central1
```

### Delete Service
```bash
gcloud run services delete quantum-mind-web --region us-central1
```

---

## URLs

| Resource | URL |
|----------|-----|
| Web App | https://quantum-mind-web-xxxx-uc.a.run.app |
| Cloud Console | https://console.cloud.google.com/welcome/new?project=quantum-mind-498105 |
| Cloud Run | https://console.cloud.google.com/run |
