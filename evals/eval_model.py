"""Quality eval: does the two-stage model still predict unseen customers? Needs the survey, so it runs locally only.

Usage: python evals/eval_model.py    Passes when mean ROC-AUC over 50 test sets is at least 0.65.
"""
import sys
from pathlib import Path
import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import RepeatedStratifiedKFold
sys.path.insert(0, str(Path(__file__).parent.parent))
from scoring import MODEL, score
from train import SURVEY, fit, load

THRESHOLD = 0.65
d = load(sys.argv[1] if len(sys.argv) > 1 else SURVEY)
aucs = []
for tr, te in RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=42).split(d, d.churn):
    m = {**MODEL, **fit(d.iloc[tr].reset_index(drop=True))}
    t = d.iloc[te]
    p = [score("SuperValu" if s else "Tesco", int(v), int(q), m)["churn"] for v, q, s in zip(t.value, t.pricing, t.supervalu)]
    aucs.append(roc_auc_score(t.churn, p))
mean = float(np.mean(aucs))
print(f"ROC-AUC {mean:.2f} ± {np.std(aucs):.2f} over {len(aucs)} test sets; threshold {THRESHOLD}: {'PASS' if mean >= THRESHOLD else 'FAIL'}")
sys.exit(mean < THRESHOLD)
