# Research Methodology

## 1. Research Objective

This project investigates whether combining URL-based features with HTML and webpage features improves phishing website detection compared with using URL-based features alone.

The research question is:

**Does combining URL-based features with HTML and webpage/body features improve cross-dataset phishing detection performance compared with using URL-based features alone?**

To investigate this question, Logistic Regression, Random Forest, and a small multilayer perceptron were compared using URL-only and combined URL + HTML features. The models were trained on CompPhish and tested on independent PhreshPhish records to assess generalization to previously unseen websites.

## 2. Datasets

Two datasets were used in this project.

### 2.1 CompPhish

CompPhish was used for training, cross-validation, and internal validation.

The dataset contains extracted URL and HTML features for legitimate and phishing websites.

After removing duplicate URLs, 15,351 records remained.

The dataset was divided into:

| Split | Records |
|---|---:|
| Training | 12,826 |
| Validation | 2,525 |
| Total | 15,351 |

A domain-aware split was performed using `GroupShuffleSplit` with `random_state=42`.

Websites were grouped by registered domain to prevent the same registered domain from appearing in both the training and validation sets.

The target labels were:

- `0`: Legitimate website
- `1`: Phishing website

### 2.2 PhreshPhish

PhreshPhish was used for independent cross-dataset evaluation.

A preliminary sample was used during pipeline development and validation. Those preliminary records were excluded from the final evaluation sample.

The final evaluation used 3,000 websites:

- 1,500 legitimate websites
- 1,500 phishing websites

The final sample was selected before evaluation, and its selection manifest was preserved to ensure reproducibility.

An additional domain-disjoint subset was constructed by excluding records whose registered domains appeared in the CompPhish training dataset.

| Evaluation subset | Records | Unique registered domains |
|---|---:|---:|
| Full external | 3,000 | 2,038 |
| Domain-disjoint | 2,246 | 1,811 |

The full external evaluation measures performance on an independent dataset, while the domain-disjoint evaluation provides a stricter assessment by removing registered-domain overlap with training data.

Domain-disjoint evaluation does not guarantee complete independence between phishing campaigns or website templates.

## 3. Feature Extraction

The models use features describing different characteristics of a website.

A total of 70 features were used:

| Feature category | Number of features | Examples |
|---|---:|---|
| URL-based | 47 | URL length, domain length, special characters, brand-related patterns |
| HTML-based | 23 | Forms, links, images, scripts, external resources |
| Total | 70 | |

The original CompPhish feature extraction implementation was adapted into a reusable Python pipeline.

The pipeline accepts a URL and its corresponding HTML content, extracts the required features, and returns values in a consistent format.

### 3.1 Feature Validation

Feature validation was performed to check consistency with the original feature extraction implementation.

The validation process included:

- Comparing reconstructed URL features against existing CompPhish feature values.
- Testing brand-related feature extraction.
- Testing HTML features using controlled HTML examples.
- Comparing the reconstructed HTML calculations with the original extractor.
- Checking that the combined pipeline returned all 70 expected features.

Most URL features matched the original dataset values. A small number of discrepancies were identified in threshold-dependent and brand-related features.

HTML extraction was verified through controlled consistency tests, although the original historical HTML snapshots were not available for complete record-by-record verification.

These limitations were documented rather than modifying the feature definitions based on external evaluation performance.

### 3.2 Training-Derived Thresholds

Some URL features depend on dataset-level thresholds, including:

- `url_more_than_mean`
- `domain_more_than_mean`

These thresholds were calculated using CompPhish training data and preserved in `training_thresholds.json`.

For the final external evaluation, the same training-derived thresholds were applied to PhreshPhish.

This prevented external evaluation records from influencing the feature thresholds.

## 4. Machine Learning Models

The research comparison evaluates Logistic Regression (LR), Random Forest (RF), and a multilayer perceptron (MLP) on identical saved splits and external records. Earlier grouped cross-validation and bootstrap analyses remain historical LR/RF-only evidence.

