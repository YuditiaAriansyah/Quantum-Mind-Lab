# BUSINESS REQUIREMENTS DOCUMENT (BRD)
## Quantum Mind v2.0 – Sistem Prediksi Tingkat Stres Berbasis QML dengan Web UI dan Cloud Deployment

**Tanggal:** 2026-06-04
**Versi Dokumen:** 2.0 (Major Update dari v1.0)
**Status:** Final

---

## Daftar Isi

1. [Ringkasan Eksekutif](#1-ringkasan-eksekutif)
2. [Tujuan Proyek](#2-tujuan-proyek)
3. [Arsitektur Sistem](#3-arsitektur-sistem)
4. [Ruang Lingkup Proyek](#4-ruang-lingkup-proyek)
5. [Kebutuhan Data](#5-kebutuhan-data)
6. [Kebutuhan Teknis & Infrastruktur](#6-kebutuhan-teknis--infrastruktur)
7. [Komponen QML (PoC)](#7-komponen-qml-poc)
8. [Komponen Web Application](#8-komponen-web-application)
9. [Metodologi & Alur Kerja](#9-metodologi--alur-kerja)
10. [Cloud Deployment](#10-cloud-deployment)
11. [Kriteria Keberhasilan](#11-kriteria-keberhasilan)
12. [Risiko & Mitigasi](#12-risiko--mitigasi)
13. [Deliverables](#13-deliverables)
14. [Estimasi Timeline](#14-estimasi-timeline)
15. [Tim Proyek](#15-tim-proyek)
16. [Glosarium](#16-glosarium)
17. [Appendix: Perubahan dari BRD v1.0](#17-appendix-perubahan-dari-brd-v10)

---

## 1. Ringkasan Eksekutif

Proyek **Quantum Mind v2.0** adalah sistem prediksi tingkat stres yang menggabungkan **Quantum Machine Learning (QML)** untuk modeling dengan **Web Application** berbasis Flask untuk user interface, serta **Google Cloud Run** untuk deployment.

Berbeda dari BRD v1.0 yang hanya fokus pada PoC QML, versi ini menambahkan layer aplikasi web yang memungkinkan pengguna input data dan mendapatkan prediksi stres secara real-time.

> **Output:** Proof of Concept (PoC) QML + Web Application yang dapat diakses via browser.

| Aspek | Detail |
|---|---|
| Nama Proyek | Quantum Mind |
| Versi | 2.0 |
| Teknologi Utama | Qiskit, Python 3.10+, Flask, Google Cloud Run |
| IDE | VS Code |
| Status | Production-ready (PoC level) |
| Deployment | Google Cloud Run (Free tier) |

---

## 2. Tujuan Proyek

### 2.1 Tujuan Utama

Membangun sistem prediksi stres end-to-end yang terdiri dari:
1. **QML Model** (PoC): Variational Quantum Classifier untuk klasifikasi stres
2. **Web UI**: Antarmuka pengguna untuk input data dan view hasil
3. **Cloud Deployment**: Deployment gratis ke Google Cloud Run

### 2.2 Tujuan Teknis

| No. | Tujuan Teknis | Keterangan |
|---|---|---|
| 1 | Arsitektur Hybrid Classical-Quantum | QML model dengan VS Code |
| 2 | Implementasi VQC | Variational Quantum Classifier |
| 3 | Web Application | Flask-based UI dengan input form |
| 4 | REST API | Endpoint untuk prediksi stress level |
| 5 | Cloud Deployment | Docker container di Google Cloud Run |
| 6 | Data Persistence | Simpan user entries ke JSON file |
| 7 | Visualisasi Hasil | Dashboard dengan weekly report |

### 2.3 Tujuan Bisnis

- Menyediakan alat prediksi stres yang mudah diakses via web
- Mendukung profesional kesehatan mental dengan data-driven insights
- Mendemonstrasikan kelayakan QML dalam aplikasi nyata

---

## 3. Arsitektur Sistem

### 3.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        QUANTUM MIND v2.0                             │
│                 Stress Prediction System Architecture                 │
└─────────────────────────────────────────────────────────────────────┘

                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
┌───────────────┐    ┌───────────────┐    ┌───────────────┐
│   User        │    │   Cloud      │    │   QML        │
│   Interface   │───▶│   Backend    │───▶│   Engine     │
│   (Web UI)    │    │   (Flask)    │    │   (Qiskit)   │
└───────────────┘    └───────────────┘    └───────────────┘
                           │                     │
                           ▼                     │
                    ┌───────────────┐            │
                    │   Data        │◀───────────┘
                    │   Storage     │
                    │   (JSON)      │
                    └───────────────┘
```

### 3.2 Component Architecture

```
Internet
    │
    ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Google Cloud Run                              │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │                    Docker Container                         ││
│  │  ┌───────────┐  ┌───────────┐  ┌────────────────────────┐  ││
│  │  │   Nginx   │──│  Flask    │──│   QML Model Loader     │  ││
│  │  │  (Optional)│  │  App     │  │   + Classical ML       │  ││
│  │  └───────────┘  └─────┬────┘  └────────────────────────┘  ││
│  │                      │                                       ││
│  │                      ▼                                       ││
│  │              ┌───────────────┐                               ││
│  │              │  User Entries │                               ││
│  │              │  (JSON File)  │                               ││
│  │              └───────────────┘                               ││
│  └─────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘
```

### 3.3 Data Flow

```
User Input Form
     │
     ▼
[1] Validate Input (sleep_hours, work_hours, etc.)
     │
     ▼
[2] Scale using saved scaler (pickle)
     │
     ▼
[3] Load QML/ML model from pickle
     │
     ▼
[4] Predict stress level (VQC or Classical fallback)
     │
     ▼
[5] Save entry to JSON
     │
     ▼
[6] Return prediction + weekly summary
```

---

## 4. Ruang Lingkup Proyek

### 4.1 Yang Termasuk Dalam Scope ✅

| Aktivitas | Deskripsi |
|---|---|
| QML Model Training | VQC implementation dengan Qiskit |
| Classical ML Models | RF, SVM, LR, GB, MLP sebagai fallback/comparison |
| Web Application | Flask app dengan input form dan dashboard |
| Data Persistence | Simpan entries ke JSON file |
| Docker Containerization | Multi-stage build untuk Cloud Run |
| Cloud Deployment | Google Cloud Run dengan free tier |
| Weekly Report | Generate summary dari entries |

### 4.2 Yang Tidak Termasuk Dalam Scope ❌

| Item | Alasan |
|---|---|
| Real Quantum Hardware | Biaya tinggi; gunakan simulator |
| Mobile Application | Web UI cukup untuk MVP |
| Database (SQL) | JSON cukup untuk PoC |
| Real-time Streaming | Batch prediction cukup |
| User Authentication | Untuk fase berikutnya |
| Multi-language Support | Bahasa Inggris saja untuk MVP |

### 4.3 Perbandingan dengan BRD v1.0

| Aspek | BRD v1.0 | BRD v2.0 |
|---|---|---|
| Cakupan | QML PoC only | QML + Web + Cloud |
| Web UI | ❌ Tidak ada | ✅ Flask-based |
| Deployment | Colab only | Cloud Run |
| Data | Synthetic only | Real datasets + synthetic |
| User Interface | Notebook | Web browser |

---

## 5. Kebutuhan Data

### 5.1 Fitur Input (User Form)

| Fitur | Tipe Data | Rentang | Keterangan |
|---|---|---|---|
| Age | Integer | 18–80 | Usia pengguna |
| Gender | Categorical | Male/Female/Other | - |
| Sleep Hours | Float | 0–24 | Jam tidur per hari |
| Work Hours | Float | 0–24 | Jam kerja per hari |
| Physical Activity | Integer | 1–5 | Level aktivitas (1=rendah, 5=tinggi) |
| Caffeine Intake | Integer | 0–10 | Cangkir per hari |
| Screen Time | Float | 0–24 | Jam di layar per hari |
| Social Interactions | Integer | 0–10 | Jumlah interaksi sosial per hari |

### 5.2 Fitur Psikologis (Internal)

| Fitur | Sumber | Keterangan |
|---|---|---|
| Stress Score | Calculated | Derived dari DASS-21 formula |
| Depression Score | Calculated | Derived dari DASS-21 formula |
| Anxiety Score | Calculated | Derived dari DASS-21 formula |
| Sleep Quality | Derived | sleep_hours adjusted by screen_time |

### 5.3 Label Target

| Nilai | Kategori | Deskripsi |
|---|---|---|
| 0 | Normal | Tidak ada tanda stres signifikan |
| 1 | Mild | Stres ringan, self-management cukup |
| 2 | Moderate | Stres sedang, perlu perhatian |
| 3 | High | Stres tinggi, disarankan konsultasi |

### 5.4 Dataset yang Digunakan

| Dataset | Lokasi | Jumlah Record | Fitur |
|---|---|---|---|
| stress_level_detection.csv | data/raw/ | ~1000 | 16 fitur + label |
| daily-mood-tracker.csv | data/raw/ | ~500 | 10 fitur + label |
| Synthetic Generator | src/data/dataset.py | On-demand | Customizable |

---

## 6. Kebutuhan Teknis & Infrastruktur

### 6.1 Development Environment

| Komponen | Spesifikasi | Keterangan |
|---|---|---|
| IDE | VS Code | Dengan Python + Jupyter extensions |
| Python | 3.10+ | Direct or conda |
| Virtual Env | venv | Isolasi dependency |
| Git | Latest | Version control |

### 6.2 Library Dependencies

**Core QML:**
```
qiskit>=1.0.0
qiskit-ibm-runtime>=0.25.0
qiskit-aer>=0.14.0
pennylane>=0.38.0
```

**Classical ML:**
```
scikit-learn>=1.4.0
numpy>=1.24.0
pandas>=2.0.0
scipy>=1.7.0
joblib>=1.3.0
```

**Web Application:**
```
flask>=3.0.0
flask-cors>=4.0.0
werkzeug>=3.0.0
jinja2>=3.1.0
```

**Visualization:**
```
matplotlib>=3.8.0
seaborn>=0.13.0
plotly>=5.18.0
```

### 6.3 Hardware Requirements

| Komponen | Minimum | Rekomendasi |
|---|---|---|
| RAM | 8 GB | 16 GB |
| CPU | Dual-core 2.0 GHz | Quad-core 2.5 GHz+ |
| Storage | 5 GB free | SSD 20 GB free |
| GPU | Optional | Untuk Colab training |

### 6.4 Cloud Infrastructure

| Resource | Specification | Biaya |
|---|---|---|
| Google Cloud Run | 512 MiB RAM, 1 CPU | Free tier (2 juta req/bulan) |
| Cloud Build | Standard | Free tier |
| Container Registry | 1 GB | Free tier |

---

## 7. Komponen QML (PoC)

### 7.1 VQC Architecture

```
Input Features (8)
        │
        ▼
┌───────────────────┐
│  Feature Map      │
│  (Angle Embedding)│
│  8 qubits         │
└─────────┬─────────┘
          │
          ▼
┌───────────────────┐
│  Ansatz           │
│  (2-Layer         │
│   Strongly        │
│   Entangled)      │
└─────────┬─────────┘
          │
          ▼
┌───────────────────┐
│  Measurement      │
│  (Pauli-Z on      │
│   qubit 0)        │
└─────────┬─────────┘
          │
          ▼
  Probability Output
  [0, 1] → Stress Level
```

### 7.2 Model Files

| File | Lokasi | Deskripsi |
|---|---|---|
| stress_model.pkl | web_app/models/ | Trained QML/ML model |
| scaler.pkl | web_app/models/ | StandardScaler untuk preprocessing |
| data_stats.pkl | web_app/models/ | Dataset statistics |

### 7.3 Fallback Strategy

Jika VQC gagal (barren plateau atau timeout):
1. **First Fallback**: Random Forest (RF) - akurasi ~85%
2. **Second Fallback**: Logistic Regression - akurasi ~75%
3. **Final Fallback**: Rule-based scoring - deterministic

---

## 8. Komponen Web Application

### 8.1 File Structure

```
web_app/
├── app.py                  # Flask application (entry point)
├── requirements.txt         # Web-specific dependencies
├── models/
│   ├── stress_model.pkl    # Trained model
│   ├── scaler.pkl          # Data scaler
│   └── data_stats.pkl      # Dataset statistics
├── data/
│   ├── raw/                # Source datasets
│   │   ├── stress_level_detection.csv
│   │   └── daily-mood-tracker.csv
│   └── user_entries/
│       └── entries.json    # User input storage
├── templates/
│   ├── index.html          # Main form
│   ├── about.html          # About page
│   ├── weekly-report.html  # Weekly summary
│   └── 404.html            # Error page
├── static/
│   ├── css/
│   │   └── style.css       # Custom styles
│   └── js/
│       ├── app.js          # Frontend logic
│       ├── constants.js    # Constants
│       ├── state.js        # State management
│       ├── hooks.js        # React hooks
│       ├── SkeletonLoader.js
│       └── ErrorBoundary.js
└── __pycache__/
```

### 8.2 API Endpoints

| Method | Endpoint | Deskripsi |
|---|---|---|
| GET | `/` | Render main form |
| POST | `/predict` | Submit data dan get prediction |
| GET | `/history` | Get all user entries |
| GET | `/weekly-report` | Get weekly summary |
| GET | `/about` | About page |
| GET | `/api/stats` | Get system statistics |

### 8.3 User Interface Features

| Feature | Deskripsi |
|---|---|
| Input Form | 8 input fields dengan validation |
| Real-time Feedback | Skeleton loader + error boundary |
| Prediction Display | Color-coded stress level |
| Weekly Report | Chart dengan mood/trend |
| Responsive Design | Mobile-friendly |

### 8.4 Template Variables

| Variable | Type | Source |
|---|---|---|
| stress_level | Integer (0-3) | Model prediction |
| stress_category | String | Based on stress_level |
| stress_color | Hex | Visual indicator |
| weekly_summary | Dict | Aggregated from entries |
| recent_entries | List | Last 10 entries |

---

## 9. Metodologi & Alur Kerja

### 9.1 Overall Pipeline

```
┌─────────────────────────────────────────────────────────────────┐
│                    DEVELOPMENT WORKFLOW                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  [1] Local Development                                          │
│      ├── Write code in VS Code                                  │
│      ├── Test with synthetic data                               │
│      └── Run: python src/models/compare_models.py               │
│                                                                  │
│  [2] Model Training (Colab - Optional)                          │
│      ├── Train VQC + Classical models                           │
│      ├── Export to pickle                                        │
│      └── Download to web_app/models/                           │
│                                                                  │
│  [3] Web Application Development                                 │
│      ├── Flask routes + templates                               │
│      ├── Model loader + prediction                              │
│      └── Test locally: python web_app/app.py                    │
│                                                                  │
│  [4] Docker Build & Test                                        │
│      ├── docker build -t quantum-mind-web .                     │
│      └── docker run -p 8080:8080 quantum-mind-web              │
│                                                                  │
│  [5] Cloud Deployment                                           │
│      ├── gcloud run deploy                                      │
│      └── Verify with endpoint                                   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 9.2 QML Training Pipeline (Detail)

```
Raw Data (CSV)
     │
     ▼
[1] Data Loading
     │
     ▼
[2] Preprocessing
     ├── Handle missing values
     ├── Normalization (StandardScaler)
     └── PCA (optional, jika fitur > 8)
     │
     ▼
[3] Train/Test Split (70/15/15)
     │
     ▼
[4] Classical Model Training
     ├── Random Forest
     ├── SVM
     ├── Logistic Regression
     ├── Gradient Boosting
     └── MLP
     │
     ▼
[5] VQC Training
     ├── Feature Map (Angle Embedding)
     ├── Ansatz (2-layer Strongly Entangled)
     ├── Optimizer (COBYLA)
     └── maxiter=100
     │
     ▼
[6] Model Comparison
     ├── Accuracy
     ├── Precision
     ├── Recall
     ├── F1-Score
     └── Confusion Matrix
     │
     ▼
[7] Export Best Model to pickle
```

### 9.3 Web Request Pipeline

```
User POST /predict
     │
     ▼
Flask validates JSON
     │
     ▼
Load scaler.pkl → scale input
     │
     ▼
Load stress_model.pkl
     │
     ▼
model.predict(input_scaled)
     │
     ▼
Save to entries.json
     │
     ▼
Return JSON response
{
  "status": "success",
  "prediction": 2,
  "category": "Moderate",
  "color": "#ffa500"
}
```

---

## 10. Cloud Deployment

### 10.1 Deployment Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    DEPLOYMENT FLOW                               │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Local Machine                    Google Cloud                   │
│  ────────────                    ────────────                    │
│                                                                  │
│  [1] Code ready                 [2] Authenticate                 │
│      │                               │                           │
│      ▼                               ▼                           │
│  docker build                gcloud auth                       │
│      │                               │                           │
│      │                               ▼                           │
│      ▼                         [3] Set Project                   │
│  Image created                      │                           │
│      │                               ▼                           │
│      ▼                         [4] Enable APIs                   │
│  docker push                cloudbuild + run                    │
│      │                               │                           │
│      │                               ▼                           │
│      ▼                         [5] Deploy                       │
│  gcloud run deploy          Cloud Run                           │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 10.2 Dockerfile Configuration

```dockerfile
# Multi-stage build
FROM python:3.11-slim AS builder

# Install dependencies
COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# Production stage
FROM python:3.11-slim

COPY --from=builder /root/.local /root/.local
COPY web_app/ ./web_app/
COPY src/ ./src/

ENV PATH=/root/.local:$PATH
ENV FLASK_APP=web_app/app.py

EXPOSE 8080

CMD ["python", "-m", "gunicorn", "-b", "0.0.0.0:8080", "web_app.app:app"]
```

### 10.3 Cloud Run Configuration

| Setting | Value | Reason |
|---|---|---|
| Memory | 512 MiB | Sufficient for Flask + ML |
| CPU | 1 | Free tier limit |
| Max Instances | 2 | Free tier limit |
| Region | us-central1 | Lowest latency |
| Port | 8080 | Standard |

### 10.4 URLs dan Credentials

| Resource | URL/Info |
|---|---|
| Web App | `https://quantum-mind-web-xxxx-uc.a.run.app` |
| Cloud Console | `https://console.cloud.google.com/welcome/new?project=quantum-mind-498105` |
| Cloud Run | `https://console.cloud.google.com/run` |
| Project ID | `quantum-mind-498105` |

### 10.5 Free Tier Limits

| Resource | Limit | Notes |
|---|---|---|
| Requests | 2 million/month | Cukup untuk MVP |
| Compute time | 360,000 vCPU-seconds | Cukup untuk uso umum |
| Instances | 2 max | Scales to 0 when idle |

---

## 11. Kriteria Keberhasilan

### 11.1 QML Component (PoC)

| No. | Kriteria | Indikator | Prioritas |
|---|---|---|---|
| 1 | Eksekusi tanpa error | Pipeline berjalan dari input ke output | P0 - Wajib |
| 2 | Konvergensi model | Loss menurun konsisten (min 50 epoch) | P0 - Wajib |
| 3 | Accuracy QML ≥ 70% | Accuracy >= 70% pada test set | P1 - Penting |
| 4 | Fallback berfungsi | RF accuracy >= 80% jika VQC gagal | P1 - Penting |
| 5 | Model exportable | Pickle files dapat diload dengan benar | P1 - Penting |

### 11.2 Web Application Component

| No. | Kriteria | Indikator | Prioritas |
|---|---|---|---|
| 1 | Form submission | Data tersimpan dengan benar | P0 - Wajib |
| 2 | Prediction display | Hasil prediksi muncul < 2 detik | P0 - Wajib |
| 3 | Weekly report | Summary menampilkan data dengan benar | P1 - Penting |
| 4 | Responsive design | WCAG-compliant, mobile-friendly | P2 - Diharapkan |
| 5 | Error handling | Error boundary menangkap semua error | P1 - Penting |

### 11.3 Deployment Component

| No. | Kriteria | Indikator | Prioritas |
|---|---|---|---|
| 1 | Docker build | Image berhasil dibuat tanpa error | P0 - Wajib |
| 2 | Cloud Run deploy | Service up dan accessible | P0 - Wajib |
| 3 | Health check | GET / returns 200 | P0 - Wajib |
| 4 | Free tier compliance | Tidak melebihi limits | P0 - Wajib |

### 11.4 Overall Success Criteria

Proyek dianggap berhasil jika:
1. ✅ QML model memiliki accuracy >= 70%
2. ✅ Web UI dapat menerima input dan menampilkan prediksi
3. ✅ Cloud deployment berhasil dan accessible public
4. ✅ Weekly report menampilkan data aggregation yang benar

---

## 12. Risiko & Mitigasi

### 12.1 Technical Risks

| Risiko | Dampak | Probabilitas | Mitigasi |
|---|---|---|---|
| VQC training timeout | Tinggi | Sedang | Gunakan Classical fallback (RF) |
| Model accuracy rendah | Tinggi | Rendah | Tune hyperparameter, gunakan ensemble |
| Docker build gagal | Sedang | Rendah | Test build locally sebelum deploy |
| Cloud Run cold start | Rendah | Rendah | Set min_instances=1 jika budget允许 |
| Memory exceeded | Tinggi | Sedang | Batasi model size, gunakan lighter models |

### 12.2 Data Risks

| Risiko | Dampak | Probabilitas | Mitigasi |
|---|---|---|---|
| Dataset bias | Sedang | Sedang | Gunakan diverse dataset, balance classes |
| Missing values | Rendah | Tinggi | Imputation + validation |
| JSON file corruption | Tinggi | Rendah | Implement backup mechanism |

### 12.3 Deployment Risks

| Risiko | Dampak | Probabilitas | Mitigasi |
|---|---|---|---|
| Quota exceeded | Tinggi | Rendah | Monitor usage, set alerts |
| Region unavailable | Rendah | Rendah | Use fallback region |
| Service downtime | Sedang | Rendah | Implement health check endpoint |

---

## 13. Deliverables

### 13.1 QML Model Deliverables

| No. | Deliverable | Format | Lokasi |
|---|---|---|---|---|
| 1 | Main Notebook | `.ipynb` | notebooks/quantum_mind_main.ipynb |
| 2 | Colab Notebook | `.ipynb` | notebooks/Quantum_Mind_VQC_Colab.ipynb |
| 3 | Data Loader | `.py` | src/data/dataset.py |
| 4 | Preprocessing | `.py` | src/data/preprocessing.py |
| 5 | Quantum Feature Map | `.py` | src/quantum/feature_map.py |
| 6 | Variational Ansatz | `.py` | src/quantum/ansatz.py |
| 7 | VQC Classifier | `.py` | src/quantum/vqc.py |
| 8 | Classical Models | `.py` | src/models/classical_ml.py |
| 9 | Model Comparison | `.py` | src/models/compare_models.py |

### 13.2 Web Application Deliverables

| No. | Deliverable | Format | Lokasi |
|---|---|---|---|---|
| 1 | Flask App | `app.py` | web_app/app.py |
| 2 | Main Template | `.html` | web_app/templates/index.html |
| 3 | Weekly Report Template | `.html` | web_app/templates/weekly-report.html |
| 4 | About Page | `.html` | web_app/templates/about.html |
| 5 | CSS Styles | `.css` | web_app/static/css/style.css |
| 6 | JavaScript App | `.js` | web_app/static/js/app.js |
| 7 | User Entries Data | `.json` | web_app/data/user_entries/entries.json |
| 8 | Web Requirements | `.txt` | web_app/requirements.txt |

### 13.3 Deployment Deliverables

| No. | Deliverable | Format | Lokasi |
|---|---|---|---|---|
| 1 | Dockerfile | `Dockerfile` | Dockerfile |
| 2 | Cloud Build Config | `.yaml` | cloudbuild.yaml |
| 3 | Deploy Script | `.sh` | deploy.sh |
| 4 | Docker Ignore | `.dockerignore` | .dockerignore |
| 5 | Deployment Guide | `.md` | DEPLOY.md |

### 13.4 Documentation Deliverables

| No. | Deliverable | Format | Lokasi |
|---|---|---|---|---|
| 1 | BRD | `.md` | BRD_Quantum_Mind.md (this file) |
| 2 | Architecture Docs | `.md` | docs/architecture.md |
| 3 | Methodology Docs | `.md` | docs/methodology.md |
| 4 | README | `.md` | README.md |
| 5 | Audit Report | `.md` | AUDIT_REPORT_BRD.md |

---

## 14. Estimasi Timeline

### 14.1 Project Timeline

| Fase | Aktivitas | Durasi | Total |
|---|---|---|---|
| **Phase 1** | Setup Environment | 1-2 days | |
| | - Install dependencies | | |
| | - Configure VS Code | | |
| | - Verify Docker | | 2 days |
| **Phase 2** | QML Model Development | 1 week | |
| | - Data loading & EDA | | |
| | - Preprocessing pipeline | | |
| | - VQC implementation | | |
| | - Classical models | | |
| | - Model comparison | | 1 week |
| **Phase 3** | Web Application Development | 1 week | |
| | - Flask routes | | |
| | - HTML templates | | |
| | - CSS styling | | |
| | - JavaScript frontend | | |
| | - Model integration | | 1 week |
| **Phase 4** | Docker & Deployment | 3 days | |
| | - Dockerfile creation | | |
| | - Local testing | | |
| | - Cloud Run deployment | | |
| | - Verification | | 3 days |
| **Phase 5** | Documentation & Review | 2 days | |
| | - Update BRD | | |
| | - Update README | | |
| | - Final testing | | 2 days |
| **Total** | | | **~2.5 weeks** |

### 14.2 Milestones

| Milestone | Target | Criteria |
|---|---|---|
| M1: QML Model Ready | Day 7 | Accuracy >= 70% |
| M2: Web UI Functional | Day 12 | Form submission works |
| M3: Cloud Deployment | Day 14 | Public URL accessible |
| M4: Final Sign-off | Day 17 | All criteria met |

---

## 15. Tim Proyek

### 15.1 Roles

| Role | Responsibilities |
|---|---|
| Project Lead | Overall coordination, BRD management |
| QML Developer | VQC implementation, model training |
| Web Developer | Flask app, frontend, templates |
| DevOps | Docker, Cloud deployment, CI/CD |

### 15.2 Communication

| Channel | Purpose |
|---|---|
| GitHub Issues | Task tracking, bug reports |
| GitHub Discussions | Technical discussions |
| Google Colab | Collaborative training |

---

## 16. Glosarium

| Istilah | Definisi |
|---|---|
| **VQC** | Variational Quantum Classifier - model quantum dengan circuit terparameterisasi |
| **Qubit** | Unit informasi kuantum (dapat dalam superposisi) |
| **Quantum Feature Map** | Encoding data klasik ke quantum states |
| **Ansatz** | Template circuit terparameterisasi |
| **COBYLA** | Constrained Optimization BY Linear Approximations |
| **Barren Plateau** | Gradien mendekati nol saat training terlalu dalam |
| **PCA** | Principal Component Analysis |
| **Flask** | Python web framework ringan |
| **Cloud Run** | Google Cloud serverless container platform |
| **Docker** | Containerization platform |
| **Gunicorn** | Python WSGI HTTP server untuk production |
| **Pickle** | Python serialization format untuk model storage |
| **DASS-21** | Depression Anxiety Stress Scales |
| **PoC** | Proof of Concept |
| **WCAG** | Web Content Accessibility Guidelines |

---

## 17. Appendix: Perubahan dari BRD v1.0

### 17.1 Summary of Changes

| Section | v1.0 | v2.0 | Change Type |
|---|---|---|---|
| Scope | QML PoC only | QML + Web + Cloud | Major expansion |
| Web UI | Not present | Flask-based | New addition |
| Deployment | Colab only | Cloud Run | New addition |
| Data | Synthetic only | Real datasets + synthetic | Expanded |
| Output | Notebook | Web browser | New delivery |
| Architecture | Simple pipeline | 3-tier (UI/API/Model) | New structure |

### 17.2 Issues Fixed from Audit

| Issue (from AUDIT_REPORT_BRD.md) | v2.0 Status |
|---|---|
| VQC Silent Fallback | ✅ Fallback explicitly documented |
| Missing scipy | ✅ Added to requirements |
| Both Qiskit & PennyLane | ✅ Qiskit primary, PennyLane optional |
| No real dataset loader | ✅ Real CSV datasets added |
| Missing deliverables | ✅ All deliverables tracked |

### 17.3 New Additions

1. **Web Application Layer**: Complete Flask app with templates
2. **Docker Configuration**: Multi-stage build optimized for Cloud Run
3. **Cloud Deployment Guide**: Step-by-step deploy instructions
4. **User Entry Storage**: JSON-based persistence
5. **Weekly Report**: Data aggregation and visualization
6. **Frontend Components**: React-like structure with vanilla JS

### 17.4 Version History

| Version | Date | Changes |
|---|---|---|
| 1.0 | Prior | Initial QML PoC BRD |
| 1.1 | 2026-06-01 | Audit report generated |
| 2.0 | 2026-06-04 | Full revision with web + cloud |

---

*— Akhir Dokumen BRD Quantum Mind v2.0 —*
*Document ID: BRD_Quantum_Mind_v2.0*
*Last Updated: 2026-06-04*