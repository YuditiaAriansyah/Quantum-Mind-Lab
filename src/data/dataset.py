import numpy as np
import pandas as pd
from sklearn.datasets import make_classification
from typing import Optional, Tuple
import os


def generate_synthetic_data(n_samples: int = 1000, n_features: int = 8,
                            random_state: int = 42) -> pd.DataFrame:
    """Generate synthetic stress dataset for demonstration purposes."""
    np.random.seed(random_state)

    n_informative = min(3, n_features - 1)
    n_redundant = min(1, n_features - n_informative - 1)

    X, y = make_classification(
        n_samples=n_samples,
        n_features=n_features,
        n_informative=n_informative,
        n_redundant=n_redundant,
        n_classes=2,
        weights=[0.6, 0.4],
        flip_y=0.05,
        random_state=random_state
    )

    feature_names = [
        'sleep_hours', 'resting_heart_rate', 'physical_activity',
        'stress_score', 'anxiety_score', 'depression_score',
        'work_hours', 'social_interactions'
    ][:n_features]

    df = pd.DataFrame(X, columns=feature_names)
    df['stress_level'] = y

    if 'sleep_hours' in df.columns:
        df['sleep_hours'] = np.clip(df['sleep_hours'] * 2 + 7, 3, 10)
    if 'resting_heart_rate' in df.columns:
        df['resting_heart_rate'] = np.clip(df['resting_heart_rate'] * 20 + 70, 50, 120)
    if 'physical_activity' in df.columns:
        df['physical_activity'] = np.clip(df['physical_activity'] * 1.25 + 2, 1, 5).astype(int)
    if 'stress_score' in df.columns:
        df['stress_score'] = np.clip(df['stress_score'] * 10 + 20, 0, 40)
    if 'anxiety_score' in df.columns:
        df['anxiety_score'] = np.clip(df['anxiety_score'] * 5 + 5, 0, 21)
    if 'depression_score' in df.columns:
        df['depression_score'] = np.clip(df['depression_score'] * 10 + 10, 0, 42)
    if 'work_hours' in df.columns:
        df['work_hours'] = np.clip(df['work_hours'] * 3 + 8, 4, 16)
    if 'social_interactions' in df.columns:
        df['social_interactions'] = np.clip(df['social_interactions'] * 5 + 5, 0, 20).astype(int)

    for col in ['stress_score', 'anxiety_score', 'depression_score']:
        if col in df.columns:
            df[col] = df[col].round().astype(int)

    return df


class StressDataset:
    """Dataset class for stress level prediction."""

    def __init__(self, X: np.ndarray, y: np.ndarray, feature_names: Optional[list] = None):
        self.X = X
        self.y = y
        self.feature_names = feature_names or [f"feature_{i}" for i in range(X.shape[1])]
        self.n_samples = X.shape[0]
        self.n_features = X.shape[1]
        self.n_classes = len(np.unique(y))

    def __len__(self) -> int:
        return self.n_samples

    def __getitem__(self, idx: int) -> Tuple[np.ndarray, int]:
        return self.X[idx], self.y[idx]

    def get_batch(self, indices: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        return self.X[indices], self.y[indices]

    def summary(self) -> dict:
        """Return dataset summary statistics."""
        return {
            'n_samples': self.n_samples,
            'n_features': self.n_features,
            'n_classes': self.n_classes,
            'class_distribution': {
                cls: int(np.sum(self.y == cls)) for cls in np.unique(self.y)
            },
            'feature_range': {
                name: (float(self.X[:, i].min()), float(self.X[:, i].max()))
                for i, name in enumerate(self.feature_names)
            }
        }

    def save(self, filepath: str):
        """Save dataset to CSV file."""
        df = pd.DataFrame(self.X, columns=self.feature_names)
        df['stress_level'] = self.y
        df.to_csv(filepath, index=False)
        print(f"Dataset saved to {filepath}")

    @classmethod
    def load(cls, filepath: str) -> 'StressDataset':
        """Load dataset from CSV file."""
        df = pd.read_csv(filepath)
        X = df.drop(columns=['stress_level']).values
        y = df['stress_level'].values
        feature_names = [col for col in df.columns if col != 'stress_level']
        return cls(X, y, feature_names)

    @classmethod
    def from_synthetic(cls, n_samples: int = 1000, n_features: int = 8,
                       random_state: int = 42) -> 'StressDataset':
        """Create dataset from synthetic data."""
        df = generate_synthetic_data(n_samples, n_features, random_state)
        return cls.from_dataframe(df)

    @classmethod
    def from_dataframe(cls, df: pd.DataFrame, target_col: str = 'stress_level') -> 'StressDataset':
        """Create dataset from pandas DataFrame."""
        X = df.drop(columns=[target_col]).values
        y = df[target_col].values
        feature_names = [col for col in df.columns if col != target_col]
        return cls(X, y, feature_names)


def create_train_val_test_split(dataset: StressDataset, test_size: float = 0.15,
                                 val_size: float = 0.15,
                                 random_state: int = 42) -> Tuple[StressDataset, ...]:
    """Split dataset into train, validation, and test sets."""
    from sklearn.model_selection import train_test_split

    indices = np.arange(dataset.n_samples)
    train_idx, temp_idx = train_test_split(
        indices, test_size=(test_size + val_size),
        random_state=random_state, stratify=dataset.y
    )

    val_ratio = val_size / (test_size + val_size)
    val_idx, test_idx = train_test_split(
        temp_idx, test_size=val_ratio,
        random_state=random_state, stratify=dataset.y[temp_idx]
    )

    X_train, X_val, X_test = dataset.X[train_idx], dataset.X[val_idx], dataset.X[test_idx]
    y_train, y_val, y_test = dataset.y[train_idx], dataset.y[val_idx], dataset.y[test_idx]

    train_dataset = StressDataset(X_train, y_train, dataset.feature_names)
    val_dataset = StressDataset(X_val, y_val, dataset.feature_names)
    test_dataset = StressDataset(X_test, y_test, dataset.feature_names)

    return train_dataset, val_dataset, test_dataset