import csv
import json
import re
from datetime import date,datetime,timedelta,timezone
from collections import defaultdict
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo
from bs4 import BeautifulSoup
from common import RAW,TEAMS,write,read,team
from clean_data import LOCAL
from v2_sources import SUP,PLACES,ZONE,slug,venue_url
from v2_weather import coordinates
from extract_attendance import date as fixture_date

CAPITALS={"Adelaide","Brisbane","Perth","Sydney","Melbourne","Hobart","Canberra","Darwin"}


def season_details(y):
    soup=BeautifulSoup((RAW/f"{y}.html").read_text(encoding="utf8"),"html.parser")
    revision_time=next((json.loads(s.get_text()).get("dateModified","") for s in soup.select('script[type="application/ld+json"]')),"")
    details={}
    homes={}
    table_refs={}
    for t in soup.select("table"):
        head=t.find("tr")
        if not head:continue
        labels=[x.get_text(" ",strip=True) for x in head.find_all(["th","td"],recursive=False)]
        if not {"Date","Attendance","Teams"}.issubset(labels):continue
        for tr in t.select("tr")[1:]:
            cells=tr.find_all(["th","td"],recursive=False)
            if len(cells)!=len(labels):continue
            cell=cells[labels.index("Attendance")]
            number=re.match(r"[\d,]+",cell.get_text(strip=True))
            ref=cell.select_one("sup a[href]")
            target=soup.find(id=ref["href"].split("#")[-1]) if ref else None
            source=target.select_one("a.external") if target else None
            if number and source:
                table_refs[(fixture_date(cells[labels.index("Date")].get_text(" ",strip=True)),number[0].replace(",",""))]=source["href"]
    for table in soup.select("table.wikitable"):
        if "Visitor team" not in table.tr.get_text():continue
        columns=[team(a.get("title","")) for a in table.tr.select("th a[title]")]
        if len(columns)!=8:continue
        for tr in table.select("tr")[2:]:
            header=tr.find("th")
            if not header:continue
            home=team(header.get_text(" ",strip=True))
            for away,cell in zip(columns,tr.find_all("td",recursive=False)):
                for a in cell.select("a[href]"):
                    m=re.fullmatch(r"#match(\d+)",a["href"],re.I)
                    if m and home and away:homes[int(m[1])]=(home,away)
    for box in soup.select("div[data-mw]"):
        for part in json.loads(box["data-mw"]).get("parts",[]):
            p=part.get("template",{}).get("params",{}) if isinstance(part,dict) else {}
            if "team1" not in p or "date" not in p:continue
            p={k:v["wt"] for k,v in p.items()}
            m=re.search(r"match\s*(\d+)",p.get("round","")+" "+p["date"],re.I)
            small=next((t for t in box.select("small") if "Attendance" in t.get_text()),None)
            orig=""
            if small:
                ref=small.select_one("sup a[href]")
                ref=soup.find(id=ref["href"].split("#")[-1]) if ref else None
                link=ref.select_one("a.external") if ref else None
                if link:orig=link["href"]
            details[box.get("id")]=p,int(m[1]) if m else None,orig
    return details,homes,revision_time,table_refs


def local_time(s,year,d,zone):
    m=re.search(r"\b(\d{1,2}):(\d{2})\b",s)
    if not m:return None,None
    offset=re.search(r"UTC\s*\+\s*(\d+)(?::(\d{2}))?",s)
    hours=next((v for k,v in {"ACDT":10.5,"ACST":9.5,"AEDT":11,"AEST":10,"AWST":8}.items() if k in s),None)
    if offset:hours=int(offset[1])+int(offset[2] or 0)/60
    if hours is None and year in (2024,2025):hours=11  # Season pages explicitly specify AEDT.
    if hours is None:return None,None
    tm=datetime.combine(date.fromisoformat(d),datetime.min.time()).replace(hour=int(m[1]),minute=int(m[2]),tzinfo=timezone(timedelta(hours=hours)))
    loc=tm.astimezone(ZoneInfo(zone))
    if loc.date().isoformat()!=d:return None,None
    return loc.isoformat(),loc.astimezone(timezone.utc).isoformat()


