"""Build the second release from preserved snapshots. All legacy columns remain in the v1 file."""
import argparse,hashlib,math
from statistics import mean
from common import *
from v2_performance import extract
from v2_fixtures import enrich
from v2_attendance import revise
from v2_history import history,elo_probability
from v2_weather import select,match_weather

PRE=("pre_match_elo opponent_pre_match_elo pre_match_win_probability elo_difference season_entry team_fixtures_before "
     "team_fixtures_last7 home_fixtures_last7 winning_streak losing_streak days_since_previous_fixture "
     "days_since_previous_completed_fixture days_since_previous_home_fixture days_since_previous_away_fixture recent_opponent_elo "
     "recent_opponent_n ew_form ew_n").split()+[f"form{n}_{s}" for n in (3,5,10) for s in ("scores","n","mean")]+[
     f"{p}_{s}" for p in ("career","season","home","away","venue","head_to_head") for s in ("n","win_rate")]
LAG=dict(match_id="match_id",match_date="local_match_date",match_timestamp="match_start_timestamp",match_team_id="team_id",
         opponent_id="opponent_id",venue_id="venue_id",home_or_away="home_or_away_status",result_status="result_status",
         win_indicator="win_indicator",loss_indicator="loss_indicator",match_score="match_score",pre_match_elo="pre_match_elo",
         opponent_pre_match_elo="opponent_pre_match_elo",win_probability="pre_match_win_probability",post_match_elo="post_match_elo",
         elo_change="elo_change",regulation_tie="tie_indicator")
PERF="runs_scored runs_conceded wickets_lost wickets_taken legal_balls_faced legal_balls_bowled scheduled_overs target_runs target_overs target_balls batting_run_rate opposition_run_rate run_rate_differential extras fours sixes dots toss_winner toss_decision batting_first margin_runs margin_wickets balls_remaining rain_adjusted super_over".split()


def surprise(prev):
    p,y=prev.get("pre_match_win_probability"),prev.get("match_score")
    valid=y in (0,1) and not prev.get("tie_indicator")
    s=y-p if valid else None
    return dict(signed_surprise=s,positive_surprise=max(s,0) if valid else None,negative_surprise=max(-s,0) if valid else None,
                absolute_surprise=abs(s) if valid else None,probability_centered=p-.5 if p is not None else None,
                result_probability_interaction=y*(p-.5) if valid else None)


def samples(r):
    p=r["home_previous_win_probability_legacy"]
    standard=r["usual_home"]=="1"
    prior=r["home_previous_signed_surprise_legacy"] is not None
    common=[(not r["attendance"] or int(r["attendance"])<=0,"no accepted positive gate"),
            (r["potential_shared_admission"],"shared or unverified gate"),(r["pandemic"]=="1","pandemic season"),
            (r["playoff"]=="1","playoff")]
    archive=(not r["cricsheet_id"],"archive gap")
    home=(not standard,"nonstandard home")
    lag=(not prior,"prior is not a binary result")
    primary=common+[archive,home,lag]
    cap=r["occupancy_rate"] is not None and 0<=r["occupancy_rate"]<=1
    rules={
        "S1":primary,"S2":primary+[(r["home_assignment_confidence"]!="explicit","inferred designation")],
        "S3":primary+[(not cap,"missing or suspect denominator")],
        "S4":primary+[(not cap,"missing or suspect denominator"),(r["near_capacity_flag"]==1,"near nominal capacity")],
        "S5":common+[home,lag],"S6":common+[archive,lag,(not standard and not (r["home_assignment_confidence"]=="explicit" and (r["regional"] or r["relocated_fixture"])),"unverified nonstandard home")],
        "S7":primary+[(p is None or not .35<=p<=.65,"outside prespecified [0.35,0.65]")],
        "S8":primary+[(r["home_previous_home_or_away"]!="away","previous fixture not away")],
        "S9":common+[archive,home,(r["home_completed_signed_surprise_legacy"] is None,"no binary completed lag")],
        "S10":primary+[(r["home_previous_run_rate_differential"] is None,"missing prior innings rates")],
        "S11":primary+[(any(r[k] is None for k in ("tmax_c","tmin_c","rainfall_mm")),"incomplete station-day")]}
    out=dict(match_id=r["match_id"],S0=int(r["analysis_eligible"]),S0_reasons=r["exclusion_reasons"])
    for name,conditions in rules.items():
        reasons=[label for failed,label in conditions if failed]
        out[name]=int(not reasons)
        out[name+"_reasons"]=" | ".join(reasons)
    return out


