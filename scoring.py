"""Score one customer from model.json. Standard library only."""
import json, math
from pathlib import Path

MODEL = json.loads((Path(__file__).parent / "model.json").read_text())
STORES = ("Tesco", "SuperValu")
_logistic = lambda z: 1 / (1 + math.exp(-z))


def score(store, value, pricing, model=MODEL):
    """Stage 1: chance of each behaviour level. Stage 2: churn probability from the expected levels."""
    low = model["about"]["lowest_score"]
    if store not in STORES:
        raise ValueError(f"store must be one of {STORES}")
    if any(isinstance(s, bool) or s not in range(low, 6) for s in (value, pricing)):
        raise ValueError(f"scores must be whole numbers from {low} to 5: nobody in the survey scored lower")
    x = [value, pricing, int(store == "SuperValu")]
    behaviour, z = {}, model["stage2"]["intercept"]
    for i, name in enumerate(model["behaviours"]):
        s1, s2 = model["stage1"][name], model["stage2"]
        eta = sum(c * v for c, v in zip(s1["coef"], x))
        cum = [0.0] + [_logistic(c - eta) for c in s1["cuts"]] + [1.0]
        probs = [b - a for a, b in zip(cum, cum[1:])]
        expected = sum(l * p for l, p in zip(s1["levels"], probs))
        best = max(range(len(probs)), key=probs.__getitem__)
        behaviour[name] = {"expected": expected, "top": max(s1["levels"]), "likely": model["labels"][name][str(s1["levels"][best])], "chance": probs[best], "probs": probs}
        z += s2["coef"][i] * (expected - s2["mean"][i]) / s2["scale"][i]
    return {"behaviour": behaviour, "churn": _logistic(z), "supported": f"{store}|{value}|{pricing}" in model["support"]}
