# BUSINESS REQUIREMENTS DOCUMENT (BRD)
## Quantum Mind – Prediksi Tingkat Stres Menggunakan Quantum Machine Learning (QML)

---

| Atribut | Detail |
|---|---|
| **Nama Proyek** | Quantum Mind |
| **Versi Dokumen** | 1.0 (Draft Awal) |
| **Teknologi Utama** | Qiskit / PennyLane, Python 3.8+ |
| **Environment** | Visual Studio Code (VS Code) |
| **Status** | Untuk Ditinjau |

---

## Daftar Isi

1. [Ringkasan Eksekutif](#1-ringkasan-eksekutif)
2. [Tujuan Proyek](#2-tujuan-proyek)
3. [Ruang Lingkup Proyek](#3-ruang-lingkup-proyek)
4. [Kebutuhan Data](#4-kebutuhan-data)
5. [Kebutuhan Teknis & Infrastruktur](#5-kebutuhan-teknis--infrastruktur)
6. [Metodologi & Alur Kerja](#6-metodologi--alur-kerja)
7. [Kriteria Keberhasilan](#7-kriteria-keberhasilan)
8. [Risiko & Mitigasi](#8-risiko--mitigasi)
9. [Deliverables](#9-deliverables)
10. [Estimasi Timeline](#10-estimasi-timeline)
11. [Platform yang Digunakan](#11-platform-yang-digunakan)
12. [Glosarium](#12-glosarium)

---

## 1. Ringkasan Eksekutif

Proyek **Quantum Mind** bertujuan membangun model Machine Learning berbasis komputasi kuantum untuk memprediksi tingkat stres atau risiko burnout pada individu.

Dengan memanfaatkan **Parameterized Quantum Circuits (Variational Quantum Classifier / VQC)**, proyek ini mengeksplorasi potensi *quantum advantage* dalam memproses pola data fisiologis dan psikologis yang kompleks dibandingkan algoritma klasik tradisional.

> **Output akhir proyek ini adalah Proof of Concept (PoC)** — bukan aplikasi produksi siap pakai.

| Aspek | Detail |
|---|---|
| Tujuan Utama | Klasifikasi tingkat stres: Normal / Stressed |
| Pendekatan | Hybrid Classical-Quantum Machine Learning |
| Simulator | Lokal (tidak memerlukan hardware kuantum nyata) |
| Target Pengguna | Psikolog, Psikiater, HR Perusahaan |

---

## 2. Tujuan Proyek

### 2.1 Tujuan Utama

Membangun model klasifikasi biner/multikelas yang mampu memprediksi tingkat stres **(Normal, Sedang, Tinggi)** berdasarkan data input metrik individu.

### 2.2 Tujuan Teknis

| No. | Tujuan Teknis | Keterangan |
|---|---|---|
| 1 | Arsitektur Hybrid Classical-Quantum | Dibangun dalam VS Code menggunakan Python |
| 2 | Implementasi VQC | Variational Quantum Classifier dengan simulator lokal |
| 3 | Perbandingan performa | QML vs model klasik (Random Forest / SVM) |
| 4 | Encoding data klasik | PCA + Quantum Feature Map (4–8 qubit) |
| 5 | Evaluasi metrik | Accuracy, Precision, Recall, F1-Score |

### 2.3 Tujuan Bisnis / Riset

- Membuka jalur bagi alat diagnostik presisi untuk profesional kesehatan mental (Psikolog / Psikiater)
- Mendukung departemen HR perusahaan dalam mendeteksi risiko burnout karyawan secara dini
- Menghasilkan bukti ilmiah (Proof of Concept) tentang penerapan komputasi kuantum di bidang kesehatan mental

---

## 3. Ruang Lingkup Proyek

### 3.1 Yang Termasuk Dalam Scope ✅

| Aktivitas | Deskripsi Detail |
|---|---|
| Pengumpulan Dataset | Dataset publik: kuesioner DASS-21, pola tidur, detak jantung |
| Preprocessing Data | Pembersihan data, normalisasi nilai numerik (scaling 0–1 atau −1 ke 1) |
| Reduksi Dimensi | PCA untuk menyesuaikan jumlah qubit (4–8 qubit) |
| Quantum Feature Map | Encoding data klasik ke quantum states via rotation gates |
| Training VQC | Melatih Variational Quantum Classifier menggunakan simulator lokal |
| Evaluasi Model | Accuracy, Precision, Recall, F1-Score |
| Perbandingan Baseline | QML vs Random Forest / SVM |

### 3.2 Yang Tidak Termasuk Dalam Scope ❌

| Item | Alasan Dikecualikan |
|---|---|
| Hardware Kuantum Nyata | Biaya tinggi; fokus pada simulator lokal untuk fase awal |
| Aplikasi Web / Mobile | Hanya pemodelan backend dan PoC |
| Deployment ke Produksi | Direncanakan untuk fase pengembangan berikutnya |
| Integrasi Database Real-time | Data diambil dari dataset statis |

---

## 4. Kebutuhan Data

### 4.1 Data Fisiologis (Opsional)

| Fitur | Tipe Data | Satuan | Keterangan |
|---|---|---|---|
| Jam Tidur per Hari | Numerik | Jam | Rata-rata jam tidur harian |
| Detak Jantung Istirahat | Numerik | BPM | Average resting heart rate |
| Tingkat Aktivitas Fisik | Kategorikal/Numerik | Level/Langkah | Rendah / Sedang / Tinggi |

### 4.2 Data Psikologis

| Fitur | Tipe Data | Sumber | Keterangan |
|---|---|---|---|
| Skor PSS | Numerik | Perceived Stress Scale | Skala 0–40; semakin tinggi = lebih stres |
| Skor DASS-21 | Numerik | Depression Anxiety Stress Scale | Sub-skala stres tervalidasi klinis |
| Metrik Kebiasaan Harian | Numerik | Self-report | Konsumsi kafein, screen time, dll. |

### 4.3 Label Target (Output)

| Nilai Label | Kategori | Deskripsi |
|---|---|---|
| `0` | Normal | Tidak menunjukkan tanda stres signifikan |
| `1` | Stressed | Menunjukkan indikator stres yang perlu perhatian |

### 4.4 Rekomendasi Dataset Publik

| Dataset | Sumber | Keterangan |
|---|---|---|
| Stress-Lysis | Kaggle / UCI | Data psikologis + fisiologis berlabel |
| WESAD | UCI Repository | Wearable Stress and Affect Detection |
| DASS-21 Public Dataset | OSF / ResearchGate | Kuesioner tervalidasi skala internasional |
| Sleep Health & Lifestyle | Kaggle | Pola tidur + gaya hidup dengan label stres |

---

## 5. Kebutuhan Teknis & Infrastruktur

### 5.1 Environment Pengembangan

| Komponen | Spesifikasi | Keterangan |
|---|---|---|
| IDE | Visual Studio Code | Dengan ekstensi Python + Jupyter |
| Python | Versi 3.10+ | Disarankan untuk kompatibilitas maksimal |
| Notebook | Jupyter Notebook / JupyterLab | Eksplorasi data dan visualisasi interaktif |
| Virtual Env | `venv` atau `conda` | Isolasi dependency proyek |

### 5.2 Library Quantum (Pilih Salah Satu)

| Library | Developer | Keunggulan | Rekomendasi |
|---|---|---|---|
| **Qiskit** | IBM | Populer, komunitas besar, dokumentasi lengkap | Untuk pemula di QML |
| **PennyLane** | Xanadu | Dioptimalkan untuk QML, integrasi PyTorch/TensorFlow | Untuk integrasi ML lebih dalam |

### 5.3 Library Klasik

```
scikit-learn >= 1.0     # Preprocessing, model baseline, metrik evaluasi
pandas >= 1.3           # Manipulasi data tabular
numpy >= 1.21           # Operasi numerik dan array
matplotlib >= 3.4       # Visualisasi data
seaborn >= 0.11         # Visualisasi statistik
scipy >= 1.7            # Operasi statistik tambahan
```

### 5.4 Spesifikasi Hardware

| Komponen | Minimum | Rekomendasi |
|---|---|---|
| RAM | 8 GB | 16 GB (untuk simulasi >6 qubit) |
| CPU | Dual-core 2.0 GHz | Quad-core 2.5 GHz+ |
| Storage | 5 GB free | SSD 20 GB free |
| OS | Windows 10 / macOS 11 / Ubuntu 20.04 | OS 64-bit terbaru |

---

## 6. Metodologi & Alur Kerja

Pipeline Hybrid Classical-Quantum terdiri dari **6 tahap utama**:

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
[5] Loss Calculation → Classical Optimizer (COBYLA/Adam)
    ↓
[6] Iterasi hingga konvergen
    ↓
Evaluasi Akhir (Accuracy, F1-Score, Confusion Matrix)
```

### Detail Setiap Tahap

| Tahap | Nama | Aktivitas Utama | Output |
|---|---|---|---|
| 1 | Persiapan Data Klasik | Load dataset, handling missing values, normalisasi, PCA → n_features = n_qubits | Dataset bersih siap encode |
| 2 | State Preparation | Encode data ke quantum states via rotation gates (Angle/Amplitude Embedding) | Quantum circuit siap input |
| 3 | Parameterized Circuit (Ansatz) | Buat lapisan variational circuit dengan parameter theta + entanglement (CNOT gates) | Circuit terparameterisasi |
| 4 | Measurement | Ukur expectation value qubit terakhir (Pauli-Z operator) sebagai prediksi probabilitas | Nilai klasik (0 hingga 1) |
| 5 | Hybrid Optimization | Hitung loss (Binary Cross-Entropy), optimizer perbarui parameter theta iteratif | Model terkonvergensi |
| 6 | Evaluasi & Perbandingan | Hitung semua metrik; bandingkan QML vs RF vs SVM | Laporan performa akhir |

---

## 7. Kriteria Keberhasilan

| No. | Kriteria | Indikator Terukur | Prioritas |
|---|---|---|---|
| 1 | Eksekusi kode tanpa error | Pipeline berjalan sempurna dari input hingga output | **P0 – Wajib** |
| 2 | Konvergensi model QML | Loss function turun konsisten selama training (min. 50 epoch) | **P0 – Wajib** |
| 3 | Performa kompetitif | Accuracy QML ≥ 70% atau mendekati model baseline | **P1 – Penting** |
| 4 | Reproduksibilitas | Hasil dapat direproduksi dengan `random_state` yang sama | **P1 – Penting** |
| 5 | Dokumentasi kode | Setiap fungsi memiliki docstring dan komentar jelas | **P2 – Diharapkan** |
| 6 | Visualisasi hasil | Grafik loss curve, confusion matrix, perbandingan model tersedia | **P2 – Diharapkan** |

---

## 8. Risiko & Mitigasi

| Risiko | Dampak | Kemungkinan | Strategi Mitigasi |
|---|---|---|---|
| Simulasi >8 qubit sangat lambat | Tinggi | Tinggi | Batasi qubit 4–6 untuk PoC; gunakan shots rendah |
| Dataset tidak seimbang (imbalanced) | Sedang | Sedang | Gunakan SMOTE oversampling atau `class_weight` |
| Konvergensi lambat / tidak terjadi | Tinggi | Sedang | Coba berbagai optimizer (COBYLA, SPSA, Adam); tuning learning rate |
| Barren plateau pada VQC | Tinggi | Sedang | Gunakan layered ansatz dangkal; gunakan local cost functions |
| Konflik versi library | Sedang | Rendah | Gunakan virtual environment; pin versi di `requirements.txt` |

---

## 9. Deliverables

| No. | Deliverable | Format | Deskripsi |
|---|---|---|---|
| 1 | Notebook Utama | `.ipynb` | Pipeline lengkap dari preprocessing hingga evaluasi |
| 2 | Skrip Helper | `.py` | `data_loader.py`, `quantum_circuit.py`, `evaluate.py` |
| 3 | Dataset Terproses | `.csv` | Data sudah dinormalisasi dan direduksi dimensinya |
| 4 | Requirements | `.txt` | Semua dependency beserta versinya |
| 5 | Laporan Evaluasi | `.pdf` / `.docx` | Hasil perbandingan performa QML vs model klasik |
| 6 | README | `.md` | Panduan instalasi dan cara menjalankan proyek |

### Struktur Folder Proyek yang Disarankan

```
quantum-mind/
├── data/
│   ├── raw/                  # Dataset mentah
│   └── processed/            # Dataset setelah preprocessing
├── notebooks/
│   └── quantum_mind_main.ipynb
├── src/
│   ├── data_loader.py
│   ├── quantum_circuit.py
│   ├── classical_baseline.py
│   └── evaluate.py
├── results/
│   ├── figures/              # Grafik & visualisasi
│   └── reports/              # Laporan evaluasi
├── requirements.txt
└── README.md
```

---

## 10. Estimasi Timeline

| Fase | Aktivitas | Estimasi Waktu |
|---|---|---|
| **Fase 1** | Setup environment, pengumpulan dataset, EDA | 1–2 minggu |
| **Fase 2** | Preprocessing, PCA, encoding ke quantum states | 1 minggu |
| **Fase 3** | Implementasi VQC, training awal, debugging | 2 minggu |
| **Fase 4** | Optimasi hyperparameter, perbandingan model klasik | 1 minggu |
| **Fase 5** | Evaluasi akhir, visualisasi, dokumentasi, laporan | 1 minggu |
| **Total** | | **6–7 minggu** |

---

## 11. Platform yang Digunakan

### Platform Gratis yang Direkomendasikan

| Platform | Biaya | GPU | Quantum Hardware | Kegunaan Utama |
|---|---|---|---|---|
| **Google Colab** | Gratis | ✅ | ❌ (simulator) | Training VQC & eksperimen utama |
| **IBM Quantum (Open Plan)** | Gratis (10 mnt/bln) | N/A | ✅ | Validasi di quantum hardware nyata |
| **Kaggle Notebooks** | Gratis | ✅ | ❌ (simulator) | Eksplorasi dataset |
| **VS Code Lokal** | Gratis | Tergantung PC | ❌ (simulator) | Development & debugging sehari-hari |

### Strategi Penggunaan Platform

1. **VS Code** → Tulis dan debug kode
2. **Google Colab** → Training model (lebih cepat, GPU gratis)
3. **IBM Quantum** → Validasi akhir di hardware kuantum nyata

---

## 12. Glosarium

| Istilah | Definisi |
|---|---|
| **VQC** | Variational Quantum Classifier — model quantum dengan circuit terparameterisasi yang dioptimalkan secara klasik |
| **Qubit** | Unit informasi kuantum yang dapat berada dalam superposisi (0 dan 1 secara bersamaan) |
| **Quantum Feature Map** | Proses encoding data klasik ke dalam ruang Hilbert kuantum menggunakan rotation gates |
| **Ansatz** | Template circuit kuantum terparameterisasi yang bentuknya ditentukan sebelum training |
| **Expectation Value** | Nilai rata-rata hasil pengukuran quantum observable sebagai output prediksi |
| **Barren Plateau** | Fenomena di mana gradien mendekati nol saat training VQC terlalu dalam |
| **PCA** | Principal Component Analysis — teknik reduksi dimensi untuk mengekstrak fitur paling informatif |
| **COBYLA** | Constrained Optimization BY Linear Approximations — optimizer klasik cocok untuk QML |
| **Hybrid Classical-Quantum** | Arsitektur yang menggabungkan komputer klasik (optimasi) dengan quantum circuit (komputasi) |
| **PoC** | Proof of Concept — demonstrasi awal untuk membuktikan kelayakan teknis |
| **DASS-21** | Depression Anxiety Stress Scales — kuesioner psikologis tervalidasi klinis internasional |
| **SMOTE** | Synthetic Minority Over-sampling Technique — metode untuk menangani dataset tidak seimbang |

---

*— Akhir Dokumen BRD Quantum Mind v1.0 —*