### 4.1 Logistic Regression

Logistic Regression was used as a linear classification baseline.

Configuration:

- `StandardScaler` preprocessing
- `max_iter=2000`
- `random_state=42`

Scaling was included in a scikit-learn pipeline so that the scaler could be fitted using training data only.

### 4.2 Random Forest

Random Forest was used as a nonlinear ensemble classification model.

Configuration:

- `n_estimators=300`
- `random_state=42`
- `n_jobs=-1`

### 4.3 Research-Only Multilayer Perceptron

The MLP uses a scikit-learn pipeline of `StandardScaler` followed by `MLPClassifier` with:

- `hidden_layer_sizes=(64, 32)`
- `activation="relu"`
- `solver="adam"`
- `alpha=0.0001`
- `max_iter=1000`
- `early_stopping=False`
- `random_state=42`

The measured URL-only and URL + HTML MLP fits stopped after 190 and 131 iterations, respectively, before the 1,000-iteration limit. Neither run emitted a convergence warning.

For both LR and MLP, scaling is fitted on CompPhish training records only and then applied unchanged to validation and external records. RF does not use scaling. There is no hyperparameter or threshold tuning on the held-out validation or external data.

### 4.4 Feature Configurations

Three configurations were investigated during development:

1. **URL-only:** Uses 47 URL features.
2. **HTML-only:** Uses 23 HTML features.
3. **URL + HTML:** Uses all 70 features.

The main research comparison focused on URL-only and URL + HTML.

The three-model comparison uses exactly two configurations: URL-only (`schema[:47]`) and URL + HTML (all 70 schema features), giving six fitted models. It does not add an HTML-only MLP experiment.

For all six models, positive label `1` means phishing; predict phishing when its probability is `>= 0.5`. F1, precision, and recall refer to this positive class.

## 5. Experimental Design

The evaluation was organized into three main stages:

1. Internal validation using CompPhish.
2. Five-fold grouped cross-validation using CompPhish training data.
3. Independent cross-dataset evaluation using PhreshPhish.

The grouped cross-validation stage below is historical LR/RF evidence only. The new six-model comparison covers the saved internal validation split and the same held-out external manifest; no MLP grouped cross-validation or bootstrap results are claimed.

### 5.1 Internal Validation

The CompPhish training set was used to fit the models.

The separate CompPhish validation set was used to evaluate model performance on unseen registered domains within the same dataset.

This provided a baseline for comparing internal performance with external performance.

The comparison reuses the original saved `data/comp_train.csv` (12,826 rows) and `data/comp_validation.csv` (2,525 rows), recovered from `machine_learning/data/` at commit `9e202f7`; no split was regenerated. Each CSV contains `url`, `label`, and all 70 feature columns named in the original freeze metadata's `schema`, in that feature order when constructing model inputs. Required SHA-256 hashes from `results/final_experiment/frozen_models/freeze_metadata.json` are:

| Split | Required SHA-256 |
|---|---|
| Training | `d95f6f8e693422161fd1a0da66c643ed5d32f5c29594b5decedb502f748127d3` |
| Validation | `5fed4c4a5e01193a8005a5d80d65442dc3b1c113d4aa7bdafd981697e22b439c` |

### 5.2 Five-Fold Grouped Cross-Validation

Five-fold cross-validation was performed using `StratifiedGroupKFold` with:

- `n_splits=5`
- `shuffle=True`
- `random_state=42`

The cross-validation experiment used the CompPhish training set, leaving the separate validation set unchanged.

Websites were grouped by registered domain. Each validation fold contained domains that did not appear in that fold's training portion.

For every fold:

1. The training and validation portions were identified.
2. Fold-specific URL length and domain length thresholds were calculated using the fold's training records.
3. The threshold-dependent features were updated for that fold.
4. A new model was trained.
5. Predictions were generated for the validation portion.
6. Evaluation metrics were recorded.

