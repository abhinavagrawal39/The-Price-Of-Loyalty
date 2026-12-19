"""Summaries, source fingerprints, information cutoffs and forward-only partitions."""
from collections import Counter,defaultdict
from statistics import mean,median,correlation
from bisect import bisect_right
from pathlib import Path
import hashlib,json,itertools
from common import *
from validate_data import table
from v2_sources import SUP
from v2_build import PRE

REPORT=ROOT/"reports"
SAMPLES=[f"S{i}" for i in range(12)]
CATEGORIES=["fixture identity and metadata","economic outcome","before previous outcome","before current fixture",
            "realized current fixture","retrospective metadata","source and quality control","research sample"]
CUTOFF=["fixture listing; publication time often unknown","after gate count","prior fixture pre-start, date-batched",
        "current fixture pre-start, date-batched","during or after current fixture","historical reconstruction after event",
        "after source reconciliation","after sample construction"]


def category(k,forecast):
    if re.fullmatch(r"S\d+.*",k) or k in ("analysis_eligible","exclusion_reasons"):return 7
    if k=="attendance":return 1
    if "source" in k or "basis" in k or "confidence" in k or "quality" in k or "evidence" in k or k in ("conflicting_counts","attendance_status","attendance_status_v1","venue_disagreement","closed_event","separate_count_documented","actual_innings_performance_source"):return 6
    if k.startswith("state_a_matchup") or k=="state_a_uncertainty_legacy":return 5
    if k.startswith("state_a") or re.search(r"_(previous|completed)_(pre_match_elo|opponent_pre_match_elo|win_probability|probability_centered)",k):return 2
    if k in ("winner","match_result","result_status","no_play","super_over","regulation_tie","rain_adjusted","abandoned","cancelled","actual_start_timestamp","tmax_c","tmin_c","rainfall_mm","precipitation_indicator","wind_mean_ms","weather_observation_date"):return 4
    if k in ("team1","team2","stadium_capacity","capacity_value","capacity_type","capacity_reference_date","event_capacity_known","occupancy_rate","occupancy_above_one_flag","near_capacity_flag","confirmed_shared_admission","potential_shared_admission","attendance_attribution","wbbl_same_ground","same_ground_mens_doubleheader","event_group_id","station_distance_km","weather_station_id"):return 5
    if k in ("match_id","cricsheet_id","season","date","venue","venue_id","home_team","away_team","city","state","latitude","longitude","iana_timezone","regional","match_number","tournament_stage"):return 0
    return 3


def availability(master,files):
    forecast=set(read("probability_model_features.csv")[0])
    out=[]
    for f in files:
        data=read(f)
        for k in data[0]:
            if f=="team_match_history.csv":
                c=4 if k in ("match_score","result_status","win_indicator","loss_indicator","tie_indicator","post_match_elo","elo_change") else 3
                if k in ("match_id","season","team_id","opponent_id","venue_id","local_match_date","home_or_away_status"):c=0
            elif f=="match_performance_features.csv":
                c=0 if k in ("match_id","team_id","match_number","stage") else 4
            elif f=="calendar_features.csv" or f=="bbl_economics_master_v2.csv" or f=="probability_model_features.csv":c=category(k,forecast)
            elif f in ("sample_membership.csv","chronological_splits.csv"):c=7
            else:c=6
            out.append(dict(dataset=f,variable=k,availability_category=CATEGORIES[c],earliest_justified_use=CUTOFF[c],
                            forecast_matrix_column=int(f=="probability_model_features.csv" and c==3),
                            missing_count=sum(r[k]=="" for r in data)))
    write("feature_availability_manifest.csv",out)


def descriptive(a):
    a=[float(v) for v in a if v not in (None,"")]
    return [len(a),min(a),median(a),mean(a),max(a)] if a else [0,None,None,None,None]


