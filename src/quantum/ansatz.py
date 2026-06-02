import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit import ParameterVector
from typing import Optional, List


class StronglyEntangledAnsatz:
    """Strongly entangled ansatz for VQC."""

    def __init__(self, n_qubits: int, n_layers: int = 2, entanglement: str = 'circular'):
        self.n_qubits = n_qubits
        self.n_layers = n_layers
        self.entanglement = entanglement
        self.n_parameters = n_qubits * n_layers * 3

    def build(self, parameters: ParameterVector) -> QuantumCircuit:
        """Build ansatz circuit with strong entanglement."""
        qc = QuantumCircuit(self.n_qubits)

        param_idx = 0
        for layer in range(self.n_layers):
            for i in range(self.n_qubits):
                qc.ry(parameters[param_idx], i)
                param_idx += 1

            for i in range(self.n_qubits):
                qc.rz(parameters[param_idx], i)
                param_idx += 1

            for i in range(self.n_qubits):
                qc.rx(parameters[param_idx], i)
                param_idx += 1

            if self.entanglement == 'circular':
                for i in range(self.n_qubits):
                    qc.cx(i, (i + 1) % self.n_qubits)
            elif self.entanglement == 'linear':
                for i in range(self.n_qubits - 1):
                    qc.cx(i, i + 1)
            elif self.entanglement == 'full':
                for i in range(self.n_qubits):
                    for j in range(i + 1, self.n_qubits):
                        qc.cx(i, j)

        return qc

    def __call__(self, parameters: ParameterVector) -> QuantumCircuit:
        return self.build(parameters)


class TwoLocalAnsatz:
    """Two-local ansatz with single-qubit rotations and entanglement."""

    def __init__(self, n_qubits: int, n_layers: int = 2,
                 rotation_gates: Optional[List[str]] = None,
                 entanglement: str = 'linear'):
        self.n_qubits = n_qubits
        self.n_layers = n_layers
        self.rotation_gates = rotation_gates or ['ry', 'rz']
        self.entanglement = entanglement
        self.n_parameters = n_qubits * n_layers * len(self.rotation_gates)

    def build(self, parameters: ParameterVector) -> QuantumCircuit:
        """Build two-local ansatz circuit."""
        qc = QuantumCircuit(self.n_qubits)

        param_idx = 0
        for layer in range(self.n_layers):
            for i in range(self.n_qubits):
                for gate in self.rotation_gates:
                    if gate == 'ry':
                        qc.ry(parameters[param_idx], i)
                    elif gate == 'rz':
                        qc.rz(parameters[param_idx], i)
                    elif gate == 'rx':
                        qc.rx(parameters[param_idx], i)
                    param_idx += 1

            if self.entanglement == 'linear':
                for i in range(self.n_qubits - 1):
                    qc.cx(i, i + 1)
            elif self.entanglement == 'reverse_linear':
                for i in range(self.n_qubits - 1, 0, -1):
                    qc.cx(i, i - 1)
            elif self.entanglement == 'circular':
                for i in range(self.n_qubits - 1):
                    qc.cx(i, i + 1)
                qc.cx(self.n_qubits - 1, 0)

        return qc

    def __call__(self, parameters: ParameterVector) -> QuantumCircuit:
        return self.build(parameters)


class EfficientSU2Ansatz:
    """Efficient SU2 ansatz for universal approximation."""

    def __init__(self, n_qubits: int, n_layers: int = 2):
        self.n_qubits = n_qubits
        self.n_layers = n_layers
        self.n_parameters = n_qubits * n_layers * 2

    def build(self, parameters: ParameterVector) -> QuantumCircuit:
        """Build Efficient SU2 ansatz."""
        qc = QuantumCircuit(self.n_qubits)

        param_idx = 0
        for layer in range(self.n_layers):
            for i in range(self.n_qubits):
                qc.u(parameters[param_idx], parameters[param_idx + 1], 0, i)
                param_idx += 2

            for i in range(self.n_qubits - 1):
                qc.cx(i, i + 1)

            qc.cx(self.n_qubits - 1, 0)

        return qc


class SimpleAnsatz:
    """Simple layered ansatz for quick experiments."""

    def __init__(self, n_qubits: int, n_layers: int = 1):
        self.n_qubits = n_qubits
        self.n_layers = n_layers
        self.n_parameters = n_qubits * n_layers

    def build(self, parameters: ParameterVector) -> QuantumCircuit:
        """Build simple ansatz circuit."""
        qc = QuantumCircuit(self.n_qubits)

        param_idx = 0
        for layer in range(self.n_layers):
            for i in range(self.n_qubits):
                qc.ry(parameters[param_idx], i)
                param_idx += 1

            for i in range(0, self.n_qubits - 1, 2):
                qc.cx(i, i + 1)

        return qc


def create_ansatz(n_qubits: int, n_layers: int = 2,
                  ansatz_type: str = 'two_local',
                  entanglement: str = 'linear') -> tuple:
    """Create an ansatz circuit and return circuit builder and parameter count.

    Args:
        n_qubits: Number of qubits
        n_layers: Number of ansatz layers
        ansatz_type: Type of ansatz ('two_local', 'strongly_entangled', 'efficient_su2', 'simple')
        entanglement: Entanglement pattern ('linear', 'circular', 'full')

    Returns:
        Tuple of (ansatz_builder, n_parameters)
    """
    if ansatz_type == 'two_local':
        ansatz = TwoLocalAnsatz(n_qubits, n_layers, entanglement=entanglement)
    elif ansatz_type == 'strongly_entangled':
        ansatz = StronglyEntangledAnsatz(n_qubits, n_layers, entanglement=entanglement)
    elif ansatz_type == 'efficient_su2':
        ansatz = EfficientSU2Ansatz(n_qubits, n_layers)
    elif ansatz_type == 'simple':
        ansatz = SimpleAnsatz(n_qubits, n_layers)
    else:
        raise ValueError(f"Unknown ansatz type: {ansatz_type}")

    return ansatz, ansatz.n_parameters