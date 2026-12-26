#!/usr/bin/env python3
"""Check geocoded road-log points against geologic maps.

For each point, look up the mapped geologic units (Macrostrat API, which serves
state geologic maps such as Tweto 1979 for Colorado and the USGS State Geologic
Map Compilation) at the point and on rings around it, then compare them with the
formations / ages named in the road-log text.

Input  CSV (or the Points sheet of an .xlsx) with columns:
    id (optional), lat, lon, description, geologic_units (optional)
Output CSV with the input columns plus:
    units_mentioned   formation names found in the text
    map_unit_here     mapped unit(s) at the point  (source:name [age])
    match             exact | nearby | group | age | mismatch | no_geology_in_text | no_map_data
    match_detail      which text unit matched which map unit
    match_dist_m      distance to the nearest matching map unit (0 = at point)
    match_bearing     compass direction to it

Usage:
    python3 check_geology.py points.csv results.csv [--radii 300,800] [--sheet Points]
Lookups are cached in ../cache/macrostrat_cache.json, so reruns are fast.

Interpreting results: state maps are ~1:500,000, contacts are good to a few
hundred meters, roads follow valleys mapped as alluvium, and logs often describe
cliffs across the valley. Treat "nearby" as a pass; review "mismatch" rows,
and look for runs of mismatches (a sign the mileage anchor has drifted).
"""
import argparse
import csv
import json
import math
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "cache", "macrostrat_cache.json")
API = "https://macrostrat.org/api/v2"
UA = "road-log-geology-check/0.1"

# Map sources that are not surface geology (e.g. interpreted basement) or too coarse.
EXCLUDE_SOURCES = {460}
KEEP_SCALES = {"medium", "large"}

GENERIC = r"\b(formations?|fm|group|gp|members?|mbr|sandstones?|ss|shales?|limestones?|ls|" \
          r"conglomerates?|quartzites?|tuffs?|siltstones?|mudstones?|dolomites?|beds?|tongue|complex|supergroup|" \
          r"deposits?|or|and|of|the|rocks?|upper|lower|middle|part|unit)\b"

# Members/formations -> the group or broader unit a 1:500k map often shows instead.
GROUPS = {
    "mesaverde": ["castlegate", "blackhawk", "star point", "price river", "point lookout", "menefee",
                  "cliff house", "rollins", "cozzette", "corcoran", "sego", "neslen", "farrer", "tuscher",
                  "iles", "williams fork", "bluecastle", "emery"],
    "dakota": ["burro canyon", "cedar mountain"],
    "glen canyon": ["wingate", "kayenta", "navajo", "moenave"],
    "san rafael": ["carmel", "entrada", "curtis", "summerville", "wanakah", "page"],
    "green river": ["parachute creek", "garden gulch", "douglas creek", "anvil points", "evacuation creek",
                    "uinta", "mahogany"],
    "wasatch": ["colton", "debeque", "atwell gulch", "molina", "shire"],
    "morrison": ["brushy basin", "salt wash", "tidwell", "recapture", "westwater canyon"],
    "chinle": ["shinarump", "moss back", "petrified forest", "owl rock", "church rock", "dolores"],
    "cutler": ["organ rock", "cedar mesa", "white rim", "de chelly", "halgaito", "elephant canyon"],
    "hermosa": ["honaker trail", "paradox", "pinkerton trail", "ismay", "desert creek"],
    "mancos": ["ferron", "tununk", "blue gate", "emery", "juana lopez", "niobrara", "prairie canyon",
               "mancos b", "smoky hill", "fort hays", "lewis"],
    "oquirrh": ["weber", "butterfield peaks", "bingham mine"],
}

# Geologic time names -> (older Ma, younger Ma)
AGES = {
    "quaternary": (2.58, 0), "holocene": (0.0117, 0), "pleistocene": (2.58, 0.0117),
    "tertiary": (66, 2.58), "neogene": (23.03, 2.58), "pliocene": (5.33, 2.58), "miocene": (23.03, 5.33),
    "paleogene": (66, 23.03), "oligocene": (33.9, 23.03), "eocene": (56, 33.9), "paleocene": (66, 56),
    "cretaceous": (145, 66), "jurassic": (201.3, 145), "triassic": (251.9, 201.3), "permian": (298.9, 251.9),
    "pennsylvanian": (323.2, 298.9), "mississippian": (358.9, 323.2), "devonian": (419.2, 358.9),
    "silurian": (443.8, 419.2), "ordovician": (485.4, 443.8), "cambrian": (538.8, 485.4),
    "precambrian": (4600, 538.8), "proterozoic": (2500, 538.8), "archean": (4000, 2500),
    "mesozoic": (251.9, 66), "paleozoic": (538.8, 251.9), "cenozoic": (66, 0),
}

