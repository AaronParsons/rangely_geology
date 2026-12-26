#!/usr/bin/env python3
"""Add machine-derived facts to each site in content/sites/*.yaml.

For every site this looks up:
  - nearest state highway and milepost (CDOT/UDOT data in gis/)
  - land manager (BLM Surface Management Agency service)
  - BLM special designation (Area of Critical Environmental Concern), if any
  - mapped geologic unit(s) at the point (Macrostrat state map compilations;
    add --sources ugs24k for Utah 1:24k quads)

Results go to content/generated/site_facts.json (never edits the YAML, which
is human-written). Re-run whenever a site's coordinates change.

Usage: python3 scripts/enrich_sites.py [--only SITE_ID ...]
"""
import argparse
import datetime
import glob
import json
import os
import sys
import urllib.parse
import urllib.request

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from check_geology import COMPASS, Combined, offset  # noqa: E402
from mp_geocode import MilepostLocator, _dist_m, co_label  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "content", "generated", "site_facts.json")
BLM = "https://gis.blm.gov/arcgis/rest/services/lands"
UA = "geology-tour-site-dev/0.1"

AGENCY = {
    "BLM": "Bureau of Land Management", "NPS": "National Park Service", "FS": "US Forest Service",
    "FWS": "US Fish and Wildlife Service", "BOR": "Bureau of Reclamation", "PVT": "Private or unknown",
    "ST": "State of Colorado / Utah", "LG": "Local government", "BIA": "Bureau of Indian Affairs",
}


