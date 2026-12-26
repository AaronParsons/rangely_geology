#!/usr/bin/env python3
"""Build road_log_geocoding.xlsx: source catalog, GIS data list, and road-log points
(sample rows geocoded from highway mileposts with mp_geocode.MilepostLocator)."""
import os
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mp_geocode import MilepostLocator  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "road_log_geocoding.xlsx")

SOURCES = [
    # id, title, publisher/series, year, area/routes, mileage style, access, URL, local file
    ("CGS-96-4-09", "Geology of the Western San Juan Mountains and a Tour of the San Juan Skyway, SW Colorado (Field Trip 9)",
     "Colorado Geological Survey OF-96-4", 1996, "Durango-Silverton-Ouray-Ridgway-Telluride-Rico-Cortez loop (US 550, CO 62, CO 145, US 160)",
     "Stops + some highway mileposts (mp)", "Free PDF", "https://coloradogeologicalsurvey.org/publications/geology-san-juan-mountains-skyway-colorado",
     "road_logs/colorado_cgs/CGS_OF-96-04-09_San_Juan_Skyway.pdf"),
    ("CGS-96-4-08", "Field Trip Guidebook on the Geology and Geologic Hazards of the Glenwood Springs Area, Colorado",
     "Colorado Geological Survey OF-96-4", 1996, "Glenwood Springs (I-70, CO 82)", "Cumulative trip mileage", "Free PDF",
     "https://coloradogeologicalsurvey.org/wp-content/uploads/woocommerce_uploads/OF-96-04-08.pdf",
     "road_logs/colorado_cgs/CGS_OF-96-04-08_Glenwood_Springs_geology_hazards.pdf"),
    ("CGS-96-4-11", "The Slumgullion Landslide, Hinsdale County, Colorado", "Colorado Geological Survey OF-96-4", 1996,
     "Lake City (CO 149)", "Stops", "Free PDF",
     "https://coloradogeologicalsurvey.org/wp-content/uploads/woocommerce_uploads/OF-96-04-11.pdf",
     "road_logs/colorado_cgs/CGS_OF-96-04-11_Slumgullion_landslide.pdf"),
    ("CGS-96-4-05", "Permian-Triassic Depositional Systems, Paleogeography, Paleoclimate, and Hydrocarbon Resources in Canyonlands, Utah",
     "Colorado Geological Survey OF-96-4", 1996, "Canyonlands / Moab area, UT", "Stops", "Free PDF",
     "https://coloradogeologicalsurvey.org/wp-content/uploads/woocommerce_uploads/OF-96-04-05.pdf",
     "road_logs/colorado_cgs/CGS_OF-96-04-05_Permian-Triassic_Canyonlands_UT.pdf"),
    ("NMGS-48-D1", "First-day road log: Cortez, CO to Montezuma Creek, Bluff, Aneth and Four Corners",
     "NM Geological Society Guidebook 48", 1997, "US 160, McElmo Canyon Rd, UT 162, US 191", "Cumulative trip mileage + increments",
     "Free PDF", "https://nmgs.nmt.edu/publications/guidebooks/48/",
     "road_logs/nmgs/NMGS48_1997_Day1_Cortez_to_Bluff_Aneth_FourCorners.pdf"),
    ("NMGS-48-D2", "Second-day road log: Cortez to Mesa Verde National Park, Mancos and Durango",
     "NM Geological Society Guidebook 48", 1997, "US 160, Mesa Verde NP road", "Cumulative trip mileage + increments",
     "Free PDF", "https://nmgs.nmt.edu/publications/guidebooks/48/",
     "road_logs/nmgs/NMGS48_1997_Day2_Cortez_MesaVerde_Mancos_Durango.pdf"),
    ("NMGS-48-D3", "Third-day road log: Durango, CO to Aztec, Farmington and Shiprock, NM",
     "NM Geological Society Guidebook 48", 1997, "US 550 (CO/NM), US 64", "Cumulative trip mileage + increments",
     "Free PDF", "https://nmgs.nmt.edu/publications/guidebooks/48/",
     "road_logs/nmgs/NMGS48_1997_Day3_Durango_Aztec_Farmington_Shiprock.pdf"),
    ("UGS-OFR-181", "Geologic Road Log, Spanish Fork, Utah to Price, Utah (J.L. Baer)", "Utah Geological & Mineral Survey OFR 181", 1990,
     "US 6 Spanish Fork Canyon - Soldier Summit - Price", "Cumulative miles + km from Spanish Fork", "Free PDF (scanned)",
     "https://ugspub.nr.utah.gov/publications/open_file_reports/OFR-181.pdf",
     "road_logs/utah_ugs/UGS_OFR-181_Spanish_Fork_to_Price_road_log_1990.pdf"),
    ("UGS-OFR-407", "Geologic Guide and Road Logs of the Willow Creek, Indian, Soldier Creek, Nine Mile, Gate, and Desolation Canyons, Uinta Basin (C.D. Morgan)",
     "Utah Geological Survey OFR 407", 2003, "Uinta Basin (US 191, Nine Mile Canyon Rd, county roads)", "Cumulative trip mileage",
     "Free PDF", "https://ugspub.nr.utah.gov/publications/open_file_reports/ofr-407.pdf",
     "road_logs/utah_ugs/UGS_OFR-407_Uinta_Basin_canyons_road_logs_2003.pdf"),
    ("UGS-PI-9", "Geologic Journey Through the Central Wasatch Range (road log, Big Cottonwood Canyon) (M. Bugden)",
     "Utah Geological & Mineral Survey Public Information Series 9", 1991, "Big Cottonwood Canyon (SR 190)", "Cumulative mileage",
     "Free PDF (scanned)", "https://ugspub.nr.utah.gov/publications/public_information/PI-9.pdf",
     "road_logs/utah_ugs/UGS_PI-9_Big_Cottonwood_Canyon_road_log_1991.pdf"),
    ("USGS-B1508", "Geologic Story of Colorado National Monument (Lohman) - includes road logs from Grand Junction",
     "USGS Bulletin 1508", 1981, "Rim Rock Drive, Glade Park, Grand Junction", "Cumulative trip mileage", "Free PDF (scanned, no text layer)",
     "https://pubs.usgs.gov/bul/1508/report.pdf", "road_logs/usgs/USGS_Bul1508_Colorado_National_Monument.pdf"),
    ("USGS-OF87-430", "Field Guide and Road Log, Pennsylvanian and Permian Depositional Systems and Cycles in the Eagle Basin, NW Colorado (Schenk)",
     "USGS Open-File Report 87-430", 1987, "I-70 Copper Mtn - Vail - Eagle - Glenwood Canyon", "Cumulative trip mileage", "Free PDF",
     "https://pubs.usgs.gov/of/1987/0430/report.pdf", "road_logs/usgs/USGS_OF87-430_Eagle_Basin_road_log.pdf"),
    # ---- not downloadable for free (print / paid) ----
    ("RMAG-1981", "Geology of the Paradox Basin (D.L. Wiegand, ed.) - road logs: Durango-Telluride via Silverton & Ouray; Moab-Durango via Dead Horse Point; Telluride-Moab via Paradox & Lisbon Valleys",
     "Rocky Mountain Association of Geologists field conference", 1981, "SW Colorado / SE Utah", "Cumulative trip mileage (typical)",
     "Paid (AAPG Datapages, per article) or library/used copy",
     "https://archives.datapages.com/data/browse/rocky-mountain-association-of-geologists/other-publications/1981", ""),
    ("UGA-9", "Central Wasatch Geology, 1981 (B.N. Kaliser & D.L. Whiting, eds.) - UGA Publication 9",
     "Utah Geological Association", 1981, "Central Wasatch, UT", "Cumulative trip mileage (typical)",
     "Paid (AAPG Datapages) or library/used copy", "https://archives.datapages.com/data/browse/utah-geological-association/1981", ""),
    ("NMGS-32", "Western Slope (Western Colorado and Eastern Utah) - 3 day logs + 2 supplemental (Grand Junction-Unaweep-Paradox-Arches; Glenwood Canyon; Delta-Montrose-Gunnison-Crested Butte; Montrose-Durango; Gunnison-Saguache)",
     "NM Geological Society Guidebook 32", 1981, "Western Colorado / eastern Utah", "Cumulative trip mileage + increments",
     "Road logs print only (papers free)", "https://nmgs.nmt.edu/publications/guidebooks/32/",
     "road_logs/nmgs/NMGS32_Western_Slope_1981_FrontMatter.pdf (front matter only)"),
    ("NMGS-68", "The Geology of the Ouray-Silverton Area", "NM Geological Society Guidebook 68", 2017, "US 550 Ouray-Silverton",
     "Cumulative trip mileage + increments", "Road logs print only", "https://nmgs.nmt.edu/publications/guidebooks/68/", ""),
    ("NMGS-61", "Geology of the Four Corners Country", "NM Geological Society Guidebook 61", 2010, "Four Corners (CO/UT/NM/AZ)",
     "Cumulative trip mileage + increments", "Road logs print only", "https://nmgs.nmt.edu/publications/guidebooks/61/", ""),
    ("NMGS-19", "San Juan-San Miguel-La Plata Region, New Mexico and Colorado", "NM Geological Society Guidebook 19", 1968,
     "SW Colorado", "Cumulative trip mileage", "Road logs print only", "https://nmgs.nmt.edu/publications/guidebooks/19/", ""),
    ("NMGS-8", "Southwestern San Juan Mountains, Colorado", "NM Geological Society Guidebook 8", 1957, "SW Colorado",
     "Cumulative trip mileage", "Print only", "https://nmgs.nmt.edu/publications/guidebooks/8/", ""),
    ("NMGS-24", "Monument Valley and Vicinity, Arizona and Utah", "NM Geological Society Guidebook 24", 1973, "SE Utah / NE Arizona",
     "Cumulative trip mileage", "Road logs print only", "https://nmgs.nmt.edu/publications/guidebooks/24/", ""),
    ("FCGS-1987", "Geology of Cataract Canyon and Vicinity (10th Field Conference)", "Four Corners Geological Society", 1987,
     "Canyonlands / Cataract Canyon, UT", "River + road logs", "Paid (AAPG Datapages)",
     "https://archives.datapages.com/data/browse/four-corners-geological-society/geology-of-cataract-canyon-and-vicinity-tenth-field-conference-1987", ""),
    ("UGS-online", "Utah road guides (e.g. I-70 to Moab to Monticello on US 191)", "utahgeology.com (web)", None,
     "US 191 and others", "Highway mileposts (web guide)", "Free web page", "https://utahgeology.com/?p=3270", ""),
]