UNIT_RE = re.compile(
    r"\b((?:[A-Z][a-z]+(?:[- ][A-Z][a-z]+){0,3}))\s+"
    r"((?i:formation|fm\.|group|member|mbr\.|sandstone|shale|limestone|conglomerates?|quartzite|tuff|dolomite|tongue))\b")
STOP_WORDS = {"The", "This", "These", "Upper", "Lower", "Middle", "Late", "Early", "Cretaceous", "Jurassic",
              "Triassic", "Permian", "Tertiary", "Eocene", "Paleocene", "Pennsylvanian", "Mississippian",
              "Cambrian", "Devonian", "Quaternary", "Precambrian", "Oligocene", "Miocene", "Proterozoic",
              "Pleistocene", "Paleozoic", "Mesozoic", "Cenozoic", "Ordovician", "Silurian"}


# keys too generic to count as a formation mention when found in free text
GENERIC_KEYS = {"alluvium", "colluvium", "alluvium colluvium", "landslide", "landslide deposits", "deposits",
                "terrace", "terrace deposits", "fan", "talus", "unknown", "water"}


def key(name):
    """'Mancos Shale' -> 'mancos'; 'Dakota Sandstone or Group' -> 'dakota'."""
    s = re.sub(GENERIC, " ", (name or "").lower())
    s = re.sub(r"[^a-z ]", " ", s)
    return " ".join(s.split())


def find_units(text):
    found = []
    text = re.sub(r"(?i)\bformat\s+ion\b", "Formation", text or "")  # common OCR split
    for m in UNIT_RE.finditer(text or ""):
        words = [w for w in re.split(r"[- ]", m.group(1)) if w not in STOP_WORDS]
        if words:
            k = key(" ".join(words))
            if k and k not in found:
                found.append(k)
    return found


def find_ages(text):
    t = (text or "").lower()
    return [a for a in AGES if re.search(r"\b" + a + r"\b", t)]


def group_of(k):
    for g, members in GROUPS.items():
        if k == g or k in members:
            return g
    return None


class Macrostrat:
    def __init__(self, path=CACHE):
        self.path = path
        self.cache = {}
        if os.path.exists(path):
            with open(path) as f:
                self.cache = json.load(f)
        self.dirty = 0

    def save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w") as f:
            json.dump(self.cache, f)
        self.dirty = 0

    def units_at(self, lat, lon):
        k = f"{lat:.5f},{lon:.5f}"
        if k not in self.cache:
            url = f"{API}/geologic_units/map?" + urllib.parse.urlencode({"lat": f"{lat:.5f}", "lng": f"{lon:.5f}"})
            for i in range(4):
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": UA})
                    with urllib.request.urlopen(req, timeout=60) as r:
                        data = json.load(r)["success"]["data"]
                    break
                except Exception as e:  # noqa: BLE001
                    if i == 3:
                        print(f"  lookup failed {k}: {e}", file=sys.stderr)
                        return []
                    time.sleep(2 * (i + 1))
            self.cache[k] = [
                {"source_id": u["source_id"], "scale": u.get("scale"), "name": u.get("name"),
                 "strat_name": u.get("strat_name"), "b_age": u.get("b_age"), "t_age": u.get("t_age"),
                 "age": " - ".join(x for x in (u.get("b_int_name"), u.get("t_int_name")) if x),
                 "lith": u.get("lith")}
                for u in data]
            self.dirty += 1
            if self.dirty >= 25:
                self.save()
            time.sleep(0.1)
        return [u for u in self.cache[k]
                if u["source_id"] not in EXCLUDE_SOURCES and (u.get("scale") in KEEP_SCALES)]


