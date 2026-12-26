#!/usr/bin/env python3
"""Validate content/ (sites, tours) and export GeoJSON for the website.

Reads   content/sites/*.yaml, content/tours/*.yaml, content/generated/site_facts.json
Writes  site/src/data/sites.geojson, site/src/data/tours.geojson

Publishing rules enforced here (see PLAN.md §4):
  - sensitivity: do-not-publish  -> never exported
  - sensitivity: generalize      -> exact coordinates replaced by the nearest whole
                                    highway milepost, flagged "approximate location"
  - status: published            -> requires last_verified and an empty verify list
  - --production                 -> exports only status: published

Usage:
    python3 scripts/build_site_data.py            # dev build: drafts included, warnings shown
    python3 scripts/build_site_data.py --production
    python3 scripts/build_site_data.py --check    # validate only
Exit status 1 if there are errors.
"""
import argparse
import glob
import json
import os
import re
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from mp_geocode import MilepostLocator  # noqa: E402
from check_geology import group_of, key  # noqa: E402

PHRASE_RE = re.compile(
    r"\b((?:[A-Z][a-z]+[- ]){0,3}[A-Z][a-z]+\s+"
    r"(?:Formation|Fm\.?|Group|Member|Sandstone|Shale|Limestone|Conglomerate|Tuff|Tongue))\b")


def unit_keyset(u):
    ks = {key(u["name"])} | {key(x) for x in re.split(r"[;,]", u.get("strat_name") or "") if x.strip()}
    # "Douglas Creek Member of the Green River Formation" -> also "green river"
    m = re.search(r"\bof (?:the )?(.+)$", u["name"], re.I)
    if m:
        ks.add(key(m.group(1)))
    return {k for k in ks if k}


def geology_xref(texts, overlay):
    """Match formation names in the text to units shown on the geologic overlay (nearest first).

    Returns [{phrase, color, unit, age, distance_m, direction}] for the first match of each phrase.
    """
    out, seen = [], set()
    for text in texts:
        for m in PHRASE_RE.finditer(text or ""):
            phrase = re.sub(r"^(?:(?:The|This|These|Its|Upper|Lower|Middle|Pale|Gray|Red|Soft|Hard)\s+)+", "", m.group(1))
            k = key(phrase)
            if not k or phrase in seen:
                continue
            # strongest evidence first: exact unit name, then parent/partial name, then same group
            tests = (
                lambda ks: k in ks,
                lambda ks: any(len(x) > 4 and (k in x.split(" and ") or k in x or x in k) for x in ks),
                lambda ks: bool(group_of(k)) and group_of(k) in ({group_of(x) for x in ks} | ks),
            )
            hit = next((u for t in tests for u in overlay if t(unit_keyset(u))), None)  # overlay is nearest-first
            if hit:
                out.append({"phrase": phrase, "color": hit["color"], "unit": hit["name"], "age": hit["age"],
                            "distance_m": hit["distance_m"], "direction": hit["direction"]})
                seen.add(phrase)
    return out

ROOT = os.path.dirname(HERE)
CONTENT = os.path.join(ROOT, "content")
OUT = os.path.join(ROOT, "site", "src", "data")

STATUS = {"draft", "reviewed", "published"}
SENSITIVITY = {"public", "generalize", "do-not-publish"}
THEMES = {"stratigraphy", "fossils", "structure", "landforms", "energy", "cultural", "scenic",
          "recreation", "history", "volcanic", "minerals"}
COORD_METHODS = {"osm-place-name", "milepost", "field-gps", "map-digitized"}
ROADS = {"paved", "gravel", "4wd", "hike", "unknown"}
# Study area: western Colorado and eastern Utah
BBOX = (37.0, -112.0, 41.1, -106.0)


class Report:
    def __init__(self):
        self.errors, self.warnings = [], []

    def err(self, where, msg):
        self.errors.append(f"ERROR   {where}: {msg}")

    def warn(self, where, msg):
        self.warnings.append(f"warning {where}: {msg}")


def load(pattern):
    items = {}
    for p in sorted(glob.glob(os.path.join(CONTENT, pattern))):
        with open(p) as f:
            d = yaml.safe_load(f)
        d["_file"] = os.path.relpath(p, ROOT)
        items[d.get("id")] = d
    return items


