"""Validate exported CSVs and produce the research feasibility report."""
from collections import Counter, defaultdict
from statistics import mean, median
from common import *


def table(headers, rows):
    return "\n".join(" | ".join(str(x) for x in row) for row in [headers,["---"]*len(headers),*rows])


def distribution(rows):
    a=[int(r["attendance"]) for r in rows if r["attendance"]!=""]
    return [len(a),min(a),round(median(a),1),round(mean(a),1),max(a)] if a else [0,"","","",""]


def main():
    rows=read("bbl_economics_dataset.csv")
    ledger=read("attendance_ledger.csv")
    by_id={r["match_id"]:r for r in rows}
    assert len(by_id)==len(rows)==len({key(r) for r in rows})
    assert len({r["season"] for r in rows})==15
    accepted=[r for r in rows if r["attendance"]!=""]
    archive=[r for r in rows if r["cricsheet_id"]]
    matched=[r for r in accepted if r["cricsheet_id"]]
    use=[r for r in rows if r["analysis_eligible"]=="1"]
    claims=defaultdict(list)
    for o in ledger:
        claims[o["match_id"]].append(o)
    for r in rows:
        a=r["attendance"]
        assert (a!="")==bool(r["attendance_source_url"])==(r["attendance_status"]=="accepted")
        if a!="":
            assert int(a)>=0 and any(o["attendance"]==a and o["source_url"]==r["attendance_source_url"] and o["link_status"]=="matched" for o in claims[r["match_id"]])
        assert abs(float(r["home_win_probability"])+float(r["away_win_probability"])-1)<1e-7
        for side in ("home","away"):
            prev=r[side+"_previous_match_id"]
            if prev:
                ref=by_id[prev]
                assert ref["date"]<r["date"] and r["season"]==ref["season"] and r[side+"_team"] in (ref["team1"],ref["team2"])
        if r["occupancy_rate"]:
            assert abs(float(r["occupancy_rate"])-int(a)/int(r["stadium_capacity"]))<1e-6
    lines=["# BBL attendance and feasibility audit",
           f"Across 15 seasons the fixture inventory has **{len(rows)} matches**. Cricsheet covers **{len(archive)}**. Accepted gates cover **{len(accepted)}** fixtures, including **{len(matched)}** exact Cricsheet matches ({len(matched)/len(archive):.1%} of the archive). The conservative asymmetric-demand sample contains **{len(use)}** rows.",
           "## Season coverage",
           "Claims counts every extracted presentation. Accepted counts each fixture once. Missing % includes unresolved conflicts. Eligible uses the restrictions below.",
           ]
    seasons=sorted({r["season"] for r in rows})
    coverage=[]
    for s in seasons:
        g=[r for r in rows if r["season"]==s]
        n=distribution(g)[0]
        coverage.append([s,len(g),sum(bool(r["cricsheet_id"]) for r in g),sum(o["season"]==s for o in ledger),
                         n,sum(bool(r["cricsheet_id"]) and r["attendance"]!="" for r in g),f"{1-n/len(g):.1%}",
                         sum(r["attendance_status"]=="conflict" for r in g),sum(r["analysis_eligible"]=="1" for r in g)])
    lines.append(table(["Season","Fixtures","Cricsheet","Claims","Accepted","Archive matched","Missing %","Unresolved","Eligible"],coverage))
    statuses=Counter(o["link_status"] for o in ledger)
    repeated=sum(len(v)-len({c["attendance"] for c in v}) for v in claims.values())
    issues=[r for r in rows if r["conflicting_counts"]=="1" or r["attendance_status"]!="accepted"]
    lines+=["## Linkage and exclusions",
            f"Exact date and unordered opponents identify each fixture. No duplicate fixture keys or final match IDs. Of {len(ledger)} claims, {statuses['matched']} matched, {statuses['venue disagreement']} disagreed on venue and {statuses['unmatched']} lacked a fixture. There are {repeated} repeat presentations of an identical count within a fixture. Repeated numbers from one Wikipedia revision offer no independent corroboration.",
            f"{sum(r['conflicting_counts']=='1' for r in rows)} fixtures have competing numbers. The host WA Cricket season review resolves the 2013 final. Other conflicting counts remain blank. Overall missingness is {1-len(accepted)/len(rows):.1%}. The ledger retains each claim and its URL.",
            "Three 2024–25 playoff table entries are dated one day before their scorebox and Cricsheet dates. The ledger leaves these table claims unmatched. The corresponding scoreboxes supply separately sourced gates on the recorded match dates.",
            table(["Date","Teams","Status","Candidate counts"],[[r["date"],r["home_team"]+" v "+r["away_team"],r["attendance_status"],", ".join(sorted({o["attendance"] for o in claims[r["match_id"]]})) or "—"] for r in issues]),
            f"The inventory includes {sum(r['no_play']=='1' for r in rows)} no-play fixtures, {sum(r['closed_event']=='1' for r in rows)} documented closed gates, {sum(r['same_ground_mens_doubleheader']=='1' for r in rows)} fixtures sharing a ground and date with another men's fixture, and {sum(r['wbbl_same_ground']=='1' for r in rows)} sharing with a WBBL fixture. An undated cancellation or a postponed listing superseded by a played fixture has no separate row. This inventory describes the final season fixtures, not every earlier schedule revision.",
            "Eligible rows require an archive ID, an accepted gate, a prior home surprise within the season, a conventional home venue and a decided regular-season match outside 2020–21 and 2021–22. Both kinds of shared venue-day are excluded even when separate numbers were published. Reasons overlap.",
            table(["Exclusion","Fixtures"],Counter(reason for r in rows for reason in r["exclusion_reasons"].split(" | ") if reason).most_common()),
            "## Attendance distributions","Reported spectators per fixture, including documented zeros and shared match days. Summing these rows may count a shared gate twice.",
            table(["Season","N","Min","Median","Mean","Max"],[[s,*distribution([r for r in rows if r["season"]==s])] for s in seasons]),
            table(["Listed home team","N","Min","Median","Mean","Max","Eligible +surprise","Eligible −surprise"],[[t,*distribution([r for r in rows if r["home_team"]==t]),*[sum(r["home_team"]==t and float(r["home_"+sign+"_surprise"])>0 for r in use) for sign in ("positive","negative")]] for t in TEAMS])]
    cells=[dict(zip(("season","home_team","observed","minimum","median","mean","maximum"),[s,t,*distribution([r for r in rows if r["season"]==s and r["home_team"]==t])])) for s in seasons for t in TEAMS]
    write("attendance_by_team_season.csv",cells)
    lines+=["The team-by-season distribution is in [attendance_by_team_season.csv](../data/processed/attendance_by_team_season.csv).",
            "## Missing variables and capacity",
            table(["Field","Blank rows","Blank %"],[[k,n,f"{n/len(rows):.1%}"] for k in rows[0] if (n:=sum(r[k]=="" for r in rows))]),
            f"{sum(bool(r['stadium_capacity']) for r in rows)} rows have a same-season nominal stadium capacity. {sum(float(r['occupancy_rate'] or 0)>1 for r in rows)} occupancy ratios exceed one. The raw ratio is retained for audit. Nominal capacity can differ from event configuration, standing room or the permitted pandemic gate. Restrict occupancy analyses to reviewed denominators. Empty exclusion reasons indicate eligibility.",
            "## Feasibility decision",
            f"A parsimonious descriptive panel is feasible with {len(use)} eligible fixtures from {len({r['season'] for r in use})} seasons and {len({r['home_team'] for r in use})} home clubs. The home side enters after a positive surprise in {sum(float(r['home_positive_surprise'])>0 for r in use)} eligible matches and after a negative surprise in {sum(float(r['home_negative_surprise'])>0 for r in use)}. The table above shows support within each club. Keep attendance in spectators as the primary outcome. Season and club effects are plausible; eight club clusters limit conventional clustered inference, and home club and usual ground largely coincide.",
            "A coefficient on a surprise measures an association with an Elo forecast error. Ticket presales, prices, promotions, weather, scheduling, broadcast alternatives and sellouts can separate the observed gate from demand at the time of the surprise. The dataset has no individual loyalty or ticket purchase dates. Elo probabilities are fixed-rule proxies for expectations. No specification has been fitted or power-tested.",
            "Restricting to decided matches uses realized weather or play status for sample selection. Compare the result with gates for attended no-results. Sensitivity checks can also include relocated games, alternative Elo constants, or earlier ticket-purchase cutoffs. Capacity is a secondary outcome denominator and is never used to generate attendance.",
            "## Provenance and reuse",
            "Cricsheet supplies licensed results and WBBL venue-days. The cached Wikipedia revisions supply structured scoreboxes, tables and season capacities. Some tables and scoreboxes cite the same original event page, often Austadiums. Most observations are secondary and have no independent turnstile or ticketing audit. Individual Cricket Australia and other published report facts are separately attributed. No season average or percentage was inverted to supply a crowd. See the attribution and reuse notes in [README.md](../README.md) and the row-level [ledger](../data/processed/attendance_ledger.csv).",
            "The shared-day check combines both Cricsheet archives and all four overlapping early WBBL season fixture lists. It tests co-location, without assuming a joint ticket was sold. Other co-ticketed events are outside these sources. The conventional-home filter omits some genuine regional home games. The scorecard's first-listed club is a proxy wherever the scorebox lacks an explicit home marker."]
    path=ROOT/"reports/data_quality_report.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text("\n\n".join(lines)+"\n",encoding="utf-8")
    print(lines[1])


if __name__=="__main__":
    main()

