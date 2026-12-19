"""Read structured fixture templates and independent table presentations from cached HTML."""
import json
import re
from datetime import datetime
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from common import *
from download_data import season, wiki

DATE = re.compile(r"\b(\d{1,2}\s+(?:November|December|January|February|March)\s+\d{4})\b", re.I)
NUMBER = r"(\d{1,3}(?:,\d{3})+|\d+)(?![\d,])"


def date(s, year=None):
    if year and not re.search(r"\b20\d\d\b", s):
        s += " " + str(year if re.search(r"November|December",s,re.I) else year+1)
    m = DATE.search(" ".join(s.split()))
    return datetime.strptime(m[1], "%d %B %Y").date().isoformat() if m else ""


def num(s):
    return int(s.replace(",", ""))


def main():
    fixtures, obs, caps = [], [], []
    for y in range(2011, 2026):
        soup = BeautifulSoup((RAW / f"{y}.html").read_text(encoding="utf-8"), "html.parser")
        url = urljoin(wiki(y), soup.select_one("#t-permalink a")["href"])
        for box in soup.select("div[data-mw]"):
            for part in json.loads(box["data-mw"]).get("parts", []):
                if not isinstance(part, dict):
                    continue
                p = {k.strip():v["wt"] for k,v in part.get("template", {}).get("params", {}).items()}
                if not all(k in p for k in ("team1","team2","date")):
                    continue
                raw = p.get("venue","")
                small = next((s for s in box.select("small") if re.search("Umpires?|Attendance", s.get_text(" "), re.I)), None)
                crowdtext = small.get_text(" ",strip=True) if small else raw
                ground = re.split(r"<br|<ref|Attendance",raw,flags=re.I)[0]
                a,b = team(p["team1"]),team(p["team2"])
                r = dict(season=season(y),date=date(p["date"], y),team1=a,team2=b,venue_raw=ground,
                         venue=venue(ground),source_url=url+"#"+box.get("id",""),result=p.get("result",""),
                         home_mark=a if "(H)" in p["team1"] else b if "(H)" in p["team2"] else "",
                         no_play=int(bool(re.search(r"without a ball bowled|no play was possible|match cancel+ed",box.get_text(" ",strip=True),re.I))),
                         report=p.get("report",""),section=box.find_previous(["h2","h3","h4"]).get_text(" ",strip=True))
                fixtures.append(r)
                m = re.search(r"Attendance\s*:\s*"+NUMBER,crowdtext,re.I)
                if m:
                    cited = re.search(r"https?://[^\s|}\]<]+",raw.partition("ttendance")[2])
                    obs.append(observation(r,num(m[1]),"scorebox",cited[0] if cited else ""))
                elif re.search(r"Attendance\s*:\s*(?:closed event|behind closed doors)",crowdtext,re.I):
                    obs.append(observation(r,0,"closed to spectators",""))
        for table in soup.select("table"):
            if not table.tr or not any(s in table.tr.get_text(" ") for s in ("Teams", "Crowd", "Attendance")) and "wikitable" not in table.get("class", []):
                continue
            rows = [[c.get_text(" ",strip=True) for c in tr.find_all(["th","td"],recursive=False)] for tr in table.select("tr")]
            header=rows[0]
            if all(k in header for k in ("Teams","Date","Venue","Attendance")):
                for cells in rows[1:]:
                    if len(cells)!=len(header): continue
                    v=dict(zip(header,cells))
                    teams=[team(next((t for t in TEAMS if t.split()[-1] in side),"")) for side in re.split(r"\s+v(?:s\.?)?\s+",v["Teams"])]
                    m=re.match(NUMBER,v["Attendance"])
                    if len(teams)==2 and all(teams) and m and date(v["Date"]):
                        r=dict(season=season(y),date=date(v["Date"]),team1=teams[0],team2=teams[1],
                               venue=venue(v["Venue"]),source_url=url)
                        obs.append(observation(r,num(m[1]),"attendance table",""))
            for names,values in zip(rows,rows[1:]):
                if len(names)!=len(values): continue
                for n,val in zip(names,values):
                    m=re.fullmatch(r"Capacity:\s*"+NUMBER,val,re.I)
                    if m and venue(n):
                        caps.append(dict(season=season(y),venue=venue(n),capacity=num(m[1]),source_url=url))
    write("fixtures.csv",fixtures)
    write("attendance_observations.csv",obs)
    write("capacity_evidence.csv",caps)
    overlap=[]
    for y in range(2015,2019):
        soup=BeautifulSoup((RAW/f"women-{y}.html").read_text(encoding="utf-8"),"html.parser")
        url=urljoin(wiki(y),soup.select_one("#t-permalink a")["href"])
        for box in soup.select("div[data-mw]"):
            for part in json.loads(box["data-mw"]).get("parts",[]):
                p=part.get("template",{}).get("params",{}) if isinstance(part,dict) else {}
                if "team1" in p and "date" in p:
                    ground=re.split(r"<br|<ref",p["venue"]["wt"],flags=re.I)[0]
                    overlap.append(dict(date=date(p["date"]["wt"],y),venue=venue(ground),raw_venue=ground,source_url=url))
    assert all(r["date"] for r in overlap)
    write("wbbl_fixtures_overlap_years.csv",overlap)


def observation(r,count,method,citation):
    return {**{k:r[k] for k in ("season","date","team1","team2","venue","source_url")},
            "attendance":count,"method":method,"citation":citation}


if __name__=="__main__":
    main()

