#!/usr/bin/env python3
"""Load processed CSVs into a SQLite mirror of the PostGIS schema.
PostGIS geometry columns become plain lat/lon reals; kg_edge is populated
from the relational tables (the knowledge graph)."""
import csv, sqlite3, os, re

DB = "data/processed/heuro.db"
if os.path.exists(DB): os.remove(DB)
con = sqlite3.connect(DB); c = con.cursor()
c.executescript("""
CREATE TABLE administrative_unit (unit_type TEXT, code TEXT, name_latin TEXT, name_devanagari TEXT, parent_code TEXT, PRIMARY KEY (unit_type, code));
CREATE TABLE parcel (parcel_id TEXT PRIMARY KEY, khasra_no TEXT, khata_no TEXT, gata_code TEXT UNIQUE, village_code TEXT, area_ha REAL, area_unit TEXT, land_category TEXT, agri_year TEXT, centroid_lat REAL, centroid_lon REAL, geometry_status TEXT);
CREATE TABLE owner (owner_id TEXT PRIMARY KEY, owner_name_latin TEXT, owner_name_devanagari TEXT, guardian_latin TEXT, guardian_devanagari TEXT, residence TEXT, owner_type TEXT);
CREATE TABLE ownership (gata_code TEXT, owner_id TEXT, share_fraction TEXT, share_pct REAL, share_area_ha REAL, PRIMARY KEY (gata_code, owner_id));
CREATE TABLE mutation (id INTEGER PRIMARY KEY AUTOINCREMENT, gata_code TEXT, mutation_type TEXT, case_no TEXT, order_date TEXT, basis TEXT);
CREATE TABLE infrastructure (asset_id TEXT PRIMARY KEY, asset_type TEXT, name TEXT, alt_name TEXT, ref TEXT, osm_class TEXT, center_lat REAL, center_lon REAL, distance_km_from_parcel REAL);
CREATE TABLE climate_observation (observation_id TEXT PRIMARY KEY, source TEXT, obs_date TEXT, latitude REAL, longitude REAL, temp_c REAL, precip_mm REAL, solar_kwh_m2 REAL);
CREATE TABLE satellite_image (image_id TEXT PRIMARY KEY, source TEXT, layer TEXT, image_date TEXT, bbox TEXT, file_path TEXT);
CREATE TABLE provenance (id INTEGER PRIMARY KEY AUTOINCREMENT, entity TEXT, field TEXT, original_value TEXT, normalized_value TEXT, source TEXT, source_url TEXT, access_date TEXT, rule TEXT);
CREATE TABLE kg_edge (id INTEGER PRIMARY KEY AUTOINCREMENT, subject TEXT, predicate TEXT, object TEXT, evidence TEXT);
""")

def rows(path):
    with open(path, encoding="utf-8") as f: return list(csv.DictReader(f))

# administrative units (from verified codes)
c.executemany("INSERT INTO administrative_unit VALUES (?,?,?,?,?)", [
    ("state", "09", "Uttar Pradesh", "उत्तर प्रदेश", None),
    ("district", "138", "Meerut", "मेरठ", "09"),
    ("tehsil", "00732", "Sardhana", "सरधना", "138"),
    ("village", "118661", "Mataur", "मटौर", "00732"),
])

for r in rows("data/processed/parcels.csv"):
    c.execute("INSERT INTO parcel VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
              (r["parcel_id"], r["khasra_no"], r["khata_no"], r["gata_code"], r["village_code"],
               r["area_ha"], r["area_unit"], r["land_category"], r["agri_year"],
               r["centroid_lat"], r["centroid_lon"], r["geometry_status"]))
for r in rows("data/processed/owners.csv"):
    c.execute("INSERT INTO owner VALUES (?,?,?,?,?,?,?)",
              (r["owner_id"], r["owner_name_latin"], r["owner_name_devanagari"],
               r["guardian_latin"], r["guardian_devanagari"], r["residence"], r["owner_type"]))
