"""Construct pre-match variables before updating either team's state."""
from collections import defaultdict
from datetime import date
from itertools import groupby
from common import *


def engineer(rows):
    ratings=defaultdict(lambda:1500.)
    history=defaultdict(list)
    rows=sorted(rows,key=lambda r:(r["date"],r["match_id"]))
    for day,group in groupby(rows,key=lambda r:r["date"]):
        pending=[]
        played=set()
        for original in group:
            r=original.copy()
            a,b=r["home_team"],r["away_team"]
            assert a and b and not played.intersection([a,b]), "Ambiguous team order on same day"
            played.update([a,b])
            p=1/(1+10**((ratings[b]-ratings[a])/400))
            r.update(competitive_uncertainty=round(4*p*(1-p),8),weekend=int(date.fromisoformat(day).weekday()>=5),
                     rivalry=int(a.split()[0]==b.split()[0]))
            for side,t,prob in (("home",a,p),("away",b,1-p)):
                h=history[r["season"],t]
                last=h[-1] if h else {}
                s=last.get("surprise")
                form=[e["score"] for e in h if e["score"] is not None][-5:]
                streak=0
                for e in reversed(h):
                    if last["result"] not in ("win","loss") or e["result"]!=last["result"]: break
                    streak+=1
                fields=dict(elo=round(ratings[t],6),win_probability=round(prob,8),
                            previous_match_id=last.get("id",""),previous_result=last.get("result",""),
                            days_since_previous=(date.fromisoformat(day)-date.fromisoformat(last["day"])).days if h else "",
                            previous_surprise=round(s,8) if s is not None else "",
                            positive_surprise=round(max(s,0),8) if s is not None else "",
                            negative_surprise=round(max(-s,0),8) if s is not None else "",
                            recent_form=round(sum(form)/len(form),6) if form else "",
                            winning_streak=streak if last.get("result")=="win" else 0,
                            losing_streak=streak if last.get("result")=="loss" else 0)
                r.update({side+"_"+k:v for k,v in fields.items()})
                result=("win" if r["winner"]==t else "loss") if r["winner"] else r["result_status"]
                score={"win":1,"loss":0,"tie":0.5}.get(result)
                surprise=None if score is None else score-prob
                pending.append((r["season"],t,dict(day=day,id=r["match_id"],result=result,score=score,surprise=surprise)))
            reasons=[]
            for condition,label in ((not r["cricsheet_id"],"archive gap"),(r["attendance_status"]!="accepted","attendance"),
                                    (r["home_previous_surprise"]=="","no lagged surprise"),(r["usual_home"]!="1","nonstandard home"),
                                    (r["playoff"]=="1","playoff"),(r["pandemic"]=="1","pandemic"),
                                    (r["same_ground_mens_doubleheader"]=="1" or r["wbbl_same_ground"]=="1","shared venue-day"),
                                    (r["result_status"]!="decided","undecided fixture")):
                if condition: reasons.append(label)
            r.update(analysis_eligible=int(not reasons),exclusion_reasons=" | ".join(reasons))
            yield r
        for season,t,event in pending:
            history[season,t].append(event)
            if event["surprise"] is not None: ratings[t]+=20*event["surprise"]


def main():
    write("bbl_economics_dataset.csv",engineer(read("merged.csv")))


if __name__=="__main__":
    main()

