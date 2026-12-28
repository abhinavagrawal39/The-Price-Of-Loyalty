"""Prespecified attendance sensitivities. All fixture joins use released IDs."""
import csv
import json
from collections import defaultdict
from datetime import date
from hashlib import sha256

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import t

from common import RAW, ROOT, read
from phase_3_1 import save
from phase_5 import METHODS, construct, exposure, matrix, report_rows
from phase_6_1 import covariance, solve
from v2_build import samples
from v2_history import history

OUT=ROOT/"reports"/"phase_6_2"
STATE=("state_a_home_elo_legacy","state_a_upcoming_opponent_elo_legacy")
WEATHER=("tmin_c","tmax_c","rainfall_mm")
RR="home_previous_run_rate_differential"


def membership(master):
    sets={f"S{i}":set() for i in range(12)}
    ledger={r["match_id"]:r for r in read("sample_membership.csv")}
    assert len(master)==len(ledger) and {r["match_id"] for r in master}==set(ledger)
    for r in master:
        typed=r.copy()
        for k in ("potential_shared_admission","near_capacity_flag","regional","relocated_fixture"):
            typed[k]=int(r[k] or 0)
        for k in ("occupancy_rate","home_previous_win_probability_legacy","home_previous_signed_surprise_legacy",
                  "home_completed_signed_surprise_legacy",RR,*WEATHER):
            typed[k]=float(r[k]) if r[k] else None
        flags=samples(typed)
        for k in sets:
            assert str(flags[k])==r[k]==ledger[r["match_id"]][k]
            if flags[k]:
                sets[k].add(r["match_id"])
    assert sets["S0"]=={r["match_id"] for r in read("bbl_original_conservative_sample.csv")}
    assert sets["S1"]==sets["S2"] and sets["S3"]==sets["S4"]
    return sets


def calendar_audit(rows):
    # Compare state-specific provider records with the published jurisdiction/year calendars.
    by_date=defaultdict(list)
    files=defaultdict(set)
    provider=defaultdict(list)
    for path in sorted((RAW/"v2").glob("holiday-????.json")):
        for entry in json.loads(path.read_text(encoding="utf8")):
            if "Public" in entry["types"]:
                provider[entry["date"]].append(entry)
    for path in sorted((RAW/"v2").glob("gov-*.csv")):
        with path.open(encoding="utf-8-sig",newline="") as f:
            for entry in csv.DictReader(f):
                day=entry["Date"]
                if not day.isdigit() or len(day)!=8:
                    continue
                for state in (entry.get("Applicable To") or entry["Jurisdiction"]).upper().split("|"):
                    files[day[:4],state].add(path.name)
                    by_date[day,state].append((entry,path.name))
    result=[]
    for r in rows:
        day=r["date"].replace("-","")
        year,state=day[:4],r["state"]
        sources=files[year,state]|files[year,"NAT"]
        entries=[(e,f) for e,f in by_date[day,state]+by_date[day,"NAT"]
                 if "Hobart Regatta" not in e["Holiday Name"] or r["city"]=="Hobart"]
        names=sorted({e["Holiday Name"] for e,f in entries})
        descriptions=[(e["Holiday Name"]+" "+e["Information"]).lower() for e,f in entries]
        part=bool(entries) and all(any(word in d for word in ("part-day","part day","7pm","7.00 pm","6pm","6.00pm"))
                                   for d in descriptions)
        # Evening-only listings indicate an ordinary daytime date in the full-day sensitivity.
        alternative=int(bool(entries) and not part) if sources else ""
        kind="unresolved: outside cached government years" if not sources else "no applicable entry"
        if entries:
            kind="part-day" if part else "full day"
            if any(w in " ".join(names).lower() for w in ("additional","substitute","in lieu","observed")):
                kind+=" (additional/substitute)"
            elif day[4:] not in ("0101","0126","1225","1226") and any(w in " ".join(names).lower() for w in ("australia day","new year’s day","new year's day","boxing day","christmas day")):
                kind+=" (observed date)"
        provider_names=sorted({e["name"] for e in provider[r["date"]]
                               if e["global"] or "AU-"+state in (e["counties"] or [])})
        nominal={"0101":"New Year's Day","0126":"Australia Day","1225":"Christmas Day",
                 "1226":"Boxing / Proclamation Day","1231":"New Year's Eve"}.get(day[4:],"")
        note=""
        if day=="20120101" and state=="TAS":
            kind="nominal date; Monday substitute (outside calendar panel)"
            note="Section 4(a), Tasmanian Statutory Holidays Act 2000: observed Monday 2 January. Outside the matched calendar panel."
        if day=="20200126" and state in ("NSW","SA"):
            note="Government calendar lists 27 January in both states; 26 January also listed in SA."
        result.append(dict(match_id=r["match_id"],date=r["date"],state=state,city=r["city"],
                           original=int(r["public_holiday"]),alternative=alternative,classification=kind,
                           nominal_occasion=nominal,nager_names=" | ".join(provider_names),audit_note=note,
                           original_name=r["holiday_name"],original_source=r["holiday_evidence_file"],government_names=" | ".join(names),
                           evidence=" | ".join(sorted({f for _,f in entries} or sources)),scheduled_local=r["local_start_time"],
                           information=" | ".join(sorted({e["Information"] for e,_ in entries}))))
    return result


