import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler, StandardScaler
from sklearn.decomposition import PCA
from sklearn.model_selection import train_test_split
from typing import Tuple, Optional, Dict, Any
import warnings

warnings.filterwarnings('ignore')


def load_data(filepath: str) -> pd.DataFrame:
    """Load dataset from CSV file."""
    try:
        df = pd.read_csv(filepath)
        print(f"Loaded {len(df)} samples from {filepath}")
        return df
    except FileNotFoundError:
        print(f"File not found: {filepath}. Using synthetic data instead.")
        return None
    except Exception as e:
        print(f"Error loading data: {e}")
        return None


def handle_missing_values(df: pd.DataFrame, strategy: str = 'mean') -> pd.DataFrame:
    """Handle missing values in dataset."""
    df_copy = df.copy()

    numeric_cols = df_copy.select_dtypes(include=[np.number]).columns
    categorical_cols = df_copy.select_dtypes(exclude=[np.number]).columns

    if strategy == 'mean':
        df_copy[numeric_cols] = df_copy[numeric_cols].fillna(df_copy[numeric_cols].mean())
    elif strategy == 'median':
        df_copy[numeric_cols] = df_copy[numeric_cols].fillna(df_copy[numeric_cols].median())
    elif strategy == 'drop':
        df_copy = df_copy.dropna()

    for col in categorical_cols:
        df_copy[col] = df_copy[col].fillna(df_copy[col].mode().iloc[0] if len(df_copy[col].mode()) > 0 else 'Unknown')

    return df_copy


def normalize_data(X: np.ndarray, method: str = 'minmax', scaler: Optional[object] = None) -> Tuple[np.ndarray, object]:
    """Normalize data to [0, 1] or [-1, 1] range."""
    if scaler is None:
        if method == 'minmax':
            scaler = MinMaxScaler(feature_range=(0, 1))
        elif method == 'standard':
            scaler = StandardScaler()
        else:
            raise ValueError(f"Unknown normalization method: {method}")

        X_normalized = scaler.fit_transform(X)
    else:
        X_normalized = scaler.transform(X)

    return X_normalized, scaler


def reduce_dimensions(X: np.ndarray, n_components: int, pca: Optional[object] = None) -> Tuple[np.ndarray, object]:
    """Reduce feature dimensions using PCA."""
    if X.shape[1] <= n_components:
        print(f"Features ({X.shape[1]}) <= n_components ({n_components}). Skipping PCA.")
        return X, None

    if pca is None:
        pca = PCA(n_components=n_components)
        X_reduced = pca.fit_transform(X)
        explained_variance = np.sum(pca.explained_variance_ratio_) * 100
        print(f"PCA: Reduced {X.shape[1]} features to {n_components}. Explained variance: {explained_variance:.2f}%")
    else:
        X_reduced = pca.transform(X)

    return X_reduced, pca


def split_data(X: np.ndarray, y: np.ndarray, test_size: float = 0.15,
               val_size: float = 0.15, random_state: int = 42) -> Tuple[np.ndarray, ...]:
    """Split data into train, validation, and test sets."""
    X_train, X_temp, y_train, y_temp = train_test_split(
        X, y, test_size=(test_size + val_size), random_state=random_state, stratify=y
    )

    val_ratio = val_size / (test_size + val_size)
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=val_ratio, random_state=random_state, stratify=y_temp
    )

    print(f"Data split: Train={len(X_train)}, Val={len(X_val)}, Test={len(X_test)}")
    return X_train, X_val, X_test, y_train, y_val, y_test


def preprocess_data(df: pd.DataFrame, target_col: str = 'stress_level',
                   n_features: int = 4, normalize: str = 'minmax') -> Dict[str, Any]:
    """Complete preprocessing pipeline."""
    if df is None:
        return None

    df_clean = handle_missing_values(df)

    if target_col not in df_clean.columns:
        raise ValueError(f"Target column '{target_col}' not found in dataset")

    X = df_clean.drop(columns=[target_col]).values
    y = df_clean[target_col].values

    X_norm, scaler = normalize_data(X, method=normalize)
    X_reduced, pca = reduce_dimensions(X_norm, n_components=n_features)

    X_train, X_val, X_test, y_train, y_val, y_test = split_data(
        X_reduced, y, test_size=0.15, val_size=0.15
    )

    return {
        'X_train': X_train, 'X_val': X_val, 'X_test': X_test,
        'y_train': y_train, 'y_val': y_val, 'y_test': y_test,
        'scaler': scaler, 'pca': pca,
        'n_features': n_features, 'n_classes': len(np.unique(y))
    }


def get_feature_names(df: pd.DataFrame, target_col: str) -> list:
    """Get feature names from dataframe."""
    return [col for col in df.columns if col != target_col]


def validate_data(X: np.ndarray, y: np.ndarray) -> bool:
    """Validate data shapes and values."""
    if X.shape[0] != y.shape[0]:
        print("Error: X and y have different number of samples")
        return False

    if np.any(np.isnan(X)) or np.any(np.isnan(y)):
        print("Error: Data contains NaN values")
        return False

    if np.any(np.isinf(X)) or np.any(np.isinf(y)):
        print("Error: Data contains infinite values")
        return False

    return True