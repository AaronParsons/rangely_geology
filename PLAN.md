# Rangely Geology Trails: Project Goals & Development Plan

A public website for the **Rangely (Colorado) Area Chamber of Commerce**. It shows the area's geologic attractions on an interactive map. Visitors can click a site to learn about it and plan their own self-guided driving tours across public lands.

This document is the working reference for the project. Update it as decisions are made; the **Decision log** at the end records why.

---

## 1. Goals

### Primary goals
1. **Promote tourism in Rangely.** Give visitors reasons to come, stay longer, and spend locally (lodging, food, fuel, guides). Rangely should be the hub for exploring NW Colorado geology.
2. **Make local geology discoverable and understandable.** Present rock formations, fossils, structures, landforms and energy history in plain language. Readers should be curious non-specialists, families and road-trippers.
3. **Enable self-guided tours.** Visitors can follow curated driving routes with stops tied to GPS coordinates and highway mileposts. Routes work on a phone in the car, including where cell service is poor.
4. **Encourage responsible recreation on public lands.** Point people to legal access and current land-management rules (collecting, camping, OHV, cultural resources). Promote Leave No Trace and protect sensitive sites.

### Secondary goals
- Give the Chamber something it can **maintain without developers**, such as editing sites in a spreadsheet or simple CMS.
- Build a **reusable data pipeline** that turns geologic road logs into map points. This is the milepost geocoder already in `scripts/`.
- Support partners and links: BLM White River Field Office, Colorado Geological Survey, Dinosaur National Monument, Rio Blanco County, local museums.
- Measure impact through visits, tour downloads, and referrals to local businesses.

### Non-goals (for now)
- Turn-by-turn navigation. We hand off to Google/Apple Maps.
- User accounts, reviews, or user-submitted sites.
- Off-highway trail mapping or backcountry route-finding.
- Selling anything on the site.

### Success measures (to agree with the Chamber)
- Monthly unique visitors, and the share of visitors from outside the region.
- Tour views and downloads (GPX/PDF/offline saves).
- Click-throughs to the Chamber's lodging and dining pages.
- Chamber staff can add or edit a site in under 15 minutes without help.

---

## 2. Audience & key use cases

| Audience | Need | Example |
|---|---|---|
| Road-trippers on CO 64 / CO 139 / US 40 | Quick roadside stops that fit a drive | "What's worth stopping for between Dinosaur and Rangely?" |
| Families / weekenders | Half-day or full-day loops based in Rangely | "Plan a Saturday: fossils, petroglyphs, picnic, back for dinner" |
| Geology enthusiasts, students, rockhounds | More depth, formation names, references, collecting rules | "Where is the Green River Formation exposed, and can I collect?" |
| Chamber / visitor center staff | Point visitors to a map; print handouts | Printable tour sheet at the front desk |

Primary device: **mobile phone, often offline**. Secondary: desktop for trip planning.

---

## 3. Geographic scope & candidate content

**Hub:** Rangely, Rio Blanco County. Main corridors in the CDOT data already downloaded:

| Route | CDOT id | Extent (CDOT milepoints) |
|---|---|---|
| SH 64 | `064A` | MP 0 at US 40 near Dinosaur → MP 73.7 at Meeker, through Rangely |
| SH 139 | `139A` | MP 0 at I-70 Loma → MP 72.0 at Rangely (over Douglas Pass) |
| US 40 | `040A` | Utah line → east (Dinosaur, Massadona, Elk Springs) |

**Candidate sites and themes.** Verify each with BLM, CGS and the Chamber before publishing.

- **Canyon Pintado National Historic District** (SH 139 south of Rangely). Rock art in sandstone canyons along Douglas Creek. It is a cultural site, so show only the developed and interpreted sites.
- **Douglas Pass / Book Cliffs–Roan Plateau.** Eocene Green River Formation lake beds, oil shale, fossil insects, plants and fish, and a scenic overlook.
- **Rangely Oil Field / Rangely anticline.** One of the Rockies' largest oil fields. The theme is structure and energy history, with a link to a local museum if one is available.
- **Raven Ridge** (SH 64 west of Rangely). Hogback of tilted Cretaceous–Tertiary strata, with fossils. Check BLM special-management status.
- **Kenney Reservoir / White River.** River terraces and recreation.
- **Dinosaur National Monument** (via SH 64 / US 40). The gateway connection: Morrison Formation, the Uinta uplift, and canyon country.
- **Cathedral Bluffs, Piceance Basin edge, Mancos Shale badlands.** Landscape-scale features best explained from overlooks.

