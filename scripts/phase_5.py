"""Prespecified S1 attendance regressions and matched expectation comparisons."""
import csv
from collections import defaultdict
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.linalg import lstsq
from scipy.stats import t

from common import ROOT, read
from phase_3_1 import save, target

OUTPUT = ROOT/"reports"/"phase_5"
CONTROLS = ("weekend","public_holiday","rivalry","home_days_since_previous_fixture","season_elapsed_days")
FACTORS = ("venue_id","season","away_team")
METHODS = ("legacy","partial","candidate","elo","raw","smoothed")
GRID = (.35,.50,.65)


def report_rows(path):
    with (ROOT/"reports"/path).open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))


def exposure(win, probability):
    centered=probability-.5
    return dict(q=probability,centered=centered,surprise=win-probability,interaction=win*centered)


def construct():
    master=read("bbl_economics_master_v2.csv")
    released=read("bbl_primary_analysis_sample.csv")
    by_id={r["match_id"]:r for r in master}
    s1={r["match_id"] for r in master if r["S1"]=="1"}
    assert s1=={r["match_id"] for r in released} and len(s1)==len(released)
    forward={r["match_id"]:r for r in report_rows("phase_4_2/predictions.csv")}
    seasonal={r["match_id"]:r for r in report_rows("phase_3_2/predictions.csv")}
    manifest=report_rows("phase_3_1/folds.csv")
    folds={r["season"]:r["fold"] for r in manifest if r["role"]=="evaluation"}
    for season,fold in folds.items():
        assert all(r["season"]<season for r in manifest if r["fold"]==fold and r["role"] in ("train","validation"))
    last={}
    primary,common,audit=[],[],[]
    for r in sorted(master,key=lambda r:(r["date"],r["match_id"])):
        team=r["home_team"]
        mid=r["match_id"]
        if mid in s1:
            prev=last[r["season"],team]
            pid=prev["match_id"]
            assert pid==r["home_previous_match_id"] and prev["date"]<r["date"]
            side="home" if prev["home_team"]==team else "away"
            assert prev[side+"_team"]==team and side==r["home_previous_home_or_away"]
            y=target(prev)
            assert y is not None
            win=y if side=="home" else 1-y
            assert win==int(r["home_previous_match_score"])
            q=float(prev[side+"_win_probability_legacy"])
            base={k:r[k] for k in ("match_id","date","home_team","away_team","season","venue_id","attendance",*CONTROLS)}
            assert all(str(v)!="" for v in base.values()) and int(base["attendance"])>0
            base.update(log_attendance=np.log(int(base["attendance"])),previous_id=pid,previous_date=prev["date"],
                        previous_home=prev["home_team"],previous_away=prev["away_team"],previous_side=side,win=win)
            exp=exposure(win,q)
            for k,field in zip(exp,("win_probability","probability_centered","signed_surprise","result_probability_interaction")):
                assert abs(exp[k]-float(r["home_previous_"+field+"_legacy"]))<1e-12
            base.update({"legacy_"+k:v for k,v in exp.items()})
            primary.append(base)
            pred=forward.get(pid)
            assert bool(pred)==(prev["season"] in folds)
            audit.append(dict(current_id=mid,previous_id=pid,current_date=r["date"],previous_date=prev["date"],
                              season=r["season"],club=team,previous_home=prev["home_team"],previous_away=prev["away_team"],
                              orientation=side,previous_winner=prev["winner"],fold=pred["fold"] if pred else "",
                              status="matched" if pred else "before first evaluation season"))
            if pred:
                assert pred["fold"]==folds[prev["season"]] and all(pred[k]==prev[k] for k in ("date","season","home_team","away_team"))
                assert float(pred["partial"])==float(seasonal[pid]["partial"])
                row=dict(base,fold=pred["fold"])
                for method in METHODS:
                    ph=float(prev["home_win_probability_candidate"] if method=="candidate" else pred[method])
                    assert 0<=ph<=1
                    oriented=ph if side=="home" else 1-ph
                    if method in ("legacy","candidate"):
                        assert abs(oriented-float(prev[side+"_win_probability_"+method]))<1e-12
                    row.update({method+"_"+k:v for k,v in exposure(win,oriented).items()})
                common.append(row)
        for club in (team,r["away_team"]):
            last[r["season"],club]=r
    return primary,common,audit


