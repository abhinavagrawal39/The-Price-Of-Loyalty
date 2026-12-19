"""Read-only Phase 2.2 diagnostics. Run from the release root with numpy and matplotlib."""
from collections import Counter, defaultdict
from datetime import date

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from common import ROOT, read

OUT = ROOT / "reports"
PROB = "home_previous_win_probability_legacy"
WIN = "home_previous_match_score"
SIDES = ("home", "away")


def values(rows, key):
    return np.array([float(r[key]) for r in rows])


def table(lines, title, columns, rows):
    lines.extend(["", "## " + title, "", " | ".join(columns), " | ".join(["---"] * len(columns))])
    for row in rows:
        lines.append(" | ".join(f"{v:.4f}".rstrip("0").rstrip(".") if isinstance(v, float)
                                else str(v) for v in row))


def design(rows):
    columns = [np.ones(len(rows))]
    for key in ("venue_id", "season", "away_team"):
        levels = sorted({r[key] for r in rows})
        columns.extend([[r[key] == level for r in rows] for level in levels[1:]])
    w, c = values(rows, WIN), values(rows, PROB) - .5
    columns.extend([values(rows, "weekend"), values(rows, "public_holiday"), w, c, w*c])
    columns.extend(values(rows, k) for k in ("rivalry", "home_days_since_previous_fixture", "season_elapsed_days"))
    return np.column_stack(columns)


def draw(gates, seasons, master, sample):
    blue, orange = "#145570", "#BA592C"
    fig, axes = plt.subplots(1, 2, figsize=(8.5, 3.4), layout="constrained")
    for ax, data, label, step in zip(axes, (gates, np.log(gates)), ("Attendance (spectators)", "Natural log of attendance"), (5000, .25)):
        edges = np.arange(np.floor(min(data)/step)*step, max(data)+step, step)
        ax.hist(data, bins=edges, color=blue, edgecolor="white")
        ax.set(xlabel=label, ylabel="Fixtures")
    fig.suptitle(f"Home-match attendance in S1 (n = {len(sample)})")
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(OUT/"attendance_distributions.pdf")
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(9, 3.7), layout="constrained")
    x = np.arange(len(seasons))
    for rows, label, color, offset in ((master, "All fixtures", "#a4b1b5", -.26),
                                       ([r for r in master if r["attendance_status"] == "accepted"], "Accepted gate", blue, 0),
                                       (sample, "S1", orange, .26)):
        counts = Counter(r["season"] for r in rows)
        ax.bar(x+offset, [counts[s] for s in seasons], width=.26, label=label, color=color)
    ax.set_xticks(x, seasons, rotation=45, ha="right")
    ax.set(ylabel="Fixtures", title="Attendance coverage by season")
    ax.legend(frameon=False, ncol=3)
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(OUT/"attendance_coverage.pdf")
    plt.close(fig)


