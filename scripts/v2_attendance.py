import csv,re
from collections import defaultdict
from urllib.parse import urlsplit
from common import read,write
from v2_sources import SUP


def revise(rows,citations,near):
    ledger=read("attendance_ledger.csv")
    groups=defaultdict(list)
    for o in ledger:groups[o["match_id"]].append(o)
    reviews=defaultdict(list)
    with (SUP/"attendance_reviews.csv").open() as f:
        for o in csv.DictReader(f):reviews[o["date"],o["venue"]].append(o)
    conflicts=[]
    for r in rows:
        mid=r["match_id"]
        overlap=r["wbbl_same_ground"]=="1" or r["same_ground_mens_doubleheader"]=="1"
        confirmed=r["date"]=="2016-01-02" and r["venue"]=="Melbourne Cricket Ground"
        r.update(event_group_id=r["date"]+"_"+r["venue_id"],potential_shared_admission=int(overlap),
                 separate_count_documented=int(r["date"]=="2017-12-30" and r["venue"]=="York Park"),
                 confirmed_shared_admission=1 if confirmed else None if overlap else 0,
                 attendance_attribution="shared event" if confirmed else "unverified overlap" if overlap else "single listed fixture")
        old_status=r["attendance_status"]
        r["attendance_status_v1"]=old_status
        candidates=reviews.get((r["date"],r["venue"]),[])
        for o in candidates:
            assert r["attendance_status"]=="conflict"
            entry={k:r[k] for k in ("date","team1","team2","venue","season","match_id")}
            entry.update(source_url=o["source_url"],attendance=o["attendance"],method=o["priority"],
                         citation="",link_status="matched",publication_date=o["published"],retrieved_utc="",
                         review_completed_utc="2026-12-10T10:45:47Z")
            ledger.append(entry)
            groups[mid].append(entry)
        if candidates:
            selected=next((o for o in candidates if o["priority"]=="organiser match report"),candidates[0])
            r.update(attendance=selected["attendance"],attendance_source_url=selected["source_url"],attendance_status="accepted")
        if r["conflicting_counts"]=="1" or old_status in ("conflict","missing"):
            reason=("organiser match-specific gate takes precedence" if candidates and selected["priority"]=="organiser match report" else
                    "verified cited event record overrides secondary transcription" if candidates else
                    "host-association report" if r["conflicting_counts"]=="1" else "washout; no exact gate documented")
            conflicts.append(dict(match_id=mid,date=r["date"],venue=r["venue"],v1_status=old_status,
                                  claims=" | ".join(sorted({o["attendance"] for o in groups[mid]})),v2_status=r["attendance_status"],
                                  selected=r["attendance"],reason=reason,source_url=r["attendance_source_url"] or r["fixture_source_url"]))
        r["evidence_count"]=len(groups[mid])
        occ=int(r["attendance"])/int(r["stadium_capacity"]) if r["attendance"]!="" and r["stadium_capacity"] else None
        r.update(capacity_value=r["stadium_capacity"],capacity_type="season nominal" if r["stadium_capacity"] else None,
                 capacity_reference_date=None,capacity_quality_flag="above nominal" if occ and occ>1 else "nominal only" if r["stadium_capacity"] else "unavailable",
                 event_capacity_known=0,occupancy_rate=occ,occupancy_above_one_flag=int(occ>1) if occ is not None else None,
                 near_capacity_flag=int(occ>=near) if occ is not None else None)
    index={r["match_id"]:r for r in rows}
    for i,o in enumerate(ledger,1):
        r=index.get(o["match_id"],{})
        url=o["source_url"]
        revision=re.search(r"oldid=(\d+)",url)
        ref,revision_time=citations.get(o["match_id"],("",""))
        orig=o["citation"] or (ref if o["method"] in ("scorebox","closed to spectators") else "")
        if o["method"]=="attendance table":
            refs,revision_time=citations[o["season"]]
            orig=refs.get((o["date"],o["attendance"]),orig)
        same=o["attendance"]==r.get("attendance")
        o.update(claim_id=f"C{i:04}",publisher=urlsplit(url).netloc,source_revision=revision[1] if revision else "",
                 original_cited_source=orig,source_quality=("secondary season record" if "wikipedia" in url else "event database" if "austadiums" in url else "publisher report"),
                 attribution=r.get("attendance_attribution"),claim_decision="unlinked" if not r else "accepted count" if same else "rejected" if r["attendance"]!="" else "unresolved",
                 decision_reason="fixture key mismatch" if not r else "consistent with selected evidence" if same else "see attendance_conflicts.csv",
                 publication_date=o.get("publication_date","") or (revision_time if revision else ""),retrieved_utc=o.get("retrieved_utc",""),review_completed_utc=o.get("review_completed_utc",""))
    write("attendance_ledger_v2.csv",ledger,list(ledger[0]))
    write("attendance_conflicts.csv",conflicts)

