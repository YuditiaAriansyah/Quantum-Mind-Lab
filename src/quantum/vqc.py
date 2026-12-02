import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit import ParameterVector, Parameter
from qiskit.circuit.library import ZZFeatureMap, TwoLocal
from qiskit_machine_learning.algorithms import VQC
from qiskit.primitives import StatevectorSampler as Sampler
from typing import Optional, List, Tuple, Callable
import warnings

warnings.filterwarnings('ignore')


class QuantumCircuitBuilder:
    """Builder for hybrid quantum-classical circuits."""

    def __init__(self, n_qubits: int, n_layers_ansatz: int = 2,
                 embedding_type: str = 'angle',
                 ansatz_type: str = 'two_local',
                 entanglement: str = 'linear'):
        self.n_qubits = n_qubits
        self.n_layers_ansatz = n_layers_ansatz
        self.embedding_type = embedding_type
        self.ansatz_type = ansatz_type
        self.entanglement = entanglement

    def build_circuit(self, n_features: int) -> QuantumCircuit:
        """Build complete VQC circuit."""
        qc = QuantumCircuit(self.n_qubits)

        feature_params = ParameterVector('features', length=n_features)
        ansatz_params = ParameterVector('ansatz', length=self.n_layers_ansatz * self.n_qubits * 2)

        if self.embedding_type == 'angle':
            for i in range(min(n_features, self.n_qubits)):
                qc.ry(feature_params[i], i)

        elif self.embedding_type == 'amplitude':
            norm = np.linalg.norm([feature_params[i] for i in range(n_features)])
            if norm > 0:
                for i in range(min(n_features, self.n_qubits)):
                    qc.ry(feature_params[i] / norm * np.pi, i)

        for layer in range(self.n_layers_ansatz):
            for i in range(self.n_qubits):
                qc.ry(ansatz_params[layer * self.n_qubits + i], i)
                qc.rz(ansatz_params[layer * self.n_qubits + self.n_qubits + i], i)

            if self.entanglement == 'linear':
                for i in range(self.n_qubits - 1):
                    qc.cx(i, i + 1)
            elif self.entanglement == 'circular':
                for i in range(self.n_qubits - 1):
                    qc.cx(i, i + 1)
                qc.cx(self.n_qubits - 1, 0)

        return qc

    def get_n_parameters(self, n_features: int) -> int:
        """Get total number of trainable parameters."""
        ansatz_params = self.n_layers_ansatz * self.n_qubits * 2
        return ansatz_params


