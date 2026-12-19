"""Pre-match designs and ridge logistic primitives. The checkpoint audits inputs only."""
from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

from common import read
from phase_3_1 import split_manifest, target
from phase_3_2 import fixed_rows
from v2_history import history

PENALTIES = (.001, .01, .1, 1.)
GAP = "home_elo_difference_legacy"
MODELS = {"elo": (GAP,), "raw": (GAP, "form_mean_difference", "form_count_difference"),
          "smoothed": (GAP, "smoothed_form_difference")}
FORM = ("form5_scores", "form5_n", "form5_mean")
INPUTS = (GAP,) + tuple(side+"_"+key for side in ("home","away") for key in FORM)


def team_form(row, side):
    scores, count, average = (row[side+"_"+key] for key in FORM)
    scores = [float(s) for s in scores.split("|")] if scores else []
    n = int(count)
    if len(scores) != n or n > 5 or any(s not in (0., .5, 1.) for s in scores):
        raise ValueError(f"Inconsistent {side} form history")
    total = sum(scores)
    if (average in ("", None)) != (n == 0) or (n and not np.isclose(float(average), total/n, rtol=0, atol=1e-12)):
        raise ValueError(f"Inconsistent {side} form mean")
    return (float(average) if n else .5), n, (total+1.5)/(n+3)


def predictors(row):
    home, home_n, home_smoothed = team_form(row, "home")
    away, away_n, away_smoothed = team_form(row, "away")
    return {GAP: float(row[GAP]), "form_mean_difference": home-away,
            "form_count_difference": home_n-away_n,
            "smoothed_form_difference": home_smoothed-away_smoothed}


def design_matrix(prepared, model):
    columns = MODELS[model]
    return np.asarray([[row[c] for c in columns] for row in prepared], dtype=float)


def history_inputs(row, histories):
    record = {}
    for side in ("home","away"):
        h = histories[row["match_id"], row[side+"_team"]]
        for key in FORM:
            record[side+"_"+key] = h[key]
        if side == "home":
            record[GAP] = h["elo_difference"]
    return record


@dataclass
class Standardizer:
    center: np.ndarray
    scale: np.ndarray
    constant: np.ndarray

    @classmethod
    def fit(cls, x):
        x = np.asarray(x, dtype=float)
        if x.ndim != 2 or not len(x) or not np.isfinite(x).all():
            raise ValueError("Expected a finite, nonempty training matrix")
        constant = np.ptp(x,axis=0) == 0
        return cls(x.mean(axis=0), np.where(constant,1.,x.std(axis=0)), constant)

    def transform(self, x):
        x = np.asarray(x, dtype=float)
        if x.ndim != 2 or x.shape[1] != self.center.size or not np.isfinite(x).all():
            raise ValueError("Invalid feature matrix")
        z = (x-self.center)/self.scale
        z[:, self.constant] = 0.
        return z


def standardized_split(x, parts, refit=False):
    fit = np.concatenate((parts["train"], parts["validation"])) if refit else parts["train"]
    apply = parts["evaluation"] if refit else parts["validation"]
    scaler = Standardizer.fit(x[fit])
    return scaler, scaler.transform(x[fit]), scaler.transform(x[apply])


def objective(beta, x, y, penalty):
    """Mean logistic loss with slope-only ridge. beta[0] is the intercept."""
    sign = 1.-2.*y
    margins = sign*(beta[0]+x@beta[1:])
    residual = sign*expit(margins)
    value = np.logaddexp(0., margins).mean() + .5*penalty*(beta[1:]@beta[1:])
    gradient = np.r_[residual.mean(), x.T@residual/len(y)+penalty*beta[1:]]
    return value, gradient


def fit_ridge(x, y, penalty, maxiter=500, *, c2=.9):
    x, y = np.asarray(x,dtype=float), np.asarray(y,dtype=float)
    if x.ndim!=2 or y.shape!=(len(x),) or not np.isfinite(x).all() or set(y)!={0.,1.}:
        raise ValueError("Training requires a finite matrix and both binary classes")
    if not np.isfinite(penalty) or penalty<=0:
        raise ValueError("A positive finite penalty is required")
    tol=1e-8
    result=minimize(objective,np.zeros(x.shape[1]+1),args=(x,y,penalty),jac=True,
                    method="BFGS",options={"gtol":tol,"maxiter":maxiter,"c2":c2})
    loss,grad=objective(result.x,x,y,penalty)
    norm=np.linalg.norm(grad,ord=np.inf)
    if not result.success or not np.isfinite(result.x).all() or not np.isfinite(loss) or not norm<=tol:
        raise RuntimeError(f"BFGS status {result.status}: {result.message}; gradient infinity norm {norm:g}")
    return result


def probabilities(beta, x):
    logits=beta[0]+x@beta[1:]
    return expit(logits), expit(-logits)


def partitions(rows, labels, manifest):
    for fold in sorted({int(r["fold"]) for r in manifest}):
        roles={r["season"]:r["role"] for r in manifest if int(r["fold"])==fold}
        parts={role:np.array([i for i,r in enumerate(rows) if roles[r["season"]]==role
                              and (role=="evaluation" or labels[i] is not None)],dtype=int)
               for role in ("train","validation","evaluation")}
        parts["scored"]=np.array([i for i in parts["evaluation"] if labels[i] is not None],dtype=int)
        yield fold,parts


def audit():
    rows=read("probability_model_features.csv")
    master=read("bbl_economics_master_v2.csv")
    by_id={r["match_id"]:r for r in master}
    assert len(rows)==len(by_id)==len({r["match_id"] for r in rows})
    allowed={r["variable"] for r in read("feature_availability_manifest.csv")
             if r["dataset"]=="probability_model_features.csv" and r["forecast_matrix_column"]=="1"
             and r["availability_category"]=="before current fixture"}
    assert set(INPUTS)<=allowed
    histories,_=history(master)
    prepared=[]
    labels=[]
    for r in rows:
        fixture=by_id[r["match_id"]]
        assert all(r[k]==fixture[k] for k in ("date","season","home_team","away_team"))
        check=history_inputs(fixture,histories)
        for key in INPUTS:
            assert r[key]==("" if check[key] is None else str(check[key])), (r["match_id"],key)
        prepared.append(predictors(r))
        labels.append(target(fixture))
    manifest=fixed_rows("folds.csv")
    expected=split_manifest(sorted({r["season"] for r in rows}))
    assert manifest==[dict(r,fold=str(r["fold"])) for r in expected]
    forecasts=fixed_rows("predictions.csv")
    for fold,parts in partitions(rows,labels,manifest):
        ids={rows[i]["match_id"] for i in parts["evaluation"]}
        assert ids=={r["match_id"] for r in forecasts if int(r["fold"])==fold}
        for name,cols in MODELS.items():
            x=design_matrix(prepared,name)
            for refit in (False,True):
                scaler,z,_=standardized_split(x,parts,refit)
                rank=np.linalg.matrix_rank(np.column_stack((np.ones(len(z)),z)))
                if rank!=1+len(cols) or scaler.constant.any():
                    print(f"Fold {fold} {name} refit={refit}: rank {rank}, constants {np.array(cols)[scaler.constant]}")
        print(fold, *(len(parts[k]) for k in ("train","validation","evaluation","scored")))


if __name__=="__main__":
    audit()
