# Heuro challenge: land data + knowledge graph, Mataur (118661)

Candidate khasras were 798, 800 and 1361. I went with 798, village Mataur
(118661), Sardhana tehsil (00732), Meerut (138), UP.

The task: pull the raw public records, normalize them into a clean relational
model, define a small ontology, and build a knowledge graph from the actual
data. The six questions in the brief are answered by
`scripts/answer_questions.py` querying the database, not typed in by hand.

## Layout

```
data/raw/         untouched source captures
  nasa_power_2026_10.json          NASA POWER daily, Oct 2026, point 29.1378 N 77.7162 E
  osm_bbox_mataur.osm              OSM API 0.6 map export, bbox around the village
  osm_overpass_attempt_406.html    failed Overpass attempt (406), kept as evidence
  upbhulekh_khatauni_798.txt       UP Bhulekh khatauni (unverified copy) for khasra 798
  bhunaksha_plot798_info.txt       BhuNaksha Plot Info panel text for plot 798
  up_geodashboard_sardhana.html    UP GeoDashboard public report, Meerut / Sardhana
  gibs_modis_mataur_2026-10-15.png NASA GIBS MODIS Terra true-colour tile
data/processed/   normalized CSVs, SQLite db, kg store
scripts/          normalize.py, load_sqlite.py, answer_questions.py, build_graph.py
sql/schema.sql    PostgreSQL/PostGIS schema
ontology/         ontology.ttl, kg_parcel_P_118661_798.png/.json
```

## Run it

```
python3 scripts/normalize.py          # raw -> processed CSVs + provenance.csv
python3 scripts/load_sqlite.py        # CSVs -> data/processed/heuro.db + kg_edge
python3 scripts/answer_questions.py   # the six answers, from the database
python3 scripts/build_graph.py        # KG -> ontology/kg_parcel_P_118661_798.png
```

`sql/schema.sql` is the same model for PostgreSQL/PostGIS with real
geography/geometry columns. The SQLite mirror exists so the whole thing runs
anywhere without a server.

## Where the data came from

- UP Bhulekh: went through the SPA flow (Meerut -> Sardhana -> Mataur -> khasra
  798, on-screen keypad) and saved the khatauni for Khata 00155 verbatim,
  fetched 07-Dec-2026.
- UP BhuNaksha: Plot Info for giscode 13800732118661 plot 798 confirms khata
  00155, area 0.025000 ha and the same 16 co-owners. Independent cross-check.
  The parcel polygon only comes out as session-bound WMS rasters, and the
  public getPlotByPlotNo/getPlotInfo endpoints return nothing without the app
  session. So geometry is marked not_retrieved_programmatically, recorded as a
  gap rather than fabricated.
- UP GeoDashboard: confirms village code 118661 and that the khatauni is
  digitized (row 96 of the Sardhana report).
- NASA POWER: 31 daily observations for Oct 2026 at the parcel coordinates
  (T2M, PRECTOTCORR, ALLSKY_SFC_SW_DWN).
- OpenStreetMap: Overpass kept returning 406 from my network (response kept as
  evidence), so I used the API 0.6 /map bbox export instead, about 8 km around
  the village.
- NASA GIBS: one MODIS Terra true-colour tile, 2026-10-15.
- ISRO Bhuvan: optional per the brief, skipped to keep this small.

## Model

`administrative_unit` (state/district/tehsil/village with official codes and
parent links), `parcel`, `owner`, `ownership` (share per owner), `mutation`,
`infrastructure`, `climate_observation`, `satellite_image`, `provenance`, and
`kg_edge` (subject-predicate-object, the graph derived from the relational
state). Nothing is flattened into one big table.

## Normalization rules

All logged row by row in `provenance.csv`.

1. Script: Devanagari values kept as-is, Latin forms from a small manual
   transliteration table (मटौर -> Mataur). No machine transliteration guesses.
2. Units: `0.025000 हे०` -> 0.025 hectare. Bigha/sq-m rules are written up but
   were not needed for this parcel.
3. NH-334 vs NH-58: canonical NH-334, alias NH-58 (the old designation).
4. IDs: gata code 1186610798000012 kept verbatim; parcel_id derived as
   P_<village_code>_<khasra_no>.
5. NASA POWER fill values (<= -900) become explicit NULL. October had none,
   but the rule runs and logs if it triggers.
6. Duplicate OSM way segments of one asset (the EDFC railway) collapse to a
   single asset, keeping the nearest distance.
7. Owners marked नाबा0 (minor) become individual_minor_under_guardianship with
   the recorded guardian; the rest are individual.
8. Distances are haversine from the pre-verified centroid, so approximate.

## What came out of it

- 16 recorded co-owners on Khata 00155; shares sum to exactly 250/250, which
  normalize.py asserts. Largest share: Virendra Kumar Chauhan, 62/250 (24.8%).
  Two owners are minors. Two mutation orders: an inheritance (उत्तराधिकार)
  dated 18-11-2021 and a correction (दुरस्ती) dated 30-07-2025.
- Area 0.025 hectare, category 1-क (transferable bhumidhar).
- Nearby infrastructure: EDFC railway ~0.9 km, Daurala station (DRLA) 1.75 km,
  NH-334 ~1.9 km, MDR101W ~2.1 km. Matches the brief's pre-verified list.
- Climate, Oct 2026: T2M min/avg/max 20.9 / 23.6 / 25.8 C, total rain 58.8 mm,
  mean solar 15.8 kWh/m2/day, 31 observations.

## Ontology and graph

`ontology/ontology.ttl` defines the classes (Parcel, Owner, Khasra, Khata,
AdministrativeUnit with Village/Tehsil/District/State subclasses,
Infrastructure subclasses, ClimateObservation, SatelliteImage, MutationOrder)
and properties (ownedBy, locatedIn transitive, near, hasClimateObservation,
observedIn, hasMutation, hasAlias, plus datatype properties for area, share,
codes and climate metrics).

The graph lives in the `kg_edge` table rather than Neo4j. It is only about 94
edges, this keeps one toolchain, and every edge carries the table it was
derived from so it stays traceable. Rendered view:
`ontology/kg_parcel_P_118661_798.png`.

## Known gaps and assumptions

- No parcel polygon: BhuNaksha serves it only as session-bound WMS rasters.
  The centroid is the brief's pre-verified value and geometry_status says so.
- Area-share per owner truncated to 6 decimals as displayed in the khatauni.
- Village area 489.94 ha is from the brief, not re-verified against census.
- Distances are to OSM way centroids, not nearest-point on the geometry.

## AI use

I used AI assistance for research, scripting and Hindi text handling; all data
is from the sources above and every transformation is a re-runnable script
logged in `provenance.csv`.

## Checks

- normalize.py asserts ownership shares sum to the denominator (250/250).
- Bhulekh khatauni and BhuNaksha Plot Info agree on khata number, area and
  owner list.
- GeoDashboard confirms the village code independently.