For Logistic Regression, feature scaling was fitted separately within each training fold.

The experiment used four model configurations across five folds, resulting in 20 model fits.

The mean and standard deviation of each evaluation metric were calculated across the five folds.

**Cross-validation results**

| Model | Features | Mean F1 | F1 Standard Deviation | Mean ROC-AUC |
|---|---|---:|---:|---:|
| Logistic Regression | URL-only | 0.9007 | 0.0375 | 0.9668 |
| Logistic Regression | URL + HTML | 0.9347 | 0.0324 | 0.9855 |
| Random Forest | URL-only | 0.9338 | 0.0110 | 0.9801 |
| Random Forest | URL + HTML | 0.9595 | 0.0100 | 0.9932 |

The combined feature configuration achieved higher mean F1-scores for both algorithms.

The improvement was observed in all five folds.

The URL and domain threshold features were recalculated within each fold. Their exact implementation should remain consistent with the original feature extractor.

### 5.3 Independent Cross-Dataset Evaluation

The final models were trained using CompPhish and frozen before evaluation on the final PhreshPhish sample.

The external dataset was not used to retrain the frozen models or optimize classification thresholds.

The same feature extraction pipeline and training-derived thresholds were used.

Two external evaluations were conducted:

**Full external evaluation:** All 3,000 selected PhreshPhish samples.

**Domain-disjoint evaluation:** The 2,246 records remaining after registered-domain overlap filtering.

This design allowed the project to investigate both cross-dataset performance and the effect of removing overlapping registered domains.

## 6. Evaluation Metrics

Six metrics were used to evaluate model performance.

| Metric | Purpose |
|---|---|
| Accuracy | Percentage of correctly classified websites |
| Precision | Proportion of predicted phishing websites that were phishing |
| Recall | Proportion of actual phishing websites correctly detected |
| F1-score | Harmonic mean of precision and recall |
| ROC-AUC | Ability to distinguish between classes across thresholds |
| PR-AUC | Precision-recall performance across thresholds |

F1-score was the primary comparison metric because both false positives and false negatives are important in phishing detection.

ROC-AUC and PR-AUC were also reported to assess model discrimination beyond a single classification threshold.

## 7. Measured Three-Model Results

All six models were fitted afresh on the recovered CompPhish training split using scikit-learn 1.7.2, then evaluated without refitting on the same saved validation split and PhreshPhish sample. Results are saved under `results/final_experiment/mlp_comparison/`. Original LR/RF artifacts remain unchanged in the parent directory; they were produced with scikit-learn 1.9.1. Small RF differences from historical scores must not be mistaken for an MLP effect. All comparisons below use the newly fitted baselines and a shared probability threshold of 0.5.

### 7.1 Internal Validation

The validation set contains 2,525 records, including 854 phishing records. `validation_metrics.csv` contains the full-precision metrics.

| Model | Features | F1 | Precision | Phishing recall |
|---|---|---:|---:|---:|
| Logistic Regression | URL-only | 0.8538 | 0.8896 | 0.8208 |
| Random Forest | URL-only | 0.8990 | 0.8964 | 0.9016 |
| MLP (64, 32) | URL-only | 0.8946 | 0.8800 | 0.9098 |
| Logistic Regression | URL + HTML | 0.9111 | 0.9100 | 0.9122 |
| Random Forest | URL + HTML | 0.9466 | 0.9483 | 0.9450 |
| MLP (64, 32) | URL + HTML | 0.9315 | 0.9479 | 0.9157 |

RF achieved the highest internal F1 for both feature configurations. The URL-only MLP had slightly higher phishing recall than RF but lower precision; the combined MLP had lower precision and recall than the combined RF.

### 7.2 Full External Evaluation

The held-out PhreshPhish sample contains 3,000 records, balanced between legitimate and phishing websites.

