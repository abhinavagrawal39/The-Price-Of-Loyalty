"""Small-cluster inference for the prespecified S1 interaction (last design column)."""
from itertools import product

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.linalg import lstsq
from scipy.stats import t

from common import ROOT
from phase_3_1 import save
from phase_5 import construct, matrix, report_rows

OUT = ROOT/"reports"/"phase_6_1"


def solve(x,y):
    b,_,rank,_=lstsq(x,y,cond=max(x.shape)*np.finfo(float).eps,lapack_driver="gelsy")
    if rank != x.shape[1]:
        raise ValueError("Unidentified design")
    return b


def restricted(x,y,null):
    b=np.r_[solve(x[:,:-1],y-x[:,-1]*null),null]
    residual=y-x@b
    np.testing.assert_allclose(x[:,:-1].T@residual,0,atol=1e-8)
    assert b[-1]==null
    return x@b,residual


def correction(n,k,g):
    if g<2 or n<=k:
        raise ValueError("Insufficient clusters or residual degrees of freedom")
    return g/(g-1)*(n-1)/(n-k)


def covariance(inverse,residual,groups):
    labels=np.unique(groups)
    scores=np.array([inverse[:,groups==c]@residual[groups==c] for c in labels])
    k,n=inverse.shape
    return correction(n,k,len(labels))*(scores.T@scores)


def tail_count(stats,observed):
    a=np.abs(stats)
    if not np.isfinite(a).all() or not np.isfinite(observed):
        raise ValueError("Undefined bootstrap statistic")
    return int(np.count_nonzero((a>=abs(observed)) | np.isclose(a,abs(observed),rtol=1e-10,atol=1e-12)))


def direct(x,y,groups,null):
    fitted,res=restricted(x,y,null)
    inverse=np.linalg.pinv(x)
    labels,idx=np.unique(groups,return_inverse=True)
    stats=[]
    for signs in product((-1,1),repeat=len(labels)):
        response=fitted+np.asarray(signs)[idx]*res
        b=solve(x,response)
        v=covariance(inverse,response-x@b,groups)[-1,-1]
        if v<=0 or not np.isfinite(v):
            raise ValueError("Undefined studentizing variance")
        stats.append((b[-1]-null)/np.sqrt(v))
    return np.array(stats)


class Bootstrap:
    """Cache the affine numerator and cluster scores, in observed-SE units of null displacement."""
    def __init__(self,x,y,groups):
        b=solve(x,y)
        inv=np.linalg.pinv(x)
        e=y-x@b
        clusters,idx=np.unique(groups,return_inverse=True)
        self.estimate=b[-1]
        self.se=np.sqrt(covariance(inv,e,groups)[-1,-1])
        if not self.se>0 or np.linalg.norm(e)<=1e-12*np.linalg.norm(y):
            raise ValueError("Degenerate observed variance")
        signs=np.array(list(product((-1,1),repeat=len(clusters)))).T[idx]
        # Restricted residual at b_last + u*SE is e - u*SE*z.
        z=x[:,-1]-x[:,:-1]@solve(x[:,:-1],x[:,-1])
        self.factor=correction(*x.shape,len(clusters))
        def components(res):
            shocks=res[:,None]*signs
            delta=inv@shocks
            errors=shocks-x@delta
            scores=np.array([inv[-1,idx==g]@errors[idx==g] for g in range(len(clusters))])
            return delta[-1],scores
        self.a,self.s=components(e)
        self.b,self.v=components(-self.se*z)

    def stats(self,null):
        u=(null-self.estimate)/self.se
        variance=self.factor*np.sum((self.s+u*self.v)**2,axis=0)
        if np.any(variance<=0) or not np.isfinite(variance).all():
            raise ValueError("Undefined studentizing variance")
        return (self.a+u*self.b)/np.sqrt(variance)

    def count(self,null):
        return tail_count(self.stats(null),(self.estimate-null)/self.se)


def invert(grid,accepted,tolerance=1e-9):
    """Find every sampled change, refining each bracket without assuming global monotonicity."""
    grid=np.asarray(grid,dtype=float)
    if grid.ndim!=1 or len(grid)<2 or not np.isfinite(grid).all() or not np.all(np.diff(grid)>0):
        raise ValueError("Expected at least two finite, strictly increasing grid points")
    if not np.isfinite(tolerance) or tolerance<=0:
        raise ValueError("Boundary tolerance must be finite and positive")
    cells=[]
    flags=[accepted(v) for v in grid]
    start=grid[0] if flags[0] else None
    for left,right,a,b in zip(grid,grid[1:],flags,flags[1:]):
        if a==b:
            continue
        while right-left>tolerance:
            mid=(left+right)/2
            if mid==left or mid==right:
                break
            if accepted(mid)==a:
                left=mid
            else:
                right=mid
        if b:
            start=right
        else:
            cells.append((start,left))
    if flags[-1]:
        cells.append((start,grid[-1]))
    return cells


def conventional(method,b,se,g):
    stat=b/se
    width=t.ppf(.975,g-1)*se
    return dict(method=method,estimate=b,se=se,t=stat,df=g-1,p=2*t.sf(abs(stat),g-1),
                lo95=b-width,hi95=b+width,numerator="",denominator="")


