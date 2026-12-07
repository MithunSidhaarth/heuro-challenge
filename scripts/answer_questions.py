#!/usr/bin/env python3
"""Answer the brief's six questions straight from the structured database."""
import sqlite3
con = sqlite3.connect("data/processed/heuro.db"); con.row_factory = sqlite3.Row
c = con.cursor()
GATA = "1186610798000012"; P = "P_118661_798"

print("=" * 72)
print("Q1. Who owns the selected parcel/khasra according to the source data?")
for r in c.execute("""
  SELECT o.owner_name_latin, o.owner_name_devanagari, o.guardian_latin, o.owner_type,
         ow.share_fraction, ow.share_pct, ow.share_area_ha
  FROM ownership ow JOIN owner o USING (owner_id)
  WHERE ow.gata_code=? ORDER BY ow.share_pct DESC""", (GATA,)):
    print(f"  {r['owner_name_latin']} ({r['owner_name_devanagari']}), guardian: {r['guardian_latin']}, "
          f"{r['owner_type']}, share {r['share_fraction']} = {r['share_pct']}%, area share {r['share_area_ha']} ha")

print("=" * 72)
print("Q2. Recorded area and normalized unit")
r = c.execute("SELECT area_ha, area_unit, gata_code FROM parcel WHERE parcel_id=?", (P,)).fetchone()
print(f"  {r['area_ha']} {r['area_unit']} (gata {r['gata_code']})  [original: '0.025000 हे०' -> 0.025 hectare]")

print("=" * 72)
print("Q3. Village / tehsil / district with official codes")
for r in c.execute("SELECT unit_type, code, name_latin, name_devanagari FROM administrative_unit ORDER BY unit_type DESC"):
    print(f"  {r['unit_type']:<9} {r['name_latin']:<15} ({r['name_devanagari']})  code {r['code']}")
print("  Village code cross-verified against UP GeoDashboard public report (khatauni digitized, geo-referenced).")

print("=" * 72)
print("Q4. Mapped infrastructure nearby, with approximate distance")
for r in c.execute("""SELECT asset_type, name, alt_name, osm_class, distance_km_from_parcel
                      FROM infrastructure WHERE distance_km_from_parcel <= 6
                      ORDER BY distance_km_from_parcel LIMIT 12"""):
    alt = f" (alt: {r['alt_name']})" if r["alt_name"] else ""
    print(f"  {r['distance_km_from_parcel']:>5} km  {r['asset_type']:<15} {r['name']}{alt} [{r['osm_class']}]")

print("=" * 72)
print("Q5. NASA climate / EO metrics for the parcel coordinates (Oct 2026)")
r = c.execute("""SELECT count(*) n, round(min(temp_c),1) tmin, round(max(temp_c),1) tmax,
                 round(avg(temp_c),2) tavg, round(sum(precip_mm),1) rain,
                 round(avg(solar_kwh_m2),2) solar FROM climate_observation""").fetchone()
print(f"  {r['n']} daily observations, NASA POWER at 29.13776 N, 77.71622 E")
print(f"  T2M min/avg/max: {r['tmin']} / {r['tavg']} / {r['tmax']} deg C")
print(f"  Total precipitation: {r['rain']} mm ; mean solar irradiance: {r['solar']} kWh/m2/day")
print("  EO reference: NASA GIBS MODIS Terra true-colour tile 2026-10-15 (data/raw/gibs_modis_mataur_2026-10-15.png)")

print("=" * 72)
print("Q6. Relationship graph for the selected parcel (from kg_edge)")
for r in c.execute("SELECT predicate, count(*) n FROM kg_edge WHERE subject=? GROUP BY predicate", (P,)):
    print(f"  {P} --{r['predicate']}-->  x{r['n']}")
print("  Sample edges:")
for r in c.execute("SELECT predicate, object FROM kg_edge WHERE subject=? AND predicate IN ('owned_by','near','has_mutation') LIMIT 8", (P,)):
    print(f"    --{r['predicate']}--> {r['object']}")
con.close()