def build(k=24,advantage=35,retain=.85,near=.95,neutral_adjustment=False):
    version=OUT/"bbl_economics_dataset_v1_preserved.csv"
    assert hashlib.sha256(version.read_bytes()).hexdigest()=="a61a4e9389c024fe94e848a6c7c06261aa9f76b9acd1b056d129139050b1e2ad"
    rows=read(version.name)
    perf=extract(rows)
    original={r["match_id"]:r.copy() for r in rows}
    citations=enrich(rows,perf)
    revise(rows,citations,near)
    state,snapshots=history(rows)
    alternate,_=history(rows,k,advantage,retain,neutral_adjustment)
    weather=select(rows)
    features=[]
    membership=[]
    for r in rows:
        mid=r["match_id"]
        r.update(match_weather(r,weather))
        matrix=dict(match_id=mid,season=r["season"],date=r["date"],home_team=r["home_team"],away_team=r["away_team"])
        for side in ("home","away"):
            t=r[side+"_team"]
            v=state[mid,t]
            # Legacy retained columns are team-relative even if source side designations changed.
            old=original[mid]
            former="home" if old["home_team"]==t else "away"
            for suffix in ("elo","win_probability","previous_match_id","previous_result","days_since_previous","previous_surprise","positive_surprise","negative_surprise","recent_form","winning_streak","losing_streak"):
                r[side+"_"+suffix]=old[former+"_"+suffix]
            assert abs(v["pre_match_win_probability"]-float(r[side+"_win_probability"]))<1e-7
            for name in PRE:
                value=v[name]
                matrix[side+"_"+name+"_legacy" if "elo" in name or "probability" in name else side+"_"+name]=value
            r[side+"_win_probability_candidate"]=alternate[mid,t]["pre_match_win_probability"]
            r[side+"_win_probability_legacy"]=v["pre_match_win_probability"]
            r[side+"_pre_match_elo_candidate"]=alternate[mid,t]["pre_match_elo"]
            matrix[side+"_win_probability_candidate"]=r[side+"_win_probability_candidate"]
            for label,lag_key in (("previous","previous_fixture_id"),("completed","previous_completed_fixture_id")):
                last=state.get((v[lag_key],t),{})
                candidate=alternate.get((v[lag_key],t),{})
                r[f"{side}_{label}_win_probability_candidate"]=candidate.get("pre_match_win_probability")
                for name,value in surprise(candidate).items():r[f"{side}_{label}_{name}_candidate"]=value
                for name,field in LAG.items():
                    suffix="_legacy" if "elo" in name or "probability" in name else ""
                    r[f"{side}_{label}_{name}{suffix}"]=last.get(field)
                for name,value in surprise(last).items():r[f"{side}_{label}_{name}_legacy"]=value
            last=state.get((v["previous_fixture_id"],t),{})
            performance=perf.get((v["previous_fixture_id"],t),{})
            for name in PERF:r[side+"_previous_"+name]=performance.get(name)
            if side=="home":
                day=last.get("local_match_date")
                other=snapshots[day][r["away_team"]] if day else None
                a=last.get("pre_match_elo")
                pre=elo_probability(a,other) if day else None
                r.update(state_a_home_elo_legacy=a,state_a_upcoming_opponent_elo_legacy=other,
                         state_a_previous_opponent_elo_legacy=last.get("opponent_pre_match_elo"),state_a_form5=last.get("form5_mean"),
                         state_a_matchup_probability_legacy=pre,state_a_uncertainty_legacy=4*pre*(1-pre) if day else None,
                         state_a_matchup_basis=("published pairing; model reconstruction" if r["schedule_publication_date"] and r["schedule_publication_date"]<day else "retrospective opponent scenario") if day else None,
                         state_b_home_elo_legacy=v["pre_match_elo"],state_b_opponent_elo_legacy=v["opponent_pre_match_elo"],
                         state_b_form5=v["form5_mean"],home_elo_change_a_to_b=v["pre_match_elo"]-a if day else None,
                         opponent_elo_change_a_to_b=v["opponent_pre_match_elo"]-other if day else None)
        r.update(matrix)
        r["actual_innings_performance_source"]="Cricsheet" if r["cricsheet_id"] else None
        p=state[mid,r["home_team"]]["pre_match_win_probability"]
        r.update(probability_deviation_legacy=abs(p-.5),probability_squared_legacy=p*p,
                 binary_entropy_legacy=-sum(x*math.log(x) for x in (p,1-p) if x>0),uncertainty_normalized_legacy=4*p*(1-p),
                 absolute_elo_difference_legacy=abs(r["home_elo_difference_legacy"]))
        mem=samples(r)
        mem["S1_attributable_overlap"]=int(mem["S1"] or (r["separate_count_documented"] and mem["S1_reasons"]=="shared or unverified gate"))
        r.update(mem)
        features.append(matrix)
        membership.append(mem)
    write("bbl_economics_master_v2.csv",rows)
    write("team_match_history.csv",state.values())
    write("probability_model_features.csv",features)
    write("sample_membership.csv",membership)
    write("bbl_original_conservative_sample.csv",[r for r in original.values() if r["analysis_eligible"]=="1"])
    write("bbl_primary_analysis_sample.csv",[r for r in rows if r["S1"]])
    write("fixture_matching_audit.csv",[dict(match_id=r["match_id"],date=r["date"],cricsheet_id=r["cricsheet_id"],
          match_key=str(key(r)),original_home=original[r["match_id"]]["home_team"],v2_home=r["home_team"],basis=r["home_assignment_basis"],
          originally_inferred_S0=int(r["S0"] and original[r["match_id"]]["home_basis"]!="fixture (H)"),source=r["fixture_source_url"]) for r in rows])
    return rows


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for name,value in (("k",24),("advantage",35),("retain",.85),("near",.95)):parser.add_argument("--"+name,type=float,default=value)
    parser.add_argument("--neutral-adjustment",action="store_true")
    build(**vars(parser.parse_args()))