for r in rows("data/processed/ownership.csv"):
    c.execute("INSERT INTO ownership VALUES (?,?,?,?,?)",
              (r["gata_code"], r["owner_id"], r["share_fraction"], r["share_pct"], r["share_area_ha"] or None))
for r in rows("data/processed/mutations.csv"):
    import datetime
    d = r["order_date"]; iso = f"{d[6:10]}-{d[3:5]}-{d[0:2]}" if "-" in d and len(d) == 10 else d
    c.execute("INSERT INTO mutation (gata_code, mutation_type, case_no, order_date, basis) VALUES (?,?,?,?,?)",
              (r["gata_code"], r["type"], r["case_no"], iso, r["basis"]))
for r in rows("data/processed/infrastructure.csv"):
    c.execute("INSERT INTO infrastructure VALUES (?,?,?,?,?,?,?,?,?)",
              (r["asset_id"], r["asset_type"], r["name"], r["alt_name"], r["ref"], r["osm_class"],
               r["center_lat"], r["center_lon"], r["distance_km_from_parcel"]))
for r in rows("data/processed/climate_daily.csv"):
    c.execute("INSERT INTO climate_observation VALUES (?,?,?,?,?,?,?,?)",
              (r["observation_id"], r["source"], r["date"], r["latitude"], r["longitude"],
               r["temp_c"] or None, r["precip_mm"] or None, r["solar_kwh_m2"] or None))
for r in rows("data/processed/satellite_images.csv"):
    c.execute("INSERT INTO satellite_image VALUES (?,?,?,?,?,?)",
              (r["image_id"], r["source"], r["layer"], r["date"], r["bbox"], r["file"]))
for r in rows("data/processed/provenance.csv"):
    c.execute("INSERT INTO provenance (entity, field, original_value, normalized_value, source, source_url, access_date, rule) VALUES (?,?,?,?,?,?,?,?)",
              (r["entity"], r["field"], r["original_value"], r["normalized_value"], r["source"], r["source_url"], r["access_date"], r["rule"]))

# ---- knowledge graph edges derived from relational state ----
P = "P_118661_798"; GATA = "1186610798000012"
edges = []
for r in c.execute("SELECT owner_id FROM ownership WHERE gata_code=?", (GATA,)):
    edges.append((P, "owned_by", r[0], "ownership"))
edges += [
    (P, "has_khasra", "Khasra 798", "parcel"),
    (P, "has_khata", f"Khata 00155", "parcel"),
    (P, "located_in", "Village Mataur (118661)", "parcel"),
    ("Village Mataur (118661)", "located_in", "Tehsil Sardhana (00732)", "administrative_unit"),
    ("Tehsil Sardhana (00732)", "located_in", "District Meerut (138)", "administrative_unit"),
    ("District Meerut (138)", "located_in", "State Uttar Pradesh (09)", "administrative_unit"),
]
for r in c.execute("SELECT asset_id, asset_type, name FROM infrastructure WHERE distance_km_from_parcel <= 6"):
    edges.append((P, "near", f"{r[1]} {r[2]} [{r[0]}]", "infrastructure"))
for r in c.execute("SELECT observation_id FROM climate_observation"):
    edges.append((P, "has_climate_observation", r[0], "climate_observation"))
    edges.append((r[0], "observed_in", "NASA POWER", "climate_observation"))
for r in c.execute("SELECT image_id, source FROM satellite_image"):
    edges.append((P, "observed_in", f"{r[1]} image {r[0]}", "satellite_image"))
for r in c.execute("SELECT case_no, mutation_type FROM mutation"):
    lab=re.sub(r"\([^)]*\)","",r[1]).strip(); edges.append((P, "has_mutation", f"{lab} case {r[0]}", "mutation"))
c.executemany("INSERT INTO kg_edge (subject, predicate, object, evidence) VALUES (?,?,?,?)", edges)
con.commit()
n = {t: c.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in
     ["parcel","owner","ownership","mutation","infrastructure","climate_observation","satellite_image","provenance","kg_edge"]}
print(n)
con.close()