class UGS24k:
    """Utah Geological Survey 7.5' (1:24,000) quadrangle maps, ArcGIS MapServer.

    Coverage is patchy (only quads UGS has published digitally); each quad is a
    separate layer, so a catalog of layer extents is cached and only the quads
    containing a point are queried.
    """
    URL = "https://webmaps.geology.utah.gov/arcgis/rest/services/GeolMap/7_5_Quads/MapServer"
    NAME_FIELDS = ("UnitName", "Unit_Name", "UNITNAME", "MapUnitName", "Name")
    SYM_FIELDS = ("UnitSymbol", "Unit_Symbol", "UNITSYMBOL", "MapUnit", "Symbol", "UnitLabel", "Label")
    AGE_FIELDS = ("Age_Strat", "Age", "AGE")

    def __init__(self, cache):
        self.cache = cache  # shares the Macrostrat cache dict/file
        if "_ugs24k_catalog" not in cache.cache:
            cache.cache["_ugs24k_catalog"] = self._catalog()
            cache.save()
        self.layers = cache.cache["_ugs24k_catalog"]

    def _get(self, url, params):
        q = url + "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(q, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)

    def _catalog(self):
        d = self._get(self.URL + "/layers", {"f": "json"})
        out = []
        for l in d["layers"]:
            if l.get("geometryType") != "esriGeometryPolygon" or "label" in l["name"].lower():
                continue
            e = l.get("extent") or {}
            if "xmin" not in e:
                continue
            def ll(x, y):
                return (math.degrees(math.atan(math.sinh(y / 6378137.0))), math.degrees(x / 6378137.0))
            s, w = ll(e["xmin"], e["ymin"])
            n, ea = ll(e["xmax"], e["ymax"])
            fields = [f["name"] for f in l.get("fields", [])]
            out.append({"id": l["id"], "quad": (l.get("parentLayer") or {}).get("name", l["name"]),
                        "bbox": [s, w, n, ea], "fields": fields})
        return out

    def units_at(self, lat, lon):
        k = f"ugs24k:{lat:.5f},{lon:.5f}"
        if k not in self.cache.cache:
            res = []
            for l in self.layers:
                s, w, n, e = l["bbox"]
                if not (s <= lat <= n and w <= lon <= e):
                    continue
                try:
                    d = self._get(f"{self.URL}/{l['id']}/query", {
                        "geometry": f"{lon},{lat}", "geometryType": "esriGeometryPoint", "inSR": 4326,
                        "spatialRel": "esriSpatialRelIntersects", "outFields": "*",
                        "returnGeometry": "false", "f": "json"})
                except Exception as ex:  # noqa: BLE001
                    print(f"  ugs24k query failed layer {l['id']}: {ex}", file=sys.stderr)
                    continue
                for f in d.get("features", []):
                    a = f["attributes"]
                    pick = lambda keys: next((str(a[x]) for x in keys if a.get(x) not in (None, "")), "")  # noqa: E731
                    name, sym, age = pick(self.NAME_FIELDS), pick(self.SYM_FIELDS), pick(self.AGE_FIELDS)
                    res.append({"source_id": f"UGS24k:{l['quad']}", "scale": "large",
                                "name": name or sym, "strat_name": sym, "b_age": None, "t_age": None,
                                "age": age, "lith": ""})
            self.cache.cache[k] = res
            self.cache.dirty += 1
        return self.cache.cache[k]


def _strat_age(self, k):
    """Age span (old_Ma, young_Ma) of a stratigraphic name from the Macrostrat lexicon."""
    ck = f"strat:{k}"
    if ck not in self.cache:
        span = None
        try:
            url = f"{API}/defs/strat_names?" + urllib.parse.urlencode({"strat_name_like": k})
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.load(r)["success"]["data"]
            # keep entries whose name matches the key (not e.g. 'Point Lookout Granite' for 'point lookout')
            ages = [(float(x["b_age"]), float(x["t_age"])) for x in data
                    if x.get("b_age") is not None and key(x.get("strat_name_long", "")) == k]
            if ages:
                span = (max(a[0] for a in ages), min(a[1] for a in ages))
        except Exception as e:  # noqa: BLE001
            print(f"  lexicon lookup failed {k}: {e}", file=sys.stderr)
        self.cache[ck] = span
        self.dirty += 1
    return self.cache[ck]


Macrostrat.strat_age = _strat_age


class Combined:
    """Query several map providers; detailed maps first."""

    def __init__(self, names):
        self.ms = Macrostrat()
        self.providers = []
        for n in names:
            if n == "ugs24k":
                self.providers.append(UGS24k(self.ms))
            elif n == "macrostrat":
                self.providers.append(self.ms)
            else:
                raise SystemExit(f"unknown source {n}")

    def units_at(self, lat, lon):
        out = []
        for p in self.providers:
            out.extend(p.units_at(lat, lon))
        return out

    def strat_age(self, k):
        return self.ms.strat_age(k)

    def save(self):
        self.ms.save()


def unit_keys(u):
    keys = {key(u["name"])}
    for part in re.split(r"[;,]", u.get("strat_name") or ""):
        if part.strip():
            keys.add(key(part))
    keys.discard("")
    return keys


def offset(lat, lon, dist_m, bearing_deg):
    r = 6371000.0
    b = math.radians(bearing_deg)
    dlat = dist_m * math.cos(b) / r
    dlon = dist_m * math.sin(b) / (r * math.cos(math.radians(lat)))
    return lat + math.degrees(dlat), lon + math.degrees(dlon)


COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


