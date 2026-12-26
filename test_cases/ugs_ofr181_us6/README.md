# Test case: UGS OFR-181, Spanish Fork → Price (US 6, Utah)

**Source:** Baer, J.L., 1990, *Geologic Road Log, Spanish Fork, Utah to Price, Utah*. Utah Geological and Mineral Survey Open-File Report 181. PDF: `road_logs/utah_ugs/UGS_OFR-181_Spanish_Fork_to_Price_road_log_1990.pdf`.

**Why this log:**
- The whole 66-mile trip stays on one state highway, US 6.
- Each entry gives cumulative miles *and* miles remaining, which checks the extracted mileages.
- The route crosses about 15 formations, from the Oquirrh Group to the Mancos Shale.
- It is free and public.

## Pipeline (run from the repo root)

```bash
pdftotext -layout road_logs/utah_ugs/UGS_OFR-181_Spanish_Fork_to_Price_road_log_1990.pdf \
    test_cases/ugs_ofr181_us6/ofr181_layout.txt

python3 scripts/parse_road_log.py test_cases/ugs_ofr181_us6/ofr181_layout.txt \
    test_cases/ugs_ofr181_us6/entries.csv --start-line 220 --end-line 1740

python3 scripts/geocode_log.py test_cases/ugs_ofr181_us6/entries.csv \
    test_cases/ugs_ofr181_us6/geocoded.csv --state UT --route 6 \
    --anchor 13.5=jct:89@39.995,-111.475 --anchor 41.7=jct:96 --anchor 56.0=jct:191 \
    --on-route-from 3.2

python3 scripts/check_geology.py test_cases/ugs_ofr181_us6/geocoded.csv \
    test_cases/ugs_ofr181_us6/geocheck.csv --sources ugs24k,macrostrat
```

## Results (2026-12-25)

**Extraction:** 88 entries. All 88 satisfy cumulative + remaining = 66.0 mi, so no OCR errors in the mileages.

**Anchoring.** Junctions were found automatically from UDOT route data:

| Log mi | Anchor | US 6 milepost | Gap between routes |
|---|---|---|---|
| 13.5 | US 89 junction, Thistle | 187.55 | 83 m |
| 41.7 | SR 96 junction, Colton | 216.28 | 125 m |
| 56.0 | US 191 junction | 230.01 | 40 m |

The log fits the highway within 2–4% between anchors (scale 1.019 and 0.960), which is consistent with 1990 odometer error. Entries 0.0–3.2 are on city streets in Spanish Fork and were not geocoded.

**Geology check** (Macrostrat state compilations; this route has no UGS 1:24k coverage):

| Result | Entries | Meaning |
|---|---|---|
| exact | 18 | Named unit mapped at the point |
| nearby | 17 | Mapped within 300–800 m (valley-floor alluvium, cliffs across the canyon) |
| age | 6 | No name match; age agrees, e.g. Red Narrows Conglomerate (lexicon age) vs. North Horn Fm |
| mismatch | 1 | Soldier Summit (36.4): text from the next column was mixed in during extraction |
| no_geology_in_text | 45 | Railroad crossings, rest areas, history notes, etc. |

**Conclusion:** 40 of 41 checkable entries agree with the geologic map. The only mismatch is an extraction artifact, not a bad position. On this route, the anchored-mileage positions are good enough for a tour map. Stops still need field verification before publishing.

## Lessons for the pipeline
- Routes that share pavement (US 6 and US 89 between Spanish Fork and Thistle) are missing from one route's DOT data. Junctions there need a `@lat,lon` hint.
- Old OCR splits words ("Format ion") and mixes in neighboring columns and figure captions. Proofread `entries.csv` before relying on descriptions.
- The 1:500k maps miss local units (Red Narrows); lexicon ages help. Detailed 1:24k maps would turn many `nearby`/`age` results into `exact`.

## Files
- `ofr181_layout.txt`: pdftotext output (UGS text; do not publish)
- `entries.csv`: extracted entries
- `geocoded.csv`: entries plus milepost and lat/lon
- `geocheck.csv` / `geocheck.geojson`: geology check results (open the GeoJSON in QGIS or geojson.io)
- `geocheck.log`: run log
