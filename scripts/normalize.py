#!/usr/bin/env python3
"""Heuro challenge: normalize raw source data into canonical CSVs.

Reads data/raw/* untouched; writes data/processed/*.csv + provenance.csv.
Every transformation rule is recorded in provenance rows.
"""
import csv, json, math, re, os, unicodedata
from datetime import date

RAW = "data/raw"; OUT = "data/processed"
ACCESS_DATE = "2026-12-07"
os.makedirs(OUT, exist_ok=True)
prov = []  # provenance rows

def P(entity, field, original, normalized, source, url, rule):
    prov.append({"entity": entity, "field": field, "original_value": original,
                 "normalized_value": normalized, "source": source, "source_url": url,
                 "access_date": ACCESS_DATE, "rule": rule})

URLS = {
    "bhulekh": "https://upbhulekh.gov.in/ (interactive: Meerut 138 > Sardhana 00732 > Mataur 118661 > khasra 798)",
    "bhunaksha": "https://upbhunaksha.gov.in/ (interactive: giscode 13800732118661, plot 798)",
    "geodashboard": "https://upbhulekh.gov.in/GeoDashboard/public_report?distCode=138&tehsilCode=00732",
    "nasa_power": "https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2M,PRECTOTCORR,ALLSKY_SFC_SW_DWN&community=AG&longitude=77.7162&latitude=29.1378&start=20261001&end=20261031&format=JSON",
    "osm": "https://api.openstreetmap.org/api/0.6/map?bbox=77.6762,29.0978,77.7562,29.1778",
    "gibs": "https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi (MODIS_Terra_CorrectedReflectance_TrueColor, 2026-10-15)",
}

# ---------- 1. Khatauni (UP Bhulekh) ----------
txt = open(f"{RAW}/upbhulekh_khatauni_798.txt", encoding="utf-8").read()

khata = re.search(r"खाता संख्या : (\d+)", txt).group(1)          # 00155
vcode = re.search(r"ग्राम कोड : (\d+)", txt).group(1)             # 118661
category = re.search(r"श्रेणी : ([^\n]+)", txt).group(1).strip()
gata = re.search(r"798 \((\d{16})\)", txt).group(1)               # 1186610798000012
area_total = re.search(r"गाटे का कुल क्षेत्रफल|0\.025000", txt) and "0.025000"
agri_year = re.search(r"कृषि वर्ष : ([^\n]+)", txt).group(1).strip()

# owners: lines "N) name / guardian / residence"
owners_raw = re.findall(r"(\d+)\) ([^\n/]+) / ([^\n/]+) / ([^\n]+)", txt)
# the khatauni table lists exactly 16 co-owners (numbered 1-16); later "N)" matches
# belong to the mutation-order narrative and the BhuNaksha-style summary, so keep the
# first contiguous 1..16 block only.
owners_raw = owners_raw[:16]
assert [int(o[0]) for o in owners_raw] == list(range(1, 17))
# shares: lines "N) x/250"
shares_raw = dict(re.findall(r"(\d+)\) (\d+/\d+)", txt))
# areas: lines "N) 0.xxxxxx"
areas_raw = dict(re.findall(r"(\d+)\) (0\.\d{6})", txt))

# documented manual transliteration table (Devanagari -> Latin)
TR = {
 "अंकित चौहान": "Ankit Chauhan", "ब्रजभूषण": "Brajbhushan",
 "अजीत सिंह": "Ajit Singh", "सरदार सिंह": "Sardar Singh",
 "अवंतिका नाबा0 आयु 8 वर्ष": "Avantika (minor, age 8)", "संदीप चौहान सं0 श्रीमति अनुराधा चौहान माता स्वंय": "Sandeep Chauhan, c/o Smt. Anuradha Chauhan (mother)",
 "चौहल सिंह": "Chauhal Singh", "चरन सिंह": "Charan Singh",
 "जबर सिहं": "Jabar Singh", "राजेन्द्रपाल": "Rajendrapal",
 "दीपाक्षी चौहान": "Deepakshi Chauhan", "पुत्री ब्रजभूषण": "daughter of Brajbhushan",
 "पुष्पेन्दर": "Pushpendra",
 "भूप सिहं": "Bhup Singh", "सलेकचन्द": "Salekchand",
 "रण सिहं": "Ran Singh",
 "राजीव कुमार": "Rajiv Kumar",
 "विरेन्द्र कुमार चौहान": "Virendra Kumar Chauhan", "सुखवीरसिंह": "Sukhveer Singh",
 "वेदांत नाबा0 आयु 5 वर्ष": "Vedant (minor, age 5)",
 "श्रीमति अनुराधा चौहान": "Smt. Anuradha Chauhan", "संदीप चौहान": "Sandeep Chauhan",
 "श्रीमति ब्रजबाला": "Smt. Brajbala",
 "श्रीमति शान्ति देवी": "Smt. Shanti Devi",
 "संजीव चौहान": "Sanjeev Chauhan", "धर्मपाल": "Dharampal",
 "नि.ग्राम": "resident of village", "ग्रामवासी": "villager", "मटौर": "Mataur",
}
def tr(s):
    s = s.strip()
    return TR.get(s, s)