| Model | Features | F1 | Precision | Phishing recall |
|---|---|---:|---:|---:|
| Logistic Regression | URL-only | 0.6935 | 0.6239 | 0.7807 |
| Random Forest | URL-only | 0.6976 | 0.6034 | 0.8267 |
| MLP (64, 32) | URL-only | 0.7080 | 0.6539 | 0.7720 |
| Logistic Regression | URL + HTML | 0.8052 | 0.7836 | 0.8280 |
| Random Forest | URL + HTML | 0.8190 | 0.8206 | 0.8173 |
| MLP (64, 32) | URL + HTML | 0.7590 | 0.7984 | 0.7233 |

The URL-only MLP exceeded both URL-only baselines in F1, but not phishing recall. With URL + HTML, RF achieved the highest F1 overall; MLP trailed both RF and LR. Adding HTML improved external F1 for all three algorithms, but it did not make MLP the strongest generalizing model.

### 7.3 Domain-Disjoint Evaluation

The stricter subset contains 2,246 records, including 1,155 phishing records, after removing registered domains present in CompPhish training.

| Model | Features | F1 | Precision | Phishing recall |
|---|---|---:|---:|---:|
| Logistic Regression | URL-only | 0.6712 | 0.6225 | 0.7281 |
| Random Forest | URL-only | 0.6777 | 0.5975 | 0.7827 |
| MLP (64, 32) | URL-only | 0.6794 | 0.6408 | 0.7229 |
| Logistic Regression | URL + HTML | 0.7739 | 0.7628 | 0.7853 |
| Random Forest | URL + HTML | 0.7822 | 0.7952 | 0.7697 |
| MLP (64, 32) | URL + HTML | 0.7105 | 0.7627 | 0.6649 |

The same ordering held: MLP narrowly led the URL-only models in F1, while combined RF was strongest overall. The committed `final_metrics.csv` contains both external subsets. The generated `final_predictions.csv` preserves per-record predictions locally, but contains raw URLs and registered domains and is excluded from staging.

### 7.4 RF-versus-MLP Hypothesis and Deployment Decision

The hypothesis was that RF would match or beat MLP on PhreshPhish F1, assessed separately for each feature configuration. The measured F1 differences below are MLP minus RF; `rf_mlp_comparison.csv` also records precision and phishing recall for each comparison.

| Evaluation | URL-only F1 difference | URL + HTML F1 difference |
|---|---:|---:|
| Internal validation | -0.0044 | -0.0151 |
| Full external | +0.0104 | -0.0600 |
| Domain-disjoint | +0.0018 | -0.0718 |

The hypothesis held for URL + HTML but not URL-only on either external subset. It therefore did not hold across both feature configurations. This is a descriptive, single-seed result; the historical bootstrap does not establish statistical significance for RF-versus-MLP differences.

The URL-only F1 gain came with lower phishing recall: 0.7720 versus RF's 0.8267 on the full sample, and 0.7229 versus 0.7827 on the domain-disjoint subset. For combined features, MLP reduced both precision and phishing recall relative to RF. These findings do not justify replacing the existing RF deployment: the best overall model remains combined RF, and the small URL-only F1 gain does not establish a sufficiently robust benefit given the missed-phishing tradeoff. MLP remains research-only; neither backend model nor `/predict` was changed.

## 8. Statistical Analysis

Domain-grouped bootstrap resampling was used to estimate uncertainty in the F1-score improvements.

This analysis is historical LR/RF-only evidence about adding HTML features. It neither evaluates MLP nor estimates uncertainty for RF-versus-MLP differences.

For each comparison, the difference between combined-feature and URL-only F1-scores was calculated using paired predictions on the same evaluation records.

Bootstrap sampling was performed at the registered-domain level to account for websites sharing the same domain.

A total of 5,000 bootstrap resamples were used.

### Results