**Starter tour ideas**
1. *Douglas Pass Fossil Lake Drive*: Loma → Douglas Pass → Canyon Pintado → Rangely (SH 139).
2. *Gateway to Dinosaur*: Rangely → Raven Ridge → Dinosaur town → Monument entrance (SH 64 / US 40).
3. *White River Valley*: Rangely → Kenney Reservoir → Meeker (SH 64).
4. *Rangely in an hour*: in-town and short loops (oil field overlook, anticline views).

**Content gap:** none of the road logs downloaded so far cover the Rangely corridors. Priority research:
- Guidebooks covering CO 139 / Douglas Pass, the Piceance and Uinta basins, and Dinosaur NM: RMAG, UGA, Grand Junction Geological Society, CGS, USGS.
- BLM White River Field Office brochures, and NPS Dinosaur geology resources.

---

## 4. Content, legal & safety principles

- **Write our own text.** Guidebook road logs are copyrighted. Use them as sources, paraphrase, cite them, and link to where they can be bought. Quote or reproduce figures only with written permission. NMGS, for example, requires permission to reprint.
- **Protect cultural and paleontological resources.** Never publish exact locations of undeveloped rock-art, archaeological or fossil sites. Use only developed, interpreted sites, approved by BLM or NPS. Explain the rules on each site page:
  - Collecting vertebrate fossils and artifacts on federal land is illegal.
  - Invertebrate and plant fossil collecting has limits.
- **Land status on every site.** Record the manager, the rules and a link to the managing agency. Never route visitors across private land, including oil-field leases.
- **Safety.** Remote roads, weather, flash floods, limited cell service, fuel distances, and pull-off safety. Say "Pull completely off the highway."
- **Accuracy.** Every site has a source citation, a "last verified" date, and the method used to get its coordinates.

---

## 5. Data model

Each **site** has:

| Field | Notes |
|---|---|
| `id`, `name`, `slug` | |
| `summary` (≤ 40 words), `description` (Markdown) | Plain-language; optional "For geologists" section |
| `themes` | fossils, structure, stratigraphy, landforms, energy, rock art/cultural, scenic |
| `formations`, `age` | e.g. Green River Fm, Eocene |
| `lat`, `lon`, `coord_method`, `coord_accuracy_m` | method: GPS field visit / milepost interpolation / map digitized |
| `state`, `route`, `milepost`, `side_of_road` | From `scripts/mp_geocode.py` |
| `access` | paved / gravel / 4WD / hike, distance, parking |
| `land_manager`, `rules`, `rules_url` | BLM / NPS / State / Town |
| `sensitivity` | public / generalize-location / do-not-publish |
| `photos` (with credit and license), `sources` (citations), `last_verified` | |

Each **tour** has: `id`, `name`, `description`, `duration`, `distance_mi`, `start`/`end`, an ordered list of `stops` (site ids, plus leg notes such as "continue 4.2 mi to MP 63"), the route line geometry, and services along the way (fuel, food, restrooms).

**Source of truth:** a version-controlled spreadsheet (extending `road_log_geocoding.xlsx`) or CSV/YAML files in this repo. A build script validates and exports them to GeoJSON for the website.

---

## 6. Architecture (recommended)

Keep it **static, cheap and low-maintenance**, so a small town can host it for years.

- **Frontend:** a static site generator (Astro or Eleventy) with **MapLibre GL JS** for the map. MapLibre is open source and has no per-load fees.
- **Basemap:** an open vector basemap plus optional hillshade/terrain. Add a geology layer from the CGS or USGS geologic map as a toggle.
- **Data:** GeoJSON built from the source spreadsheet at build time (`scripts/` → `site/data/`).
- **Offline:** a PWA service worker that caches tour pages, the site data and the map tiles for a chosen tour. Offer GPX and printable PDF tour sheets.
- **Hosting:** GitHub Pages, Netlify or Cloudflare Pages (free tier), with a custom Chamber domain.
- **Editing:** Phase 1, the Chamber edits a shared spreadsheet and a developer rebuilds. Phase 3, a Git-backed CMS (Decap/Netlify CMS) or a Google Sheet that rebuilds automatically.
- **Analytics:** privacy-friendly (Plausible, or GoatCounter).
- **Accessibility:** WCAG 2.1 AA. A list view of every site is also available, not just the map.

