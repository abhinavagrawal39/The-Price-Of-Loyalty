from collections import defaultdict
from common import *


def main():
    rows=read("matches.csv")
    by_key={key(r):r for r in rows}
    observations=read("attendance_observations.csv")
    with (RAW / "report_observations.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            observations.append(dict(r,season=by_key[key(r)]["season"],method="report extract",citation=""))
    groups=defaultdict(list)
    for o in observations:
        m=by_key.get(key(o))
        o["match_id"]=m["match_id"] if m else ""
        o["link_status"]="unmatched" if not m else "venue disagreement" if o["venue"] and o["venue"]!=m["venue"] else "matched"
        if m: groups[m["match_id"]].append(o)
    write("attendance_ledger.csv",observations)
    caps=defaultdict(list)
    for c in read("capacity_evidence.csv"): caps[c["season"],c["venue"]].append(c)
    for r in rows:
        claims=groups[r["match_id"]]
        valid=[c for c in claims if c["link_status"]=="matched"]
        values={c["attendance"] for c in valid}
        chosen=next((c for c in reversed(valid) if c["method"]=="report extract"),valid[0] if valid else None)
        accepted=len(values)==1 and len(valid)==len(claims)
        # The host association's season review explicitly identifies the 2013 final gate.
        host_report=next((c for c in valid if c["date"]=="2013-01-19" and
                          "resources.wa-cricket.pulselive.com/" in c["source_url"]),None)
        if host_report:
            accepted,chosen=True,host_report
        cap=caps[r["season"],r["venue"]]
        capacity=int(cap[0]["capacity"]) if len({c["capacity"] for c in cap})==1 else None
        r.update(attendance=chosen["attendance"] if accepted else "",
                 attendance_source_url=chosen["source_url"] if accepted else "",
                 attendance_status="accepted" if accepted else "conflict" if claims else "missing",
                 conflicting_counts=int(len(values)>1),closed_event=int(accepted and chosen["attendance"]=="0"),
                 evidence_count=len(claims),stadium_capacity=capacity or "",
                 capacity_source_url=cap[0]["source_url"] if capacity else "",
                 occupancy_rate=round(int(chosen["attendance"])/capacity,6) if capacity and accepted else "")
    write("merged.csv",rows)


if __name__=="__main__":
    main()

