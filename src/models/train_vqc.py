import numpy as np
import sys
import os
from typing import Optional, Dict, Any

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.quantum.vqc import VQCClassifier
from src.data.dataset import StressDataset, create_train_val_test_split


def train_vqc_model(X_train: np.ndarray, y_train: np.ndarray,
                     X_val: Optional[np.ndarray] = None,
                     y_val: Optional[np.ndarray] = None,
                     n_qubits: int = 4,
                     n_layers: int = 2,
                     maxiter: int = 100,
                     learning_rate: float = 0.05,
                     embedding_type: str = 'angle',
                     ansatz_type: str = 'two_local',
                     entanglement: str = 'linear',
                     verbose: bool = True) -> Dict[str, Any]:
    """Train VQC model with specified parameters.

    Args:
        X_train: Training features
        y_train: Training labels
        X_val: Validation features (optional)
        y_val: Validation labels (optional)
        n_qubits: Number of qubits
        n_layers: Number of ansatz layers
        maxiter: Maximum optimizer iterations
        learning_rate: Learning rate (placeholder for optimizer)
        embedding_type: Feature embedding type
        ansatz_type: Ansatz circuit type
        entanglement: Entanglement pattern
        verbose: Print training progress

    Returns:
        Dictionary with model and training history
    """
    if verbose:
        print("=" * 50)
        print("VQC Training - Quantum Mind Project")
        print("=" * 50)
        print(f"Configuration:")
        print(f"  - Qubits: {n_qubits}")
        print(f"  - Ansatz layers: {n_layers}")
        print(f"  - Embedding type: {embedding_type}")
        print(f"  - Entanglement: {entanglement}")
        print(f"  - Max iterations: {maxiter}")
        print("-" * 50)

    model = VQCClassifier(
        n_qubits=n_qubits,
        n_layers_ansatz=n_layers,
        embedding_type=embedding_type,
        ansatz_type=ansatz_type,
        entanglement=entanglement,
        shots=1024
    )

    history = model.fit(X_train, y_train, maxiter=maxiter, learning_rate=learning_rate)

    if verbose:
        print("-" * 50)
        print(f"Training completed!")
        print(f"Final loss: {history['loss'][-1]:.4f}")

        if X_val is not None and y_val is not None:
            val_accuracy = model.score(X_val, y_val)
            print(f"Validation accuracy: {val_accuracy:.4f}")

    return {
        'model': model,
        'history': history,
        'config': {
            'n_qubits': n_qubits,
            'n_layers': n_layers,
            'embedding_type': embedding_type,
            'ansatz_type': ansatz_type,
            'entanglement': entanglement,
            'maxiter': maxiter
        }
    }


def main():
    """Run VQC training with sample data."""
    print("Generating synthetic stress dataset...")

    dataset = StressDataset.from_synthetic(n_samples=500, n_features=4, random_state=42)
    train_dataset, val_dataset, test_dataset = create_train_val_test_split(
        dataset, test_size=0.15, val_size=0.15, random_state=42
    )

    print(f"Dataset: {dataset.summary()}")

    n_qubits = min(4, train_dataset.n_features)
    print(f"\nUsing {n_qubits} qubits for {train_dataset.n_features} features")

    results = train_vqc_model(
        X_train=train_dataset.X,
        y_train=train_dataset.y,
        X_val=val_dataset.X,
        y_val=val_dataset.y,
        n_qubits=n_qubits,
        n_layers=2,
        maxiter=100,
        verbose=True
    )

    model = results['model']
    history = results['history']

    print("\n" + "=" * 50)
    print("Testing model on held-out test set...")
    test_accuracy = model.score(test_dataset.X, test_dataset.y)
    print(f"Test accuracy: {test_accuracy:.4f}")

    model.save("D:/Yudit/Quantum_Lab/models/vqc_model.json")

    print("\nVQC Training Complete!")

    return results


if __name__ == "__main__":
    results = main()