---

## 7. Development phases

### Phase 0: Discovery & agreements (2–3 weeks)
- [ ] Kickoff with the Chamber: goals, audience, branding, budget, who maintains it, domain.
- [ ] Contact the BLM White River Field Office (Meeker), Dinosaur NM, CGS and the Town of Rangely about site approvals, sensitive sites, and shared photos and text.
- [ ] Agree on success metrics and the content review process (who signs off on accuracy and on land rules).
- [ ] Decide CMS and hosting.

### Phase 1: Data foundation (3–4 weeks)
- [x] Download CDOT and UDOT milepoint data; build the milepost → lat/lon geocoder (`scripts/mp_geocode.py`).
- [x] **Cumulative-mileage anchoring.** `scripts/geocode_log.py` ties the log to several anchors (junctions, known mileposts, known points). It stretches the log between anchors to correct odometer error.
- [x] **Reverse lookup** (lat/lon → route + milepost) and a **junction finder**: `nearest()` and `junction()` in `mp_geocode.py`.
- [x] **Road-log text extraction** (`scripts/parse_road_log.py`): column-style logs from `pdftotext -layout`. Uses the "remaining miles" column, when present, to check the extracted mileages.
- [x] **Geology position check** (`scripts/check_geology.py`; see §7a).
- [x] Run the full pipeline on a test case and record the error rates. Test case: UGS OFR-181 (US 6, Spanish Fork–Price). 40 of 41 checkable entries agree with the geologic map; see `test_cases/ugs_ofr181_us6/README.md`.
- [ ] Download CDOT Local Roads and BLM surface management (land status) for Rio Blanco and Garfield counties.
- [ ] Get **detailed local geologic maps** for the Rangely corridors (see §7a). The statewide 1:500,000 maps are only a first pass.
- [ ] Find and acquire road logs covering SH 64, SH 139 and US 40 (see the content gap in §3).
- [x] Site/tour schema as YAML in `content/`. The validator and exporter (`scripts/build_site_data.py`) enforce §4: `do-not-publish` is never exported, `generalize` is snapped to the nearest whole milepost and coarsened, and `published` requires verification.
- [x] Enrichment (`scripts/enrich_sites.py`) adds the nearest highway and milepost, BLM land manager and ACEC, and the mapped geologic unit for each site.
- [ ] Draft 15–25 candidate sites. **7 drafted** (Douglas Pass, Canyon Pintado, Cathedral Bluffs, Rangely oil field, Kenney Reservoir, Raven Ridge, Dinosaur gateway), with coordinates from OpenStreetMap place names.
- [ ] Resolve the enrichment warnings: Douglas Pass, Rangely and Cathedral Bluffs points fall on private/unknown land; Raven Ridge and Kenney Reservoir are inside BLM ACECs; Cathedral Bluffs has no highway within 5 km.

### 7a. Position checking against geologic maps

Idea: check each geocoded point by comparing the formation named in the road log with the unit mapped at that point on the state geological survey's map. Disagreement flags a bad coordinate, a mileage anchor that has drifted, or an extraction error.

**Pipeline:** `parse_road_log.py` → `geocode_log.py` → `check_geology.py`. The check writes a `match` value for each entry:
- `exact`: the formation named in the text is mapped at the point.
- `nearby`: it is mapped within 300 or 800 m, with distance and direction reported.
- `group`: the text names a member or formation, and the map shows the group that contains it, e.g. Castlegate Sandstone inside the Mesaverde Group.
- `age`: no name match, but the geologic age in the text matches the map unit.
- `mismatch`: review in the field.
- `no_geology_in_text`: nothing to compare.

**Interpreting results:**
- Treat `nearby` as a pass. Map contacts are approximate, roads follow alluvial valleys, and logs often describe cliffs across the valley.
- A **run** of mismatches all offset the same way points to a mileage-anchor problem, not to individual bad points.

**Map sources, coarse to detailed:**