def matrix(rows,method,model):
    cols={"intercept":np.ones(len(rows))}
    for k in FACTORS:
        for level in sorted({r[k] for r in rows})[1:]:
            cols[f"{k}={level}"]=[r[k]==level for r in rows]
    for k in CONTROLS:
        cols[k]=[float(r[k]) for r in rows]
    if model>=2:
        cols["win"]=[r["win"] for r in rows]
        cols["centered"]=[r[method+"_centered"] for r in rows]
    if model==3:
        cols["interaction"]=[r[method+"_interaction"] for r in rows]
    return list(cols),np.column_stack(list(cols.values()))


def fit(rows,sample,method,model):
    names,x=matrix(rows,method,model)
    y=np.array([r["log_attendance"] for r in rows])
    n,k=x.shape
    b,_,rank,_=np.linalg.lstsq(x,y,rcond=None)
    assert rank==k and np.isfinite(x).all() and np.isfinite(y).all()
    qr_b=lstsq(x,y,lapack_driver="gelsy")[0]
    np.testing.assert_allclose(b,qr_b,rtol=1e-9,atol=1e-10)
    pinv=np.linalg.pinv(x)
    fitted=x@b
    e=y-fitted
    rss=e@e
    r2=1-rss/sum((y-y.mean())**2)
    h=np.einsum("ij,ji->i",x,pinv)
    mse=rss/(n-k)
    clusters=np.array([r["home_team"] for r in rows])
    scores=np.array([pinv[:,clusters==c]@e[clusters==c] for c in sorted(set(clusters))])
    g=len(scores)
    cov=scores.T@scores*(g/(g-1))*((n-1)/(n-k))
    crit=t.ppf(.975,g-1)
    key=dict(sample=sample,method=method,model=f"M{model}")
    coefs=[]
    for i,name in enumerate(names):
        se=np.sqrt(cov[i,i])
        coefs.append(dict(**key,term=name,estimate=b[i],crv1_se=se,lo95=b[i]-crit*se,hi95=b[i]+crit*se))
    z=x.copy()
    z[:,1:]=(x[:,1:]-x[:,1:].mean(0))/x[:,1:].std(0)
    summary=dict(**key,n=n,rank=rank,residual_df=n-k,r_squared=r2,adjusted_r_squared=1-(1-r2)*(n-1)/(n-k),
                 residual_sd=np.sqrt(mse),residual_mean=e.mean(),residual_median=np.median(e),max_abs_residual=max(abs(e)),
                 condition=np.linalg.cond(x),scaled_condition=np.linalg.cond(z),max_leverage=max(h),clusters=g)
    diagnostics=[]
    for i,row in enumerate(rows):
        identifiable=1-h[i]>1e-10
        standardized=e[i]/np.sqrt(mse*(1-h[i])) if identifiable else None
        cook=standardized**2*h[i]/(k*(1-h[i])) if identifiable else None
        diagnostics.append(dict(**key,match_id=row["match_id"],home_team=row["home_team"],venue_id=row["venue_id"],
                                fitted_log=fitted[i],residual=e[i],leverage=h[i],standardized_residual=standardized,cooks_d=cook))
    contrasts=[]
    comparison=[]
    if model==3:
        q=np.array([r[method+"_q"] for r in rows])
        win=np.array([r["win"] for r in rows])
        comparison=[dict(**coefs[-1],n=n,p_min=min(q),p_max=max(q),distinct_q=len(set(q)),
                         common_min=max(min(q[win==0]),min(q[win==1])),common_max=min(max(q[win==0]),max(q[win==1])))]
        for p in GRID:
            v=np.zeros(k)
            v[names.index("win")]=1
            v[-1]=p-.5
            d=v@b
            se=np.sqrt(v@cov@v)
            local=np.abs(q-p)<=.025
            wins=sum(local&(win==1))
            losses=sum(local&(win==0))
            contrasts.append(dict(**key,p=p,local_wins=wins,local_losses=losses,local_two_sided=bool(wins and losses),
                                  log_difference=d,crv1_se=se,log_lo95=d-crit*se,log_hi95=d+crit*se,
                                  percent=100*np.expm1(d),percent_lo95=100*np.expm1(d-crit*se),
                                  percent_hi95=100*np.expm1(d+crit*se)))
    return summary,coefs,diagnostics,contrasts,comparison