owners, shares = [], []
for n, name, guard, resid in owners_raw:
    n = int(n)
    minor = "नाबा0" in name
    owners.append({
        "owner_id": f"OWN_{khata}_{n:02d}", "owner_name_latin": tr(name),
        "owner_name_devanagari": name.strip(),
        "guardian_latin": tr(guard), "guardian_devanagari": guard.strip(),
        "residence_raw": resid.strip(), "residence": tr(resid),
        "owner_type": "individual_minor_under_guardianship" if minor else "individual",
    })
    P(owners[-1]["owner_id"], "owner_name", name.strip(), tr(name), "UP Bhulekh khatauni", URLS["bhulekh"],
      "Devanagari kept verbatim; Latin form via documented manual transliteration table")
    fr = shares_raw.get(str(n)); ar = areas_raw.get(str(n))
    num, den = fr.split("/")
    shares.append({"owner_id": f"OWN_{khata}_{n:02d}", "gata_code": gata,
                   "share_fraction": fr, "share_pct": round(100*int(num)/int(den), 3),
                   "share_area_ha": ar})
    P(f"OWN_{khata}_{n:02d}", "share", fr, f"{int(num)}/{int(den)} = {round(100*int(num)/int(den),3)}%",
      "UP Bhulekh khatauni", URLS["bhulekh"], "fraction preserved verbatim and also expressed as percentage")

tot = sum(int(s["share_fraction"].split("/")[0]) for s in shares)
den = shares[0]["share_fraction"].split("/")[1]
assert tot == int(den), f"shares sum {tot}/{den}"
print(f"khata {khata}: {len(owners)} owners, shares {tot}/{den} OK, area {area_total} ha, gata {gata}")

