"""NOAA GHCN daily observations; station selection uses coordinates and inventory years."""
import math
from functools import lru_cache
from collections import defaultdict
from bs4 import BeautifulSoup
from v2_sources import SUP,slug,fetch
from common import read


@lru_cache(None)
def coordinates(ground):
    if ground=="Ted Summerton Reserve":return -38.18275,146.2572
    path=SUP/(slug(ground)+".html")
    if not path.exists():return None
    geo=BeautifulSoup(path.read_text("utf8"),"html.parser").select_one(".geo")
    return tuple(float(x) for x in geo.get_text().split(";")) if geo else None


def distance(a,b):
    lat,lon=map(math.radians,a)
    x,y=map(math.radians,b)
    return 12742*math.asin(math.sqrt(math.sin((x-lat)/2)**2+math.cos(lat)*math.cos(x)*math.sin((y-lon)/2)**2))


def select(rows):
    inv=defaultdict(dict)
    path=SUP/"inventory.txt"
    if not path.exists():return {}
    for line in path.open(encoding="ascii"):
        if not line.startswith("AS"):continue
        sid,lat,lon,var,first,last=line.split()
        if var in ("TMIN","TMAX","PRCP"):inv[sid][var]=(int(first),int(last),float(lat),float(lon))
    selection={}
    for ground,year in sorted({(r["venue"],int(r["date"][:4])) for r in rows}):
        pt=coordinates(ground)
        if not pt:continue
        options=[]
        for sid,elems in inv.items():
            if len(elems)!=3 or not all(a<=year<=b for a,b,*_ in elems.values()):continue
            km=distance(pt,elems["TMAX"][2:])
            if km<=50:options.append((km,sid))
        if options:selection[ground,year]=min(options)
    return selection


def url(sid):return "https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/"+sid+".dly"


def acquire():
    fetch("inventory.txt","https://www.ncei.noaa.gov/pub/data/ghcn/daily/ghcnd-inventory.txt")
    for _,sid in sorted(set(select(read("matches.csv")).values())):fetch(sid+".dly",url(sid))


@lru_cache(None)
def station(sid):
    path=SUP/(sid+".dly")
    observations=defaultdict(dict)
    if not path.exists():return observations
    for line in path.read_text("ascii").splitlines():
        var=line[17:21]
        if var not in ("TMIN","TMAX","PRCP","AWND"):continue
        for i in range(31):
            start=21+i*8
            val=int(line[start:start+5])
            if val==-9999 or line[start+6]!=" ":continue
            observations[f"{line[11:15]}-{line[15:17]}-{i+1:02}"][var]=val/10
    return observations


def match_weather(r,selection):
    km,sid=selection.get((r["venue"],int(r["date"][:4])),(None,None))
    obs=station(sid).get(r["date"],{}) if sid else {}
    return dict(weather_station_id=sid,station_distance_km=round(km,2) if km is not None else None,
                tmax_c=obs.get("TMAX"),tmin_c=obs.get("TMIN"),rainfall_mm=obs.get("PRCP"),
                precipitation_indicator=int(obs["PRCP"]>0) if "PRCP" in obs else None,wind_mean_ms=obs.get("AWND"),
                weather_source_url=url(sid) if sid else None,weather_observation_date=r["date"] if obs else None)


if __name__=="__main__":acquire()

