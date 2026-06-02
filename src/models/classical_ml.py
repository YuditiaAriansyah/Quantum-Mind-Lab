import numpy as np
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.svm import SVC
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from typing import Dict, List, Optional, Any
import joblib
import os


class BaselineModels:
    """Collection of classical ML baseline models for comparison."""

    def __init__(self, random_state: int = 42):
        self.random_state = random_state
        self.models = {}
        self.scaler = StandardScaler()
        self._history = {}

    def _create_models(self) -> Dict[str, Pipeline]:
        """Create baseline model pipelines."""
        return {
            'random_forest': Pipeline([
                ('scaler', StandardScaler()),
                ('clf', RandomForestClassifier(
                    n_estimators=100,
                    max_depth=10,
                    random_state=self.random_state
                ))
            ]),
            'svm': Pipeline([
                ('scaler', StandardScaler()),
                ('clf', SVC(
                    kernel='rbf',
                    C=1.0,
                    gamma='scale',
                    random_state=self.random_state
                ))
            ]),
            'logistic_regression': Pipeline([
                ('scaler', StandardScaler()),
                ('clf', LogisticRegression(
                    max_iter=1000,
                    random_state=self.random_state
                ))
            ]),
            'gradient_boosting': Pipeline([
                ('scaler', StandardScaler()),
                ('clf', GradientBoostingClassifier(
                    n_estimators=100,
                    max_depth=5,
                    learning_rate=0.1,
                    random_state=self.random_state
                ))
            ]),
            'mlp': Pipeline([
                ('scaler', StandardScaler()),
                ('clf', MLPClassifier(
                    hidden_layer_sizes=(64, 32),
                    max_iter=500,
                    random_state=self.random_state
                ))
            ])
        }

    def fit(self, X_train: np.ndarray, y_train: np.ndarray,
            model_names: Optional[List[str]] = None) -> Dict[str, Any]:
        """Train baseline models."""
        if not self.models:
            self.models = self._create_models()

        X_train_scaled = self.scaler.fit_transform(X_train)

        results = {}
        for name, model in self.models.items():
            if model_names and name not in model_names:
                continue

            print(f"Training {name}...")
            try:
                model.fit(X_train_scaled, y_train)
                self._history[name] = {'trained': True}
                results[name] = {'status': 'success'}
            except Exception as e:
                results[name] = {'status': 'error', 'message': str(e)}

        return results

    def predict(self, X: np.ndarray, model_name: str) -> np.ndarray:
        """Make predictions with specified model."""
        if model_name not in self.models:
            raise ValueError(f"Model '{model_name}' not found. Available: {list(self.models.keys())}")

        X_scaled = self.scaler.transform(X)
        return self.models[model_name].predict(X_scaled)

    def evaluate(self, X: np.ndarray, y: np.ndarray,
                 model_name: str) -> Dict[str, float]:
        """Evaluate model performance."""
        y_pred = self.predict(X, model_name)

        return {
            'accuracy': accuracy_score(y, y_pred),
            'precision': precision_score(y, y_pred, average='weighted', zero_division=0),
            'recall': recall_score(y, y_pred, average='weighted', zero_division=0),
            'f1_score': f1_score(y, y_pred, average='weighted', zero_division=0)
        }

    def evaluate_all(self, X: np.ndarray, y: np.ndarray) -> Dict[str, Dict[str, float]]:
        """Evaluate all trained models."""
        results = {}
        for name in self.models.keys():
            if self._history.get(name, {}).get('trained', False):
                results[name] = self.evaluate(X, y, name)
        return results

    def save_model(self, model_name: str, filepath: str):
        """Save a specific model to file."""
        if model_name not in self.models:
            raise ValueError(f"Model '{model_name}' not found")

        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        joblib.dump(self.models[model_name], filepath)
        print(f"Model '{model_name}' saved to {filepath}")

    def load_model(self, model_name: str, filepath: str):
        """Load a model from file."""
        self.models[model_name] = joblib.load(filepath)
        print(f"Model '{model_name}' loaded from {filepath}")

    def save_all(self, directory: str):
        """Save all models and scaler."""
        os.makedirs(directory, exist_ok=True)

        for name, model in self.models.items():
            filepath = os.path.join(directory, f"{name}.pkl")
            joblib.dump(model, filepath)

        scaler_path = os.path.join(directory, "scaler.pkl")
        joblib.dump(self.scaler, scaler_path)

        print(f"All models saved to {directory}")

    def load_all(self, directory: str):
        """Load all models and scaler."""
        for name in self.models.keys():
            filepath = os.path.join(directory, f"{name}.pkl")
            if os.path.exists(filepath):
                self.models[name] = joblib.load(filepath)

        scaler_path = os.path.join(directory, "scaler.pkl")
        if os.path.exists(scaler_path):
            self.scaler = joblib.load(scaler_path)

        print(f"All models loaded from {directory}")

    def get_history(self) -> Dict[str, Any]:
        """Get training history."""
        return self._history


class RandomForestWrapper:
    """Wrapper class for Random Forest model."""

    def __init__(self, n_estimators: int = 100, max_depth: int = 10, random_state: int = 42):
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.random_state = random_state
        self.model = None
        self._history = {'loss': []}

    def fit(self, X: np.ndarray, y: np.ndarray) -> 'RandomForestWrapper':
        """Train the model."""
        from sklearn.ensemble import RandomForestClassifier as RF

        self.model = RF(
            n_estimators=self.n_estimators,
            max_depth=self.max_depth,
            random_state=self.random_state
        )
        self.model.fit(X, y)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions."""
        if self.model is None:
            raise RuntimeError("Model not fitted. Call fit() first.")
        return self.model.predict(X)

    def score(self, X: np.ndarray, y: np.ndarray) -> float:
        """Calculate accuracy."""
        return accuracy_score(y, self.predict(X))

    def get_params(self) -> dict:
        """Get model parameters."""
        return {
            'n_estimators': self.n_estimators,
            'max_depth': self.max_depth,
            'random_state': self.random_state
        }


class SVMClassifier:
    """Wrapper class for SVM model."""

    def __init__(self, kernel: str = 'rbf', C: float = 1.0, gamma: str = 'scale', random_state: int = 42):
        self.kernel = kernel
        self.C = C
        self.gamma = gamma
        self.random_state = random_state
        self.model = None
        self.scaler = StandardScaler()

    def fit(self, X: np.ndarray, y: np.ndarray) -> 'SVMClassifier':
        """Train the model."""
        from sklearn.svm import SVC

        X_scaled = self.scaler.fit_transform(X)
        self.model = SVC(
            kernel=self.kernel,
            C=self.C,
            gamma=self.gamma,
            random_state=self.random_state
        )
        self.model.fit(X_scaled, y)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions."""
        if self.model is None:
            raise RuntimeError("Model not fitted. Call fit() first.")
        X_scaled = self.scaler.transform(X)
        return self.model.predict(X_scaled)

    def score(self, X: np.ndarray, y: np.ndarray) -> float:
        """Calculate accuracy."""
        return accuracy_score(y, self.predict(X))

    def get_params(self) -> dict:
        """Get model parameters."""
        return {
            'kernel': self.kernel,
            'C': self.C,
            'gamma': self.gamma,
            'random_state': self.random_state
        }