GIS = [
    ("CDOT Milepoints (whole miles)", "CO", "points", "ROUTE, REFPT", 9006,
     "https://dtdapps.codot.gov/server/rest/services/Webapps/open_data_sde/MapServer/19",
     "gis/colorado_cdot/cdot_milepoints_whole.geojson", "Reference points on CDOT routes; physical mile signs may differ slightly"),
    ("CDOT Milepoints (tenths)", "CO", "points", "ROUTE, REFPT, CALYR", 91012,
     "https://dtdapps.codot.gov/server/rest/services/Webapps/open_data_sde/MapServer/38",
     "gis/colorado_cdot/cdot_milepoints_tenths.geojson", "Used for interpolation (milepost_lookup/colorado_cdot_milepoints_tenths.csv)"),
    ("CDOT Highways (generalized)", "CO", "lines", "ROUTE, REFPT, ENDREFPT", 292,
     "https://dtdapps.codot.gov/server/rest/services/Webapps/open_data_sde/MapServer/6",
     "gis/colorado_cdot/cdot_highways_generalized.geojson", "For maps; full-detail Highways is layer 7 (81k segments, not downloaded)"),
    ("CDOT Scenic Byways", "CO", "lines", "NAME, ROUTE, REFPT", 114,
     "https://dtdapps.codot.gov/server/rest/services/Webapps/open_data_sde/MapServer/29",
     "gis/colorado_cdot/cdot_scenic_byways.geojson", "San Juan Skyway, Unaweep-Tabeguache, Grand Mesa, etc."),
    ("CDOT Local Roads", "CO", "lines", "", None,
     "https://dtdapps.codot.gov/server/rest/services/Webapps/open_data_sde/MapServer/14", "(not downloaded)",
     "Needed for logs on county roads (no mileposts): measure distance along centerline"),
    ("UDOT Linear Measure - tenths", "UT", "points", "ROUTE_ID, Measure, ROUTE_ALIAS_COMMON", 58829,
     "https://roads.udot.utah.gov/server/rest/services/Public/Mile_Point_Tenth_Measures_Open_Data/MapServer/0",
     "gis/utah_udot/udot_milepoints_tenths.geojson", "Used for interpolation; matches posted signs within ~0.2-0.5 mi"),
    ("UDOT Linear Measure - whole miles", "UT", "points", "ROUTE_ID, Measure", 5774,
     "https://roads.udot.utah.gov/server/rest/services/Public/Mile_Point_Measures_Open_Data/MapServer/0",
     "gis/utah_udot/udot_milepoints_whole.geojson", ""),
    ("UDOT Reference Post (physical milepost signs)", "UT", "points", "ROUTE_ID, LEGEND_NUM (sign #), MEASURE", 7722,
     "https://roads.udot.utah.gov/server/rest/services/Public/Physical_Location_of_Reference_Post_RP_Open_Data/MapServer/3",
     "gis/utah_udot/udot_milepost_signs_physical.geojson", "Where the green mile signs actually stand"),
    ("UGRC Utah Roads", "UT", "lines", "", None, "https://gis.utah.gov/products/sgid/transportation/road-centerlines/",
     "(not downloaded)", "All roads incl. county; for logs off state highways"),
]

