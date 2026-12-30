import json, re
from pathlib import Path
import pytest
from scoring import MODEL, STORES, score

# Table 4.16 in Chapter 4: store, score on both questions, recency, frequency, spend, churn %
TABLE_4_16 = [("Tesco", 5, 1.26, 4.02, 1.89, 11), ("Tesco", 4, 1.39, 3.58, 1.71, 22), ("Tesco", 3, 1.57, 3.01, 1.53, 41),
              ("SuperValu", 5, 1.99, 3.97, 1.91, 16), ("SuperValu", 4, 2.27, 3.51, 1.72, 33), ("SuperValu", 3, 2.57, 2.92, 1.55, 57)]


@pytest.mark.parametrize("store,s,rec,freq,spend,churn", TABLE_4_16)
def test_matches_the_thesis(store, s, rec, freq, spend, churn):
    r = score(store, s, s)
    assert [round(r["behaviour"][k]["expected"], 2) for k in ("recency", "frequency", "monetary")] == [rec, freq, spend]
    assert round(r["churn"] * 100) == churn


def test_every_input_gives_valid_probabilities():
    for store in STORES:
        for v in range(2, 6):
            for p in range(2, 6):
                r = score(store, v, p)
                assert 0 < r["churn"] < 1
                for b in r["behaviour"].values():
                    assert abs(sum(b["probs"]) - 1) < 1e-9 and min(b["probs"]) >= 0


def test_better_pricing_satisfaction_lowers_churn():
    for store in STORES:
        for v in range(2, 6):
            c = [score(store, v, p)["churn"] for p in range(2, 6)]
            assert c == sorted(c, reverse=True)


@pytest.mark.parametrize("args", [("Lidl", 4, 4), ("Tesco", 1, 4), ("Tesco", 4, 6), ("Tesco", 3.5, 4), ("Tesco", True, 4)])
def test_rejects_answers_the_model_cannot_support(args):
    with pytest.raises(ValueError):
        score(*args)


def test_rare_profile_is_flagged():
    assert score("Tesco", 4, 4)["supported"] and not score("SuperValu", 3, 3)["supported"]


def test_model_file_holds_no_survey_rows():
    text = (Path(__file__).parent.parent / "model.json").read_text()
    longest = max((len(x) for x in _lists(json.loads(text))), default=0)
    assert longest < 20 and not re.search(r"timestamp|consent|gender", text, re.I)
    assert set(MODEL) == {"inputs", "behaviours", "stage1", "stage2", "labels", "support", "about"}


def _lists(x):
    if isinstance(x, list): yield x
    for y in (x.values() if isinstance(x, dict) else x if isinstance(x, list) else ()): yield from _lists(y)
