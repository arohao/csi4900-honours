"""Freeze six research configurations without consulting external data."""
import argparse
import json
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                             roc_auc_score, average_precision_score)

from common import ROOT, RESULTS, load_schema, digest_file


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--results-dir', type=Path, default=RESULTS / 'mlp_comparison')
    args = parser.parse_args()
    train_path = ROOT / 'data' / 'comp_train.csv'
    val_path = ROOT / 'data' / 'comp_validation.csv'
    missing = [path for path in (train_path, val_path) if not path.is_file()]
    if missing:
        raise FileNotFoundError('Missing required CompPhish split files:\n' +
                                '\n'.join(str(path) for path in missing))
    hashes = {'train_sha256': digest_file(train_path),
              'validation_sha256': digest_file(val_path)}
    baseline_path = RESULTS / 'frozen_models' / 'freeze_metadata.json'
    if baseline_path.exists():
        baseline = json.loads(baseline_path.read_text())
        if any(baseline[key] != value for key, value in hashes.items()):
            raise ValueError('CompPhish split hashes differ from the original frozen LR/RF baseline')
    out = args.results_dir / 'frozen_models'
    validation_output = args.results_dir / 'validation_metrics.csv'
    for path in (out, validation_output):
        if path.exists():
            raise FileExistsError(f'{path} exists; do not silently replace frozen results')
    train, val = pd.read_csv(train_path), pd.read_csv(val_path)
    schema = load_schema()
    feature_sets = {'url_only': schema[:47], 'url_html': schema}
    configs = {
        'logistic_regression': lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, random_state=42)),
        'random_forest': lambda: RandomForestClassifier(n_estimators=300, random_state=42, n_jobs=-1),
        'mlp': lambda: make_pipeline(StandardScaler(), MLPClassifier(
            hidden_layer_sizes=(64, 32), activation='relu', solver='adam',
            alpha=0.0001, max_iter=1000, early_stopping=False, random_state=42)),
    }
    out.mkdir(parents=True)
    rows, settings, iterations = [], {}, {}
    for fs_name, columns in feature_sets.items():
        for model_name, constructor in configs.items():
            model = constructor()
            # The pipeline learns scaling exclusively from the training split.
            model.fit(train[columns], train['label'])
            proba = model.predict_proba(val[columns])[:, list(model.classes_).index(1)]
            pred = (proba >= 0.5).astype(int)
            name = f'{fs_name}_{model_name}'
            joblib.dump(model, out / f'{name}.joblib')
            classifier = model.steps[-1][1] if hasattr(model, 'steps') else model
            settings[name] = {
                'classifier': type(classifier).__name__,
                'hyperparameters': classifier.get_params(),
                'scaler': model.steps[0][1].get_params() if hasattr(model, 'steps') else None,
            }
            if model_name == 'mlp':
                iterations[name] = int(classifier.n_iter_)
            rows.append({'subset': 'validation', 'features': fs_name, 'model': model_name,
                         'n': len(val), 'phish_n': int((val['label'] == 1).sum()),
                         'accuracy': accuracy_score(val['label'], pred),
                         'precision': precision_score(val['label'], pred, pos_label=1, zero_division=0),
                         'recall': recall_score(val['label'], pred, pos_label=1, zero_division=0),
                         'f1': f1_score(val['label'], pred, pos_label=1, zero_division=0),
                         'roc_auc': roc_auc_score(val['label'], proba),
                         'pr_auc': average_precision_score(val['label'], proba)})
            print(name, rows[-1])
    (out / 'freeze_metadata.json').write_text(json.dumps({
        **hashes, 'schema': schema, 'sklearn_version': sklearn.__version__,
        'threshold': 0.5, 'positive_label': 1,
        'train_n': len(train), 'validation_n': len(val),
        'model_settings': settings, 'mlp_iterations': iterations,
        'validation_metrics': rows,
    }, indent=2))
    pd.DataFrame(rows).to_csv(validation_output, index=False)
    print('Frozen artifacts saved at:', out)


if __name__ == '__main__':
    main()
