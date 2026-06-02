import numpy as np
import sys
import os
from typing import Optional, Dict, Any, List

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models.classical_ml import BaselineModels
from src.data.dataset import StressDataset, create_train_val_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score


def train_classical_model(X_train: np.ndarray, y_train: np.ndarray,
                          X_val: Optional[np.ndarray] = None,
                          y_val: Optional[np.ndarray] = None,
                          model_names: Optional[List[str]] = None,
                          random_state: int = 42,
                          verbose: bool = True) -> Dict[str, Any]:
    """Train classical ML models.

    Args:
        X_train: Training features
        y_train: Training labels
        X_val: Validation features (optional)
        y_val: Validation labels (optional)
        model_names: List of model names to train
        random_state: Random seed
        verbose: Print training progress

    Returns:
        Dictionary with models and evaluation results
    """
    if verbose:
        print("=" * 50)
        print("Classical ML Training - Quantum Mind Project")
        print("=" * 50)

    baseline = BaselineModels(random_state=random_state)

    results = baseline.fit(X_train, y_train, model_names=model_names)

    if X_val is not None and y_val is not None:
        if verbose:
            print("-" * 50)
            print("Validation Results:")
            print("-" * 50)

        val_results = baseline.evaluate_all(X_val, y_val)
        for name, metrics in val_results.items():
            if verbose:
                print(f"{name}:")
                print(f"  Accuracy:  {metrics['accuracy']:.4f}")
                print(f"  Precision: {metrics['precision']:.4f}")
                print(f"  Recall:    {metrics['recall']:.4f}")
                print(f"  F1-Score:  {metrics['f1_score']:.4f}")

        results['val_results'] = val_results

    if verbose:
        print("-" * 50)
        print("Classical models training completed!")

    return {
        'models': baseline,
        'results': results,
        'model_names': model_names or ['random_forest', 'svm', 'logistic_regression',
                                       'gradient_boosting', 'mlp']
    }


def train_single_model(X_train: np.ndarray, y_train: np.ndarray,
                       model_type: str = 'random_forest',
                       random_state: int = 42,
                       **kwargs) -> tuple:
    """Train a single classical model.

    Args:
        X_train: Training features
        y_train: Training labels
        model_type: Type of model ('random_forest', 'svm')
        random_state: Random seed
        **kwargs: Additional model parameters

    Returns:
        Tuple of (trained_model, scaler)
    """
    if model_type == 'random_forest':
        model = RandomForestClassifier(
            n_estimators=kwargs.get('n_estimators', 100),
            max_depth=kwargs.get('max_depth', 10),
            random_state=random_state
        )
    elif model_type == 'svm':
        model = SVMClassifier(
            kernel=kwargs.get('kernel', 'rbf'),
            C=kwargs.get('C', 1.0),
            gamma=kwargs.get('gamma', 'scale'),
            random_state=random_state
        )
    else:
        raise ValueError(f"Unknown model type: {model_type}")

    model.fit(X_train, y_train)
    return model


def evaluate_model(model, X: np.ndarray, y: np.ndarray) -> Dict[str, float]:
    """Evaluate a trained model.

    Args:
        model: Trained model with predict method
        X: Test features
        y: True labels

    Returns:
        Dictionary of metrics
    """
    y_pred = model.predict(X)

    return {
        'accuracy': accuracy_score(y, y_pred),
        'precision': precision_score(y, y_pred, average='weighted', zero_division=0),
        'recall': recall_score(y, y_pred, average='weighted', zero_division=0),
        'f1_score': f1_score(y, y_pred, average='weighted', zero_division=0)
    }


def main():
    """Run classical model training with sample data."""
    print("Generating synthetic stress dataset...")

    dataset = StressDataset.from_synthetic(n_samples=500, n_features=4, random_state=42)
    train_dataset, val_dataset, test_dataset = create_train_val_test_split(
        dataset, test_size=0.15, val_size=0.15, random_state=42
    )

    print(f"Dataset: {dataset.summary()}")

    results = train_classical_model(
        X_train=train_dataset.X,
        y_train=train_dataset.y,
        X_val=val_dataset.X,
        y_val=val_dataset.y,
        verbose=True
    )

    print("\n" + "=" * 50)
    print("Testing models on held-out test set...")
    print("-" * 50)

    baseline = results['models']
    test_results = baseline.evaluate_all(test_dataset.X, test_dataset.y)

    for name, metrics in test_results.items():
        print(f"{name}:")
        print(f"  Accuracy:  {metrics['accuracy']:.4f}")
        print(f"  Precision: {metrics['precision']:.4f}")
        print(f"  Recall:    {metrics['recall']:.4f}")
        print(f"  F1-Score:  {metrics['f1_score']:.4f}")

    baseline.save_all("D:/Yudit/Quantum_Lab/models/")

    print("\nClassical Model Training Complete!")

    return results


if __name__ == "__main__":
    results = main()