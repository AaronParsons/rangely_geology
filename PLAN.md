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
- [ ] Add **cumulative-mileage anchoring** to the geocoder: an anchor milepost plus direction, re-anchored at junctions.
- [ ] Add **reverse lookup** (lat/lon → route + milepost) for field-collected points.
- [ ] Download CDOT Local Roads and BLM surface management (land status) for Rio Blanco and Garfield counties. Add the CGS/USGS geologic map for the area.
- [ ] Find and acquire road logs covering SH 64, SH 139 and US 40 (see the content gap in §3).
- [ ] Build the site schema and a validation script (required fields, coordinates inside the study area, sensitivity flag set).
- [ ] Draft 15–25 candidate sites in the spreadsheet.

### Phase 2: MVP website (4–6 weeks)
- [ ] Map page: clustered markers, filters by theme and access type, a popup with summary and photo, and a link to the site page.
- [ ] Site pages: description, photos, "Get directions" (hands off to the phone's maps app), land rules, sources.
- [ ] 2–3 tours with ordered stops, route line, mileage between stops, and printable PDF and GPX downloads.
- [ ] Mobile-first layout; list view; basic accessibility pass.
- [ ] "Plan your visit" page: Rangely lodging, food, fuel and events (Chamber content), safety, Leave No Trace.
- [ ] Deploy to a staging URL for Chamber review.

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
  mp_geocode.py             ← milepost → lat/lon
  build_workbook.py         ← rebuild the spreadsheet
  (planned) validate_sites.py, export_geojson.py
content/                    ← (planned) sites/ and tours/ source data, photos
site/                       ← (planned) website source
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