def enrich(rows,performance):
    with (SUP/"published_schedules.csv").open() as f:schedules=list(csv.DictReader(f))
    school={}
    if (SUP/"school.txt").exists():
        with (SUP/"school.txt").open() as f:
            for _,city,day,val,_ in list(csv.reader(f))[1:]:school[city,day]=int(val)
    hol={}
    for path in SUP.glob("holiday-[0-9][0-9][0-9][0-9].json"):
        hol[int(path.stem[-4:])]=json.loads(path.read_text("utf8"))
    statutory=defaultdict(list)
    for path in sorted(SUP.glob("gov-*.csv")):
        try: raw=path.read_text("utf-8-sig")
        except UnicodeError: raw=path.read_text("cp1252")
        for record in csv.DictReader(raw.splitlines()):
            d=record["Date"]
            if not re.fullmatch(r"\d{8}",d or ""):continue
            states=(record.get("Applicable To") or record.get("Jurisdiction") or "").upper().split("|")
            for st in ZONE if "NAT" in states else states:
                statutory[d,st].append((record["Holiday Name"],path.name))
    by_year={}
    venue_info={}
    citations={}
    calendar=[]
    start={}
    for r in rows:
        y=int(r["season"][:4])
        if y not in by_year:by_year[y]=season_details(y)
        boxes,homes,revision_time,table_refs=by_year[y]
        citations[r["season"]]=(table_refs,revision_time)
        p,number,orig=boxes[urlsplit(r["fixture_source_url"]).fragment]
        citations[r["match_id"]]=(orig,revision_time)
        perf=performance.get((r["match_id"],r["home_team"]),{})
        number=perf.get("match_number") or number
        v=r["venue"]
        city,state=PLACES[v]
        pt=coordinates(v)
        zone="Australia/"+ZONE[state]
        venue_info[v]=dict(venue_id=slug(v),city=city,state=state,iana_timezone=zone,regional=int(city not in CAPITALS),
                           latitude=pt[0] if pt else None,longitude=pt[1] if pt else None,usual_franchise=LOCAL.get(v),
                           venue_source_url=venue_url(v) if pt else r["fixture_source_url"].split("#")[0])
        r.update({k:v for k,v in venue_info[v].items() if k!="usual_franchise"})
        explicit=r["home_basis"]=="fixture (H)"
        matrix=homes.get(int(number)) if number and str(number).isdigit() and r["playoff"]=="0" else None
        if matrix and set(matrix)=={r["team1"],r["team2"]}:
            if not explicit or matrix[0]==r["home_team"]:
                r["home_team"],r["away_team"]=matrix
                r["home_assignment_basis"]="labelled home/visitor matrix"
                explicit=True
        r.setdefault("home_assignment_basis",r["home_basis"])
        r["home_assignment_confidence"]="explicit" if explicit else "inferred"
        r["usual_home"]=str(int(LOCAL.get(v)==r["home_team"]))
        r["relocated_fixture"]=1 if r["date"] in ("2021-01-14","2021-12-11") and r["closed_event"]=="1" else None
        r["neutral_venue"]=0 if r["usual_home"]=="1" else 1 if r["relocated_fixture"] else None
        r.update(match_number=number,tournament_stage=perf.get("stage") or ("regular season" if r["playoff"]=="0" else "playoff"),
                 super_over=perf.get("super_over"),rain_adjusted=perf.get("rain_adjusted"),
                 regulation_tie=perf.get("regulation_tie",0 if r["winner"] else None),cancelled=int(r["result_status"]=="cancelled"),
                 abandoned=int(r["result_status"]=="abandoned" or r["no_play"]=="1"))
        raw=p.get("time","")
        local,utc=local_time(raw,y,r["date"],zone)
        day=date.fromisoformat(r["date"])
        names=[h["name"] for h in hol.get(day.year,[]) if h["date"]==r["date"] and (h["global"] or "AU-"+state in (h["counties"] or [])) and "Public" in h["types"]]
        government=[(name,file) for name,file in statutory[day.strftime("%Y%m%d"),state] if "Hobart Regatta" not in name or city=="Hobart"]
        evidence=f"holiday-{day.year}.json"
        if government:
            names=sorted({name for name,file in government})
            evidence=" | ".join(sorted({file for name,file in government}))
        start.setdefault(y,day)
        hr=int(local[11:13]) if local else None
        entry=dict(match_id=r["match_id"],scheduled_time_as_listed=raw,scheduled_start_local=local,scheduled_start_utc=utc,
                   actual_start_timestamp=None,local_start_time=local[11:16] if local else None,day_of_week=day.strftime("%A"),
                   weekday=int(day.weekday()<5),month=day.month,calendar_year=day.year,evening=int(hr>=17) if hr is not None else None,
                   start_hour_group=("before 13" if hr<13 else "13-16" if hr<17 else "17 and later") if hr is not None else None,
                   public_holiday=int(bool(names)) if day.year in hol or government else None,holiday_name=" / ".join(names),
                   holiday_evidence_file=evidence,
                   school_holiday=school.get((city,r["date"])),days_from_christmas=(day-date(y,12,25)).days,
                   days_from_new_year=(day-date(y+1,1,1)).days,season_elapsed_days=(day-start[y]).days)
        calendar.append(entry)
        planned=next((s for s in schedules if s["date"]==r["date"] and s["venue"]==v and {s["club"],s["opponent"]}=={r["home_team"],r["away_team"]}),{})
        entry.update(schedule_source_url=planned.get("source_url"),schedule_publication_date=planned.get("publication_date"),
                     scheduled_broadcast=planned.get("scheduled_broadcast"),published_schedule_club=planned.get("club"),
                     club_remaining_regular_fixtures_as_published=None,club_days_to_next_as_published=None)
        if planned:
            later=sorted(s["date"] for s in schedules if s["source_url"]==planned["source_url"] and s["date"]>r["date"])
            entry["club_remaining_regular_fixtures_as_published"]=len(later)
            entry["club_days_to_next_as_published"]=(date.fromisoformat(later[0])-day).days if later else None
        r.update(entry)
    write("venue_mapping_v2.csv",[dict(r,**venue_info[r["venue"]]) for r in read("venue_mapping.csv")])
    write("calendar_features.csv",calendar)
    return citations