| Source | Scale | Coverage | Status |
|---|---|---|---|
| Macrostrat API (USGS State Geologic Map Compilation; Tweto 1979 Colorado; Utah 1:500k). Flyover Country uses the same data. | ~1:500k | Both states, seamless | Implemented (`--sources macrostrat`) |
| UGS 7.5′ quadrangle map service | 1:24k | Utah, about 100 quads, patchy | Implemented (`--sources ugs24k`) |
| UGS 30′×60′ quadrangle service | 1:62.5k–1:100k | Utah | Needs an access token; request from UGS |
| CGS 30′×60′ GeMS datasets (OF-22-12D…18D: Craig, Delta, Grand Junction, Meeker, Montrose, Steamboat, Walden) | 1:100k merged with CGS 1:24k | W. Colorado, but **not the Rangely sheet** | To download (GIS packages) |
| USGS 7.5′ quads near Rangely: Rangely (GQ-903, Cullins 1971), Rangely NE (OF 80-274), Douglas Pass (MF-1772), Rio Blanco (MF-1816); CGS Rattlesnake Mesa (OF-13-06) | 1:24k | Rangely corridors | Scanned PDFs: georeference and digitize along SH 64/139, or ask CGS/USGS for digital versions |
| USGS Craig 1°×2° (Tweto 1976) and Grand Junction 1°×2° GIS data | 1:250k | NW Colorado | To download |

**Next steps:**
- [ ] Load local GIS datasets (GeMS/shapefile) as a provider in `check_geology.py`, so CGS and USGS downloads work offline.
- [ ] Georeference the Rangely-area 1:24k quads along SH 64 and SH 139 (corridors about 1 mile wide are enough).
- [ ] Add a list of unit names that mean the same thing, per area (e.g. Burro Canyon Fm ≈ Dakota; Colton Fm = Wasatch tongue).
- [ ] Show the mapped unit on each website site page ("Rocks at this stop").

### Phase 2: MVP website (4–6 weeks)
- [x] Map page: markers, theme filters, popups linking to site pages, tour lines, and a geologic-map overlay toggle.
- [x] Geologic map overlay as Macrostrat vector tiles:
  - **legend** of the units in the current view; click an entry to outline that unit on the map
  - **click-to-identify** popup with color, name, age, rock type and description (full name fetched when the map label is terse)
  - fault lines drawn on the map *Still to do: access-type filter, photos in popups, marker clustering once there are enough sites.*
- [x] Site pages: description, "Directions" (hands off to Google Maps), land rules by agency/ACEC, mapped geology, sources, and a draft checklist.
- [x] **Color cross-referencing.** Formation names in a site's text get a swatch in the overlay's color, matched by `build_site_data.py` to the units mapped at and around the site (`enrich_sites.py` → `overlay_units`). Clicking a swatch outlines the unit on the map. Site maps open with geology on. *Photos still to come.*
- [x] 3 draft tours with ordered stops, route lines from CDOT milepoints, GPX download and a print button. *Still to do: mileage between stops, print stylesheet/PDF.*
- [x] Mobile-first layout and list view (checked at 390 px and 1280 px in headless Chromium). *Accessibility audit still to do.*
- [x] "Plan your visit" page: safety, collecting rules, Leave No Trace. *Waiting on Chamber content: lodging, food, fuel, events.*
- [ ] Deploy to a staging URL for Chamber review (GitHub Pages or Netlify). Needs your choice of host.
- [ ] Upgrade Node (≥ 22.23.4) and Astro 5 → 7 to clear the `npm audit` advisories before launch.

### Phase 3: Field verification & content polish (3–4 weeks, in parallel with Phase 2)
- [ ] Drive every tour: confirm pull-offs, mileposts, GPS, photos, signage and cell coverage.
- [ ] Replace milepost-interpolated coordinates with field GPS where possible; record `coord_method`.
- [ ] Have a geologist review the text, and have BLM or NPS review the land and cultural content.
- [ ] Get photo rights and credits.

### Phase 4: Launch (1–2 weeks)
- [ ] Offline/PWA support for tours.
- [ ] SEO: site pages with descriptive titles, structured data (TouristAttraction), and a sitemap.
- [ ] Analytics, custom domain, QR codes for the visitor center and print materials.
- [ ] Train Chamber staff to edit; write a short maintenance guide.
- [ ] Public launch with the Chamber, and coordinate with the Colorado Tourism Office and partner sites.

### Phase 5: Grow (ongoing)
- More tours: Utah connections (Vernal, the Uinta Basin) and Meeker/Flat Tops.
- Seasonal notes and road conditions (links to CDOT COtrip).
- Optional audio narration per stop; Spanish translation.
- Event tie-ins and partner itineraries with local businesses.
- Possibly bring in the broader western Colorado/Utah road-log dataset as an "explore more" layer.

