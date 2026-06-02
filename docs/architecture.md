# Quantum Mind - Project Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        QUANTUM MIND                             │
│            Stress Level Prediction using QML                    │
└─────────────────────────────────────────────────────────────────┘
                              │
          ┌───────────────────┼───────────────────┐
          │                   │                   │
          ▼                   ▼                   ▼
    ┌──────────┐        ┌──────────┐        ┌──────────┐
    │   Data   │        │ Quantum │        │  Model   │
    │  Module  │        │ Module  │        │ Module   │
    └────┬─────┘        └────┬─────┘        └────┬─────┘
         │                   │                   │
         ▼                   ▼                   ▼
   ┌────────────┐     ┌────────────┐      ┌────────────┐
   │preprocessin│     │Feature Map│      │ Classical  │
   │  .py       │     │.py        │      │ ML         │
   │            │     │           │      │            │
   │dataset.py  │     │ansatz.py  │      │train_vqc.py│
   │            │     │           │      │            │
   │            │     │vqc.py     │      │compare_    │
   │            │     │           │      │models.py   │
   └────────────┘     └────────────┘      └────────────┘
```

## Module Descriptions

### 1. Data Module (`src/data/`)

Responsible for data loading, preprocessing, and dataset management.

- **preprocessing.py**: Data cleaning, normalization, PCA
- **dataset.py**: StressDataset class with synthetic data generation

### 2. Quantum Module (`src/quantum/`)

Handles quantum circuit construction and VQC implementation.

- **feature_map.py**: Angle and Amplitude embedding circuits
- **ansatz.py**: Variational ansatz circuits (TwoLocal, StronglyEntangled)
- **vqc.py**: Variational Quantum Classifier implementation

### 3. Model Module (`src/models/`)

Training, evaluation, and model comparison.

- **classical_ml.py**: Baseline models (RF, SVM, LR, GB, MLP)
- **train_vqc.py**: VQC training script
- **train_classical.py**: Classical model training script
- **compare_models.py**: QML vs Classical comparison

## Data Flow

```
Raw Data → Preprocessing → Feature Engineering → Model Training → Evaluation
              │                  │                    │
         Handle missing    Normalize + PCA     Train VQC + Classical
              │                  │                    │
         Split data        Embed to quantum    Compare performance
```

## Quantum Circuit Architecture

### Feature Map (Encoding)

```
Classical Data (4 features) → Quantum Feature Map → Quantum State
                                    │
                              Angle Embedding
                              or Amplitude Embedding
```

### Ansatz (Variational Circuit)

```
Quantum State → Ansatz Layers → Measurement
                      │
                RY + RZ rotations
                + CNOT entanglement
```

### Full VQC Architecture

```
Input (4 features) → Feature Map → Ansatz (2 layers) → Measurement → Output (Probability)
```

## Technology Stack

| Component | Library | Version |
|-----------|--------|---------|
| Quantum Framework | Qiskit | >= 1.0.0 |
| Classical ML | Scikit-learn | >= 1.4.0 |
| Data Processing | Pandas, NumPy | Latest |
| Visualization | Matplotlib | >= 3.8.0 |

## File Structure

```
src/
├── __init__.py
├── data/
│   ├── __init__.py
│   ├── preprocessing.py      # 150+ lines
│   └── dataset.py            # 200+ lines
├── quantum/
│   ├── __init__.py
│   ├── feature_map.py        # 150+ lines
│   ├── ansatz.py             # 150+ lines
│   └── vqc.py                # 250+ lines
└── models/
    ├── __init__.py
    ├── classical_ml.py       # 200+ lines
    ├── train_vqc.py          # 150+ lines
    ├── train_classical.py    # 150+ lines
    └── compare_models.py     # 250+ lines
```