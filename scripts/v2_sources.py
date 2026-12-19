"""Supplementary public snapshots. Run separately to populate an offline release."""
import json
import subprocess
import time
import shutil
from pathlib import Path
from urllib.parse import quote
from datetime import datetime, timezone
from common import RAW, read

SUP=RAW/"v2"
# City denotes host locality/metro. Regional means outside state/territory capital metro.
PLACES={
 "Adelaide Oval":("Adelaide","SA"),"Gabba":("Brisbane","QLD"),"Carrara Stadium":("Gold Coast","QLD"),
 "Cazalys Stadium":("Cairns","QLD"),"Bellerive Oval":("Hobart","TAS"),"York Park":("Launceston","TAS"),
 "WACA Ground":("Perth","WA"),"Perth Stadium":("Perth","WA"),"Manuka Oval":("Canberra","ACT"),
 "Traeger Park":("Alice Springs","NT"),"Coffs Harbour International Stadium":("Coffs Harbour","NSW"),
 "Lavington Sports Ground":("Albury","NSW"),"Sydney Cricket Ground":("Sydney","NSW"),
 "Sydney Showground Stadium":("Sydney","NSW"),"Stadium Australia":("Sydney","NSW"),"North Sydney Oval":("Sydney","NSW"),
 "Docklands Stadium":("Melbourne","VIC"),"Melbourne Cricket Ground":("Melbourne","VIC"),"Junction Oval":("Melbourne","VIC"),
 "Kardinia Park":("Geelong","VIC"),"Ted Summerton Reserve":("Moe","VIC")}
ZONE=dict(SA="Adelaide",QLD="Brisbane",TAS="Hobart",WA="Perth",ACT="Sydney",NT="Darwin",NSW="Sydney",VIC="Melbourne")
TITLES={"Gabba":"The Gabba","Kardinia Park":"Kardinia Park (stadium)","Coffs Harbour International Stadium":"Coffs Harbour International Stadium",
        "Lavington Sports Ground":"Lavington Sports Ground"}
def slug(s): return s.lower().replace(" ","-")
def venue_url(v):
    if v=="Ted Summerton Reserve":return "https://mapcarta.com/W147105294"
    return "https://en.wikipedia.org/wiki/"+quote(TITLES.get(v,v).replace(" ","_"))
def fetch(name,url):
    SUP.mkdir(exist_ok=True)
    path=SUP/name
    if path.exists():return True
    tmp=path.with_suffix(".part")
    res=subprocess.run([shutil.which("curl.exe") or "curl","-fsSL","--max-time","50","-A","BBLAcademicResearch/2.0","-o",str(tmp),url])
    if res.returncode:return False
    tmp.replace(path)
    with (SUP/"retrieval.jsonl").open("a",encoding="utf-8") as f:
        print(json.dumps(dict(file=name,url=url,retrieved_utc=datetime.now(timezone.utc).isoformat())),file=f)
    time.sleep(0.5)
    return True

def main():
    government_calendars()
    if fetch("school-info.json","https://api.figshare.com/v2/articles/20732173"):
        for f in json.loads((SUP/"school-info.json").read_text("utf-8"))["files"]:
            if f["name"].lower().endswith(".txt"):fetch("school.txt",f["download_url"])
    for year in range(2011,2027):
        fetch(f"holiday-{year}.json",f"https://date.nager.at/api/v3/PublicHolidays/{year}/AU")
    for v in sorted({r["venue"] for r in read("matches.csv")}):
        if v!="Ted Summerton Reserve":fetch(slug(v)+".html",venue_url(v))
    fetch("stations.txt","https://www.ncei.noaa.gov/pub/data/ghcn/daily/ghcnd-stations.txt")

def government_calendars():
    if fetch("holiday-catalog.json","https://data.gov.au/data/api/3/action/package_show?id=australian-holidays-machine-readable-dataset"):
        catalog=json.loads((SUP/"holiday-catalog.json").read_text("utf8"))
        for r in catalog["result"]["resources"]:
            if r.get("format","").upper()=="CSV" and not r["name"].split()[-1] in ("2021","2023","2024","2025"):
                fetch("gov-"+r["id"]+".csv",r["url"])

if __name__=="__main__":main()