# Sample points: San Juan Skyway (explicit highway mileposts in the text).
# Route assignment is from the surrounding stop description.
SAMPLES = [
    ("CGS-96-4-09", "Stop 16 Dallas Divide", None, "CO", "62", 13.0,
     "Tertiary sill intruded into Mancos Shale, north roadcut (start)", "Mancos Shale; Tertiary sill"),
    ("CGS-96-4-09", "Stop 16 Dallas Divide", None, "CO", "62", 14.6,
     "Tertiary sill intruded into Mancos Shale, north roadcut (end)", "Mancos Shale; Tertiary sill"),
    ("CGS-96-4-09", "Stop 17 San Miguel Canyon", None, "CO", "145", 77.1,
     "Olivine basalt dike (gray) on both sides of highway", "Olivine basalt dike"),
    ("CGS-96-4-09", "Stop 17 San Miguel Canyon", None, "CO", "145", 77.4,
     "Olivine basalt dike (gray) on both sides of highway", "Olivine basalt dike"),
    ("CGS-96-4-09", "Trout Lake - Lizard Head", None, "CO", "145", 57.0,
     "Southern edge of subalpine meadows; road on Upper Cretaceous Mancos Shale beyond", "Mancos Shale"),
]
# Cumulative-mileage example rows (need an anchor before they can be geocoded)
UNANCHORED = [
    ("NMGS-48-D1", "Day 1", 0.0, "CO", "160", None, "Holiday Inn, E Main St (US 160), Cortez; proceed west on US 160", "Dakota Fm"),
    ("NMGS-48-D1", "Day 1", 1.7, "CO", "160", None, "Traffic light at Maple St; continue on 160 as it curves to S Broadway", ""),
    ("NMGS-48-D1", "Day 1", 3.1, "CO", "160", None, "Trough-crossbedded sandstone, Upper Cretaceous Dakota Fm on right; Sleeping Ute Mtn at 2:00", "Dakota Fm"),
    ("NMGS-48-D1", "Day 1", 4.6, "CO", "160", None, "Turn right on McElmo Canyon road (to Hovenweep NM & county airport)", ""),
    ("NMGS-48-D1", "Day 1", 7.0, "CO", "(county road)", None, "Descend into McElmo Canyon; Dakota Fm sandstones both sides (Fig 1.1)", "Dakota Fm / Burro Canyon Fm"),
]

