# Quantum Mind – Stress Level Prediction using QML

Proyek **Quantum Mind** bertujuan membangun model Machine Learning berbasis komputasi kuantum untuk memprediksi tingkat stres atau risiko burnout pada individu.

> **Output akhir proyek ini adalah Proof of Concept (PoC)** — bukan aplikasi produksi siap pakai.

##身在

| Aspek | Detail |
|---|---|
| Tujuan Utama | Klasifikasi tingkat stres: Normal (0) / Stressed (1) |
| Pendekatan | Hybrid Classical-Quantum Machine Learning |
| Simulator | Lokal (Qiskit Aer) atau IBM Quantum |
| Target Pengguna | Psikolog, Psikiater, HR Perusahaan |

## Struktur Proyek

```
Quantum_Lab/
├── BRD.md                          # Business Requirements Document (Bahasa Indonesia)
├── BRD_Quantum_Mind.md             # Business Requirements Document v1.0
├── AUDIT_REPORT_BRD.md             # Audit report terhadap BRD
├── requirements.txt                # Python dependencies
├── .vscode/                        # VS Code settings
│   ├── settings.json
│   └── launch.json
├── data/                          # Dataset storage
│   └── README.md
├── docs/                          # Documentation
│   ├── architecture.md
│   └── methodology.md
├── notebooks/                      # Jupyter notebooks
│   ├── 01_data_exploration.ipynb
│   ├── 02_quantum_embedding.ipynb
│   ├── 03_vqc_training.ipynb
│   ├── 04_model_comparison.ipynb
│   └── Quantum_Mind_VQC_Colab.ipynb  # Google Colab notebook
├── results/                        # Training results
│   └── README.md
├── models/                         # Saved models
│   └── README.md
└── src/                           # Source code
    ├── __init__.py
    ├── data/                      # Data processing
    │   ├── __init__.py
    │   ├── preprocessing.py       # Data cleaning, normalization, PCA
    │   └── dataset.py            # StressDataset class
    ├── quantum/                  # Quantum circuits
    │   ├── __init__.py
    │   ├── feature_map.py        # Angle & Amplitude embedding
    │   ├── ansatz.py             # Variational ansatz circuits
    │   └── vqc.py                # Variational Quantum Classifier
    └── models/                   # ML models
        ├── __init__.py
        ├── classical_ml.py       # Baseline models (RF, SVM, LR, GB, MLP)
        ├── train_vqc.py          # VQC training script
        ├── train_classical.py    # Classical training script
        └── compare_models.py      # QML vs Classical comparison
```

## Quick Start

### Local Development (VS Code)

```bash
# Install dependencies
pip install -r requirements.txt

# Run VQC training
python src/models/train_vqc.py

# Run classical baseline training
python src/models/train_classical.py

# Compare QML vs Classical models
python src/models/compare_models.py
```

### Google Colab

Buka `notebooks/Quantum_Mind_VQC_Colab.ipynb` di Google Colab untuk training dengan GPU gratis.

### IBM Quantum (Optional)

1. Dapatkan token dari https://quantum.ibm.com/
2. Masukkan token di Colab notebook
3. Set `use_real_hardware=True`

## Kebutuhan Sistem

| Komponen | Minimum | Rekomendasi |
|---|---|---|
| RAM | 8 GB | 16 GB |
| CPU | Dual-core 2.0 GHz | Quad-core 2.5 GHz+ |
| Python | 3.8+ | 3.10+ |

## Metodologi

Pipeline Hybrid Classical-Quantum 6 tahap:

```
Input Data
    ↓
[1] Preprocessing (Normalisasi + PCA)
    ↓
[2] Quantum Encoding (Angle/Amplitude Embedding)
    ↓
[3] Parameterized Quantum Circuit / Ansatz
    ↓
[4] Measurement (Expectation Value Pauli-Z)
    ↓
[5] Loss Calculation → Classical Optimizer (COBYLA)
    ↓
[6] Iterasi hingga konvergen
    ↓
Evaluasi Akhir (Accuracy, F1-Score, Confusion Matrix)
```

## Dokumentasi

- [BRD.md](BRD.md) - Business Requirements Document (Bahasa Indonesia)
- [BRD_Quantum_Mind.md](BRD_Quantum_Mind.md) - Business Requirements Document v1.0
- [AUDIT_REPORT_BRD.md](AUDIT_REPORT_BRD.md) - Audit report
- [docs/](docs/) - Dokumentasi teknis

## Logging

Quantum Mind uses structured JSON logging for monitoring and debugging.

### Log Format

All logs are stored in `web_app/logs/` as JSON lines:

```json
{
  "timestamp": "2026-06-04T10:30:00.123456+00:00",
  "level": "INFO",
  "message": "Request completed: 200",
  "request_id": "uuid-v4-string",
  "method": "POST",
  "endpoint": "/api/predict",
  "user_id": "hashed-user-id",
  "ip_hash": "hashed-ip-address",
  "duration_ms": 45.23
}
```

### Log Levels

| Level | Usage |
|-------|-------|
| INFO | Every request with endpoint + response time |
| WARNING | Validation errors, model fallback triggered |
| ERROR | Exceptions, model load failures |
| CRITICAL | Database connection failure, 3+ consecutive errors |

### Log Files

| File | Description |
|------|-------------|
| `quantum_mind.log` | All application logs (rotated) |
| `error_log.txt` | Consecutive error alerts (3+ errors) |
| `startup_errors.txt` | Model load failures on startup |

### API Endpoints

- `GET /health` - Basic health check
- `GET /health/detailed` - Detailed health with 24h stats
- `GET /api/stats` - Performance metrics

### Performance Metrics

The following metrics are tracked in memory:

- `total_predictions` - Total predictions served
- `avg_prediction_latency_ms` - Average prediction latency
- `model_fallback_rate` - % using RF instead of VQC
- `error_rate` - % of requests that failed
- `consecutive_errors` - Current consecutive error count

## Lisensi

MIT License