def support(rows,method):
    p=np.array([float(r[method+"_q"]) for r in rows])
    w=np.array([int(r["win"]) for r in rows],dtype=bool)
    stats=dict(n=len(rows),clusters=len({r["home_team"] for r in rows}),seasons=len({r["season"] for r in rows}),
               wins=int(w.sum()),losses=int((~w).sum()),identity_sha256=sha256("\n".join(sorted(r["match_id"] for r in rows)).encode()).hexdigest())
    for label,mask in (("win",w),("loss",~w)):
        a=p[mask]
        for name,value in zip(("min","p25","median","p75","max"),np.percentile(a,[0,25,50,75,100])):
            stats[label+"_"+name]=value
        for point in (.35,.5,.65):
            stats[f"{label}_near_{point}"]=int(sum(abs(a-point)<=.025))
    return stats


def regression(rows, *, reduced=False, franchise=False, extra=(), occupancy=False, holiday=False, hour=False):
    names,x=matrix(rows,"legacy",3)
    cols=dict(zip(names,x.T))
    if reduced:
        for k in ("rivalry","home_days_since_previous_fixture","season_elapsed_days"):
            del cols[k]
    if franchise:
        cols={k:v for k,v in cols.items() if not k.startswith("venue_id=")}
        for team in sorted({r["home_team"] for r in rows})[1:]:
            cols[team]=[r["home_team"]==team for r in rows]
    if hour:
        for level in sorted({r["start_hour_group"] for r in rows})[1:]:
            cols["hour="+level]=[r["start_hour_group"]==level for r in rows]
    for k in extra:
        cols[k]=[float(r[k]) for r in rows]
    if holiday:
        cols["public_holiday"]=[r["holiday_alt"] for r in rows]
    x=np.column_stack(list(cols.values()))
    y=np.log([float(r["occupancy_rate"] if occupancy else r["attendance"]) for r in rows])
    j=list(cols).index("interaction")
    b=solve(x,y)
    se=np.sqrt(covariance(np.linalg.pinv(x),y-x@b,np.array([r["home_team"] for r in rows]))[j,j])
    z=x[:,1:]
    cond=np.linalg.cond(np.column_stack((x[:,0],(z-z.mean(0))/z.std(0))))
    return b[j],se,len(b),cond


def prepare(master,sets):
    by_id={r["match_id"]:r for r in master}
    histories,snapshots=history(master)
    perf={(r["match_id"],r["team_id"]):r for r in read("match_performance_features.csv")}
    result={}
    for sample in ("S1","S3","S5","S6","S7","S8","S9","S10","S11"):
        rows=[]
        for mid in sorted(sets[sample]):
            r=by_id[mid].copy()
            club=r["home_team"]
            completed=sample=="S9"
            prefix="home_completed_" if completed else "home_previous_"
            h=histories[mid,club]
            pid=h["previous_completed_fixture_id" if completed else "previous_fixture_id"]
            assert pid==r[prefix+"match_id"]
            prev=by_id[pid]
            side="home" if prev["home_team"]==club else "away"
            assert prev[side+"_team"]==club and prev["season"]==r["season"] and prev["date"]<r["date"]
            assert prev["winner"] and prev["regulation_tie"]!="1"
            w=int(prev["winner"]==club)
            q=float(prev[side+"_win_probability_legacy"])
            days=(date.fromisoformat(r["date"])-date.fromisoformat(prev["date"])).days
            space="home_days_since_previous_completed_fixture" if completed else "home_days_since_previous_fixture"
            assert days==int(r[space]) and w==int(r[prefix+"match_score"])
            r.update(win=w,previous_id=pid,home_days_since_previous_fixture=days)
            for k,v in exposure(w,q).items():
                r["legacy_"+k]=v
            assert np.isclose(q,float(r[prefix+"win_probability_legacy"]))
            assert np.isclose(r["legacy_interaction"],float(r[prefix+"result_probability_interaction_legacy"]))
            assert np.isclose(r["legacy_centered"],float(r[prefix+"probability_centered_legacy"]))
            if sample=="S1":
                for k,team in zip(STATE,(club,r["away_team"])):
                    assert np.isclose(snapshots[prev["date"]][team],float(r[k]))
                published=bool(r["schedule_publication_date"] and r["schedule_publication_date"]<prev["date"])
                assert published==r["state_a_matchup_basis"].startswith("published")
            if sample=="S3":
                assert 0<float(r["occupancy_rate"])<=1 and np.isclose(float(r["occupancy_rate"]),int(r["attendance"])/float(r["capacity_value"]))
            if sample=="S10":
                earlier=perf[pid,club]
                assert np.isclose(float(r[RR]),float(earlier["batting_run_rate"])-float(earlier["opposition_run_rate"]))
            rows.append(r)
        result[sample]=rows
    return result