def figures(contrasts,comparisons,directory):
    rows=[r for r in contrasts if r["sample"]=="S1"]
    fig,ax=plt.subplots(figsize=(6.5,3.8),layout="constrained")
    for r in rows:
        ax.plot([r["p"]]*2,[r["percent_lo95"],r["percent_hi95"]],color="#145570")
        ax.scatter(r["p"],r["percent"],color="#145570")
    ax.set(xticks=GRID,xlabel="Prior win probability (legacy Elo)",ylabel="Fitted geometric-mean attendance difference (%)",
           title="Previous win versus loss on S1 (355 fixtures)")
    ax.axhline(0,color=".5",lw=.8)
    ax.text(.02,.03,"Pointwise 95% CRV1 intervals; eight home franchises",transform=ax.transAxes,fontsize=9)
    fig.savefig(directory/"primary_contrasts.pdf",metadata={"CreationDate":None})
    plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,4),layout="constrained")
    labels={"legacy":"Legacy Elo","partial":"85% Elo (controlled)","candidate":"Candidate Elo","elo":"Ridge: Elo",
            "raw":"Ridge: raw form","smoothed":"Ridge: smoothed form"}
    for i,r in enumerate(comparisons):
        label=labels[r["method"]]+f" ({r['n']})"
        ax.plot([r["lo95"],r["hi95"]],[label]*2,color=".55")
        ax.scatter(r["estimate"],label,color="#145570")
    ax.invert_yaxis()
    ax.axvline(0,color=".4",lw=.8)
    ax.set(xlabel="Interaction coefficient (log points per unit probability)",title="Expectation sensitivity with preliminary 95% CRV1 intervals")
    fig.savefig(directory/"interaction_comparison.pdf",metadata={"CreationDate":None})
    plt.close(fig)


def main(directory=OUTPUT):
    directory.mkdir(exist_ok=True,parents=True)
    primary,common,audit=construct()
    for name,rows in (("primary",primary),("common",common),("fixture_audit",audit)):
        save(name+".csv",rows,directory)
    checks=[dict(stage="5.1",check="S1 identities, previous club, side, chronology and released transforms",n=len(primary)),
            dict(stage="5.1",check="Forward fold and oriented probabilities matched",n=len(common))]
    save("validation.csv",checks,directory)
    print("5.1 validated:",len(primary),len(common))
    summaries,coefficients,residuals,contrasts,comparisons=[],[],[],[],[]
    for sample,rows in (("S1",primary),("common",common)):
        for method,model in ([("legacy",i) for i in (1,2,3)] if sample=="S1" else [(m,3) for m in METHODS]):
            summary,coef,diag,ct,comp=fit(rows,sample,method,model)
            summaries.append(summary)
            coefficients.extend(coef)
            residuals.extend(diag)
            contrasts.extend(ct)
            comparisons.extend(comp)
        checks.append(dict(stage="5.2" if sample=="S1" else "5.3",check="Full rank, finite rows and SVD/pivoted QR agreement",n=len(rows)))
        save("validation.csv",checks,directory)
    for name,rows in (("regressions",summaries),("coefficients",coefficients),("residuals",residuals),
                      ("contrasts",contrasts),("expectation_comparison",comparisons)):
        save(name+".csv",rows,directory)
    figures(contrasts,comparisons,directory)


if __name__=="__main__":
    main()
