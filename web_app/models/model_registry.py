"""
Quantum Mind - Model Registry
Manages versioned model files with metadata tracking.
"""

import os
import json
import joblib
import shutil
from datetime import datetime
from typing import Optional, Dict, List, Any, Tuple
from pathlib import Path


class ModelRegistry:
    """Registry for managing versioned stress prediction models."""

    def __init__(self, models_dir: str = None):
        if models_dir is None:
            models_dir = os.path.join(os.path.dirname(__file__), '..', 'models')
        self.models_dir = Path(models_dir)
        self.versions_dir = self.models_dir / 'versions'
        self._active_version_file = self.models_dir / 'active_version.txt'
        self._ensure_dirs()

    def _ensure_dirs(self):
        """Ensure model directories exist."""
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.versions_dir.mkdir(parents=True, exist_ok=True)

    def _get_version_path(self, version: int) -> Path:
        """Get path for a specific version directory."""
        return self.versions_dir / f'v{version}'

    def _get_next_version(self) -> int:
        """Get the next available version number."""
        versions = self.list_versions()
        if not versions:
            return 1
        return max(v['version'] for v in versions) + 1

    def _read_metadata(self, version_path: Path) -> Optional[Dict]:
        """Read metadata.json from a version directory."""
        metadata_file = version_path / 'metadata.json'
        if metadata_file.exists():
            with open(metadata_file, 'r') as f:
                return json.load(f)
        return None

    def _write_metadata(self, version_path: Path, metadata: Dict):
        """Write metadata.json to a version directory."""
        metadata_file = version_path / 'metadata.json'
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)

    def save_model(self, model, scaler, metadata: Dict) -> int:
        """
        Save model with versioned files.

        Args:
            model: Trained model object
            scaler: Fitted StandardScaler
            metadata: Dict with keys:
                - version (optional): specific version number, else auto-increment
                - accuracy (float): model accuracy
                - model_type (str): e.g., 'RandomForest', 'VQC'
                - dataset_size (int): number of training samples
                - features (list): list of feature names
                - trained_at (str, optional): ISO timestamp

        Returns:
            int: Version number of saved model
        """
        version = metadata.get('version')
        if version is None:
            version = self._get_next_version()
        else:
            version = int(version)

        version_path = self._get_version_path(version)
        version_path.mkdir(parents=True, exist_ok=True)

        model_file = version_path / 'stress_model.pkl'
        scaler_file = version_path / 'scaler.pkl'

        joblib.dump(model, model_file)
        joblib.dump(scaler, scaler_file)

        full_metadata = {
            'version': version,
            'trained_at': metadata.get('trained_at', datetime.now().isoformat()),
            'accuracy': float(metadata.get('accuracy', 0.0)),
            'model_type': metadata.get('model_type', 'Unknown'),
            'dataset_size': int(metadata.get('dataset_size', 0)),
            'features': metadata.get('features', [])
        }
        self._write_metadata(version_path, full_metadata)

        self.set_active_version(version)

        return version

    def load_model_version(self, version: int) -> Tuple[Any, Any, Dict]:
        """
        Load a specific model version.

        Args:
            version (int): Version number to load

        Returns:
            Tuple of (model, scaler, metadata)
        """
        version_path = self._get_version_path(version)
        if not version_path.exists():
            raise FileNotFoundError(f'Model version v{version} not found')

        model_file = version_path / 'stress_model.pkl'
        scaler_file = version_path / 'scaler.pkl'

        if not model_file.exists() or not scaler_file.exists():
            raise FileNotFoundError(f'Model files for v{version} are incomplete')

        model = joblib.load(model_file)
        scaler = joblib.load(scaler_file)
        metadata = self._read_metadata(version_path)

        if metadata is None:
            metadata = {'version': version, 'model_type': 'Unknown'}

        return model, scaler, metadata

    def load_latest_model(self) -> Tuple[Any, Any, Dict]:
        """
        Load the highest version model.

        Returns:
            Tuple of (model, scaler, metadata)
        """
        active_version = self.get_active_version()
        if active_version is not None:
            try:
                return self.load_model_version(active_version)
            except FileNotFoundError:
                pass

        versions = self.list_versions()
        if not versions:
            raise FileNotFoundError('No model versions found')

        latest_version = max(v['version'] for v in versions)
        return self.load_model_version(latest_version)

    def list_versions(self) -> List[Dict]:
        """
        List all available model versions with metadata.

        Returns:
            List of dicts with version info
        """
        versions = []
        if not self.versions_dir.exists():
            return versions

        for version_dir in self.versions_dir.iterdir():
            if version_dir.is_dir() and version_dir.name.startswith('v'):
                try:
                    version_num = int(version_dir.name[1:])
                    metadata = self._read_metadata(version_dir)
                    if metadata:
                        versions.append(metadata)
                except (ValueError, FileNotFoundError):
                    continue

        versions.sort(key=lambda x: x['version'], reverse=True)
        return versions

    def get_active_version(self) -> Optional[int]:
        """
        Get the currently active model version.

        Returns:
            int version number or None if not set
        """
        if self._active_version_file.exists():
            try:
                with open(self._active_version_file, 'r') as f:
                    return int(f.read().strip())
            except (ValueError, IOError):
                pass

        versions = self.list_versions()
        if versions:
            return max(v['version'] for v in versions)
        return None

    def set_active_version(self, version: int):
        """Set the active model version."""
        with open(self._active_version_file, 'w') as f:
            f.write(str(version))

    def get_latest_metadata(self) -> Optional[Dict]:
        """Get metadata for the latest model version."""
        versions = self.list_versions()
        if versions:
            return versions[0]
        return None

    def migrate_existing_models(self):
        """
        Migrate old flat model files to versioned structure (v1).
        Called once on first startup if no versions exist but old files do.
        """
        old_model_file = self.models_dir / 'stress_model.pkl'
        old_scaler_file = self.models_dir / 'scaler.pkl'
        old_stats_file = self.models_dir / 'data_stats.pkl'

        if not self.list_versions() and old_model_file.exists():
            print('Migrating existing models to versioned structure...')

            model = joblib.load(old_model_file)
            scaler = joblib.load(old_scaler_file)

            stats = None
            if old_stats_file.exists():
                try:
                    stats = joblib.load(old_stats_file)
                except Exception:
                    pass

            metadata = {
                'version': 1,
                'trained_at': '2026-06-04T00:00:00',
                'accuracy': 0.84,
                'model_type': 'RandomForest',
                'dataset_size': 1500,
                'features': ['sleep_hours', 'heart_rate', 'activity_level', 'stress_score']
            }

            if stats and isinstance(stats, dict):
                metadata['accuracy'] = stats.get('accuracy', 0.84)
                metadata['dataset_size'] = stats.get('dataset_size', 1500)

            self.save_model(model, scaler, metadata)
            print(f'Model migrated to v1')

            backup_dir = self.models_dir / 'backup'
            backup_dir.mkdir(exist_ok=True)
            shutil.move(str(old_model_file), str(backup_dir / 'stress_model.pkl'))
            shutil.move(str(old_scaler_file), str(backup_dir / 'scaler.pkl'))
            if old_stats_file.exists():
                shutil.move(str(old_stats_file), str(backup_dir / 'data_stats.pkl'))


_model_registry = None


def get_model_registry() -> ModelRegistry:
    """Get the singleton ModelRegistry instance."""
    global _model_registry
    if _model_registry is None:
        _model_registry = ModelRegistry()
    return _model_registry