def arcgis_point_query(layer_url, lat, lon, fields="*"):
    q = layer_url + "/query?" + urllib.parse.urlencode({
        "geometry": f"{lon},{lat}", "geometryType": "esriGeometryPoint", "inSR": 4326,
        "spatialRel": "esriSpatialRelIntersects", "outFields": fields, "returnGeometry": "false", "f": "json"})
    req = urllib.request.Request(q, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return [f["attributes"] for f in json.load(r).get("features", [])]


def land_status(lat, lon):
    rows = arcgis_point_query(f"{BLM}/BLM_Natl_SMA_LimitedScale/MapServer/1", lat, lon,
                              "ADMIN_AGENCY_CODE,ADMIN_UNIT_NAME,ADMIN_UNIT_TYPE,ADMIN_ST")
    if not rows:
        return {"agency_code": "", "agency": "unknown"}
    a = rows[0]
    code = a.get("ADMIN_AGENCY_CODE") or ""
    return {"agency_code": code, "agency": AGENCY.get(code, code),
            "unit": None if a.get("ADMIN_UNIT_TYPE") in (None, "Null") else a.get("ADMIN_UNIT_TYPE")}


def acec(lat, lon):
    rows = arcgis_point_query(f"{BLM}/BLM_Natl_ACEC/MapServer/0", lat, lon, "ACEC_NAME,LUP_NAME")
    return [r["ACEC_NAME"] for r in rows if r.get("ACEC_NAME")]


def nearest_highway(loc, lat, lon, max_m=5000):
    best = None
    for state in ("CO", "UT"):
        for rid, (ms, xy) in loc.tables[state].items():
            # cheap prefilter: skip routes with no point within ~0.3 deg
            if not any(abs(p[0] - lat) < 0.3 and abs(p[1] - lon) < 0.3 for p in xy[::20] + xy[-1:]):
                continue
            for m, (la, lo) in zip(ms, xy):
                d = _dist_m(lat, lon, la, lo)
                if best is None or d < best[0]:
                    best = (d, state, rid, m)
    if not best or best[0] > max_m:
        return None
    d, state, rid, m = best
    label = co_label(rid) if state == "CO" else loc.meta.get(rid, rid)
    return {"state": state, "route_id": rid, "highway": label, "milepost": round(m, 1), "distance_m": round(d)}


def geology(maps, lat, lon):
    units = maps.units_at(lat, lon)
    seen, out = set(), []
    for u in units:
        k = (u["name"], u["age"])
        if k in seen:
            continue
        seen.add(k)
        out.append({"source": str(u["source_id"]), "name": u["name"], "age": u["age"], "lith": u.get("lith") or ""})
    return out


OVERLAY_ZOOM = 10   # zoom whose map units the site-page cross-reference uses


def overlay_query(cache, lat, lon, z=OVERLAY_ZOOM):
    """The unit the website's geologic overlay (Macrostrat carto tiles) shows at a point and zoom."""
    k = f"mapquery:z{z}:{lat:.5f},{lon:.5f}"
    if k not in cache.cache:
        url = "https://macrostrat.org/api/v2/mobile/map_query?" + urllib.parse.urlencode(
            {"lat": f"{lat:.5f}", "lng": f"{lon:.5f}", "z": z})
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                b = json.load(r)["success"]["data"].get("burwell") or []
        except Exception as e:  # noqa: BLE001
            print(f"  map_query failed: {e}", file=sys.stderr)
            return None
        u = b[0] if b else None
        cache.cache[k] = None if not u else {
            "map_id": u.get("map_id"), "source_id": u.get("source_id"), "name": u.get("name") or "",
            "strat_name": u.get("strat_name") or "", "color": u.get("color") or "",
            "age": " – ".join(x for x in dict.fromkeys([u.get("b_int_name"), u.get("t_int_name")]) if x),
            "lith": u.get("lith") or "", "descrip": (u.get("descrip") or "")[:400]}
        cache.dirty += 1
    return cache.cache[k]


def overlay_units(cache, lat, lon, radii=(500, 1500)):
    """Units shown on the overlay at the site and around it, nearest first, with distance/direction."""
    pts = [(0, None, lat, lon)] + [(d, b, *offset(lat, lon, d, b)) for d in radii for b in range(0, 360, 45)]
    out = {}
    for d, b, la, lo in pts:
        u = overlay_query(cache, la, lo)
        if not u or not u["name"]:
            continue
        if u["map_id"] not in out:
            out[u["map_id"]] = dict(u, distance_m=d, direction="" if b is None else COMPASS[b // 45])
    return sorted(out.values(), key=lambda u: u["distance_m"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--sources", default="macrostrat")
    a = ap.parse_args()
    facts = {}
    if os.path.exists(OUT):
        with open(OUT) as f:
            facts = json.load(f)
    loc = MilepostLocator()
    maps = Combined(a.sources.split(","))
    for path in sorted(glob.glob(os.path.join(ROOT, "content", "sites", "*.yaml"))):
        with open(path) as f:
            s = yaml.safe_load(f)
        if a.only and s["id"] not in a.only:
            continue
        lat, lon = s["location"]["lat"], s["location"]["lon"]
        f = {"computed": datetime.date.today().isoformat(), "lat": lat, "lon": lon}
        f["highway"] = nearest_highway(loc, lat, lon)
        try:
            f["land"] = land_status(lat, lon)
            f["blm_acec"] = acec(lat, lon)
        except Exception as e:  # noqa: BLE001
            f["land"], f["blm_acec"] = {"agency": f"lookup failed: {e}"}, []
        f["geology"] = geology(maps, lat, lon)
        f["overlay_units"] = overlay_units(maps.ms, lat, lon)
        facts[s["id"]] = f
        h = f["highway"]
        hw = f"{h['highway']} mp {h['milepost']} ({h['distance_m']} m)" if h else "no highway within 5 km"
        print(f"{s['id']:22s} {hw:32s} {f['land'].get('agency', '')[:28]:28s} "
              f"ACEC={f['blm_acec']}  overlay={[(u['name'][:30], u['color']) for u in f['overlay_units']][:3]}")
    maps.save()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as fh:
        json.dump(facts, fh, indent=1, sort_keys=True)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