class VQCClassifier:
    """Variational Quantum Classifier implementation."""

    def __init__(self, n_qubits: int = 4, n_layers_ansatz: int = 2,
                 embedding_type: str = 'angle',
                 ansatz_type: str = 'two_local',
                 entanglement: str = 'linear',
                 shots: int = 1024,
                 sampler: Optional[Sampler] = None):
        self.n_qubits = n_qubits
        self.n_layers_ansatz = n_layers_ansatz
        self.embedding_type = embedding_type
        self.ansatz_type = ansatz_type
        self.entanglement = entanglement
        self.shots = shots
        self.sampler = sampler
        self._circuit_builder = None
        self._vqc = None
        self._is_fitted = False
        self._history = {'loss': [], 'accuracy': []}

    def _create_feature_map(self, n_features: int) -> QuantumCircuit:
        """Create feature map circuit.

        'angle' (default) encodes each feature as RY(x_i) on its own qubit.
        ZZFeatureMap gave a flat loss landscape on the stress data (VQC stuck at
        ~50/50 output), so it is only used for other embedding types.
        """
        if self.embedding_type == 'angle':
            x = ParameterVector('x', n_features)
            qc = QuantumCircuit(n_features)
            for i in range(n_features):
                qc.ry(x[i], i)
            return qc
        return ZZFeatureMap(feature_dimension=n_features, reps=1)

    def _create_ansatz(self) -> QuantumCircuit:
        """Create ansatz circuit."""
        return TwoLocal(
            num_qubits=self.n_qubits,
            reps=self.n_layers_ansatz,
            rotation_blocks=['ry', 'rz'],
            entanglement=self.entanglement
        )

    def _create_circuit(self, x: np.ndarray, parameters: np.ndarray) -> QuantumCircuit:
        """Create single VQC circuit for one sample."""
        n_features = len(x)

        feature_map = QuantumCircuit(self.n_qubits)
        for i in range(min(n_features, self.n_qubits)):
            feature_map.ry(Parameter(f'x_{i}'), i)

        ansatz = TwoLocal(
            num_qubits=self.n_qubits,
            reps=self.n_layers_ansatz,
            rotation_blocks=['ry', 'rz'],
            entanglement=self.entanglement
        )

        bound_ansatz = ansatz.assign_parameters(parameters)

        qc = feature_map.compose(bound_ansatz)

        return qc

    def fit(self, X_train: np.ndarray, y_train: np.ndarray,
            maxiter: int = 100, learning_rate: float = 0.05) -> dict:
        """Train the VQC model."""
        print(f"Training VQC with {self.n_qubits} qubits, {self.n_layers_ansatz} layers...")
        print(f"Training samples: {len(X_train)}")

        n_features = X_train.shape[1]
        feature_map = self._create_feature_map(n_features)
        ansatz = self._create_ansatz()

        total_params = ansatz.num_parameters
        print(f"Number of parameters: {total_params}")

        def callback(current_weights, objective_value):
            self._history['loss'].append(objective_value)

        try:
            # Must be qiskit_machine_learning's own optimizer: VQC only fires the
            # callback (loss history) for its SciPyOptimizer subclasses.
            from qiskit_machine_learning.optimizers import COBYLA
            from qiskit_machine_learning.primitives import QMLSampler

            initial_point = np.random.uniform(0, 2 * np.pi, total_params)

            self._vqc = VQC(
                feature_map=feature_map,
                ansatz=ansatz,
                optimizer=COBYLA(maxiter=maxiter),
                callback=callback,
                # exact probabilities by default: shot noise stalls COBYLA early
                sampler=QMLSampler() if self.sampler is None else self.sampler
            )

            self._vqc.fit(X_train, y_train)
            self._is_fitted = True

            if self._history['loss']:
                print(f"Training completed! Final loss: {self._history['loss'][-1]:.4f}")
            else:
                print("Training completed. (Note: Loss tracking via callback not available with COBYLA)")

        except Exception as e:
            import traceback
            print(f"Training error: {type(e).__name__}: {e}")
            traceback.print_exc()
            print("WARNING: VQC training failed. Model will not produce valid predictions.")
            print("Please check:")
            print("  1. Qiskit installation is correct")
            print("  2. Sufficient memory is available")
            print("  3. Try reducing n_qubits or n_layers")
            raise RuntimeError(f"VQC training failed: {e}") from e

        return self._history

    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions using trained VQC."""
        if not self._is_fitted or self._vqc is None:
            raise RuntimeError("Model not fitted. Call fit() first.")

        try:
            predictions = self._vqc.predict(X)
            return predictions
        except Exception as e:
            raise RuntimeError(f"VQC prediction failed: {e}") from e

    def score(self, X: np.ndarray, y: np.ndarray) -> float:
        """Calculate accuracy score."""
        predictions = self.predict(X)
        accuracy = np.mean(predictions == y)
        return accuracy

    def get_history(self) -> dict:
        """Return training history."""
        return self._history

    def save(self, filepath: str):
        """Save model parameters."""
        import json
        model_data = {
            'n_qubits': self.n_qubits,
            'n_layers_ansatz': self.n_layers_ansatz,
            'embedding_type': self.embedding_type,
            'ansatz_type': self.ansatz_type,
            'entanglement': self.entanglement,
            'history': self._history
        }
        with open(filepath, 'w') as f:
            json.dump(model_data, f)
        print(f"Model saved to {filepath}")

    @classmethod
    def load(cls, filepath: str) -> 'VQCClassifier':
        """Load model from file."""
        import json
        with open(filepath, 'r') as f:
            model_data = json.load(f)

        model = cls(
            n_qubits=model_data['n_qubits'],
            n_layers_ansatz=model_data['n_layers_ansatz'],
            embedding_type=model_data['embedding_type'],
            ansatz_type=model_data['ansatz_type'],
            entanglement=model_data['entanglement']
        )
        model._history = model_data['history']
        model._is_fitted = True

        return model