# Quantum Mind - Methodology

## Project Workflow

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Phase 1  │───▶│   Phase 2  │───▶│   Phase 3  │───▶│   Phase 4  │
│   Setup    │    │   Data     │    │   Quantum  │    │   Training  │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
                                              │
                                              ▼
                                        ┌─────────────┐
                                        │   Phase 5  │
                                        │ Comparison │
                                        └─────────────┘
```

## Detailed Methodology

### Phase 1: Setup

1. Install Python 3.8+
2. Create virtual environment
3. Install requirements: `pip install -r requirements.txt`
4. Configure VS Code settings
5. Verify Qiskit installation

### Phase 2: Data Preparation

#### 2.1 Data Loading

```python
from src.data.dataset import StressDataset

# Load from CSV
dataset = StressDataset.load('data/stress_data.csv')

# Or generate synthetic
dataset = StressDataset.from_synthetic(n_samples=1000, n_features=8)
```

#### 2.2 Preprocessing Pipeline

```
Raw Data
   │
   ▼
┌──────────────────┐
│ Handle Missing   │  → Mean/Median imputation
│ Values           │
└──────────────────┘
   │
   ▼
┌──────────────────┐
│ Normalization    │  → MinMax [0,1] or Standard
└──────────────────┘
   │
   ▼
┌──────────────────┐
│ PCA Reduction    │  → Reduce to n_features
└──────────────────┘
   │
   ▼
┌──────────────────┐
│ Train/Val/Test   │  → 70/15/15 split
│ Split            │
└──────────────────┘
   │
   ▼
Ready Data
```

### Phase 3: Quantum Circuit Design

#### 3.1 Feature Map Selection

**Angle Embedding:**
- Rotates each qubit based on classical feature value
- Suitable when n_features ≤ n_qubits
- Formula: `RY(feature[i], qubit[i])`

**Amplitude Embedding:**
- Encodes classical vector as quantum state amplitudes
- Requires 2^n_qubits amplitude values
- More expressive but computationally expensive

#### 3.2 Ansatz Selection

**Two-Local Ansatz:**
- Single-qubit rotations (RY, RZ)
- Linear/circular entanglement
- Parameters: `n_qubits * n_layers * 2`

**Strongly Entangled Ansatz:**
- RX, RY, RZ rotations
- Full/cicular entanglement
- Parameters: `n_qubits * n_layers * 3`

### Phase 4: VQC Training

#### 4.1 Hybrid Classical-Quantum Loop

```
┌─────────────────────────────────────────────────────────────────┐
│                      TRAINING LOOP                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌───────────────┐                                             │
│  │ Classical     │                                             │
│  │ Computer      │                                             │
│  └───────┬───────┘                                             │
│          │ parameter_vector                                    │
│          ▼                                                     │
│  ┌───────────────┐                                             │
│  │ Quantum       │                                             │
│  │ Circuit       │───── Execute on Simulator ────▶ Measurement  │
│  │               │                                    │        │
│  └───────────────┘                                    ▼        │
│                                              ┌──────────────┐  │
│                                              │ Expectation  │  │
│                                              │ Values       │  │
│                                              └──────┬───────┘  │
│                                                     │          │
│          ◀─────────────── Cost Function ◀──────────┘          │
│                                                     │          │
│          ┌───────────────┐                          │          │
│          │ Optimizer     │◀──────────────────────────┘          │
│          │ (COBYLA/SPSA) │                                     │
│          └───────┬───────┘                                     │
│                  │ updated_parameters                          │
│          ◀───────┘                                              │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

#### 4.2 Loss Function

Binary Cross-Entropy:
```
L = -1/N * Σ [y * log(pred) + (1-y) * log(1-pred)]
```

#### 4.3 Optimizer

Use COBYLA (Constrained Optimization By Linear Approximation) or SPSA (Simultaneous Perturbation Stochastic Approximation) for gradient-free optimization.

### Phase 5: Model Comparison

#### 5.1 Classical Baselines

| Model | Configuration | Expected Strength |
|-------|--------------|-------------------|
| Random Forest | n_estimators=100, max_depth=10 | Handles non-linear relationships |
| SVM | kernel='rbf', C=1.0 | Good for small datasets |
| Gradient Boosting | n_estimators=100, lr=0.1 | High accuracy |
| MLP | hidden_layers=(64,32) | Deep feature learning |

#### 5.2 Evaluation Metrics

- **Accuracy**: (TP + TN) / Total
- **Precision**: TP / (TP + FP)
- **Recall**: TP / (TP + FN)
- **F1-Score**: 2 * (Precision * Recall) / (Precision + Recall)

#### 5.3 Comparison Criteria

A QML model is considered successful if:
1. Training converges (loss decreases consistently)
2. Accuracy approaches within 5% of best classical model
3. Demonstrates quantum advantage on specific data patterns

## Quantum Advantage Considerations

### When QML Might Excel

1. **High-dimensional feature spaces**: Quantum circuits can naturally handle exponential feature spaces
2. **Specific data patterns**: When data has quantum-like correlations
3. **Feature entanglement**: Quantum naturally captures feature correlations

### Current Limitations (2024)

1. **Noisy intermediate-scale quantum (NISQ)**: Limited qubits, high error rates
2. **Simulator overhead**: Classical simulation of quantum is exponentially expensive
3. **Hybrid optimization**: Classical optimizer must handle quantum-classical interface

## References

1. Cerezo et al., "Variational quantum algorithms", Nature Reviews Physics 3, 625 (2021)
2. Schuld et al., "Circuit-centric quantum classifiers", Physical Review Letters 125, 200504 (2020)
3. Havlicek et al., "Supervised learning with quantum enhanced feature spaces", Nature 567, 209 (2019)