def main(directory=OUT):
    master=read("bbl_economics_master_v2.csv")
    sets=membership(master)
    groups=prepare(master,sets)
    primary=groups["S1"]
    directory.mkdir(parents=True,exist_ok=True)
    overlap=[dict(sample=k,other=j,n=len(s),shared=len(s&u)) for k,s in sets.items() for j,u in sets.items()]
    for r in read("sample_overlap.csv"):
        if r["sample"] in sets and r["other"] in sets:
            assert int(r["shared"])==len(sets[r["sample"]]&sets[r["other"]])
    save("membership.csv",overlap,directory)
    completed={r["match_id"]:r for r in groups["S9"]}
    assert all(all(r[k]==completed[r["match_id"]][k] for k in ("previous_id","win","legacy_q","legacy_centered","legacy_interaction","home_days_since_previous_fixture")) for r in primary)
    audit=calendar_audit(primary)
    save("calendar_audit.csv",audit,directory)
    alt={r["match_id"]:r["alternative"] for r in audit}
    calendar=[dict(r,holiday_alt=alt[r["match_id"]]) for r in primary if alt[r["match_id"]]!=""]
    records=[]
    refs={}
    def record(label,rows,ref,notes,*,method="legacy",prior=None,**options):
        b,se,k,cond=regression(rows,**options) if prior is None else prior
        bounds=t.ppf(.975,len({r["home_team"] for r in rows})-1)*se
        reference=refs[ref] if ref else b
        composition=support(rows,method)
        rec=dict(specification=label,reference=ref or label,method=method,**composition,rank=k,
                 residual_df=len(rows)-k,cluster_df=composition["clusters"]-1,
                 scaled_condition=cond,interaction=b,crv1_se=se,lo95=b-bounds,hi95=b+bounds,
                 reference_estimate=reference,change=b-reference,abs_change=abs(b-reference),
                 relative_change_pct=100*(b-reference)/reference,notes=notes)
        refs[label]=b
        records.append(rec)
    record("S1 M3",primary,None,"Primary usual-ground sample. Eight home clusters and incomplete ticket-timing evidence.")
    for sample,note in (("S7","Central legacy probability, inclusive. Narrower exposure range."),
                        ("S8","Prior fixture away. Omits prior home appearances."),
                        ("S9","Completed outcome, probability and spacing. Additional gates can follow interrupted schedules."),
                        ("S5","Archive requirement relaxed. Supplementary rows lack archive coverage."),
                        ("S6","Explicit non-usual regional or relocated homes allowed. Host designation need not imply usual home advantage."),
                        ("S3","Valid nominal occupancy. Denominator availability and the upper bound can select gates."),
                        ("S10","Prior innings-rate coverage. Requires a usable performance record."),
                        ("S11","Joint station-day coverage. Missing observations select fixtures.")):
        record(sample,groups[sample],"S1 M3",note)
    record("Sparse grounds omitted",[r for r in primary if r["venue_id"] not in ("york-park","kardinia-park")],"S1 M3","Joint exclusion of York and Kardinia changes the ground mix.")
    record("Reduced controls",primary,"S1 M3","Joint omission of rivalry, spacing and season progression prevents attributing movement to one control.",reduced=True)
    record("Home franchise FE",primary,"S1 M3","Replaces venue effects. Grounds within a franchise share an intercept.",franchise=True)
    record("State A strength",primary,"S1 M3","Prior-morning home and upcoming opponent ratings. Most pairings are retrospective.",extra=STATE)
    record("Log occupancy",groups["S3"],"S3","Log gate minus log nominal capacity. Event-specific sellable capacity is unknown.",occupancy=True)
    record("Prior run rates",groups["S10"],"S10","Focal-club batting minus opposing run rate. Realized performance can depend on match circumstances.",extra=(RR,))
    record("Observed weather",groups["S11"],"S11","Realized station-day temperature and rainfall. Spectator forecasts are unavailable.",extra=WEATHER)
    for key,name in (("school_holiday","School"),("start_hour_group","Hour")):
        subset=[r for r in primary if r[key]!=""]
        limitation="Capital-city school calendar coverage." if name=="School" else "Published local hour group available in four represented seasons."
        record(name+" supported",subset,"S1 M3","Original M3. "+limitation)
        record(name+" control",subset,name+" supported",limitation,
               extra=(key,) if name=="School" else (),hour=name=="Hour")
    record("Government calendar supported",calendar,"S1 M3","Original coding. Government calendar coverage restricted to 2014 through 2025.")
    record("Government full day",calendar,"Government calendar supported","Government full-day entries. Timing of attendance during part-day holidays is unknown.",holiday=True)
    _,common,_=construct()
    saved=report_rows("phase_5/common.csv")
    index={r["match_id"]:r for r in saved}
    assert len(common)==len(index)==len(saved)==264 and {r["match_id"] for r in common}==set(index)
    for r in common:
        prev=index[r["match_id"]]
        assert prev["previous_id"]==r["previous_id"] and prev["previous_side"]==r["previous_side"]
        assert all(np.isclose(r[m+"_q"],float(prev[m+"_q"])) for m in METHODS)
    fits={r["method"]:r for r in report_rows("phase_5/regressions.csv") if r["sample"]=="common" and r["model"]=="M3"}
    for r in report_rows("phase_5/expectation_comparison.csv"):
        if r["sample"]=="S1":
            assert np.isclose(float(r["estimate"]),refs["S1 M3"])
            continue
        m=r["method"]
        f=fits[m]
        record("Forward "+m,common,"S1 M3" if m=="legacy" else "Forward legacy","Phase 5 common forward years. Method-specific probability support limits comparisons near the tails.",
               method=m,prior=(float(r["estimate"]),float(r["crv1_se"]),int(f["rank"]),float(f["scaled_condition"])))
    save("specifications.csv",records,directory)
    fig,ax=plt.subplots(figsize=(7.5,9),layout="constrained")
    for i,r in enumerate(records):
        ax.plot([r["lo95"],r["hi95"]],[i,i],color=".65")
        ax.scatter(r["interaction"],i,color="#145570",s=16)
    ax.axvline(0,color=".4",lw=.8)
    ax.axvline(refs["S1 M3"],color="#ba592c",ls="--",lw=.9,label="Primary S1 estimate")
    labels={"S7":"S7 · Central probabilities","S8":"S8 · Prior away","S9":"S9 · Prior completed",
            "S5":"S5 · Archive gaps allowed","S6":"S6 · Non-usual homes allowed","S3":"S3 · Capacity available",
            "S10":"S10 · Prior innings rates available","S11":"S11 · Weather available",
            "Forward partial":"Matched · 85% retention","Forward candidate":"Matched · Candidate Elo",
            "Forward legacy":"Matched · Legacy Elo","Forward elo":"Matched · Ridge Elo",
            "Forward raw":"Matched · Ridge raw form","Forward smoothed":"Matched · Ridge smoothed form"}
    ax.set(yticks=range(len(records)),yticklabels=[labels.get(r["specification"],r["specification"]) for r in records],
           xlabel="Interaction estimate and descriptive 95% CRV1 interval")
    ax.legend(loc="lower right",frameon=False,bbox_to_anchor=(1,1))
    ax.invert_yaxis()
    fig.savefig(directory/"comparison.pdf",metadata={"CreationDate":None})
    plt.close(fig)
    print("State A pairing evidence:",sum(r["state_a_matchup_basis"].startswith("published") for r in primary),"of",len(primary))
    for r in records:
        print(r["specification"],r["n"],r["rank"],round(r["interaction"],4),round(r["crv1_se"],4))


if __name__=="__main__":
    main()
