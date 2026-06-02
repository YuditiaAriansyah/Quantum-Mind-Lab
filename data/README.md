# Data Directory

This directory stores datasets for the Quantum Mind project.

## Dataset Structure

Place your CSV files in this directory. The expected format is:

```
data/
├── raw/                    # Original, unmodified datasets
│   └── stress_data.csv
├── processed/              # Preprocessed datasets
│   └── stress_data_processed.csv
└── README.md
```

## Data Schema

Expected columns for stress dataset:

| Column | Type | Description |
|--------|------|-------------|
| sleep_hours | float | Hours of sleep per day (0-24) |
| resting_heart_rate | int | Average resting heart rate (BPM) |
| physical_activity | int | Physical activity level (1-5) |
| stress_score | int | Perceived Stress Scale score (0-40) |
| anxiety_score | int | Anxiety assessment score (0-21) |
| depression_score | int | Depression assessment score (0-42) |
| work_hours | float | Hours worked per day (0-24) |
| social_interactions | int | Daily social interaction count |
| stress_level | int | Target: 0 (Normal) or 1 (Stressed) |

## Generating Synthetic Data

If you don't have a real dataset, you can generate synthetic data:

```python
from src.data.dataset import generate_synthetic_data

df = generate_synthetic_data(n_samples=1000, n_features=8)
df.to_csv('data/stress_synthetic.csv', index=False)
```

## Loading Data

```python
from src.data.preprocessing import load_data, preprocess_data

df = load_data('data/stress_data.csv')
processed = preprocess_data(df, target_col='stress_level', n_features=4)
```