def check_point(ms, lat, lon, text, radii):
    mentioned = find_units(text)
    ages = find_ages(text)
    here = ms.units_at(lat, lon)
    ring_units = {d: [(b, ms.units_at(*offset(lat, lon, d, b))) for b in range(0, 360, 45)] for d in radii}
    # Lexicon pass: names of map units near the point that appear in the text even
    # without a "Formation"/"Shale" suffix (e.g. "outcrops of the Colton").
    norm = " " + re.sub(r"[^a-z]+", " ", (text or "").lower()) + " "
    for units in [here] + [u for lst in ring_units.values() for _, u in lst]:
        for u in units:
            for k in unit_keys(u):
                if len(k) >= 5 and f" {k} " in norm and k not in mentioned and k not in GENERIC_KEYS:
                    mentioned.append(k)
    out = {"units_mentioned": "; ".join(mentioned),
           "map_unit_here": "; ".join(sorted({f"{u['source_id']}:{u['name']} [{u['age']}]" for u in here})),
           "match": "", "match_detail": "", "match_dist_m": "", "match_bearing": ""}
    if not here:
        out["match"] = "no_map_data"
        return out
    if not mentioned and not ages:
        out["match"] = "no_geology_in_text"
        return out

    def name_hit(units):
        for m in mentioned:
            for u in units:
                if m in unit_keys(u) or any(m and (m in k or k in m) for k in unit_keys(u) if len(k) > 3):
                    return "name", f"{m} = {u['name']}"
        for m in mentioned:
            g = group_of(m)
            for u in units:
                ks = unit_keys(u)
                if g and (g in ks or any(group_of(k) == g for k in ks)):
                    return "group", f"{m} (in {g}) ~ {u['name']}"
        return None, None

    # exact / group at the point, then on rings
    for dist in [0] + radii:
        pts = [(None, here)] if dist == 0 else ring_units[dist]
        for bearing, units in pts:
            kind, detail = name_hit(units)
            if kind:
                out["match"] = ("exact" if dist == 0 else "nearby") if kind == "name" else "group"
                out["match_detail"] = detail
                out["match_dist_m"] = dist
                out["match_bearing"] = "" if bearing is None else COMPASS[bearing // 45]
                return out
    # age match: ages named in the text, plus lexicon ages of named units the map
    # does not show (e.g. local members), at the point then on the rings
    spans = [(a, AGES[a]) for a in ages]
    if hasattr(ms, "strat_age"):
        for m in mentioned:
            span = ms.strat_age(m)
            if span:
                spans.append((f"{m} (lexicon {span[0]:g}-{span[1]:g} Ma)", span))
    for dist in [0] + radii:
        pts = [(None, here)] if dist == 0 else ring_units[dist]
        for bearing, units in pts:
            for label, (old, young) in spans:
                for u in units:
                    if u.get("b_age") is None:
                        continue
                    overlap = min(old, float(u["b_age"])) - max(young, float(u["t_age"]))
                    if overlap > max(0.5, 0.1 * (old - young)):  # more than touching at a boundary
                        out["match"] = "age"
                        out["match_detail"] = f"{label} ~ {u['name']} [{u['age']}]"
                        out["match_dist_m"] = dist
                        out["match_bearing"] = "" if bearing is None else COMPASS[bearing // 45]
                        return out
    out["match"] = "mismatch"
    return out


def read_rows(path, sheet):
    if path.lower().endswith(".xlsx"):
        from openpyxl import load_workbook
        ws = load_workbook(path, read_only=True, data_only=True)[sheet]
        rows = list(ws.iter_rows(values_only=True))
        hdr = [str(h) if h is not None else "" for h in rows[0]]
        return [dict(zip(hdr, r)) for r in rows[1:]]
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--radii", default="300,800", help="ring distances in meters (default 300,800)")
    ap.add_argument("--sheet", default="Points")
    ap.add_argument("--sources", default="macrostrat",
                    help="comma list: macrostrat (state/USGS compilations), ugs24k (Utah 1:24k quads)")
    a = ap.parse_args()
    radii = [int(x) for x in a.radii.split(",") if x]
    rows = read_rows(a.input, a.sheet)
    ms = Combined(a.sources.split(","))
    out_rows = []
    for i, r in enumerate(rows):
        lat, lon = r.get("lat"), r.get("lon")
        text = " ".join(str(r.get(c) or "") for c in ("description", "geologic_units"))
        res = dict(r)
        if lat in (None, "") or lon in (None, ""):
            res.update(match="no_coordinates")
        else:
            res.update(check_point(ms, float(lat), float(lon), text, radii))
        out_rows.append(res)
        print(f"{i+1}/{len(rows)} {res.get('match')}", file=sys.stderr)
    ms.save()
    fields = list(rows[0].keys()) if rows else []
    for c in ("units_mentioned", "map_unit_here", "match", "match_detail", "match_dist_m", "match_bearing"):
        if c not in fields:
            fields.append(c)
    with open(a.output, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(out_rows)
    from collections import Counter
    print("summary:", dict(Counter(r.get("match") for r in out_rows)))


if __name__ == "__main__":
    main()
