# Models Directory

Saved trained models are stored here.

## Model Files

- `vqc_model.json` - Trained VQC model parameters
- `scaler.pkl` - StandardScaler for classical models
- `random_forest.pkl` - Random Forest model
- `svm.pkl` - SVM model

## Loading Models

```python
from src.quantum.vqc import VQCClassifier

model = VQCClassifier.load('models/vqc_model.json')
predictions = model.predict(X_test)
```