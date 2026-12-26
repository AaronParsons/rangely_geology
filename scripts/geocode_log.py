#!/usr/bin/env python3
"""Geocode a cumulative-mileage road log that follows one state highway.

Anchors tie log mileage to highway mileposts; between anchors the log is
stretched to fit (corrects odometer error), outside them it is extrapolated.

Anchor forms (repeat --anchor):
    LOG_MI=mp:MILEPOST                  e.g. 3.2=mp:177.9
    LOG_MI=jct:ROUTE                    junction with another state route
    LOG_MI=jct:ROUTE@LAT,LON            ... nearest to a point (routes that meet twice,
                                        or shared alignments like US 6/US 89)
    LOG_MI=at:LAT,LON                   a known location on the route

Usage:
    python3 geocode_log.py entries.csv out.csv --state UT --route 6 \
        --anchor 13.5=jct:89@39.995,-111.475 --anchor 41.7=jct:96 --anchor 56.0=jct:191 \
        [--on-route-from 3.2] [--on-route-to 66.0]

Input needs columns log_mi (+ anything else, passed through).
Adds: dot_route_id, milepost, lat, lon, method, anchor_dist_mi.
"""
import argparse
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mp_geocode import MilepostLocator, log_to_milepost  # noqa: E402


def resolve_anchor(loc, state, route, spec):
    log_s, rhs = spec.split("=", 1)
    kind, val = rhs.split(":", 1)
    if kind == "mp":
        mp, note = float(val), f"milepost {val}"
    elif kind == "jct":
        other, near = (val.split("@") + [None])[:2]
        near_pt = tuple(map(float, near.split(","))) if near else None
        r = loc.junction(state, route, other, near=near_pt, max_km=3 if near_pt else 50)
        if not r:
            raise SystemExit(f"junction with {other} not found")
        mp, note = r[0], f"junction {other} (gap {r[1]:.0f} m)"
    elif kind == "at":
        la, lo = map(float, val.split(","))
        r = loc.nearest(state, route, la, lo)
        mp, note = r[0], f"point {val} ({r[1]:.0f} m off route)"
    else:
        raise SystemExit(f"bad anchor {spec}")
    return float(log_s), mp, note


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--state", required=True)
    ap.add_argument("--route", required=True)
    ap.add_argument("--anchor", action="append", required=True)
    ap.add_argument("--on-route-from", type=float, default=None, help="log mileage where the trip joins the route")
    ap.add_argument("--on-route-to", type=float, default=None, help="log mileage where the trip leaves the route")
    a = ap.parse_args()

    loc = MilepostLocator()
    anchors = [resolve_anchor(loc, a.state, a.route, s) for s in a.anchor]
    print("anchors:")
    for l, m, n in sorted(anchors):
        print(f"  log {l:6.1f} -> mp {m:7.2f}   {n}")
    pairs = sorted((l, m) for l, m, _ in anchors)
    for (l0, m0), (l1, m1) in zip(pairs, pairs[1:]):
        print(f"  segment {l0}-{l1}: log {l1-l0:.1f} mi vs highway {abs(m1-m0):.1f} mi "
              f"(scale {abs(m1-m0)/(l1-l0):.3f})")

    with open(a.input, newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        mi = float(r["log_mi"])
        mp, near = log_to_milepost(mi, pairs)
        r["anchor_dist_mi"] = round(near, 1)
        off = (a.on_route_from is not None and mi < a.on_route_from) or \
              (a.on_route_to is not None and mi > a.on_route_to)
        hit = None if off else loc.locate(a.state, a.route, mp)
        if hit:
            r.update(dot_route_id=hit[2], milepost=round(mp, 2), lat=round(hit[0], 6), lon=round(hit[1], 6),
                     method="log mileage -> milepost (anchored, interpolated)")
        else:
            r.update(dot_route_id="", milepost=round(mp, 2) if not off else "", lat="", lon="",
                     method="off route (not geocoded)" if off else "milepost outside route data")
    fields = list(rows[0].keys())
    with open(a.output, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"{sum(1 for r in rows if r['lat'] != '')}/{len(rows)} geocoded -> {a.output}")


if __name__ == "__main__":
    main()