| Evaluation | Model | F1 Improvement | 95% Confidence Interval |
|---|---|---:|---|
| Full external | Logistic Regression | +0.1117 | [0.0810, 0.1491] |
| Full external | Random Forest | +0.1202 | [0.0934, 0.1496] |
| Domain-disjoint | Logistic Regression | +0.1027 | [0.0853, 0.1204] |
| Domain-disjoint | Random Forest | +0.1038 | [0.0834, 0.1254] |

All four confidence intervals were above zero.

This supports the conclusion that combining URL and HTML features produces a consistent improvement in F1-score under the tested conditions.

## 9. Dataset Shift

An important finding was the decrease in performance between internal CompPhish evaluation and external PhreshPhish evaluation.

Although the combined models achieved high F1-scores during internal validation and cross-validation, their performance decreased on the independent dataset.

Feature distribution analysis also identified differences between CompPhish and PhreshPhish, including URL length characteristics, token counts, and other URL-based properties.

These findings suggest that dataset shift affects phishing model generalization.

Adding HTML features improves performance but does not eliminate the challenges of transferring models between datasets.

## 10. Backend Implementation

A Python backend was developed using FastAPI to demonstrate the trained phishing detection models.

Two frozen Random Forest models are used:

- **URL-only model:** Uses 47 URL features.
- **URL + HTML model:** Uses all 70 features.

The backend provides a `/predict` endpoint that accepts website information in JSON format.

The MLP is research-only. `/predict` continues to use the existing saved RF models; the research comparison does not replace backend artifacts.

For each request, the backend:

1. Validates the input.
2. Extracts the required features.
3. Selects the appropriate trained model.
4. Generates a classification.
5. Returns the predicted label and model-estimated phishing score.

The frontend is maintained in a separate React repository and communicates with the backend through HTTP requests.

The backend currently accepts supplied URL and HTML content. Automatic retrieval of webpage HTML is not part of the current inference endpoint.

## 11. Reproducibility

The project preserves the scripts and artifacts used to produce the experimental results.

Important files include:

| File or directory | Purpose |
|---|---|
| `research/preprocessing/` | Dataset preparation |
| `research/evaluation/` | Model evaluation and cross-validation |
| `research/validation/` | Feature validation |
| `research/final_experiment/` | Final external experiment |
| `phishing_pipeline/` | Feature extraction implementation |
| `data/training_thresholds.json` | Training-derived feature thresholds |
| `data/final_experiment/final_manifest.csv` | Final sample selection |
| `results/grouped_cv_folds.csv` | Individual cross-validation fold metrics |
| `results/grouped_cv_summary.csv` | Cross-validation summary |
| `results/final_experiment/final_metrics.csv` | Final evaluation metrics |
| `results/final_experiment/final_grouped_confidence_intervals.csv` | Bootstrap results |
| `results/final_experiment/baseline_validation_metrics.csv` | Recovered historical LR/RF validation metrics, separate from the new comparison |
| `results/final_experiment/mlp_comparison/validation_metrics.csv` | New six-model internal validation metrics |
| `results/final_experiment/mlp_comparison/final_metrics.csv` | New six-model external metrics |
| `results/final_experiment/mlp_comparison/final_predictions.csv` | Local-only per-record external predictions containing raw URLs |
| `results/final_experiment/mlp_comparison/rf_mlp_comparison.csv` | Measured RF-versus-MLP differences |
| `results/final_experiment/mlp_comparison/frozen_models/freeze_metadata.json` | Committed settings, split hashes, validation metrics, and MLP iteration counts |
| `results/final_experiment/mlp_comparison/frozen_models/*.joblib` | Six local-only fitted models; excluded from staging |

The final models were saved before external evaluation, and the final sample selection was preserved.

For the new MLP comparison, only aggregate metrics, comparison summaries, and freeze metadata are committed. The raw-URL prediction CSV and all six generated model binaries remain local and are ignored, including in fresh `mlp_comparison*` output directories. The two RF binaries alone total about 79 MiB; publishing generated fitted models is unnecessary for this research-only change. Existing tracked historical artifacts are not removed or modified by these exclusions.