---

## 8. Roles

| Role | Responsibility |
|---|---|
| Chamber of Commerce | Owner; priorities, branding, local business content, sign-off, long-term upkeep |
| Project lead / developer | Data pipeline, website, hosting, documentation |
| Geologist reviewer | Scientific accuracy, formation names, plain-language check |
| BLM / NPS contacts | Land status, sensitive sites, rules, approved locations |
| Local volunteers | Field verification, photos, local knowledge |

---

## 9. Risks & mitigations

| Risk | Mitigation |
|---|---|
| Publishing sensitive cultural or fossil locations leads to vandalism or theft | `sensitivity` field enforced by the validation script; agency review before launch |
| Copyright on guidebook text and figures | Original writing, citations, permission for any reuse |
| Old road-log mileages don't match today's mileposts (realignments, odometer error) | Re-anchor often; field-verify every published stop |
| Visitors routed onto private land or unsafe pull-offs | Land-status layer check; field verification; safety notes |
| Site goes stale after launch | Simple editing workflow, a "last verified" date, and an annual review with the Chamber |
| Poor cell service in the field | Offline PWA, GPX/PDF downloads, printed handouts |
| Hosting or map tile costs grow | Static hosting plus an open-source map library; monitor tile usage |

---

## 10. Repository layout (current → planned)

```
PLAN.md                     ← this document
road_log_geocoding.xlsx     ← source catalog + geocoded points (prototype)
road_logs/                  ← reference PDFs (sources only; not for publication)
gis/                        ← CDOT/UDOT milepoint layers (GeoJSON, WGS84)
milepost_lookup/            ← flat CSV lookup tables
scripts/
  fetch_arcgis_layer.py     ← download any ArcGIS REST layer
  mp_geocode.py             ← milepost ↔ lat/lon, junction finder, log-mileage anchoring
  parse_road_log.py         ← extract entries from column-style road-log text
  geocode_log.py            ← anchored cumulative mileage → milepost → lat/lon
  check_geology.py          ← compare each point with mapped geologic units
  enrich_sites.py           ← add milepost, land status, ACEC and mapped geology to sites
  build_site_data.py        ← validate content, apply publishing rules, export GeoJSON for the site
  build_workbook.py         ← rebuild the spreadsheet
  (planned) validate_sites.py, export_geojson.py
test_cases/                 ← end-to-end pipeline tests with results (source text not for publication)
cache/                      ← geologic-map API lookups (rebuildable)
content/
  sites/*.yaml, tours/*.yaml ← human-written site and tour content
  generated/site_facts.json ← machine-derived facts (enrich_sites.py)
site/                       ← Astro + MapLibre website (see site/README.md)
```

---

## 11. Open questions for the Chamber

1. Budget, timeline, and target launch date (for example, before the summer season)?
2. Who will maintain content after launch, and how comfortable are they with spreadsheets or a simple CMS?
3. Existing brand guidelines, domain and photo library?
4. Which local businesses or events should be featured, and how should they be chosen fairly?
5. Are there existing relationships with BLM White River FO, Dinosaur NM, or local museums?
6. Is a printed companion map or brochure wanted too?

---

## Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-12-25 | Use CDOT/UDOT official 0.1-mile milepoint layers to geocode road-log entries | Free, authoritative and statewide; matches how road logs reference highways |
| 2026-12-25 | Recommend a static site plus MapLibre | Low cost, low maintenance, works offline, no vendor lock-in |
| 2026-12-25 | Check positions against geologic maps (Macrostrat + UGS 1:24k first; local CGS/USGS maps next) | An independent check on geocoding. Generic sources (as in Flyover Country) are a first pass; detailed local maps are needed for Rangely |
| 2026-12-25 | Content as one YAML file per site/tour; machine facts kept separately in `content/generated/` | Readable diffs and easy hand-editing. Generated facts never overwrite human text |
| 2026-12-25 | Astro 5 + MapLibre 6 + OpenFreeMap basemap + Macrostrat overlay | Static, no API keys or per-load fees. Astro 5 is pinned until Node is upgraded |
| 2026-12-25 | First test case: UGS OFR-181 on US 6 (Utah) | No free road log for the Rangely corridors found yet. It is free, on one highway, has a two-way mileage check, and crosses many units |