def summarize(rows):
    summaries=[];groups=[];support=[];missing=[];overlap=[];exclusions=[]
    for sample in ["master",*SAMPLES]:
        use=rows if sample=="master" else [r for r in rows if r[sample]=="1"]
        prefix="home_completed_" if sample=="S9" else "home_previous_"
        pkey=prefix+"win_probability_legacy"
        summary=dict(sample=sample,rows=len(use),teams=len({r["home_team"] for r in use}),seasons=len({r["season"] for r in use}),
                     prior_wins=sum(r[prefix+"win_indicator"]=="1" for r in use),prior_losses=sum(r[prefix+"loss_indicator"]=="1" for r in use))
        for name,k in (("probability",pkey),("attendance","attendance"),("gap_days","home_days_since_previous_completed_fixture" if sample=="S9" else "home_days_since_previous_fixture")):
            summary.update(dict(zip([name+"_"+s for s in ("n","min","median","mean","max")],descriptive(r[k] for r in use))))
        summaries.append(summary)
        for keyset in (("season",),("venue",),("home_team",),("home_team","season")):
            bins=defaultdict(list)
            for r in use:bins[tuple(r[k] for k in keyset)].append(r)
            for vals,part in sorted(bins.items()):
                row=dict(sample=sample,dimension="+".join(keyset),group=" / ".join(vals),fixtures=len(part),
                         archive=sum(bool(r["cricsheet_id"]) for r in part))
                row.update(dict(zip(("observed","minimum","median","mean","maximum"),descriptive(r["attendance"] for r in part))))
                groups.append(row)
        for k in rows[0]:
            n=sum(r[k]=="" for r in use)
            missing.append(dict(sample=sample,variable=k,rows=len(use),missing=n,share=n/len(use) if use else None))
        edges=[0,.25,.35,.45,.55,.65,.75,1.000001]
        for lo,hi in zip(edges,edges[1:]):
            g=[r for r in use if r[pkey] and lo<=float(r[pkey])<hi]
            support.append(dict(sample=sample,lower=lo,upper=min(hi,1),count=len(g),wins=sum(r[prefix+"win_indicator"]=="1" for r in g),
                                losses=sum(r[prefix+"loss_indicator"]=="1" for r in g)))
        if sample!="master":
            for name,count in Counter(v for r in rows for v in r[sample+"_reasons"].split(" | ") if v).items():
                exclusions.append(dict(sample=sample,reason=name,count=count))
            overlap.extend(dict(sample=sample,other=s,shared=sum(r[s]=="1" for r in use)) for s in SAMPLES)
    for file,data in (("sample_coverage_summary",summaries),("sample_group_coverage",groups),("probability_support",support),
                      ("sample_missingness",missing),("sample_overlap",overlap),("sample_exclusions",exclusions)):
        write(file+".csv",data)
    return summaries


def sources():
    old={r["file"]:r for r in json.loads((RAW/"manifest.json").read_text())}
    new={r["file"]:r for r in map(json.loads,(SUP/"retrieval.jsonl").read_text().splitlines())}
    out=[]
    for f in sorted(RAW.rglob("*")):
        if not f.is_file() or f.suffix==".part":continue
        meta=(new if f.parent==SUP else old).get(f.name,{})
        url=meta.get("url","")
        if f.name=="school_metadata.json":url="https://api.datacite.org/dois/10.25909/6311e7b3bc760"
        if f.name.startswith("cricsheet_"):url=old["bbl_male_json.zip"]["url"]
        out.append(dict(file=f.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(f.read_bytes()).hexdigest(),bytes=f.stat().st_size,
                        source_url=url,retrieved_utc=meta.get("retrieved_utc",""),details="per-row URLs" if f.suffix==".csv" else "see DATA_SOURCES.md"))
    write("data_source_manifest.csv",out)


