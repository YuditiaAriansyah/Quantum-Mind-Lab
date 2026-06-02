import numpy as np
import sys
import os
from typing import Dict, List, Any, Optional
import json

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.quantum.vqc import VQCClassifier
from src.models.classical_ml import BaselineModels
from src.data.dataset import StressDataset, create_train_val_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
import matplotlib.pyplot as plt


class ModelComparison:
    """Comparison framework for QML vs Classical models."""

    def __init__(self, random_state: int = 42):
        self.random_state = random_state
        self.vqc_model = None
        self.classical_models = None
        self.results = {}

    def train_vqc(self, X_train: np.ndarray, y_train: np.ndarray,
                  n_qubits: int = 4, n_layers: int = 2,
                  maxiter: int = 100) -> Dict[str, Any]:
        """Train VQC model."""
        print("Training VQC model...")
        self.vqc_model = VQCClassifier(
            n_qubits=n_qubits,
            n_layers_ansatz=n_layers,
            shots=1024
        )
        history = self.vqc_model.fit(X_train, y_train, maxiter=maxiter)
        return history

    def train_classical(self, X_train: np.ndarray, y_train: np.ndarray,
                        model_names: Optional[List[str]] = None) -> Dict[str, Any]:
        """Train classical baseline models."""
        print("Training classical models...")
        self.classical_models = BaselineModels(random_state=self.random_state)
        results = self.classical_models.fit(X_train, y_train, model_names=model_names)
        return results

    def evaluate_vqc(self, X: np.ndarray, y: np.ndarray) -> Dict[str, float]:
        """Evaluate VQC model."""
        if self.vqc_model is None:
            raise RuntimeError("VQC model not trained")

        y_pred = self.vqc_model.predict(X)

        metrics = {
            'accuracy': accuracy_score(y, y_pred),
            'precision': precision_score(y, y_pred, average='weighted', zero_division=0),
            'recall': recall_score(y, y_pred, average='weighted', zero_division=0),
            'f1_score': f1_score(y, y_pred, average='weighted', zero_division=0)
        }

        self.results['vqc'] = {
            'metrics': metrics,
            'predictions': y_pred
        }

        return metrics

    def evaluate_classical(self, X: np.ndarray, y: np.ndarray) -> Dict[str, Dict[str, float]]:
        """Evaluate classical models."""
        if self.classical_models is None:
            raise RuntimeError("Classical models not trained")

        results = self.classical_models.evaluate_all(X, y)
        self.results['classical'] = results

        return results

    def compare_models(self) -> Dict[str, Any]:
        """Generate comparison summary."""
        if not self.results:
            raise RuntimeError("No results to compare. Run evaluation first.")

        comparison = {
            'vqc': self.results.get('vqc', {}).get('metrics', {}),
            'classical_best': {},
            'winner': None
        }

        if 'classical' in self.results:
            classical_results = self.results['classical']
            best_model = max(classical_results.keys(),
                            key=lambda k: classical_results[k]['accuracy'])
            comparison['classical_best'] = {
                'model': best_model,
                'metrics': classical_results[best_model]
            }

            vqc_acc = comparison['vqc'].get('accuracy', 0)
            classical_acc = classical_results[best_model]['accuracy']

            if vqc_acc > classical_acc:
                comparison['winner'] = 'vqc'
            elif classical_acc > vqc_acc:
                comparison['winner'] = 'classical'
            else:
                comparison['winner'] = 'tie'

        return comparison

    def print_comparison(self, comparison: Dict[str, Any]):
        """Print comparison results."""
        print("\n" + "=" * 60)
        print("MODEL COMPARISON RESULTS")
        print("=" * 60)

        print("\n[VQC Model]")
        for metric, value in comparison.get('vqc', {}).items():
            print(f"  {metric.capitalize()}: {value:.4f}")

        if comparison.get('classical_best'):
            print(f"\n[Best Classical Model: {comparison['classical_best']['model']}]")
            for metric, value in comparison['classical_best']['metrics'].items():
                print(f"  {metric.capitalize()}: {value:.4f}")

        print("\n" + "-" * 60)
        winner = comparison.get('winner', 'unknown')
        if winner == 'vqc':
            print("Winner: VQC (Quantum model outperforms classical)")
        elif winner == 'classical':
            print("Winner: Classical (Classical model outperforms VQC)")
        elif winner == 'tie':
            print("Result: Tie (Both models perform equally)")
        else:
            print("Winner: Unknown")

        print("=" * 60)

    def plot_comparison(self, save_path: Optional[str] = None):
        """Plot comparison bar charts."""
        if not self.results:
            return

        fig, axes = plt.subplots(1, 2, figsize=(14, 5))

        metrics = ['accuracy', 'precision', 'recall', 'f1_score']
        x = np.arange(len(metrics))
        width = 0.35

        if 'vqc' in self.results:
            vqc_metrics = [self.results['vqc']['metrics'][m] for m in metrics]

        classical_models = list(self.results.get('classical', {}).keys())
        if classical_models:
            classical_metrics = [
                self.results['classical'][classical_models[0]]['metrics'][m]
                for m in metrics
            ]

        ax = axes[0]
        if 'vqc' in self.results:
            ax.bar(x - width/2, vqc_metrics, width, label='VQC', color='steelblue')
        if classical_models:
            ax.bar(x + width/2, classical_metrics, width, label=classical_models[0], color='coral')

        ax.set_ylabel('Score')
        ax.set_title('VQC vs Classical Model Comparison')
        ax.set_xticks(x)
        ax.set_xticklabels([m.replace('_', ' ').title() for m in metrics])
        ax.legend()
        ax.set_ylim(0, 1)
        ax.grid(axis='y', alpha=0.3)

        ax = axes[1]
        if 'vqc' in self.results:
            vqc_pred = self.results['vqc']['predictions']
            if len(vqc_pred) > 0:
                cm = confusion_matrix(np.zeros(len(vqc_pred)), vqc_pred, labels=[0, 1])
                im = ax.imshow(cm, interpolation='nearest', cmap=plt.cm.Blues)
                ax.set_title('VQC Confusion Matrix')
                ax.set_xlabel('Predicted')
                ax.set_ylabel('True')
                ax.set_xticks([0, 1])
                ax.set_yticks([0, 1])
                ax.set_xticklabels(['Normal', 'Stressed'])
                ax.set_yticklabels(['Normal', 'Stressed'])

                for i in range(2):
                    for j in range(2):
                        ax.text(j, i, str(cm[i, j]), ha='center', va='center', color='white' if cm[i, j] > cm.max()/2 else 'black')

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            print(f"Comparison plot saved to {save_path}")
        else:
            plt.show()

    def save_results(self, filepath: str):
        """Save comparison results to JSON."""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)

        save_data = {}
        if self.vqc_model:
            save_data['vqc'] = {
                'config': {
                    'n_qubits': self.vqc_model.n_qubits,
                    'n_layers_ansatz': self.vqc_model.n_layers_ansatz
                },
                'history': self.vqc_model.get_history()
            }

        with open(filepath, 'w') as f:
            json.dump(save_data, f, indent=2)

        print(f"Results saved to {filepath}")


