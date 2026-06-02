import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit import ParameterVector
from typing import Optional, List


class AngleEmbedding:
    """Angle embedding for quantum feature mapping."""

    def __init__(self, n_qubits: int, feature_dim: Optional[int] = None):
        self.n_qubits = n_qubits
        self.feature_dim = feature_dim or n_qubits

    def build(self, features: np.ndarray) -> QuantumCircuit:
        """Build quantum circuit with angle embedding."""
        n_features = min(len(features), self.n_qubits)
        qc = QuantumCircuit(self.n_qubits)

        for i in range(n_features):
            qc.ry(features[i], i)

        if len(features) > self.n_qubits:
            print(f"Warning: {len(features) - self.n_qubits} features truncated (using {self.n_qubits} qubits)")

        return qc

    def __call__(self, features: np.ndarray) -> QuantumCircuit:
        return self.build(features)


class AmplitudeEmbedding:
    """Amplitude embedding for quantum feature mapping."""

    def __init__(self, n_qubits: int, normalize: bool = True):
        self.n_qubits = n_qubits
        self.normalize = normalize
        self.n_features = 2 ** n_qubits

    def build(self, features: np.ndarray) -> QuantumCircuit:
        """Build quantum circuit with amplitude embedding."""
        qc = QuantumCircuit(self.n_qubits)

        features_normalized = features / np.linalg.norm(features) if self.normalize else features

        if len(features_normalized) < self.n_features:
            features_normalized = np.pad(
                features_normalized,
                (0, self.n_features - len(features_normalized)),
                mode='constant'
            )
        elif len(features_normalized) > self.n_features:
            features_normalized = features_normalized[:self.n_features]

        qc.initialize(features_normalized, range(self.n_qubits))

        return qc

    def __call__(self, features: np.ndarray) -> QuantumCircuit:
        return self.build(features)


class FeatureMapBuilder:
    """Builder class for creating feature maps."""

    def __init__(self, n_qubits: int, embedding_type: str = 'angle'):
        self.n_qubits = n_qubits
        self.embedding_type = embedding_type.lower()

    def build(self, features: np.ndarray) -> QuantumCircuit:
        """Build feature map circuit."""
        if self.embedding_type == 'angle':
            return AngleEmbedding(self.n_qubits).build(features)
        elif self.embedding_type == 'amplitude':
            return AmplitudeEmbedding(self.n_qubits).build(features)
        else:
            raise ValueError(f"Unknown embedding type: {self.embedding_type}")


def create_feature_map(n_qubits: int, features: np.ndarray,
                       embedding_type: str = 'angle') -> QuantumCircuit:
    """Create a feature map circuit for quantum embedding.

    Args:
        n_qubits: Number of qubits to use
        features: Classical feature values to embed
        embedding_type: Type of embedding ('angle' or 'amplitude')

    Returns:
        Quantum circuit with embedded features
    """
    builder = FeatureMapBuilder(n_qubits, embedding_type)
    return builder.build(features)


class CustomFeatureMap:
    """Custom feature map with rotations on all qubits."""

    def __init__(self, n_qubits: int):
        self.n_qubits = n_qubits

    def build(self, features: np.ndarray) -> QuantumCircuit:
        """Build custom feature map with RX, RY, RZ rotations."""
        qc = QuantumCircuit(self.n_qubits)
        n_features = len(features)

        for i in range(self.n_qubits):
            idx = i % n_features
            qc.ry(features[idx], i)

            idx = (i + 1) % n_features
            qc.rz(features[idx], i)

        return qc


def create_multi_layer_feature_map(features: np.ndarray, n_qubits: int,
                                   n_layers: int = 2) -> QuantumCircuit:
    """Create multi-layer feature map with entanglement."""
    qc = QuantumCircuit(n_qubits)
    n_features = len(features)

    for layer in range(n_layers):
        for i in range(n_qubits):
            idx = (layer * n_qubits + i) % n_features
            qc.ry(features[idx], i)

            idx = (layer * n_qubits + i + 1) % n_features
            qc.rz(features[idx], i)

        for i in range(n_qubits - 1):
            qc.cx(i, i + 1)

        if n_qubits > 2:
            qc.cx(n_qubits - 1, 0)

    return qc