def main():
    rows=read("bbl_economics_master_v2.csv")
    summaries=summarize(rows)
    from plot_probability_support import main as plot_support
    plot_support()
    seasons=sorted({r["season"] for r in rows})
    folds=[]
    for j in range(8,len(seasons)-1):
        for i,s in enumerate(seasons):
            role="warmup" if i<2 else "train" if i<j else "validation" if i==j else "evaluation" if i==j+1 else "unused future"
            folds.append(dict(fold=j-7,season=s,role=role))
    write("chronological_splits.csv",folds)
    keys=["home_previous_win_indicator","home_previous_win_probability_legacy","home_previous_result_probability_interaction_legacy",
          "home_previous_signed_surprise_legacy","home_previous_positive_surprise_legacy","home_previous_negative_surprise_legacy",
          "home_win_probability_legacy","uncertainty_normalized_legacy","home_days_since_previous_fixture","home_previous_run_rate_differential"]
    pairs=[]
    for a,b in itertools.combinations(keys,2):
        g=[(float(r[a]),float(r[b])) for r in rows if r["S1"]=="1" and r[a] and r[b]]
        if len(g)>2:pairs.append(dict(first=a,second=b,n=len(g),pearson=correlation(*zip(*g))))
    write("candidate_correlations.csv",pairs)
    sources()
    availability(rows,["bbl_economics_master_v2.csv","team_match_history.csv","probability_model_features.csv","match_performance_features.csv",
                       "calendar_features.csv","sample_membership.csv","attendance_ledger_v2.csv","chronological_splits.csv","fixture_matching_audit.csv",
                       "attendance_conflicts.csv","capacity_evidence.csv","venue_mapping_v2.csv"])
    s1=[r for r in rows if r["S1"]=="1"]
    header=table(["Sample","Fixtures","Clubs","Seasons","Prior wins","Prior losses","Median gate","Median prior p"],
                 [[s["sample"],s["rows"],s["teams"],s["seasons"],s["prior_wins"],s["prior_losses"],s["attendance_median"],round(s["probability_median"],3)] for s in summaries])
    missing=[r for r in rows if r["attendance"]==""]
    time=sum(bool(r["scheduled_start_utc"]) for r in rows)
    weak=[r for r in read("probability_support.csv") if r["sample"]=="S1" and min(int(r["wins"]),int(r["losses"]))<5]
    doc=f"""# Dataset feasibility report

The released fixture inventory has {len(rows)} rows and {len(rows[0])} columns. Of {sum(bool(r['cricsheet_id']) for r in rows)} Cricsheet matches, {sum(bool(r['cricsheet_id']) and r['attendance']!='' for r in rows)} have accepted gates. All-source coverage is {len(rows)-len(missing)}/{len(rows)}. Prior coverage was 654 archive matches and 671 overall. Eight previously disputed fixtures received documented selections. Competing published numbers remain in the ledger.

{header}

S1 admits {sum(r['result_status']!='decided' for r in s1)} attended current no-results/abandonments. The strict binary exposure excludes previous regulation ties, including super-over decisions. The legacy S0 flag retains its original treatment. S1 includes {sum(r['S0']=='0' for r in s1)} fixtures outside S0 and excludes {sum(r['S0']=='1' and r['S1']=='0' for r in rows)} original members. The gate-attribution alternative has {sum(r['S1_attributable_overlap']=='1' for r in rows)} observations. Missing event capacity does not affect S1 eligibility.

## Research designs supported by the observations

The primary sample supports a parsimonious pooled attendance analysis with team and season effects. Eight franchises provide few independent team clusters. Separate venue and club effects can be difficult to identify at conventional home grounds. Prior win/loss and its interaction with a pre-match probability can be studied within the common-support region. Extreme probability intervals have sparse opposing outcomes. Inspect [support counts](../data/processed/probability_support.csv) before specifying ranges. {len(weak)} S1 intervals have fewer than five examples of at least one outcome.

Asymmetric forecast errors have both signs in S1. Signed surprise equals win minus probability and equals positive magnitude minus negative magnitude. Conditional on a win its magnitude is 1−p, conditional on a loss it is p. The interaction with centered probability is Yp−0.5Y. Avoid fitting exact linear combinations together. Current uncertainty equals 4p−4p². Entropy is another symmetric function of p. Descriptive [candidate correlations](../data/processed/candidate_correlations.csv) use pairwise complete S1 observations; sample sizes are reported.

Fixture spacing is observable in local calendar days, including the distinction between time since a played decision and time since an abandoned fixture. Sporting-quality analysis has {summaries[11]['rows']} S10 fixtures with a prior innings rate differential. Chasing, shortened games, powerplays and D/L rules affect comparisons. The state-A scenario holds the future opponent identity fixed retrospectively. State-B strength incorporates the previous result and can mediate an association.

Only {time} fixtures have a scheduled timestamp with a supported UTC conversion. Actual start and ticket-purchase timestamps are unavailable. Station-day weather is realized and may include hours after the match. Nominal capacity, limited variation in predicted probabilities and endogenous demand at popular venues constrain interpretation. Individual loyalty, causal response and statistical power cannot be established from row counts.

See [group distributions](../data/processed/sample_group_coverage.csv), [missingness](../data/processed/sample_missingness.csv), [sample overlap](../data/processed/sample_overlap.csv), [exclusion counts](../data/processed/sample_exclusions.csv) and [data limitations](../DATA_LIMITATIONS.md).
"""
    (REPORT/"feasibility_report.md").write_text(doc,encoding="utf8")
    above=[r for r in rows if r["occupancy_above_one_flag"]=="1"]
    qc=f"""# V2 data quality audit

The baseline audit and original detailed season tables are retained in [baseline audit](baseline_audit.md) and [original quality report](data_quality_report.md). The revised coverage, distributions and sample counts are in [feasibility report](feasibility_report.md). The independent comparison of every fixture and home basis is in [matching audit](../data/processed/fixture_matching_audit.csv).

The master preserves all 684 unique fixtures and {len(read('team_match_history.csv'))} team appearances. There are {len(read('attendance_ledger_v2.csv'))} attendance claims. All original claims, including the three one-day-off 2024–25 playoff table rows, remain traceable. {len(missing)} fixtures have blank attendance. Two closed events retain zero. No washout is assigned a zero from its result alone. [Conflict decisions and missing gates](../data/processed/attendance_conflicts.csv).

{table(['No gate','Home','Away','Ground'],[[r['date'],r['home_team'],r['away_team'],r['venue']] for r in missing])}

## Nominal capacity exceptions

{table(['Date','Ground','Gate','Nominal capacity','Ratio'],[[r['date'],r['venue'],r['attendance'],r['capacity_value'],round(float(r['occupancy_rate']),3)] for r in above])}

The Tasmania and NSW annual reports independently support the York Park and Coffs gates. In Launceston, the association reports separate men's and women's counts. At Coffs Harbour the operator had previously described a sold-out crowd over 10,000. The available capacity evidence is season nominal; no event seating plan explains the precise differences. The Sydney Showground denominator also lacks event-specific verification. Above-one values are retained for audit and excluded from S3 and S4. [Tasmania report](https://read.e-brochures.com.au/crickettasmania/annual-report-2018/Cricket-Tasmania-Annual-Report.pdf#page=10), [NSW report](https://resources.cricket-nsw.pulselive.com/cricket-nsw/document/2024/09/22/1da72bf5-fc91-4f74-9abf-6bacda8b6d4c/63306-CNSW-ANNUAL-REPORT-2023_24_v7_Web-1-.pdf#page=24).
"""
    (REPORT/"data_quality_report_v2.md").write_text(qc,encoding="utf8")
    print(doc.splitlines()[2])

