# Heuro — Data Normalization & Knowledge Graph Challenge (v2)

Study area: **Parcel Khasra 798, village Mataur (118661), Sardhana tehsil (00732), Meerut district (138), Uttar Pradesh (09)**.
Candidate khasras given: 798, 800, 1361 — **798 selected** as primary parcel.

## What this is

Raw public land, geospatial and Earth-observation data from the pre-verified sources,
normalized into a canonical relational model, an OWL ontology, and a small knowledge
graph. The six questions from the brief are answered by queries over the database,
not typed by hand (see `scripts/answer_questions.py` output below).

## Repository layout

```
data/raw/         untouched source captures
  nasa_power_2026_10.json          NASA POWER daily, Oct 2026, point 29.1378 N 77.7162 E
  osm_bbox_mataur.osm              OSM API 0.6 map export, bbox 77.6762,29.0978,77.7562,29.1778
  osm_overpass_attempt_406.html    failed Overpass attempt (406), kept as evidence
  upbhulekh_khatauni_798.txt       UP Bhulekh khatauni (unverified copy) for khasra 798, fetched 07-Dec-2026
  bhunaksha_plot798_info.txt       BhuNaksha Plot Info panel text for plot 798 (cross-check)
  up_geodashboard_sardhana.html    UP GeoDashboard public report, Meerut 138 / Sardhana 00732
  gibs_modis_mataur_2026-10-15.png NASA GIBS MODIS Terra true-colour tile
data/processed/   normalized CSVs, SQLite db, KG store
scripts/          normalize.py, load_sqlite.py, answer_questions.py, build_graph.py
sql/schema.sql    PostgreSQL/PostGIS canonical schema
ontology/         ontology.ttl (OWL), kg_parcel_P_118661_798.png/.json (graph)
```

## How to run

```
python3 scripts/normalize.py          # raw -> processed CSVs + provenance.csv
python3 scripts/load_sqlite.py        # CSVs -> data/processed/heuro.db + kg_edge
python3 scripts/answer_questions.py   # the six answers, from the database
python3 scripts/build_graph.py        # KG -> ontology/kg_parcel_P_118661_798.png
```

On PostgreSQL/PostGIS, `sql/schema.sql` carries the same model with real
`geography`/`geometry` columns (`centroid`, parcel `geom`, infrastructure `center`).

## Data acquisition — what was done per source

| Source | Result |
| --- | --- |
| UP Bhulekh | Interactive SPA flow: Meerut (मेरठ) → Sardhana (सरधना) → Mataur (मटौर, 118661) → khasra 798 (on-screen keypad). Khatauni (अप्रमाणित प्रति) for **Khata 00155** captured verbatim, dated 07/Dec/2026 12:37 AM. |
| UP BhuNaksha | giscode 13800732118661, plot 798: Plot Info panel confirms khata 00155, area 0.025000 ha and the same 16 co-owners (independent cross-check). Parcel geometry is served only as session-bound WMS rasters (`LAYERS=PLOT_LIST`, EPSG:32644); the public `MapInfo/getPlotByPlotNo` and `getPlotInfo` endpoints return no vector payload without the app's session token. **Geometry therefore marked `not_retrieved_programmatically`** — recorded, not fabricated. |
| UP GeoDashboard | Public report confirms village मटौर = code 118661, khatauni digitized, Bhunaksha-linked and geo-referenced (row 96 of the Sardhana report). |
| NASA POWER | 31 daily observations (T2M, PRECTOTCORR, ALLSKY_SFC_SW_DWN) for Oct 2026 at the parcel coordinates. |
| OpenStreetMap | Overpass POST/GET returned 406 from this network (evidence kept); the OSM API 0.6 `/map` bbox export was used instead — 2.8 MB OSM XML covering ~8 km around the village. |
| NASA GIBS | MODIS Terra true-colour tile, 2026-10-15, bbox 29.09,77.67–29.19,77.77. |
| ISRO Bhuvan | Optional per brief; skipped to keep scope small. |

## Canonical model

`administrative_unit` (state/district/tehsil/village with official codes and parent links),
`parcel`, `owner`, `ownership` (share per owner), `mutation` (succession/correction orders),
`infrastructure`, `climate_observation`, `satellite_image`, `provenance`, and `kg_edge`
(subject-predicate-object, the knowledge graph derived from the relational state).
Concepts are separated per the brief; nothing is flattened into one table.

