"""Forward validation, refit and evaluation of the prespecified ridge designs."""
import csv
from collections import defaultdict
from itertools import combinations
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from common import ROOT, read
from phase_3_1 import bin_index, metrics, save, target
from phase_3_2 import fixed_rows
from phase_4_1 import (MODELS, PENALTIES, design_matrix, fit_ridge, partitions, predictors,
                       probabilities, standardized_split)

OUTPUT = ROOT / "reports" / "phase_4_2"
NAMES = ("equal","frequency","legacy","partial",*MODELS)
LABELS = ("Equal","Home frequency","Legacy Elo","85% Elo","Ridge: Elo","Ridge: raw form","Ridge: smooth form")
IDENTITY = ("match_id","season","date","home_team","away_team")


def select(candidates):
    return min(candidates,key=lambda r:(r["validation_brier"],-r["penalty"]))


def predict(fit, z):
    home,away = probabilities(fit.x,z)
    if not (np.isfinite(home).all() and np.all((home>=0)&(home<=1)) and
            np.allclose(home+away,1,rtol=0,atol=1e-14)):
        raise ValueError("Invalid fixture probabilities")
    return home


def fit_checked(x, y, penalty):
    try:
        fit = fit_ridge(x,y,penalty)
        fit.first_failure = ""
        fit.line_search_c2 = .9
    except RuntimeError as error:
        # Stronger Wolfe curvature condition; same zero start and stopping checks.
        fit = fit_ridge(x,y,penalty,c2=.1)
        fit.first_failure = str(error)
        fit.line_search_c2 = .1
    return fit


def diagnostics(fit):
    return dict(status=int(fit.status), iterations=int(fit.nit),
                gradient_inf=float(np.max(np.abs(fit.jac))),line_search_c2=fit.line_search_c2,first_failure=fit.first_failure)


def score(p,y):
    return metrics(list(zip(map(float,p),map(int,y))))


def train_fold(x,y,parts):
    _,zt,zv=standardized_split(x,parts)
    train,val=parts["train"],parts["validation"]
    candidates=[]
    for penalty in PENALTIES:
        fit=fit_checked(zt,y[train],penalty)
        row=dict(penalty=penalty,**diagnostics(fit))
        for stage,z,idx in (("train",zt,train),("validation",zv,val)):
            result=score(predict(fit,z),y[idx])
            for metric in ("brier","log_loss","accuracy"):
                row[stage+"_"+metric]=result[metric]
        candidates.append(row)
    chosen=select(candidates)
    scaler,zfit,ze=standardized_split(x,parts,refit=True)
    fit=fit_checked(zfit,y[np.r_[train,val]],chosen["penalty"])
    return candidates,chosen,scaler,fit,predict(fit,ze)


def summarize(predictions,master):
    groups=defaultdict(list)
    for r in predictions:
        m=master[r["match_id"]]
        y=target(m)
        if y is None:
            continue
        early=min(int(m[s+"_team_fixtures_before"]) for s in ("home","away"))<3
        for g in ("pooled",r["season"],"early" if early else "later",
                  "folds 1-5" if int(r["fold"])<=5 else "folds 6-11",
                  "usual" if m["usual_home"]=="1" else "non-usual",
                  "pandemic" if m["pandemic"]=="1" else "non-pandemic"):
            groups[g].append((r,y))
    scores,paired,cal=[],[],[]
    for group,obs in groups.items():
        for name in NAMES:
            pairs=[(r[name],y) for r,y in obs]
            scores.append(dict(group=group,model=name,**metrics(pairs)))
            if group=="pooled":
                for b in range(5):
                    cell=[(p,y) for p,y in pairs if bin_index(p)==b]
                    cal.append(dict(model=name,lower=b/5,upper=(b+1)/5,n=len(cell),
                                    mean_probability=mean(p for p,y in cell) if cell else "",
                                    observed=mean(y for p,y in cell) if cell else ""))
        for a,b in combinations(NAMES,2):
            delta=mean((r[b]-y)**2-(r[a]-y)**2 for r,y in obs)
            paired.append(dict(group=group,reference=a,comparison=b,n=len(obs),delta_brier=delta))
    return scores,paired,cal


