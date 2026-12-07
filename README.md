# Phishing Website Detection Using Machine Learning

## Overview

This project investigates whether combining URL-based features with HTML features improves phishing website detection compared to using URL-based features alone.

The project includes machine learning models, a feature extraction pipeline, experimental evaluations, and a FastAPI backend for making predictions.

The frontend is maintained in a separate repository.

## Technologies

- Python
- scikit-learn
- pandas
- FastAPI
- Uvicorn
- joblib

## Datasets

Two datasets were used:

- **CompPhish:** Used for training and internal validation.
- **PhreshPhish:** Used for independent cross-dataset evaluation.

The models use 70 features in total:
- 47 URL-based features
- 23 HTML-based features

## Models

The historical experiments evaluated Logistic Regression (LR) and Random Forest (RF), including URL-only, HTML-only, and combined URL + HTML development experiments.

The research-only extension compares LR, RF, and an MLP on URL-only (`schema[:47]`) and URL + HTML (all 70 features): six models on identical saved CompPhish training/validation splits and the existing held-out PhreshPhish manifest. MLP uses `StandardScaler` → `MLPClassifier(hidden_layer_sizes=(64, 32), activation="relu", solver="adam", alpha=0.0001, max_iter=1000, early_stopping=False, random_state=42)`. LR and MLP scaling is fitted on training records only. There is no held-out hyperparameter or threshold tuning. Predictions use phishing label `1` at probability `>= 0.5`; F1, precision, and recall are positive-phishing metrics.

Historical grouped cross-validation and bootstrap analyses cover LR/RF only; they are not MLP results.

The deployed backend uses two Random Forest models:
- **URL-only:** Analyzes URL features.
- **URL + HTML:** Analyzes both URL and HTML features.

MLP is not deployed: `/predict` continues to use the existing saved RF models.

## Measured Final Results

All six models were fitted on the same 12,826 CompPhish training records, with training-only scaling for LR and MLP. On the identical held-out PhreshPhish sample of 3,000 records:

| Model | Features | F1 | Precision | Phishing recall |
|---|---|---:|---:|---:|
| Logistic Regression | URL-only | 0.6935 | 0.6239 | 0.7807 |
| Random Forest | URL-only | 0.6976 | 0.6034 | 0.8267 |
| MLP (64, 32) | URL-only | 0.7080 | 0.6539 | 0.7720 |
| Logistic Regression | URL + HTML | 0.8052 | 0.7836 | 0.8280 |
| Random Forest | URL + HTML | 0.8190 | 0.8206 | 0.8173 |
| MLP (64, 32) | URL + HTML | 0.7590 | 0.7984 | 0.7233 |

Internal validation contains 2,525 records; the domain-disjoint PhreshPhish subset contains 2,246:

| Model | Features | Internal F1 | Domain-disjoint F1 |
|---|---|---:|---:|
| Logistic Regression | URL-only | 0.8538 | 0.6712 |
| Random Forest | URL-only | 0.8990 | 0.6777 |
| MLP (64, 32) | URL-only | 0.8946 | 0.6794 |
| Logistic Regression | URL + HTML | 0.9111 | 0.7739 |
| Random Forest | URL + HTML | 0.9466 | 0.7822 |
| MLP (64, 32) | URL + HTML | 0.9315 | 0.7105 |