def main():
    rows,_,_=construct()
    names,x=matrix(rows,"legacy",3)
    y=np.array([r["log_attendance"] for r in rows])
    groups=np.array([r["home_team"] for r in rows])
    seasons=np.array([r["season"] for r in rows])
    b=solve(x,y)
    inv=np.linalg.pinv(x)
    e=y-x@b
    cov=covariance(inv,e,groups)
    old=[r for r in report_rows("phase_5/coefficients.csv") if r["sample"]=="S1" and r["model"]=="M3"]
    assert names==[r["term"] for r in old]
    np.testing.assert_allclose(b,[float(r["estimate"]) for r in old],atol=1e-10)
    np.testing.assert_allclose(np.sqrt(np.diag(cov)),[float(r["crv1_se"]) for r in old],atol=1e-10)
    # Independent sandwich using cluster scores in the original design coordinates.
    bread=inv@inv.T
    sums=np.array([x[groups==c].T@e[groups==c] for c in np.unique(groups)])
    np.testing.assert_allclose(cov,correction(*x.shape,8)*bread@sums.T@sums@bread,atol=1e-10)
    reference=direct(x,y,groups,0.)
    boot=Bootstrap(x,y,groups)
    observed=b[-1]/boot.se
    numerator=tail_count(reference,observed)
    assert numerator==boot.count(0.)
    grid=boot.estimate+boot.se*np.linspace(-16,16,8193)
    accepts=lambda q: boot.count(q)/len(reference)>.05
    intervals=invert(grid,accepts)
    checks=[]
    for null in [0.,b[-1],*(v for pair in intervals for edge in pair for v in (edge-1e-7,edge,edge+1e-7))]:
        ref=reference if null==0 else direct(x,y,groups,null)
        obs=(b[-1]-null)/boot.se
        np.testing.assert_allclose(ref,boot.stats(null),atol=1e-9,rtol=1e-9)
        np.testing.assert_allclose(ref,-ref[::-1],atol=1e-9)
        np.testing.assert_allclose(ref[[-1,0]],[obs,-obs],atol=1e-9)
        count=tail_count(ref,obs)
        assert count==boot.count(null)
        checks.append(dict(null=null,direct_count=count,optimized_count=boot.count(null),
                           max_abs_t_difference=max(abs(ref-boot.stats(null)))))
    h=np.sum(x*inv.T,axis=1)
    z=x[:,-1]-x[:,:-1]@solve(x[:,:-1],x[:,-1])
    clusters=[]
    for c in sorted(set(groups)):
        reduced=[r for r in rows if r["home_team"]!=c]
        _,xd=matrix(reduced,"legacy",3)
        deleted=solve(xd,y[groups!=c])[-1]
        mask=groups==c
        members=[r for r in rows if r["home_team"]==c]
        wins=[r["legacy_q"] for r in members if r["win"]]
        losses=[r["legacy_q"] for r in members if not r["win"]]
        clusters.append(dict(club=c,n=sum(mask),deletion_rank=xd.shape[1],delete_estimate=deleted,
                             change=deleted-b[-1],wins=len(wins),losses=len(losses),
                             common_p_min=max(min(wins),min(losses)),common_p_max=min(max(wins),max(losses)),
                             leverage=sum(h[mask]),partial_leverage=sum(z[mask]**2)/sum(z**2)))
    g=len(clusters)
    eff=1/sum(r["partial_leverage"]**2 for r in clusters)
    np.testing.assert_allclose(sum(r["leverage"] for r in clusters),x.shape[1])
    np.testing.assert_allclose(sum(r["partial_leverage"] for r in clusters),1.)
    cv3=np.sqrt((g-1)/g*sum(r["change"]**2 for r in clusters))
    stats=[conventional("Home CRV1",b[-1],boot.se,g),conventional("Home CV3",b[-1],cv3,g),
           conventional("Season CRV1",b[-1],np.sqrt(covariance(inv,e,seasons)[-1,-1]),len(set(seasons)))]
    stats.append(dict(method="Home WCR11 (set in confidence_set.csv)",estimate=b[-1],se=boot.se,t=observed,
                      df="",p=numerator/len(reference),lo95="",hi95="",numerator=numerator,denominator=len(reference)))
    OUT.mkdir(exist_ok=True)
    curve=[dict(null=q,numerator=boot.count(q),denominator=len(reference),p=boot.count(q)/len(reference))
           for q in sorted(set([*grid[::16],0.,*(v for pair in intervals for v in pair),
                                 *(b[-1]+u*boot.se for u in (-1024,-128,-32,32,128,1024))]))]
    for file,records in (("inference",stats),("franchises",clusters),("verification",checks),("p_curve",curve),
                         ("confidence_set",[dict(lower=l,upper=r) for l,r in intervals])):
        save(file+".csv",records,OUT)
    fig,ax=plt.subplots(figsize=(7,3.6),layout="constrained")
    display=[r for r in curve if abs(r["null"]-b[-1])<=5*boot.se]
    ax.step([r["null"] for r in display],[r["p"] for r in display],where="mid",color="#145570")
    ax.axhline(.05,color=".4",ls="--")
    ax.axvline(0,color=".6",lw=.8)
    ax.set(xlabel="Imposed interaction coefficient",ylabel="Two-sided WCR11 p-value",title="Restricted bootstrap test inversion (256 sign patterns)")
    fig.savefig(OUT/"inversion.pdf",metadata={"CreationDate":None})
    plt.close(fig)
    fig,ax=plt.subplots(figsize=(6.6,3.7),layout="constrained")
    ax.scatter([r["delete_estimate"] for r in clusters],[r["club"] for r in clusters],color="#145570")
    ax.axvline(b[-1],ls="--",color=".4",label="Full S1 estimate")
    ax.set(xlabel="Interaction estimate",ylabel="Omitted home franchise")
    ax.legend(frameon=False)
    fig.savefig(OUT/"deletions.pdf",metadata={"CreationDate":None})
    plt.close(fig)
    print("rank, df, effective clusters:",len(b),len(y)-len(b),eff)
    print("set",intervals,"grid limits",grid[[0,-1]],"step",grid[1]-grid[0])


if __name__=="__main__":
    main()
