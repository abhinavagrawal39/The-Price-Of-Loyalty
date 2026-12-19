"""Fixed benchmarks, with all probabilities frozen before each local fixture date."""
import csv
from bisect import bisect_right
from collections import defaultdict
from itertools import combinations, groupby
from math import isclose, log
from statistics import mean

from common import ROOT, TEAMS, read

MODELS = ("equal", "frequency", "legacy", "candidate")
OUTPUT = ROOT / "reports" / "phase_3_1"


def target(row):
    if row["winner"] and row["regulation_tie"] != "1":
        return int(row["winner"] == row["home_team"])
    return None


def split_manifest(seasons):
    rows = []
    for fold, evaluation in enumerate(range(4, len(seasons)), 1):
        for i, season in enumerate(seasons):
            if i < 2:
                role = "warmup"
            elif i < evaluation - 1:
                role = "train"
            elif i == evaluation - 1:
                role = "validation"
            elif i == evaluation:
                role = "evaluation"
            else:
                role = "unused future"
            rows.append(dict(fold=fold, season=season, role=role))
    return rows


def replay(rows, settings=(("legacy", 20, 0, 1.), ("candidate", 24, 35, .85))):
    """Replay (name, K, usual-ground bonus, season retention) configurations."""
    ratings = {model: dict.fromkeys(TEAMS, 1500.) for model, _, _, _ in settings}
    wins = decisions = 0
    previous_season = None
    result = {}
    ordered = sorted(rows, key=lambda r: (r["date"], r["match_id"]))
    for _, day_rows in groupby(ordered, key=lambda r: r["date"]):
        day = list(day_rows)
        season = day[0]["season"]
        if season != previous_season:
            for model, _, _, retain in settings:
                if retain != 1:
                    center = mean(ratings[model].values())
                    ratings[model] = {t: center + retain*(v-center) for t,v in ratings[model].items()}
            previous_season = season
        for r in day:
            pred = {"equal": .5, "frequency": (wins+1)/(decisions+2)}
            for model, _, advantage, _ in settings:
                rating = ratings[model]
                h, a = rating[r["home_team"]], rating[r["away_team"]]
                bonus = advantage if r["usual_home"] == "1" else 0
                pred[model] = 1/(1 + 10**(-(h-a+bonus)/400))
                pred["home_rating_"+model] = h
                pred["away_rating_"+model] = a
            result[r["match_id"]] = pred
        for r in day:
            y = target(r)
            if y is not None:
                wins += y
                decisions += 1
            if r["winner"]:
                score = int(r["winner"] == r["home_team"])
            elif r["result_status"] == "tie":
                score = .5
            else:
                continue
            for model, k, _, _ in settings:
                delta = k*(score-result[r["match_id"]][model])
                ratings[model][r["home_team"]] += delta
                ratings[model][r["away_team"]] -= delta
    return result


def bin_index(p):
    if not 0 <= p <= 1:
        raise ValueError("Probability outside [0,1]")
    return bisect_right((.2,.4,.6,.8), p)


def metrics(pairs):
    pbar = mean(p for p,y in pairs)
    rate = mean(y for p,y in pairs)
    loss = []
    for p,y in pairs:
        clipped = max(1e-15, min(1-1e-15,p))
        loss.append(-log(clipped if y else 1-clipped))
    return dict(n=len(pairs), brier=mean((p-y)**2 for p,y in pairs), log_loss=mean(loss),
                accuracy=mean((p>=.5)==y for p,y in pairs), mean_probability=pbar,
                home_win_rate=rate, calibration_gap=rate-pbar)


def save(name, rows, output=None):
    directory = OUTPUT if output is None else output
    with (directory/name).open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    master = read("bbl_economics_master_v2.csv")
    features = {r["match_id"]: r for r in read("probability_model_features.csv")}
    splits = split_manifest(sorted({r["season"] for r in master}))
    released = read("chronological_splits.csv")
    mapped = [dict(r,fold=str(r["fold"]-5)) for r in splits if r["fold"]>5]
    assert mapped == released
    folds = {r["season"]:r["fold"] for r in splits if r["role"]=="evaluation"}
    predictions = replay(master)
    fixtures, groups = [], defaultdict(list)
    for r in master:
        mid = r["match_id"]
        expected = predictions[mid]
        f = features[mid]
        probs = {k:expected[k] for k in ("equal","frequency")}
        for model in ("legacy","candidate"):
            for side in ("home","away"):
                key = f"{side}_win_probability_{model}"
                matrix_key = key.replace("win_probability","pre_match_win_probability") if model=="legacy" else key
                p = float(f[matrix_key])
                oriented = expected[model] if side=="home" else 1-expected[model]
                assert isclose(p,oriented,abs_tol=1e-12,rel_tol=0)
                assert isclose(float(r[f"{side}_pre_match_elo_{model}"]),expected[f"{side}_rating_{model}"],abs_tol=1e-9,rel_tol=0)
                if side=="home":
                    probs[model]=p
        if r["season"] not in folds:
            continue
        fixtures.append(dict(fold=folds[r["season"]], **{k:f[k] for k in ("match_id","season","date","home_team","away_team")}, **probs))
        y = target(r)
        if y is None:
            continue
        early = min(int(f[side+"_team_fixtures_before"]) for side in ("home","away")) < 3
        for group in ("pooled",r["season"],"early" if early else "later",
                      "usual" if r["usual_home"]=="1" else "non-usual",
                      "pandemic" if r["pandemic"]=="1" else "non-pandemic"):
            groups[group].append((probs,y))
    scores, calibration, paired = [], [], []
    for group, observations in groups.items():
        for model in MODELS:
            pairs = [(p[model],y) for p,y in observations]
            scores.append(dict(group=group,model=model,**metrics(pairs)))
            if group=="pooled":
                for i in range(5):
                    cell = [(p,y) for p,y in pairs if bin_index(p)==i]
                    calibration.append(dict(model=model,lower=i/5,upper=(i+1)/5,n=len(cell),
                                            mean_probability=mean(p for p,y in cell) if cell else "",
                                            home_win_rate=mean(y for p,y in cell) if cell else ""))
        for first,second in combinations(MODELS,2):
            diff = mean((p[second]-y)**2-(p[first]-y)**2 for p,y in observations)
            paired.append(dict(group=group,reference=first,comparison=second,n=len(observations),delta_brier=diff))
    for r in paired:
        if r["group"]=="pooled":
            deltas=[v["delta_brier"] for v in paired if v["group"] in folds and
                    (v["reference"],v["comparison"])==(r["reference"],r["comparison"])]
            r.update(seasons_improved=sum(d<0 for d in deltas),seasons_tied=deltas.count(0),seasons_worse=sum(d>0 for d in deltas))
    assert len(groups["pooled"])==sum(len(groups[s]) for s in folds)
    assert len({r["match_id"] for r in fixtures})==len(fixtures)
    OUTPUT.mkdir(exist_ok=True)
    for name,rows in (("folds.csv",splits),("predictions.csv",fixtures),("metrics.csv",scores),
                      ("paired.csv",paired),("calibration.csv",calibration)):
        save(name,rows)
    print(f"{len(master)} replayed, {len(fixtures)} predictions per benchmark, {len(groups['pooled'])} scored, {len(folds)} evaluation seasons")


if __name__=="__main__":
    main()
