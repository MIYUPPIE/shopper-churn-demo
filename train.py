"""Fit both stages on the survey and save only the model's numbers to model.json.

Usage: python train.py ["path/to/survey.xlsx"]
Same cleaning, coding and models as "Chapter 4 Two-Stage Analysis (CRISP-DM).ipynb".
"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd, sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from statsmodels.miscmodels.ordinal_model import OrderedModel

HERE = Path(__file__).parent
SURVEY = HERE.parent / "DISSERTATION SURVEY  (Responses).xlsx"
AGREE = {"strongly disagree": 1, "disagree": 2, "neutral": 3, "agree": 4, "strongly agree": 5}
SAT = {"very dissatisfied": 1, "dissatisfied": 2, "neutral": 3, "satisfied": 4, "very satisfied": 5}
FREQ = {"rarely": 1, "monthly": 2, "every two weeks": 3, "weekly": 4, "daily": 5}
SPEND = {"under €40": 1, "€40 - €70": 2, "€71 - €99": 3, "€100 and above": 4}
REC = {"this week": 1, "last two weeks": 2, "last month": 3, "last 2 months": 4, "more than 3 months ago": 5}
Q11 = {"very unlikely": 1, "unlikely": 2, "neutral": 3, "likely": 4, "very likely": 5}
LABELS = {
    "recency": {1: "This week", 2: "Last two weeks", 3: "Last month", 4: "Last two months", 5: "More than three months ago"},
    "frequency": {1: "Rarely", 2: "Monthly", 3: "Every two weeks", 4: "Weekly", 5: "Daily"},
    "monetary": {1: "Under €40", 2: "€40 to €70", 3: "€71 to €99", 4: "€100 and above"},
}
INPUTS, BEHAVIOURS = ["value", "pricing", "supervalu"], ["recency", "frequency", "monetary"]
MIN_SUPPORT = 5  # profiles seen fewer times than this are flagged, and their exact count is not published


def load(path=SURVEY):
    raw = pd.read_excel(path)
    raw.columns = [str(c).strip() for c in raw.columns]

    def pair(*parts):
        hits = [c for c in raw.columns if all(p.lower() in c.lower() for p in parts)]
        if len(hits) != 2:
            raise ValueError(f"expected a Tesco and a SuperValu column for {parts}, found {hits}")
        return hits

    store = next(c for c in raw.columns if "which of the stores" in c.lower())
    area = next(c for c in raw.columns if "live in dublin" in c.lower())
    pick = lambda cols: raw[cols[0]].where(raw[store] == "Tesco", raw[cols[1]])
    ok = (raw["Consent"] == "I agree") & raw[store].notna() & (raw[area] != "No, I don't") & (pick(pair("14. are you satisfied")) == "Yes")
    code = lambda cols, m: pick(cols)[ok].astype("string").str.strip().str.lower().map(m).astype(int)  # fails on unknown answers
    d = pd.DataFrame({
        "value": code(pair("matches the value i receive"), AGREE), "pricing": code(pair("satisfied", "pricing"), SAT),
        "supervalu": (raw.loc[ok, store] == "SuperValu").astype(int),
        "recency": code(pair("10. when did you shop last"), REC), "frequency": code(pair("1. how often"), FREQ),
        "monetary": code(pair("2. how much"), SPEND), "intent": code(pair("11. how likely"), Q11)}).reset_index(drop=True)
    d["churn"] = (d.intent >= 4).astype(int)
    return d


def fit(d):
    stage1 = {}
    expected = pd.DataFrame(index=d.index)
    for b in BEHAVIOURS:
        m = OrderedModel(d[b].values, d[INPUTS].astype(float), distr="logit").fit(method="bfgs", maxiter=500, disp=0)
        levels = np.sort(d[b].unique())
        expected[b] = np.asarray(m.model.predict(m.params, exog=d[INPUTS].astype(float).values)) @ levels
        cuts = m.model.transform_threshold_params(np.asarray(m.params))[1:-1]
        stage1[b] = {"levels": levels.tolist(), "coef": [float(m.params[k]) for k in INPUTS], "cuts": [float(c) for c in cuts]}
    sc = StandardScaler().fit(expected)
    lr = LogisticRegression(max_iter=2000).fit(sc.transform(expected), d.churn)
    return {"inputs": INPUTS, "behaviours": BEHAVIOURS, "stage1": stage1,
            "stage2": {"mean": sc.mean_.tolist(), "scale": sc.scale_.tolist(), "coef": lr.coef_[0].tolist(), "intercept": float(lr.intercept_[0])}}


def main():
    d = load(sys.argv[1] if len(sys.argv) > 1 else SURVEY)
    model = fit(d)
    model["labels"] = {b: {str(k): v for k, v in m.items()} for b, m in LABELS.items()}
    n = d.groupby(["supervalu", "value", "pricing"]).size()
    model["support"] = [f"{'SuperValu' if s else 'Tesco'}|{v}|{p}" for (s, v, p), c in n.items() if c >= MIN_SUPPORT]
    model["about"] = {"respondents": len(d), "churners": int(d.churn.sum()), "min_support": MIN_SUPPORT, "scikit_learn": sklearn.__version__,
                      "lowest_score": int(min(d.value.min(), d.pricing.min()))}
    (HERE / "model.json").write_text(json.dumps(model, indent=1, ensure_ascii=False))
    print(f"model.json saved: {len(d)} respondents, {d.churn.sum()} churners; lowest score given: value {d.value.min()}, pricing {d.pricing.min()}")


if __name__ == "__main__":
    main()