def compare_models(n_qubits: int = 4, n_layers: int = 2,
                   n_samples: int = 500, n_features: int = 4,
                   maxiter: int = 100, random_state: int = 42) -> Dict[str, Any]:
    """Run complete model comparison.

    Args:
        n_qubits: Number of qubits for VQC
        n_layers: Number of ansatz layers
        n_samples: Number of synthetic samples
        n_features: Number of features
        maxiter: Maximum training iterations
        random_state: Random seed

    Returns:
        Dictionary with all results
    """
    print("=" * 60)
    print("QUANTUM MIND - MODEL COMPARISON")
    print("=" * 60)

    print("\n[1/5] Generating synthetic dataset...")
    dataset = StressDataset.from_synthetic(n_samples=n_samples, n_features=n_features, random_state=random_state)
    train_dataset, val_dataset, test_dataset = create_train_val_test_split(
        dataset, test_size=0.15, val_size=0.15, random_state=random_state
    )
    print(f"Dataset summary: {dataset.summary()}")

    print("\n[2/5] Training VQC model...")
    comparison = ModelComparison(random_state=random_state)

    n_qubits_actual = min(n_qubits, train_dataset.n_features)
    comparison.train_vqc(train_dataset.X, train_dataset.y, n_qubits=n_qubits_actual, n_layers=n_layers, maxiter=maxiter)

    print("\n[3/5] Training classical models...")
    comparison.train_classical(train_dataset.X, train_dataset.y)

    print("\n[4/5] Evaluating on test set...")
    comparison.evaluate_vqc(test_dataset.X, test_dataset.y)
    comparison.evaluate_classical(test_dataset.X, test_dataset.y)

    print("\n[5/5] Generating comparison report...")
    comparison_result = comparison.compare_models()
    comparison.print_comparison(comparison_result)

    comparison.save_results("D:/Yudit/Quantum_Lab/results/comparison_results.json")

    try:
        comparison.plot_comparison(save_path="D:/Yudit/Quantum_Lab/results/comparison_plot.png")
    except Exception as e:
        print(f"Plot generation skipped: {e}")

    return comparison_result


def main():
    """Run model comparison."""
    results = compare_models(
        n_qubits=4,
        n_layers=2,
        n_samples=500,
        n_features=4,
        maxiter=100,
        random_state=42
    )

    print("\n" + "=" * 60)
    print("Model comparison completed!")
    print("=" * 60)

    return results


if __name__ == "__main__":
    results = main()