def figure(scores,paired,cal,directory):
    pooled=[r for r in scores if r["group"]=="pooled"]
    fig,axes=plt.subplots(1,2,figsize=(9,4),sharey=True,layout="constrained")
    for ax,key,title in zip(axes,("brier","log_loss"),("Brier score","Log loss")):
        ax.scatter([r[key] for r in pooled],range(7),color="#145570")
        ax.set(xlabel=title,yticks=range(7),yticklabels=LABELS)
        ax.grid(axis="x",alpha=.25)
    axes[0].invert_yaxis()
    fig.suptitle(f"Forward evaluation: {pooled[0]['n']} decisive fixtures (lower is better)")
    fig.savefig(directory/"scores.pdf",metadata={"CreationDate":None})
    plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,3.6),layout="constrained")
    for name,label in zip(MODELS,LABELS[-3:]):
        series=[r for r in paired if r["group"][:2]=="20" and r["reference"]=="legacy" and r["comparison"]==name]
        ax.plot([r["group"] for r in series],[r["delta_brier"] for r in series],marker="o",label=label)
    ax.axhline(0,color="black",lw=.8)
    ax.tick_params(axis="x",rotation=40)
    ax.set(ylabel="Brier difference (ridge minus legacy Elo)",xlabel="Evaluation season")
    ax.legend(frameon=False,ncol=3)
    fig.savefig(directory/"season_differences.pdf",metadata={"CreationDate":None})
    plt.close(fig)
    fig,axes=plt.subplots(1,3,figsize=(9,3.5),sharey=True,layout="constrained")
    for ax,name,label in zip(axes,MODELS,LABELS[-3:]):
        ax.plot([0,1],[0,1],color=".65",lw=1)
        for r in cal:
            if r["model"]==name and r["n"]:
                p,y=r["mean_probability"],r["observed"]
                ax.scatter(p,y,color="#145570")
                ax.annotate(str(r["n"]),(p,y),xytext=(4,4),textcoords="offset points",fontsize=8)
        ax.set(xlim=(-.03,1.03),ylim=(-.03,1.03),title=label,xlabel="Mean forecast",aspect="equal")
    axes[0].set_ylabel("Observed home-win rate")
    fig.suptitle("Reliability by probability bin (labels give fixture counts)")
    fig.savefig(directory/"calibration.pdf",metadata={"CreationDate":None})
    plt.close(fig)


def main(directory=OUTPUT):
    rows=read("probability_model_features.csv")
    master={r["match_id"]:r for r in read("bbl_economics_master_v2.csv")}
    labels=[target(master[r["match_id"]]) for r in rows]
    y=np.asarray(labels,dtype=float)
    prepared=[predictors(r) for r in rows]
    designs={m:design_matrix(prepared,m) for m in MODELS}
    fixed=fixed_rows("predictions.csv")
    with (ROOT/"reports/phase_3_2/predictions.csv").open(newline="",encoding="utf8") as f:
        retention=list(csv.DictReader(f))
    assert [tuple(r[k] for k in IDENTITY) for r in fixed]==[tuple(r[k] for k in IDENTITY) for r in retention]
    reference={r["match_id"]:r for r in fixed}
    partial={r["match_id"]:float(r["partial"]) for r in retention}
    candidates,selected,coefs,forecasts=[],[],[],[]
    for fold,parts in partitions(rows,labels,fixed_rows("folds.csv")):
        eval_rows=[]
        for i in parts["evaluation"]:
            r=rows[i]
            ref=reference[r["match_id"]]
            assert int(ref["fold"])==fold and all(r[k]==ref[k] for k in IDENTITY)
            eval_rows.append(dict(fold=fold,**{k:r[k] for k in IDENTITY},
                                  **{k:float(ref[k]) for k in NAMES[:3]},partial=partial[r["match_id"]]))
        for name,x in designs.items():
            options,best,scaler,fit,p=train_fold(x,y,parts)
            key=dict(fold=fold,season=eval_rows[0]["season"],model=name)
            candidates.extend(dict(**key,**o) for o in options)
            for r,v in zip(eval_rows,p,strict=True):
                r[name]=float(v)
            eligible=np.isin(parts["evaluation"],parts["scored"])
            result=score(p[eligible],y[parts["evaluation"]][eligible])
            selected.append(dict(**key,penalty=best["penalty"],n_train=len(parts["train"]),
                                 n_validation=len(parts["validation"]),n_evaluation=len(eval_rows),
                                 n_scored=result["n"],train_brier=best["train_brier"],
                                 validation_brier=best["validation_brier"],evaluation_brier=result["brier"],
                                 evaluation_log_loss=result["log_loss"],**diagnostics(fit)))
            for j,term in enumerate(("intercept",*MODELS[name])):
                coefs.append(dict(**key,term=term,beta=fit.x[j],center=scaler.center[j-1] if j else "",
                                  scale=scaler.scale[j-1] if j else ""))
        forecasts.extend(eval_rows)
    assert [r["match_id"] for r in forecasts]==[r["match_id"] for r in fixed]
    scores,paired,cal=summarize(forecasts,master)
    directory.mkdir(exist_ok=True,parents=True)
    for filename,records in (("predictions",forecasts),("candidates",candidates),("selected",selected),
                             ("coefficients",coefs),("metrics",scores),("paired",paired),("calibration",cal)):
        save(filename+".csv",records,directory)
    figure(scores,paired,cal,directory)
    print(f"{len(candidates)} candidate fits; {len(selected)} refits; {len(forecasts)} evaluation fixtures")
    for r in scores[:len(NAMES)]:
        print(r["model"],r["n"],round(r["brier"],6),round(r["log_loss"],6),round(r["accuracy"],4),round(r["calibration_gap"],4))


if __name__=="__main__":
    main()
