# Rangely Geology Trails: website

A static site built with [Astro](https://astro.build) and [MapLibre GL JS](https://maplibre.org), using the
[OpenFreeMap](https://openfreemap.org) basemap (no API key) and an optional
[Macrostrat](https://macrostrat.org) geologic-map overlay.

## Data flow

```
content/sites/*.yaml, content/tours/*.yaml          (human-written)
        │  scripts/enrich_sites.py                   (highway milepost, BLM land status/ACEC, mapped geology)
        ▼
content/generated/site_facts.json
        │  scripts/build_site_data.py                (validate + publishing rules → GeoJSON)
        ▼
site/src/data/{sites,tours}.geojson  →  astro build  →  site/dist/
```

## Commands (from `site/`)

| | |
|---|---|
| `npm install` | install dependencies (Node ≥ 22) |
| `npm run data` | validate content and regenerate GeoJSON (drafts included) |
| `python3 ../scripts/build_site_data.py --production` | export **published** content only |
| `npm run dev` | local dev server at http://localhost:4321 |
| `npm run build` | static build into `dist/` |
| `npm run preview` | serve `dist/` |

For a sub-path deploy (e.g. GitHub Pages): `BASE_PATH=/rangely_geology/ SITE_URL=https://<user>.github.io npm run build`.

## Pages

- `/` map of all stops with theme filters, tours and a list view
- `/sites/<id>/` stop page: description, directions, land rules, mapped geology, draft checklist
- `/tours/`, `/tours/<id>/` tour page with ordered stops, map and print button; `/tours/<id>.gpx` GPS download
- `/plan/` plan your visit: safety, collecting rules, Chamber content placeholder

## Notes

- **Astro 5 is pinned** because this machine has Node 22.22. Astro 7 needs Node ≥ 22.23.4. `npm audit`
  reports build-time advisories in Astro 5's dependencies that are fixed only in Astro 7, so upgrade Node and Astro before launch.
- MapLibre 6 ships its worker as a separate ES module; `Map.astro` bundles it with Vite (`?worker&url`).
- Map labels must use fonts the basemap serves (`Noto Sans Regular` on OpenFreeMap).
