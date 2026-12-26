#!/usr/bin/env python3
"""Convert a state-highway milepost to latitude/longitude (CO via CDOT, UT via UDOT).

Interpolates linearly between the official 1/10-mile milepoint layers that were
downloaded into ../gis/.  Also builds flat CSV lookup tables in ../milepost_lookup/.

Library use:
    from mp_geocode import MilepostLocator
    loc = MilepostLocator()
    loc.locate("CO", "145", 77.1)      -> (lat, lon, route_id) or None
    loc.locate("UT", "191", 125.3)

Command line:
    python3 mp_geocode.py CO 550 79.5
    python3 mp_geocode.py UT 6 220
    python3 mp_geocode.py --build-csv     # (re)write milepost_lookup/*.csv

Route naming:
    Colorado: CDOT route ids are 3 digits + section letter, e.g. 550A (US 550),
              145A (SH 145), 070A (I-70).  "A" is the mainline; give "070A" or
              just "70" (mainline assumed).
    Utah:     UDOT ids are 4 digits + P (positive direction) + M, e.g. 0191PM.
              Give "191" (positive-direction mainline assumed) or the full id.

Cumulative road-log mileage (0.0 at the start of the trip) is NOT a highway
milepost; convert it first with an anchor:  mp = anchor_mp + dir * (log_mi - anchor_log_mi)
(see offset_to_milepost below).
"""
import bisect
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GIS = os.path.join(ROOT, "gis")
OUT = os.path.join(ROOT, "milepost_lookup")


def co_route_id(r):
    r = str(r).upper().replace("US", "").replace("SH", "").replace("I-", "").replace("CO", "").strip(" -")
    if r[-1:].isalpha():
        num, sec = r[:-1], r[-1]
    else:
        num, sec = r, "A"
    return f"{int(num):03d}{sec}"


def ut_route_id(r):
    r = str(r).upper().replace("US", "").replace("SR", "").replace("I-", "").strip(" -")
    if r.endswith("PM") or r.endswith("NM"):
        return r
    return f"{int(r):04d}PM"


def co_label(route_id):
    n = int(route_id[:3])
    if n in (25, 70, 76, 225, 270):
        p = "I-"
    elif n in (6, 24, 34, 36, 40, 50, 85, 87, 138, 160, 285, 287, 350, 385, 491, 550):
        p = "US "
    else:
        p = "SH "
    sec = route_id[3:]
    return f"{p}{n}" + ("" if sec == "A" else f" (section {sec})")


class MilepostLocator:
    def __init__(self):
        self.tables = {"CO": {}, "UT": {}}
        self._load(os.path.join(GIS, "colorado_cdot", "cdot_milepoints_tenths.geojson"),
                   "CO", "ROUTE", "REFPT")
        self._load(os.path.join(GIS, "utah_udot", "udot_milepoints_tenths.geojson"),
                   "UT", "ROUTE_ID", "Measure")
        for st in self.tables.values():
            for rid, pts in st.items():
                pts.sort()
                st[rid] = ([p[0] for p in pts], [p[1:] for p in pts])

    def _load(self, path, state, rkey, mkey):
        with open(path) as f:
            d = json.load(f)
        t = self.tables[state]
        self.meta = getattr(self, "meta", {})
        for feat in d["features"]:
            p, g = feat["properties"], feat["geometry"]
            if not g or len(g.get("coordinates") or []) < 2 or p.get(mkey) is None:
                continue
            lon, lat = g["coordinates"][:2]
            t.setdefault(p[rkey], []).append((float(p[mkey]), lat, lon))
            if state == "UT":
                self.meta[p[rkey]] = p.get("ROUTE_ALIAS_COMMON") or p[rkey]

    def route_id(self, state, route):
        return co_route_id(route) if state.upper() == "CO" else ut_route_id(route)

    def locate(self, state, route, mp, max_gap=0.6):
        """Return (lat, lon, route_id) for a milepost, or None if off the route."""
        state = state.upper()
        rid = self.route_id(state, route)
        # Colorado: a bare number (e.g. "550") may be split into sections 550A, 550B...
        # around concurrencies; try every section of that number.
        if state == "CO" and not str(route).strip()[-1:].isalpha():
            for cand in sorted(k for k in self.tables[state] if k[:3] == rid[:3]):
                r = self._interp(state, cand, mp, max_gap)
                if r:
                    return r
            return None
        return self._interp(state, rid, mp, max_gap)

    def _interp(self, state, rid, mp, max_gap):
        if rid not in self.tables[state]:
            return None
        ms, xy = self.tables[state][rid]
        mp = float(mp)
        i = bisect.bisect_left(ms, mp)
        if i < len(ms) and abs(ms[i] - mp) < 1e-6:
            return (*xy[i], rid)
        if i == 0 or i == len(ms):
            return None
        m0, m1 = ms[i - 1], ms[i]
        if m1 - m0 > max_gap:  # gap in the route (e.g. concurrency / missing section)
            return None
        f = (mp - m0) / (m1 - m0)
        (la0, lo0), (la1, lo1) = xy[i - 1], xy[i]
        return (la0 + f * (la1 - la0), lo0 + f * (lo1 - lo0), rid)

    def build_csv(self):
        os.makedirs(OUT, exist_ok=True)
        for state, fname in (("CO", "colorado_cdot_milepoints_tenths.csv"),
                             ("UT", "utah_udot_milepoints_tenths.csv")):
            with open(os.path.join(OUT, fname), "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["state", "route_id", "highway", "milepost", "lat", "lon"])
                for rid in sorted(self.tables[state]):
                    ms, xy = self.tables[state][rid]
                    lab = co_label(rid) if state == "CO" else self.meta.get(rid, rid)
                    for m, (la, lo) in zip(ms, xy):
                        w.writerow([state, rid, lab, round(m, 1), round(la, 6), round(lo, 6)])
            print("wrote", fname)
        # Utah physical milepost signs (what a driver actually sees)
        with open(os.path.join(GIS, "utah_udot", "udot_milepost_signs_physical.geojson")) as f:
            d = json.load(f)
        with open(os.path.join(OUT, "utah_udot_milepost_signs_physical.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["state", "route_id", "sign_number", "lrs_measure", "lat", "lon"])
            rows = sorted((p["ROUTE_ID"], p["MEASURE"], p["LEGEND_NUM"], g["coordinates"])
                          for x in d["features"] for p, g in [(x["properties"], x["geometry"])] if g and len(g.get("coordinates") or []) >= 2)
            for rid, m, n, (lo, la) in rows:
                w.writerow(["UT", rid, n, round(m, 3), round(la, 6), round(lo, 6)])
        print("wrote utah_udot_milepost_signs_physical.csv")


def offset_to_milepost(log_mi, anchor_log_mi, anchor_mp, direction=+1):
    """Convert cumulative road-log mileage to a highway milepost.

    direction = +1 if mileposts increase in the direction of travel, -1 otherwise.
    """
    return anchor_mp + direction * (log_mi - anchor_log_mi)


if __name__ == "__main__":
    loc = MilepostLocator()
    if sys.argv[1:] == ["--build-csv"]:
        loc.build_csv()
    else:
        st, rt, mp = sys.argv[1:4]
        r = loc.locate(st, rt, mp)
        print(r if r else "not found (check route id / milepost range)")
