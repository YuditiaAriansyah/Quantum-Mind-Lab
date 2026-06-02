# Results Directory

This directory stores training results, metrics, and visualizations.

## Contents

- `comparison_results.json` - Model comparison metrics
- `comparison_plot.png` - Visual comparison chart
- `training_logs/` - Detailed training logs
- `models/` - Saved model checkpoints

## Running Experiments

```bash
python src/models/train_vqc.py
python src/models/train_classical.py
python src/models/compare_models.py
```