HDR_FILL = PatternFill("solid", fgColor="DDE5EE")


def sheet(wb, title, header, rows, widths):
    ws = wb.create_sheet(title)
    ws.append(header)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = HDR_FILL
    for r in rows:
        ws.append(list(r))
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    return ws


def main():
    loc = MilepostLocator()
    wb = Workbook()
    ws = wb.active
    ws.title = "README"
    for line in [
        "Road-log -> GPS workbook (western Colorado & Utah)",
        "",
        "Sheets",
        "  Sources      - catalog of geologic road logs; local PDFs are under road_logs/",
        "  Points       - one row per road-log entry. Fill log_mileage, state, route, milepost; lat/lon come from scripts/mp_geocode.py",
        "  GIS_Data     - DOT milepoint layers downloaded under gis/ (GeoJSON, WGS84)",
        "",
        "Two kinds of mileage in road logs",
        "  1. Highway milepost (green sign, e.g. 'mp 77.1' on CO 145): geocode directly:  python3 scripts/mp_geocode.py CO 145 77.1",
        "  2. Cumulative trip mileage (0.0 at the motel parking lot): pick an anchor entry whose milepost you know",
        "     (a junction, county line, named bridge), then milepost = anchor_mp +/- (log_mi - anchor_log_mi).",
        "     Old logs were measured with car odometers, so re-anchor every 10-20 miles and at each turn.",
        "  Entries on county/forest roads have no mileposts: use road centerlines (CDOT Local Roads, UGRC Roads) and measure along them.",
        "",
        "Accuracy: interpolation between official 1/10-mile points; CDOT reference points and UDOT measures can differ",
        "  from posted signs by a few tenths, and highways realigned since the log was written may have shifted mileposts.",
        "",
        "Rebuild: python3 scripts/build_workbook.py   (lookup CSVs: python3 scripts/mp_geocode.py --build-csv)",
    ]:
        ws.append([line])
    ws.column_dimensions["A"].width = 130
    ws["A1"].font = Font(bold=True, size=14)

    sheet(wb, "Sources",
          ["source_id", "title", "publisher_series", "year", "area_routes", "mileage_style", "access", "url", "local_file"],
          SOURCES, [14, 60, 32, 7, 40, 26, 26, 50, 50])

    pts = []
    for sid, seg, logmi, st, rt, mp, desc, unit in SAMPLES:
        r = loc.locate(st, rt, mp)
        lat, lon, rid = (round(r[0], 6), round(r[1], 6), r[2]) if r else (None, None, "")
        pts.append((sid, seg, logmi, st, rt, rid, mp, lat, lon,
                    "milepost interpolation (DOT 0.1-mi points)" if r else "NOT FOUND",
                    "route inferred from stop text", desc, unit))
    for sid, seg, logmi, st, rt, mp, desc, unit in UNANCHORED:
        pts.append((sid, seg, logmi, st, rt, "", mp, None, None, "needs anchor", "", desc, unit))
    ws = sheet(wb, "Points",
               ["source_id", "segment_stop", "log_mileage", "state", "route", "dot_route_id", "milepost",
                "lat", "lon", "method", "notes", "description", "geologic_units"],
               pts, [14, 22, 10, 6, 12, 12, 9, 11, 12, 30, 24, 60, 26])
    for r in range(2, ws.max_row + 1):  # map link column
        if ws.cell(r, 8).value is not None:
            c = ws.cell(r, 14)
            c.value = f'=HYPERLINK("https://www.google.com/maps?q="&H{r}&","&I{r},"map")'
    ws.cell(1, 14, "map").font = Font(bold=True)
    ws.cell(1, 14).fill = HDR_FILL

    sheet(wb, "GIS_Data", ["layer", "state", "geometry", "key_fields", "features", "source_url", "local_file", "notes"],
          GIS, [36, 6, 9, 34, 9, 60, 48, 55])
    wb.save(OUT)
    print("wrote", OUT)
    for p in pts:
        print(p[0], p[4], p[6], p[7], p[8], p[9])


if __name__ == "__main__":
    main()