def main():
    m = read("bbl_economics_master_v2.csv")
    s = read("bbl_primary_analysis_sample.csv")
    ix = {r["match_id"]: r for r in m}
    seasons = sorted({r["season"] for r in m})
    starts = {t: min(r["date"] for r in m if r["season"] == t) for t in seasons}
    lines = ["# Phase 2.2 descriptive tables", "", "Counts refer to fixture rows unless labelled otherwise."]
    gates, q, w = values(s, "attendance"), values(s, PROB), values(s, WIN)
    def summary(a):
        return [len(a), np.mean(a), np.std(a, ddof=1), *np.percentile(a, [0, 5, 25, 50, 75, 95, 100])]
    cols = ["Field", "N", "Mean", "SD", "Min", "P5", "P25", "Median", "P75", "P95", "Max"]
    measures = [("Attendance", gates), ("ln attendance", np.log(gates)), ("Previous p, wins", q[w==1]),
                ("Previous p, losses", q[w==0])]
    measures.extend((k, values(s, k)) for k in ("home_days_since_previous_fixture", "season_elapsed_days"))
    table(lines, "S1 distributions", cols, [[k, *summary(a)] for k,a in measures])
    for r in s:
        day = date.fromisoformat(r["date"])
        assert int(r["weekend"]) == (day.weekday() >= 5)
        assert int(r["rivalry"]) == (r["home_team"].split()[0] == r["away_team"].split()[0])
        assert int(r["season_elapsed_days"]) == (day - date.fromisoformat(starts[r["season"]])).days
        prior = ix[r["home_previous_match_id"]]
        assert int(r["home_days_since_previous_fixture"]) == (day-date.fromisoformat(prior["date"])).days
    calendar = {r["match_id"]: r for r in read("calendar_features.csv")}
    for r in s:
        cal = calendar[r["match_id"]]
        assert r["public_holiday"] == cal["public_holiday"] == str(int(bool(cal["holiday_name"])))
    central = (q >= .35) & (q <= .65)
    assert np.array_equal(central, [r["S7"] == "1" for r in s])
    for row in read("probability_support.csv"):
        if row["sample"] == "S1":
            inside = (q >= float(row["lower"])) & (q < float(row["upper"]))
            assert sum(w[inside]) == int(row["wins"])
            assert sum(1-w[inside]) == int(row["losses"])
    table(lines, "Fixture controls and coverage", ["Field", "Level", "S1"], (
        (k, level, count) for k in ("venue_id","home_team","away_team","rivalry","weekend","public_holiday")
        for level,count in sorted(Counter(r[k] for r in s).items())))
    table(lines, "Matched optional samples", ["Control", "Available", "Missing"], (
        (k, sum(bool(r[k]) for r in s), sum(not r[k] for r in s))
        for k in ("capacity_value","occupancy_rate","school_holiday","start_hour_group","tmin_c","tmax_c","rainfall_mm")))
    table(lines, "Probability support", ["Interval", "Prior wins", "Prior losses"], (
        (f"[{a}, {b}{']' if b==1 else ')'}", sum((q>=a)&(q<b)&(w==1)), sum((q>=a)&(q<b)&(w==0)))
        for a,b in zip([0,.25,.35,.45,.55,.65,.75],[.25,.35,.45,.55,.65,.75,1.])))
    support = []
    for label, mask in [("All", np.ones(len(q), dtype=bool))]+[(t, np.array([r["home_team"]==t for r in s])) for t in sorted({r["home_team"] for r in s})]:
        a,b = q[mask & (w==1)], q[mask & (w==0)]
        counts = [f"{sum(abs(a-p)<=.025)}/{sum(abs(b-p)<=.025)}" for p in (.35,.5,.65)]
        support.append([label,len(set(a)|set(b)),len(a),len(b),max(min(a),min(b)),min(max(a),max(b)),*counts])
    table(lines, "Common ranges and local support", ["Club","Distinct p","W","L","Common min","Common max","0.35 ± .025 W/L","0.50 ± .025 W/L","0.65 ± .025 W/L"], support)
    X = design(s)
    Z = X.copy()
    Z[:,1:] = (X[:,1:]-X[:,1:].mean(axis=0))/X[:,1:].std(axis=0)
    assert X.shape == (355,39) and np.linalg.matrix_rank(Z)==39
    lines.extend(["",f"M3 raw / standardized 2-norm condition numbers: {np.linalg.cond(X):.2f} / {np.linalg.cond(Z):.2f}. Reduced rank: {np.linalg.matrix_rank(X[:,:-3])}."])
    ordered = sorted(s,key=lambda r:int(r["attendance"]))
    table(lines,"Attendance endpoints",["Date","Fixture","Home","Visitors","Gate","Gate evidence"],
          ([r["date"],r["match_id"],r["home_team"],r["away_team"],r["attendance"],f"[source]({r['attendance_source_url']})"] for r in [*ordered[:2],*ordered[-2:]]))
    forecast(m,s,ix,seasons,lines)
    draw(gates,seasons,m,s)
    (OUT/"phase_2_2_tables.md").write_text("\n".join(lines)+"\n",encoding="utf8")