def validate_site(s, facts, rep):
    w = s["_file"]
    stem = os.path.splitext(os.path.basename(w))[0]
    if s.get("id") != stem:
        rep.err(w, f"id '{s.get('id')}' must match file name '{stem}'")
    for k in ("name", "summary", "description", "sources"):
        if not s.get(k):
            rep.err(w, f"missing {k}")
    if s.get("status") not in STATUS:
        rep.err(w, f"status must be one of {sorted(STATUS)}")
    if s.get("sensitivity") not in SENSITIVITY:
        rep.err(w, f"sensitivity must be one of {sorted(SENSITIVITY)}")
    words = len(re.findall(r"\w+", s.get("summary") or ""))
    if words > 45:
        rep.warn(w, f"summary is {words} words (aim for <= 40)")
    bad = set(s.get("themes") or []) - THEMES
    if bad:
        rep.err(w, f"unknown themes {sorted(bad)} (allowed: {sorted(THEMES)})")
    loc = s.get("location") or {}
    lat, lon = loc.get("lat"), loc.get("lon")
    if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
        rep.err(w, "location.lat/lon required")
    elif not (BBOX[0] <= lat <= BBOX[2] and BBOX[1] <= lon <= BBOX[3]):
        rep.err(w, f"location {lat},{lon} is outside the study area")
    if loc.get("coord_method") not in COORD_METHODS:
        rep.err(w, f"location.coord_method must be one of {sorted(COORD_METHODS)}")
    if (s.get("access") or {}).get("road") not in ROADS:
        rep.err(w, f"access.road must be one of {sorted(ROADS)}")
    if s.get("status") == "published":
        if not s.get("last_verified"):
            rep.err(w, "published sites need last_verified")
        if s.get("verify"):
            rep.err(w, "published sites must have an empty verify list")
        if loc.get("coord_method") == "osm-place-name":
            rep.err(w, "published sites need field-gps, milepost or map-digitized coordinates")
    f = facts.get(s.get("id"))
    if not f:
        rep.warn(w, "no generated facts: run scripts/enrich_sites.py")
    else:
        if (f.get("lat"), f.get("lon")) != (lat, lon):
            rep.warn(w, "generated facts are stale (coordinates changed): rerun enrich_sites.py")
        if (f.get("land") or {}).get("agency_code") == "PVT":
            rep.warn(w, "point falls on private/unknown land: confirm public access or move to a public viewpoint")
        if f.get("blm_acec"):
            rep.warn(w, f"inside BLM ACEC {f['blm_acec']}: add its rules to the site page")
        if not f.get("highway"):
            rep.warn(w, "no state highway within 5 km: describe access route")


def site_feature(s, facts, loc_tool, rep):
    f = facts.get(s["id"], {})
    lat, lon = s["location"]["lat"], s["location"]["lon"]
    approx = False
    hw = f.get("highway")
    if s["sensitivity"] == "generalize":
        approx = True
        if hw:
            r = loc_tool.locate(hw["state"], hw["route_id"], round(hw["milepost"]))
            if r:
                lat, lon = r[0], r[1]
        lat, lon = round(lat, 2), round(lon, 2)  # also coarsen (~1 km)
    props = {
        "id": s["id"], "name": s["name"], "status": s["status"], "summary": " ".join(s["summary"].split()),
        "description": s["description"], "themes": s.get("themes") or [], "formations": s.get("formations") or [],
        "age": s.get("age") or "", "access": s.get("access") or {}, "links": s.get("links") or [],
        "sources": s.get("sources") or [], "verify": s.get("verify") or [],
        "approximate_location": approx, "coord_method": s["location"]["coord_method"],
        "highway": ({k: hw[k] for k in ("state", "highway", "milepost")} if hw else None),
        "land": f.get("land"), "blm_acec": f.get("blm_acec") or [],
        "mapped_geology": [g for g in (f.get("geology") or []) if g["source"] not in ("460",)][:4],
        "overlay_units": [{k: u[k] for k in ("name", "color", "age", "lith", "distance_m", "direction")}
                          for u in (f.get("overlay_units") or [])][:6],
        "geology_xref": geology_xref([s["description"], " ".join(s.get("formations") or [])],
                                     f.get("overlay_units") or []),
    }
    if approx and props["highway"]:
        props["highway"]["milepost"] = round(props["highway"]["milepost"])
    return {"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(lon, 5), round(lat, 5)]},
            "properties": props}