### Running the Three-Model Comparison

The original CompPhish splits were recovered from commit `9e202f7`. To recover them in another checkout, run the following from the repository root. Disabling Git's automatic CRLF conversion preserves the original byte-level hashes:

```bash
git -c core.autocrlf=false archive --format=tar --output=comp_splits.tar 9e202f7 machine_learning/data/comp_train.csv machine_learning/data/comp_validation.csv
tar -xf comp_splits.tar --strip-components=2 -C data
```

The comparison scripts validate split hashes against the original freeze metadata. With the splits available, the training and evaluation commands are:

```bash
python research/final_experiment/03_freeze_models.py
python research/final_experiment/04_evaluate_final.py
```

The default output namespace is `results/final_experiment/mlp_comparison/`, preserving the original frozen models and historical results. Training writes `frozen_models/` and `validation_metrics.csv`; evaluation uses the saved external manifest and writes `final_metrics.csv` and `final_predictions.csv`. The completed run already occupies this directory, and scripts refuse to overwrite frozen artifacts. To reproduce it, pass a fresh directory to both commands:

```bash
python research/final_experiment/03_freeze_models.py --results-dir results/final_experiment/mlp_comparison_isolated
python research/final_experiment/04_evaluate_final.py --results-dir results/final_experiment/mlp_comparison_isolated
```

The measured run used NumPy 1.26.4, pandas 2.3.2, scikit-learn 1.7.2, and joblib 1.5.2. The original freeze metadata records scikit-learn 1.9.1; the new comparison refitted LR and RF alongside MLP rather than loading those older artifacts. New freeze metadata records the actual scikit-learn version and original split hashes. Reloaded model predictions and all reported F1, precision, and recall values were checked against the saved results; LR/MLP scaler means and sample counts matched the 12,826 training records only.

## 12. Limitations

Several limitations should be considered when interpreting the results.

- Some reconstructed URL feature values differed from the original CompPhish dataset.
- Historical HTML snapshots were unavailable for complete record-level verification of HTML features.
- The cross-validation experiment used previously extracted features, with fold-specific corrections applied to two threshold-dependent features.
- Registered-domain separation does not guarantee independence between phishing campaigns or related websites.
- The final external evaluation used a selected subset of PhreshPhish rather than the complete dataset.
- Model performance decreased substantially between the training dataset and the external dataset.
- The MLP comparison used one fixed architecture and random seed; it does not establish that every MLP would perform similarly, and no RF-versus-MLP confidence intervals were estimated.
- The backend's phishing score is not a calibrated probability and should not be interpreted as a guarantee that a website is safe.

## 13. Conclusion

Combining URL and HTML features improved PhreshPhish F1 for LR, RF, and MLP. Historical LR/RF grouped cross-validation and domain-grouped bootstrap results support the HTML-feature benefit for those two algorithms, but do not supply MLP uncertainty estimates.

The RF-versus-MLP hypothesis was only partially supported: RF beat MLP with URL + HTML, but MLP had higher URL-only external F1. On the full PhreshPhish sample, combined RF achieved F1 0.8190 versus MLP's 0.7590; on the domain-disjoint subset, RF achieved 0.7822 versus 0.7105. URL-only MLP improved F1 by 0.0104 on the full sample and just 0.0018 on the domain-disjoint subset, while lowering phishing recall relative to RF on both.

The MLP did not improve generalization enough to justify replacing the deployed RF models under this evaluation. URL + HTML RF performed best overall, and the modest URL-only MLP advantage involved lower phishing recall rather than an across-the-board improvement. This was a single-seed comparison (`random_state=42`) for the tested architecture, threshold, and datasets, not proof that RF universally outperforms neural networks. The MLP stays in the research pipeline and `/predict` continues using the existing saved RF models.

All six models performed worse externally than on CompPhish validation. Adding HTML and changing the model family did not eliminate dataset shift.
