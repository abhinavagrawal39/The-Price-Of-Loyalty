import csv
import re
from pathlib import Path
from download_data import RAW, OUT, ROOT

TEAMS = ["Adelaide Strikers", "Brisbane Heat", "Hobart Hurricanes", "Melbourne Renegades",
         "Melbourne Stars", "Perth Scorchers", "Sydney Sixers", "Sydney Thunder"]


def team(s):
    return next((t for t in TEAMS if t.lower() in s.lower()), "")


def write(name, rows, fields=None):
    rows = list(rows)
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields or list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def read(name):
    with (OUT / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def key(r):
    return r["date"], tuple(sorted((r["team1"], r["team2"])))


# Only unambiguous names identify a venue. City alone is insufficient.
VENUES = {
    "Adelaide Oval": "adelaide oval",
    "Gabba": "gabba|brisbane cricket ground",
    "Bellerive Oval": "bellerive|blundstone|ninja stadium",
    "Docklands Stadium": "docklands|marvel stadium|etihad stadium",
    "Melbourne Cricket Ground": "melbourne cricket ground|\\bmcg\\b",
    "Perth Stadium": "optus stadium|perth stadium",
    "WACA Ground": "waca",
    "Sydney Cricket Ground": "sydney cricket ground|\\bscg\\b",
    "Sydney Showground Stadium": "sydney showground|spotless stadium|giants stadium|engie stadium|skoda stadium|škoda stadium",
    "Stadium Australia": "anz stadium|stadium australia|accor stadium",
    "Kardinia Park": "kardinia|geelong cricket ground|gmhba|simonds stadium",
    "Carrara Stadium": "carrara|metricon|heritage bank stadium|people first stadium",
    "Coffs Harbour International Stadium": "coffs",
    "York Park": "york park|university of tasmania stadium|aurora stadium|utas stadium",
    "Manuka Oval": "manuka",
    "Cazalys Stadium": "cazaly",
    "Junction Oval": "junction oval|citipower centre",
    "Lavington Sports Ground": "lavington",
    "North Sydney Oval": "north sydney oval",
    "Ted Summerton Reserve": "ted summerton",
    "Traeger Park": "traeger",
    "Stadium Mackay": "great barrier reef arena|harrup park",
}


def venue(s):
    return next((v for v, pattern in VENUES.items() if re.search(pattern, s, re.I)), "")