def tour_feature(t, sites, facts, loc_tool, rep):
    w = t["_file"]
    for k in ("id", "name", "summary", "stops", "route"):
        if not t.get(k):
            rep.err(w, f"missing {k}")
    missing = [x for x in t.get("stops", []) if x not in sites]
    if missing:
        rep.err(w, f"unknown stops {missing}")
        return None
    hidden = [x for x in t["stops"] if sites[x]["sensitivity"] == "do-not-publish"]
    if hidden:
        rep.err(w, f"tour includes do-not-publish sites {hidden}")
    lines = []
    for seg in t["route"]:
        st, rt = seg["state"], str(seg["route"])
        mps = [facts[x]["highway"]["milepost"] for x in t["stops"]
               if facts.get(x, {}).get("highway") and facts[x]["highway"]["route_id"].lstrip("0").startswith(rt.lstrip("0"))]
        lo_mp, hi_mp = seg.get("from_mp", min(mps) if mps else None), seg.get("to_mp", max(mps) if mps else None)
        if lo_mp is None:
            rep.err(w, f"cannot determine extent on {st} {rt}: no stops on that route")
            continue
        lo_mp, hi_mp = sorted((lo_mp, hi_mp))
        coords = []
        m = lo_mp
        while m <= hi_mp + 1e-6:
            r = loc_tool.locate(st, rt, round(m, 1))
            if r:
                coords.append([round(r[1], 5), round(r[0], 5)])
            m += 0.1
        if len(coords) < 2:
            rep.err(w, f"no route geometry for {st} {rt} mp {lo_mp}-{hi_mp}")
        else:
            lines.append(coords)
        seg["_extent"] = (lo_mp, hi_mp)
    miles = sum(s["_extent"][1] - s["_extent"][0] for s in t["route"] if "_extent" in s)
    return {"type": "Feature", "geometry": {"type": "MultiLineString", "coordinates": lines},
            "properties": {"id": t["id"], "name": t["name"], "status": t.get("status", "draft"),
                           "summary": " ".join(t["summary"].split()), "duration": t.get("duration", ""),
                           "services": t.get("services", ""), "stops": t["stops"],
                           "highway_miles_one_way": round(miles, 1)}}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--production", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    rep = Report()
    sites, tours = load("sites/*.yaml"), load("tours/*.yaml")
    fp = os.path.join(CONTENT, "generated", "site_facts.json")
    facts = json.load(open(fp)) if os.path.exists(fp) else {}
    for s in sites.values():
        validate_site(s, facts, rep)
    loc_tool = MilepostLocator()

    def visible(s):
        return s["sensitivity"] != "do-not-publish" and (not a.production or s["status"] == "published")

    site_feats = [site_feature(s, facts, loc_tool, rep) for s in sites.values() if visible(s)]
    tour_feats = []
    for t in tours.values():
        if a.production and t.get("status") != "published":
            continue
        tf = tour_feature(t, sites, facts, loc_tool, rep)
        if tf:
            tf["properties"]["stops"] = [x for x in tf["properties"]["stops"] if visible(sites[x])]
            tour_feats.append(tf)

    for line in rep.warnings + rep.errors:
        print(line)
    print(f"{len(sites)} sites ({len(site_feats)} exported), {len(tours)} tours ({len(tour_feats)} exported); "
          f"{len(rep.errors)} errors, {len(rep.warnings)} warnings")
    if rep.errors:
        sys.exit(1)
    if a.check:
        return
    os.makedirs(OUT, exist_ok=True)
    for name, feats in (("sites", site_feats), ("tours", tour_feats)):
        with open(os.path.join(OUT, f"{name}.geojson"), "w") as f:
            json.dump({"type": "FeatureCollection", "features": feats}, f, indent=1)
    print("wrote", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
