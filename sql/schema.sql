-- Heuro challenge canonical schema, PostgreSQL 15+ / PostGIS 3+
-- (a runnable SQLite mirror is created by scripts/load_sqlite.py; see README)
CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE administrative_unit (
    unit_type   text NOT NULL CHECK (unit_type IN ('state','district','tehsil','village')),
    code        text NOT NULL,
    name_latin  text NOT NULL,
    name_devanagari text,
    parent_code text,
    PRIMARY KEY (unit_type, code)
);

CREATE TABLE parcel (
    parcel_id   text PRIMARY KEY,          -- P_<village_code>_<khasra_no>
    khasra_no   text NOT NULL,
    khata_no    text NOT NULL,
    gata_code   text NOT NULL UNIQUE,      -- 16-digit BhuNaksha unique plot code
    village_code text NOT NULL REFERENCES administrative_unit(code),
    area_ha     numeric(10,6) NOT NULL,
    area_unit   text NOT NULL DEFAULT 'hectare',
    land_category text,
    agri_year   text,
    centroid    geography(Point, 4326),    -- pre-verified study-area centroid
    geom        geometry(MultiPolygon, 4326), -- NULL: BhuNaksha exposes no public vector API (see README)
    geometry_status text NOT NULL
);

CREATE TABLE owner (
    owner_id    text PRIMARY KEY,
    owner_name_latin text NOT NULL,
    owner_name_devanagari text NOT NULL,
    guardian_latin text,
    guardian_devanagari text,
    residence   text,
    owner_type  text NOT NULL              -- individual | individual_minor_under_guardianship
);

CREATE TABLE ownership (                     -- parcel <-> owner with recorded share
    gata_code   text NOT NULL REFERENCES parcel(gata_code),
    owner_id    text NOT NULL REFERENCES owner(owner_id),
    share_fraction text NOT NULL,          -- verbatim, e.g. 21/250
    share_pct   numeric(6,3),
    share_area_ha numeric(10,6),
    PRIMARY KEY (gata_code, owner_id)
);

CREATE TABLE mutation (                      -- succession / correction orders touching the parcel
    id          serial PRIMARY KEY,
    gata_code   text NOT NULL REFERENCES parcel(gata_code),
    mutation_type text NOT NULL,
    case_no     text NOT NULL,
    order_date  date,
    basis       text
);

CREATE TABLE infrastructure (
    asset_id    text PRIMARY KEY,          -- OSM_<type>_<osm_id>
    asset_type  text NOT NULL,             -- Road | RailwayStation | RailwayLine | WaterBody
    name        text NOT NULL,
    alt_name    text,
    ref         text,
    osm_class   text,
    center      geography(Point, 4326),
    distance_km_from_parcel numeric(6,2)
);

CREATE TABLE climate_observation (
    observation_id text PRIMARY KEY,       -- NASA_POWER_YYYYMMDD
    source      text NOT NULL,
    obs_date    date NOT NULL,
    latitude    numeric(8,5),
    longitude   numeric(8,5),
    temp_c      numeric(5,2),              -- NULL where NASA sentinel -999 appeared
    precip_mm   numeric(6,2),
    solar_kwh_m2 numeric(6,3)
);

CREATE TABLE satellite_image (
    image_id    text PRIMARY KEY,
    source      text NOT NULL,
    layer       text NOT NULL,
    image_date  date,
    bbox        text,
    file_path   text
);

CREATE TABLE provenance (
    id          serial PRIMARY KEY,
    entity      text NOT NULL,
    field       text NOT NULL,
    original_value text,
    normalized_value text,
    source      text NOT NULL,
    source_url  text,
    access_date date NOT NULL,
    rule        text
);

-- knowledge-graph edge store: every fact as subject-predicate-object
CREATE TABLE kg_edge (
    id          serial PRIMARY KEY,
    subject     text NOT NULL,
    predicate   text NOT NULL,             -- owned_by | located_in | near | has_climate_observation | observed_in | has_mutation
    object      text NOT NULL,
    evidence    text                       -- table/query the edge was derived from
);
