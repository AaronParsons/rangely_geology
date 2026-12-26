#!/usr/bin/env python3
"""Download every feature of an ArcGIS REST layer as GeoJSON (WGS84), paging as needed.

Usage: fetch_arcgis_layer.py <layer_url> <out.geojson> [where-clause]
Example:
  fetch_arcgis_layer.py https://dtdapps.codot.gov/server/rest/services/Webapps/open_data_sde/MapServer/19 co_milepoints.geojson
"""
import json
import sys
import time
import urllib.parse
import urllib.request


def get(url, params, tries=4):
    q = url + "?" + urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            with urllib.request.urlopen(q, timeout=120) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            if i == tries - 1:
                raise
            print(f"  retry {i+1}: {e}", file=sys.stderr)
            time.sleep(3 * (i + 1))


def main():
    layer, out = sys.argv[1], sys.argv[2]
    where = sys.argv[3] if len(sys.argv) > 3 else "1=1"
    meta = get(layer, {"f": "json"})
    page = min(meta.get("maxRecordCount") or 1000, 2000)
    oid = next((f["name"] for f in meta["fields"] if f["type"] == "esriFieldTypeOID"), "OBJECTID")
    feats, offset = [], 0
    while True:
        d = get(layer + "/query", {
            "where": where, "outFields": "*", "outSR": 4326, "f": "geojson",
            "orderByFields": oid, "resultOffset": offset, "resultRecordCount": page,
        })
        batch = d.get("features", [])
        feats.extend(batch)
        print(f"{meta['name']}: {len(feats)}", file=sys.stderr)
        if len(batch) < page and not d.get("exceededTransferLimit"):
            break
        if not batch:
            break
        offset += len(batch)
    with open(out, "w") as f:
        json.dump({"type": "FeatureCollection", "name": meta["name"],
                   "source": layer, "features": feats}, f)
    print(f"wrote {len(feats)} features -> {out}")


if __name__ == "__main__":
    main()