Full F1, precision, and phishing recall tables for all evaluations are in [Methodology](docs/methodology.md#7-measured-three-model-results). Aggregate scores, RF-versus-MLP differences, and freeze metadata are committed in `results/final_experiment/mlp_comparison/`. Per-record external predictions contain raw URLs and remain local, as do the six fitted `.joblib` models; both are excluded by `.gitignore` and can be regenerated with the research scripts. Historical LR/RF results and models in the parent directory remain unchanged; `baseline_validation_metrics.csv` separately preserves recovered historical validation scores. The tables above use freshly fitted baselines, not a mixture of historical RF and new MLP scores.

## Three-Model Research Comparison: Reproduction

The original `data/comp_train.csv` and `data/comp_validation.csv` were recovered from `machine_learning/data/` at commit `9e202f7`, and the real-data comparison is complete. The existing PhreshPhish features and manifest were reused without reselecting samples. Recovery commands are documented in [Methodology](docs/methodology.md#running-the-three-model-comparison); Git's automatic CRLF conversion must be disabled to preserve the original file bytes.

The saved splits were not regenerated. Each CSV contains `url`, `label`, and all 70 features named by `schema` in `results/final_experiment/frozen_models/freeze_metadata.json`; model inputs follow that schema order.

| Split | Rows | Required SHA-256 |
|---|---:|---|
| `data/comp_train.csv` | 12,826 | `d95f6f8e693422161fd1a0da66c643ed5d32f5c29594b5decedb502f748127d3` |
| `data/comp_validation.csv` | 2,525 | `5fed4c4a5e01193a8005a5d80d65442dc3b1c113d4aa7bdafd981697e22b439c` |

The completed run was produced from the repository root with:

```bash
python research/final_experiment/03_freeze_models.py
python research/final_experiment/04_evaluate_final.py
```

Outputs default to `results/final_experiment/mlp_comparison/`, leaving original results and backend artifacts unchanged. Training writes `frozen_models/` and `validation_metrics.csv`; external evaluation writes `final_metrics.csv` and `final_predictions.csv`. That directory now contains the measured run, and the scripts refuse to overwrite frozen results. To reproduce it, pass the same fresh directory to both commands:

```bash
python research/final_experiment/03_freeze_models.py --results-dir results/final_experiment/mlp_comparison_isolated
python research/final_experiment/04_evaluate_final.py --results-dir results/final_experiment/mlp_comparison_isolated
```

The measured run used NumPy 1.26.4, pandas 2.3.2, scikit-learn 1.7.2, and joblib 1.5.2. Original frozen metadata records scikit-learn 1.9.1; LR and RF were refitted alongside MLP in the new runtime for a shared comparison. Small historical RF score differences are not evidence of an MLP effect. The URL-only and combined MLP fits stopped at 190 and 131 iterations, below the 1,000-iteration limit.

The hypothesis that RF matches or beats MLP external F1 held for URL + HTML, but not URL-only, on both external subsets. URL-only MLP improved full-sample F1 by 0.0104, but lowered phishing recall from RF's 0.8267 to 0.7720; its domain-disjoint F1 advantage shrank to 0.0018. Combined RF beat MLP by 0.0600 F1 on the full sample and 0.0718 on the domain-disjoint subset. These are single-seed point estimates, not statistically significant claims.

## Project Structure

```text
backend/             FastAPI application and saved models
phishing_pipeline/   Feature extraction code and resources
research/            Preprocessing, training, and evaluation scripts
data/                Datasets and configuration files
results/             Predictions and experimental results
docs/                Research documentation
```

## Running the Backend

Create and activate a Python virtual environment, then install the required dependencies.

From the project root:

```bash
python3 -m pip install -r backend/requirements.txt
```

Start the API:

```bash
python3 -m uvicorn backend.main:app --reload
```

Open the API documentation at:

`http://127.0.0.1:8000/docs`

### API Endpoint

**POST `/predict`**

URL-only request:

```json
{
  "mode": "url_only",
  "url": "https://example.com"
}
```

URL + HTML request:

```json
{
  "mode": "url_html",
  "url": "https://example.com",
  "html": "<html><body>Example</body></html>"
}
```

Example response:

```json
{
  "url": "https://example.com",
  "mode": "url_only",
  "prediction": "legitimate",
  "phishing_score": 0.0033
}
```

The phishing score represents the model's estimated score, not a guarantee that a website is safe.

## Documentation

See [Methodology](docs/methodology.md) for details about preprocessing, feature extraction, model evaluation, and experimental results.

## Conclusion

Adding HTML improved PhreshPhish F1 for all three algorithms, but combined RF remained the best overall model: full-sample F1 0.8190 and domain-disjoint F1 0.7822. The RF-versus-MLP hypothesis was only partially supported because URL-only MLP narrowly led in external F1.

The MLP did not improve generalization enough to justify replacing the deployed RF models in this evaluation. Its small URL-only F1 gain came with lower phishing recall, while its combined-feature performance was substantially worse. This was a single-seed comparison (`random_state=42`), not evidence of a universal model ranking. MLP remains research-only and `/predict` continues using the existing saved RF models. All six models still lost performance relative to internal validation, so dataset shift remains unresolved.