## Normalization rules (all logged in provenance.csv)

1. **Script**: Devanagari values kept verbatim *and* given a Latin form via a documented
   manual transliteration table (e.g. मटौर → Mataur). No machine transliteration guesses.
2. **Units**: `0.025000 हे०` → `0.025` + unit `hectare`. Bigha/sq-m conversion rules are
   documented but were not needed for this parcel.
3. **Highway alias**: OSM `ref=NH334` → canonical `NH-334`, alt `NH-58` (the old
   designation), matching the brief's NH-58/NH-334 note.
4. **Identifiers**: gata unique code `1186610798000012` preserved verbatim; parcel_id is
   derived as `P_<village_code>_<khasra_no>`. No compound `798 / 1` form exists in this
   khatauni; the whitespace rule (`798 / 1` → `798/1`) is documented for reuse.
5. **Sentinels**: NASA POWER fill values (≤ -900) → explicit NULL. October 2026 contained
   none; the rule is implemented and logged if triggered.
6. **Dedup**: repeated OSM way segments of one asset (e.g. the EDFC railway) collapse to a
   single asset keeping the nearest distance.
7. **Owner types**: entries marked `नाबा0` (minor) become `individual_minor_under_guardianship`
   with the recorded guardian; all others `individual`.
8. **Distance**: haversine from the pre-verified centroid (29.137756, 77.716220) to each
   asset's mean node position; labelled approximate.

## Key findings (from the database, see answer_questions.py)

- **Owners**: 16 recorded co-owners on Khata 00155, shares summing to exactly 250/250
  (validated in the pipeline). Largest: Virendra Kumar Chauhan 62/250 = 24.8%.
  Two owners are minors under guardianship. Two mutation orders are recorded:
  an inheritance (उत्तराधिकार) order dated 18-11-2021 and a correction
  (दुरस्ती, RK-518/30-7-25) dated 30-07-2025.
- **Area**: 0.025 hectare (recorded `0.025000 हे०`), category 1-क (transferable bhumidhar).
- **Infrastructure**: EDFC railway ~0.9 km, Daurala station (DRLA) 1.75 km,
  NH-334 (alt NH-58) ~1.9 km, MDR101W ~2.1 km — consistent with the brief's
  pre-verified nearby-infrastructure list.
- **Climate (Oct 2026)**: T2M min/avg/max 20.9 / 23.58 / 25.8 °C, total rain 58.8 mm,
  mean solar 15.8 kWh/m²/day, 31 daily observations.

## Ontology & knowledge graph

`ontology/ontology.ttl` defines classes (Parcel, Owner, Khasra, Khata, AdministrativeUnit
and its Village/Tehsil/District/State subclasses, Infrastructure subclasses,
ClimateObservation, SatelliteImage, MutationOrder) and properties (ownedBy, locatedIn
— transitive, near, hasClimateObservation, observedIn, hasMutation, hasAlias, plus
datatype properties for area, share, codes and climate metrics). The graph is stored in
relational `kg_edge` (subject-predicate-object with an evidence column) rather than Neo4j:
the dataset is ~100 edges, PostgreSQL/SQLite keeps one toolchain, and every edge stays
traceable to the table it was derived from. Rendered view: `ontology/kg_parcel_P_118661_798.png`.

## Assumptions and unknowns (labelled, not fabricated)

- Parcel polygon geometry: **not retrieved** (BhuNaksha exposes only session-bound WMS
  rasters). The centroid is the brief's pre-verified study-area value; geometry_status
  says so explicitly.
- Area-share per owner truncated to 6 decimals as displayed in the khatauni.
- Census-recorded village area (489.94 ha) comes from the brief; not independently
  re-verified against census tables.
- Infrastructure distances are to OSM way centroids (approximate), not nearest-point
  on the geometry.

## AI/tool use disclosure

Built with AI assistance (research, scripting, Hindi text handling) and standard docs.
All data comes from the sources above; every transformation is scripted, re-runnable and
logged in `provenance.csv` — no hand-typed values in the answers.

## Verification

- `normalize.py` asserts the ownership shares sum to the denominator (250/250).
- Bhulekh khatauni and BhuNaksha Plot Info agree on khata no., area and owner list.
- GeoDashboard confirms the village code independently.
