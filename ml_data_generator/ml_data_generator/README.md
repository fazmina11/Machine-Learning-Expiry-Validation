# ML Shelf-Life Data Generator

Python scripts that populate the 6 ML dataset tables for **Feature 1: Shelf-Life Prediction**.

---

## Project Structure

```
ml_data_generator/
├── config/
│   └── constants.py              # Enums, category configs, feature metadata
├── generators/
│   ├── row_builder.py            # Builds a single training row (all feature engineering)
│   ├── generate_label_rules.py   # Populates ml_shelf_life_label_rules
│   ├── generate_feature_definitions.py  # Populates ml_shelf_life_feature_definitions
│   ├── generate_dataset_versions.py     # Registers / updates ml_shelf_life_dataset_versions
│   ├── generate_training_dataset.py     # Populates ml_shelf_life_training_dataset
│   ├── generate_prediction_inputs.py    # Populates ml_shelf_life_prediction_inputs
│   └── generate_prediction_outputs.py  # Simulates inference → ml_shelf_life_prediction_outputs
├── utils/
│   ├── db.py                     # psycopg2 connection + bulk_insert helper
│   └── formulas.py               # Pure Q10, risk score, and label-derivation functions
├── tests/
│   └── test_formulas.py          # Unit tests (no DB required)
├── run_all.py                    # Master orchestrator
└── requirements.txt
```

---

## Table → Generator Mapping

| ML Table                              | Generator                              |
|---------------------------------------|----------------------------------------|
| `ml_shelf_life_label_rules`           | `generate_label_rules.py`              |
| `ml_shelf_life_feature_definitions`   | `generate_feature_definitions.py`      |
| `ml_shelf_life_dataset_versions`      | `generate_dataset_versions.py`         |
| `ml_shelf_life_training_dataset`      | `generate_training_dataset.py`         |
| `ml_shelf_life_prediction_inputs`     | `generate_prediction_inputs.py`        |
| `ml_shelf_life_prediction_outputs`    | `generate_prediction_outputs.py`       |

---

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Set DB connection environment variables

```bash
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=inventory_ml
export DB_USER=postgres
export DB_PASSWORD=your_password
```

---

## Usage

### Run everything with one command

```bash
# From inside ml_data_generator/
python run_all.py
```

**Optional arguments:**

| Flag                  | Default      | Description                              |
|-----------------------|--------------|------------------------------------------|
| `--rows`              | `5000`       | Training rows to generate                |
| `--prediction-rows`   | `500`        | Prediction input rows to generate        |
| `--seed`              | `42`         | Global random seed (reproducibility)     |
| `--version`           | `v1.0.0`    | Dataset version tag                      |
| `--batch-size`        | `500`        | DB insert batch size                     |
| `--label-source`      | `RULE_BASED` | Label source enum                        |
| `--skip-training`     | off          | Skip training dataset generation         |
| `--skip-predictions`  | off          | Skip prediction rows                     |
| `--dry-run`           | off          | Print plan only, no DB writes            |

**Examples:**

```bash
# Large dataset with fixed seed
python run_all.py --rows 50000 --prediction-rows 2000 --seed 7 --version v2.0.0

# Dry-run to verify config
python run_all.py --rows 10000 --dry-run

# Regenerate only prediction tables (after new model is deployed)
python run_all.py --skip-training --prediction-rows 1000
```

---

### Run individual generators

Each generator can also be run standalone:

```bash
# Label rules only
python -m generators.generate_label_rules

# Feature definitions only
python -m generators.generate_feature_definitions

# Training dataset: 20,000 rows, version v1.1.0, seed 99
python -m generators.generate_training_dataset \
    --rows 20000 --version v1.1.0 --seed 99 --batch-size 1000

# Prediction inputs: 1000 rows
python -m generators.generate_prediction_inputs \
    --rows 1000 --seed 7 --version v1.1.0

# Prediction outputs: process PENDING inputs (max 1000)
python -m generators.generate_prediction_outputs \
    --limit 1000 --seed 7
```

---

## Running Tests

Unit tests cover all formula functions and a row-builder smoke test.
No DB connection is required.

```bash
# With pytest
pip install pytest
pytest tests/ -v

# Without pytest
python tests/test_formulas.py
```

---

## Feature Engineering Reference

### Q10 Model

```
spoilage_factor = Q10 ^ ((actual_temp - ideal_temp) / 10)
estimated_remaining = official_remaining / spoilage_factor
```

- `Q10 = 1.2` → canned goods (stable)
- `Q10 = 4.0` → frozen foods (highly temperature-sensitive)

### Target Label Rules

| Condition                                          | `target_decision` |
|----------------------------------------------------|-------------------|
| `remaining > priority_sale_threshold_pct × SL`    | `ACCEPTED`        |
| `reject_pct × SL < remaining ≤ priority_pct × SL` | `PRIORITY_SALE`   |
| `remaining ≤ reject_threshold_pct × SL`            | `REJECTED`        |

Thresholds are category-specific (defined in `constants.py`).

### Final Risk Score Weights

| Component             | Weight |
|-----------------------|--------|
| Storage risk          | 30 %   |
| Packaging risk        | 15 %   |
| Ingredient risk       | 10 %   |
| Condition penalty     | 20 %   |
| Opened penalty        | 10 %   |
| Freshness (inverted)  | 10 %   |
| Q10 factor            | 5 %    |

### Sample Weights (class balancing for XGBoost)

| Decision        | Weight |
|-----------------|--------|
| `ACCEPTED`      | 1.0    |
| `PRIORITY_SALE` | 2.5    |
| `REJECTED`      | 3.0    |

---

## Reproducibility

Pass `--seed <int>` to any generator. The same seed + same code = identical dataset.
Dataset version tags (`--version`) let you track which rows belong to which training run
in `ml_shelf_life_dataset_versions`.

---

## Adding a New Product Category

1. Add an entry to `PRODUCT_CATEGORIES` in `config/constants.py`.
2. Re-run `python -m generators.generate_label_rules` to add the new label rules.
3. Re-generate the training dataset with a new `--version` tag.