def forecast(m,s,ix,seasons,lines):
    features = read("probability_model_features.csv")
    predictors = ["home_elo_difference_legacy"]+[side+"_"+key for side in SIDES for key in ("form5_mean","form5_n","team_fixtures_before")]
    manifest = read("feature_availability_manifest.csv")
    allowed = {r["variable"] for r in manifest if r["dataset"]=="probability_model_features.csv" and r["availability_category"]=="before current fixture"}
    assert set(predictors)<=allowed
    usable = defaultdict(list)
    history_counts = Counter()
    design_by_season = defaultdict(list)
    for r in features:
        master = ix[r["match_id"]]
        assert all(r[k]==master[k] for k in predictors)
        means,counts,played = [],[],[]
        for side in SIDES:
            n = int(r[side+"_form5_n"])
            mean = r[side+"_form5_mean"]
            assert (mean=="")== (n==0) and 0<=n<=5
            counts.append(n)
            means.append(float(mean) if n else .5)
            played.append(int(r[side+"_team_fixtures_before"]))
        decisive = bool(master["winner"]) and master["regulation_tie"]!="1"
        for group in (["all","decisive"] if decisive else ["all"]):
            for label,flag in (("early",min(played)<3),("club opener",min(played)==0),("missing either mean",min(counts)==0),("both windows full",min(counts)==5)):
                history_counts[group,label]+=int(flag)
        if decisive:
            usable[r["season"]].append(r["match_id"])
            design_by_season[r["season"]].append([1,float(r[predictors[0]]),means[0]-means[1],counts[0]-counts[1]])
    table(lines,"Form coverage",["Condition","All","Decisive"],([k,history_counts["all",k],history_counts["decisive",k]] for k in ("early","club opener","missing either mean","both windows full")))
    table(lines,"Form window sizes",["Prior completed fixtures","Home rows","Away rows"],
          ([n, *[sum(int(r[side+"_form5_n"]) == n for r in features) for side in SIDES]] for n in range(6)))
    for side in SIDES:
        observed = np.array([float(r[side+"_form5_mean"]) for r in features if r[side+"_form5_mean"]])
        lines.append(f"\n{side.title()} observed five-game mean score: N={len(observed)}, range {min(observed):g} to {max(observed):g}, median {np.median(observed):g}.")
    table(lines,"Season inventory",["Season","Fixtures","Accepted gate","S1","Decisive","Home wins"],(
        [t,sum(r["season"]==t for r in m),sum(r["season"]==t and r["attendance_status"]=="accepted" for r in m),sum(r["season"]==t for r in s),len(usable[t]),sum(ix[i]["winner"]==ix[i]["home_team"] for i in usable[t])] for t in seasons))
    splits = read("chronological_splits.csv")
    folds = []
    for j in range(4,len(seasons)):
        train,val,ev = seasons[2:j-1],seasons[j-1],seasons[j]
        if j>=9:
            roles = {r["season"]:r["role"] for r in splits if int(r["fold"])==j-8}
            assert [t for t in seasons if roles[t]=="train"]==train and roles[val]=="validation" and roles[ev]=="evaluation"
        ids=set(usable[ev])
        linked=0
        for r in s:
            p=ix[r["home_previous_match_id"]]
            if p["match_id"] in ids:
                side = r["home_previous_home_or_away"]
                assert p[side+"_team"]==r["home_team"] and p["date"]<r["date"] and p["season"]==r["season"]
                assert np.isclose(float(r[PROB]),float(p[side+"_win_probability_legacy"]))
                linked+=1
        train_x=np.vstack([design_by_season[t] for t in train])
        folds.append([f"{train[0]} to {train[-1]}",len(train_x),val,len(usable[val]),ev,len(ids),linked,np.linalg.matrix_rank(train_x)])
    table(lines,"Forward folds",["Train","Train N","Validate","Val N","Evaluate","Eval N","S1 linked","Train rank / 4"],folds)
    measures=[(k,values(m,k)) for k in ("home_elo_difference_legacy","home_win_probability_legacy","home_win_probability_candidate")]
    for model in ("legacy","candidate"):
        measures.append((model+" team rating",np.array([float(r[f"{side}_pre_match_elo_{model}"]) for r in m for side in SIDES])))
    table(lines,"Released expectations",["Field","N","Mean","SD","Min","P5","P25","Median","P75","P95","Max"],[[k,len(a),a.mean(),a.std(ddof=1),*np.percentile(a,[0,5,25,50,75,95,100])] for k,a in measures])
    ends={}
    changes=defaultdict(list)
    for t in seasons:
        seen=set()
        for r in sorted((r for r in m if r["season"]==t),key=lambda r:r["date"]):
            for side in SIDES:
                team=r[side+"_team"]
                score=int(r["winner"]==team) if r["winner"] else .5 if r["result_status"]=="tie" else None
                for model,k in (("legacy",20),("candidate",24)):
                    rating=float(r[f"{side}_pre_match_elo_{model}"])
                    if team not in seen and (model,team) in ends:
                        prev=ends[model,team]
                        changes[model].append(abs(rating-prev))
                        assert np.isclose(rating,1500+(prev-1500)*(1 if model=="legacy" else .85))
                    p=float(r[f"{side}_win_probability_{model}"])
                    ends[model,team]=rating+(k*(score-p) if score is not None else 0)
                seen.add(team)
    table(lines,"Absolute offseason rating change",["Series","Team transitions","Mean points","Max points"],[[k,len(a),np.mean(a),max(a)] for k,a in changes.items()])


if __name__ == "__main__":
    main()