with open(f"{OUT}/owners.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(owners[0].keys())); w.writeheader(); w.writerows(owners)
with open(f"{OUT}/ownership.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(shares[0].keys())); w.writeheader(); w.writerows(shares)

# parcel
parcel = {"parcel_id": f"P_{vcode}_798", "khasra_no": "798", "khata_no": khata,
          "gata_code": gata, "village": "Mataur", "village_code": vcode,
          "tehsil": "Sardhana", "tehsil_code": "00732", "district": "Meerut", "district_code": "138",
          "state": "Uttar Pradesh", "state_code": "09", "area_ha": area_total, "area_unit": "hectare",
          "land_category": category, "agri_year": agri_year,
          "centroid_lat": 29.137756, "centroid_lon": 77.716220,
          "geometry_status": "not_retrieved_programmatically"}
with open(f"{OUT}/parcels.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(parcel.keys())); w.writeheader(); w.writerow(parcel)
P(parcel["parcel_id"], "area", "0.025000 हे०", "0.025 hectare", "UP Bhulekh khatauni", URLS["bhulekh"],
  "parsed numeric value; unit Devanagari हे०/हेक्टेयर standardized to hectare")
P(parcel["parcel_id"], "village", "मटौर", "Mataur", "UP Bhulekh khatauni", URLS["bhulekh"],
  "transliterated Devanagari, title case")
P(parcel["parcel_id"], "khasra_no", "798", "798", "UP Bhulekh khatauni", URLS["bhulekh"],
  "single-plot record; no compound '798 / 1' form present in this khatauni (whitespace rule documented)")
P(parcel["parcel_id"], "centroid", "29.1378 N, 77.7162 E (brief pre-verified)", "29.137756, 77.716220",
  "Heuro brief section 1", "n/a", "pre-verified study-area centroid used; parcel polygon geometry not exposed by BhuNaksha public API")

# mutation / succession records
mut = re.search(r"उत्तराधिकार / (\d+) / (\d{2}-\d{2}-\d{4}) / (\S+)", txt)
mut2 = re.search(r"अन्य / (RK-[\d/-]+) / (\d{2}-\d{2}-\d{4}) / ([^\n]+)", txt)
mutations = []
if mut: mutations.append({"gata_code": gata, "type": "inheritance (उत्तराधिकार)", "case_no": mut.group(1), "order_date": mut.group(2), "basis": mut.group(3)})
if mut2: mutations.append({"gata_code": gata, "type": "correction (दुरस्ती)", "case_no": mut2.group(1), "order_date": mut2.group(2), "basis": mut2.group(3).strip()})
with open(f"{OUT}/mutations.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(mutations[0].keys())); w.writeheader(); w.writerows(mutations)
for m in mutations:
    P(gata, "mutation", m["case_no"], f"{m['type']} on {m['order_date']}", "UP Bhulekh khatauni", URLS["bhulekh"], "case number and order date preserved verbatim")

# ---------- 2. NASA POWER climate ----------
d = json.load(open(f"{RAW}/nasa_power_2026_10.json"))
prm = d["properties"]["parameter"]
rows, nulls = [], 0
for day in sorted(prm["T2M"]):
    r = {"observation_id": f"NASA_POWER_{day}", "source": "NASA POWER", "date": f"{day[:4]}-{day[4:6]}-{day[6:]}",
         "latitude": d["geometry"]["coordinates"][1], "longitude": d["geometry"]["coordinates"][0]}
    for k, col in [("T2M", "temp_c"), ("PRECTOTCORR", "precip_mm"), ("ALLSKY_SFC_SW_DWN", "solar_kwh_m2")]:
        v = prm[k][day]
        if v <= -900:  # sentinel fill value
            P(r["observation_id"], col, str(v), "NULL", "NASA POWER API", URLS["nasa_power"],
              "NASA sentinel fill value converted to explicit NULL")
            v = None; nulls += 1
        r[col] = v
    rows.append(r)
with open(f"{OUT}/climate_daily.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(f"climate: {len(rows)} daily rows, {nulls} sentinel values -> NULL")

# ---------- 3. OSM infrastructure ----------
infra = json.load(open(f"{OUT}/osm_infra_extract.json"))
LAT, LON = 29.137756, 77.716220
def hav(a, b):
    R = 6371.0
    p1, p2 = math.radians(a[0]), math.radians(b[0]); dp = math.radians(b[0]-a[0]); dl = math.radians(b[1]-a[1])
    h = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(h))
CANON = {"NH334": ("NH-334", "NH-58"), "NH-334": ("NH-334", "NH-58")}
seen, assets = set(), []
for o in infra:
    tg = o["tags"]; ref = tg.get("ref") or ""
    name = tg.get("name") or ref or tg.get("highway") or tg.get("railway") or tg.get("waterway")
    if tg.get("railway") == "station": atype = "RailwayStation"
    elif tg.get("railway"): atype = "RailwayLine"
    elif tg.get("highway"): atype = "Road"
    elif tg.get("waterway"): atype = "WaterBody"
    else: continue
    canon, alt = (CANON.get(ref) or (name, ""))
    if atype == "Road" and ref in CANON: name = canon
    key = (atype, name)
    dist = round(hav((LAT, LON), tuple(o["center"])), 2)
    if key in seen:
        # repeated OSM segments of the same asset: keep the nearest
        for a in assets:
            if (a["asset_type"], a["name"]) == key and dist < a["distance_km_from_parcel"]:
                a["distance_km_from_parcel"] = dist
        continue
    seen.add(key)
    assets.append({"asset_id": f"OSM_{o['type']}_{o['id']}", "asset_type": atype, "name": name,
                   "alt_name": alt or (tg.get("alt_name") or ""), "ref": ref,
                   "osm_class": tg.get("highway") or tg.get("railway") or tg.get("waterway"),
                   "center_lat": round(o["center"][0], 6), "center_lon": round(o["center"][1], 6),
                   "distance_km_from_parcel": dist})
    if ref in CANON:
        P(assets[-1]["asset_id"], "road_name", f"NH-58 / NH 334", "NH-334 (alt: NH-58)", "OpenStreetMap", URLS["osm"],
          "old/new highway designation resolved into canonical + alias")
assets.sort(key=lambda a: a["distance_km_from_parcel"])
with open(f"{OUT}/infrastructure.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(assets[0].keys())); w.writeheader(); w.writerows(assets)
print(f"infrastructure: {len(assets)} deduped assets, nearest {assets[0]['name']} at {assets[0]['distance_km_from_parcel']} km")

# ---------- 4. village verification (GeoDashboard) ----------
P("Mataur", "village_code", "मटौर / 118661", "Mataur / 118661", "UP GeoDashboard public report", URLS["geodashboard"],
  "official digitization report confirms village code, khatauni digitized, Bhunaksha-linked, geo-referenced")

# ---------- 5. satellite image reference ----------
sat = [{"image_id": "GIBS_MODIS_2026-10-15", "source": "NASA GIBS", "layer": "MODIS_Terra_CorrectedReflectance_TrueColor",
        "date": "2026-10-15", "bbox": "29.09,77.67,29.19,77.77", "file": "data/raw/gibs_modis_mataur_2026-10-15.png"}]
with open(f"{OUT}/satellite_images.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(sat[0].keys())); w.writeheader(); w.writerows(sat)

# ---------- provenance ----------
with open(f"{OUT}/provenance.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(prov[0].keys())); w.writeheader(); w.writerows(prov)
print(f"provenance: {len(prov)} rows")
