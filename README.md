# Shopping behaviour and churn: research demonstration

A Streamlit app for the two-stage model in Chapter 4.

1. **Stage 1:** store, value for money and satisfaction with pricing predict last visit, frequency and spend.
2. **Stage 2:** that predicted behaviour gives the likelihood of churn (saying they will shop less).

It is a demonstration. It is not accurate enough for decisions about real customers.

## Run it

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/streamlit run app.py --server.address localhost
```

Then open http://localhost:8501.

## Files

| File | Purpose |
|---|---|
| `app.py` | The page |
| `scoring.py` | Scores one customer from `model.json` |
| `model.json` | The model's numbers. It holds no survey answers |
| `train.py` | Rebuilds `model.json` from the survey |
| `tests/` | Checks the scores against Table 4.16, the inputs and the page |
| `evals/eval_model.py` | Checks prediction on unseen people (passes at ROC-AUC 0.65 or above) |

## Test and retrain

```bash
uv pip install --python .venv/bin/python -r requirements-train.txt
.venv/bin/python train.py            # reads ../DISSERTATION SURVEY  (Responses).xlsx
env -u PYTHONPATH .venv/bin/python -m pytest -q   # the prefix keeps ROS test plugins out
.venv/bin/python evals/eval_model.py
```

## Put it online

This folder is meant to be the root of its own GitHub repo. The survey must never be added: `.gitignore` blocks it and the GitHub workflow fails if it appears.

1. Commit, then run `scripts/push-github.sh`. It pushes only this folder to the public repo `MIYUPPIE/shopper-churn-demo` and refuses if a spreadsheet or secrets file is anywhere in the history.
2. In Streamlit Community Cloud, create an app from that repo: branch `main`, file `app.py`, Python 3.12.
3. Each push to the main branch then updates the app. Streamlit does not wait for the tests, so protect the main branch and merge only when they pass.
