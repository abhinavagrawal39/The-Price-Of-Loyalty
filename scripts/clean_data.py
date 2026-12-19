"""Reconcile fixture identities and outcomes; keep both source populations visible."""
import json
from collections import Counter
from zipfile import ZipFile
from common import *

LOCAL = dict(zip(("Adelaide Oval","Gabba","Bellerive Oval","York Park","Melbourne Cricket Ground",
                  "Docklands Stadium","Perth Stadium","WACA Ground","Sydney Cricket Ground",
                  "Sydney Showground Stadium","Stadium Australia","Kardinia Park"),
                 (TEAMS[i] for i in (0,1,2,2,4,3,5,5,6,7,7,3))))


def archive(name):
    with ZipFile(RAW / name) as z:
        for file in z.namelist():
            if file.endswith(".json"):
                yield Path(file).stem, json.loads(z.read(file))["info"]


def main():
    fixtures=read("fixtures.csv")
    men={}
    aliases=set()
    for mid,x in archive("bbl_male_json.zip"):
        if not 2011 <= int(str(x["season"])[:4]) <= 2025: continue
        k=x["dates"][0],tuple(sorted(x["teams"]))
        assert k not in men and x["gender"]=="male"
        men[k]=mid,x
        aliases.add(("Cricsheet",x["venue"],venue(x["venue"])))
    keys=[key(r) for r in fixtures]
    assert len(set(keys))==len(keys) and set(men)<=set(keys)
    counts=Counter((r["date"],r["venue"]) for r in fixtures)
    women={(x["dates"][0],venue(x["venue"])) for _,x in archive("wbb_json.zip")}
    women.update((r["date"],r["venue"]) for r in read("wbbl_fixtures_overlap_years.csv"))
    rows=[]
    for r in fixtures:
        a,b=r["team1"],r["team2"]
        assert r["date"] and a and b and a!=b and r["venue"]
        mid,x=men.get(key(r),("",{}))
        ground=venue(x["venue"]) if x else r["venue"]
        aliases.add(("Wikipedia",r["venue_raw"],r["venue"]))
        res=r["result"]
        winner=team(res) if re.search(r"\b(?:won|wins?) by\b",res,re.I) else ""
        if x:
            o=x["outcome"]
            winner=o.get("winner",o.get("eliminator",o.get("bowl_out","")))
        status="decided" if winner else "abandoned" if "abandon" in res.lower() else "no result"
        if x and x["outcome"].get("result")=="tie" and not winner: status="tie"
        home=r["home_mark"]
        method="fixture (H)"
        if not home:
            method="scorecard listing"
            home=next((t for t in (a,b) if t.lower().replace(" ","-")+"-vs-" in r["report"]),"")
        if not home:
            method="usual venue" if LOCAL.get(ground) in (a,b) else "unknown"
            home=LOCAL.get(ground,"") if method=="usual venue" else ""
        away=next((t for t in (a,b) if t!=home),"") if home else ""
        playoff=int(bool(re.search("final|knockout|eliminator|qualifier|challenger",r["section"],re.I)))
        if x: playoff=int(bool(x["event"].get("stage")) or playoff)
        day=(r["date"],ground)
        rows.append(dict(match_id=mid or "wiki-"+r["date"]+"-"+a.split()[-1]+"-"+b.split()[-1],
                         cricsheet_id=mid,season=r["season"],date=r["date"],team1=a,team2=b,
                         home_team=home,away_team=away,home_basis=method,usual_home=int(LOCAL.get(ground)==home),
                         venue=ground,venue_disagreement=int(ground!=r["venue"]),winner=winner,
                         result_status="cancelled" if "cancel" in res.lower() else status,no_play=r["no_play"],match_result=res,playoff=playoff,
                         pandemic=int(r["season"] in ("2020-21","2021-22")),
                         same_ground_mens_doubleheader=int(counts[day]>1),wbbl_same_ground=int(day in women),
                         fixture_source_url=r["source_url"]))
    write("matches.csv",sorted(rows,key=lambda r:(r["date"],r["match_id"])))
    write("venue_mapping.csv",[dict(source=s,raw_name=r,venue=v) for s,r,v in sorted(aliases)])


if __name__=="__main__":
    main()

