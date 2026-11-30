#!/usr/bin/env python3
"""Render FeatureExtraction's covariate SQL for the solution's presets (docs/solution_v1-2/scope.md, W4.1; R9; W4b.7).

The characterization runs FeatureExtraction's own SQL, as Atlas does: `FeatureExtraction.createSql`
assembles the presets from its templates, and SqlRender translates the result to each dialect. Both
are Java and run here, offline, never in DSS. The output is checked in, like `cohort_scripts/`, and
the recipes only read it. The same presets are rendered in two modes (MODES):
- aggregated, one row per cohort and covariate, for the characterization:
  `solution/characterization/sql/<connection>/`;
- person, FeatureExtraction's non-aggregated mode, one row per cohort entry and covariate, for the
  patient-level extract (R9): `solution/characterization/sql/<connection>/person/`. Its scratch
  tables hold one analysis each (PERSON_TABLES), and its analysis and covariate ids are checked equal
  to the aggregated render's before anything is written.

Two analysis sets are rendered (RENDER_SETS), each into its own folder with its own MANIFEST.json and
NOTICE:
- `sql/`: the 11 presets built in W4–W4b.6 (BUILT_PRESETS), which the engine runs until W4b.9;
- `sql_next/`: the 35 analyses of OD-46 (ANALYSES), staged for W4b.9, which moves the engine onto
  them and retires `sql/`'s 11-analysis render. Its person mode is one construction per analysis
  (OD-51), under `<connection>/person/<analysis_id>/`, each with the one scratch table `cov_1`; the
  extract's recipe of each domain (OD-48) runs those of its chosen analyses. Before writing, the tool checks the 35
  against FeatureExtraction's own list of prespecified analyses, the ids of both modes against each
  other, and the 11 built analyses' covariate ids against `sql/`'s.

    python3 tools/render_feature_extraction.py --fetch   # download the pinned jars once (needs network)
    python3 tools/render_feature_extraction.py           # render and write the SQL files
    python3 tools/render_feature_extraction.py --check   # exit 1 unless a rerun gives the same bytes

Needs Java 11 or later. The jars live in `~/.cache/bs-rwe-assets/jars/` (or `$BS_RWE_JAR_DIR`), are
pinned by SHA-256 and are never committed.

Placeholders left in the SQL, filled at run time:
- `@cdm_database_schema.<table>`: every OMOP table, vocabulary included, as FeatureExtraction writes
  it. This is a fixed token of the solution's own SQL, not a naming the user chooses: the engine
  replaces each with the resolved name of the project dataset of that table, whatever the
  `cohort_script_table_naming` setting (which describes only the uploaded cohort scripts) says. A
  bare table name could not be replaced safely, since the SQL also uses table names as aliases
  (`person.person_id`);
- `@characterization_cohort` (aggregated): the table of cohorts to characterize (subject_id,
  cohort_definition_id, cohort_start_date, cohort_end_date), all of whose cohorts are characterized;
- `@extraction_cohort` (person): the table of cohort entries to extract, with the same columns plus
  `row_id`, one per entry, which the SQL writes in place of the entry;
- Databricks only: `@temp_database_schema.<session><name>`, the scratch tables (R6), as in Atlas's
  Databricks exports. Snowflake and Redshift use session temporary tables.
"""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "solution", "characterization", "sql")
LAUNCHER = os.path.join(ROOT, "tools", "feature_extraction", "Render.java")
JAR_DIR = os.environ.get("BS_RWE_JAR_DIR", os.path.expanduser("~/.cache/bs-rwe-assets/jars"))

FEATURE_EXTRACTION = "3.14.0"
SQL_RENDER = "1.19.7"
JARS = [  # (file, source, SHA-256)
    ("featureExtraction-3.14.0.jar",
     "https://raw.githubusercontent.com/OHDSI/FeatureExtraction/v3.14.0/inst/java/featureExtraction-3.14.0.jar",
     "148c135b5461287933e45215d633318bd0a81778989061930bcde3604096ccd5"),
    ("json-20231013.jar",
     "https://raw.githubusercontent.com/OHDSI/FeatureExtraction/v3.14.0/inst/java/json-20231013.jar",
     "0f18192df289114e17aa1a0d0a7f8372cc9f5c7e4f7e39adcf8906fe714fa7d3"),
    ("SqlRender-1.19.7.jar",
     "https://raw.githubusercontent.com/OHDSI/SqlRender/v1.19.7/inst/java/SqlRender.jar",
     "dc152542636e6f48d689a17b71cce31ce2d77160b76ce599b76f1e06a7e4d211"),
]

# OD-06 (owner, 2026-11-24; visits long-term only, 2026-11-25; any-time-prior dropped,
# 2026-11-25: the population has exactly one year of history, so any-time-prior equals long-term for
# it and inflates every cohort against it). Built in W4–W4b.6; rendered into `sql/` until W4b.9.
BUILT_PRESETS = [
    "DemographicsGender", "DemographicsRace", "DemographicsAge", "DemographicsAgeGroup",
    "DemographicsTimeInCohort", "DemographicsPriorObservationTime", "DemographicsPostObservationTime",
    "CharlsonIndex",
    "ConditionGroupEraLongTerm", "DrugGroupEraLongTerm",
    "VisitConceptCountLongTerm",
]
# OD-46 (owner, 2026-11-30): FeatureExtraction 3.14.0's 29 default analyses plus the non-default 2, 8,
# 9, 10, 923 and 925, as (analysis id, FeatureExtraction analysis name, extract domain of OD-48).
# Any time prior stays dropped (OD-06). Checked against PrespecAnalyses.csv inside the pinned jar.
ANALYSES = [
    (1, "DemographicsGender", "demographics"), (2, "DemographicsAge", "demographics"),
    (3, "DemographicsAgeGroup", "demographics"), (4, "DemographicsRace", "demographics"),
    (5, "DemographicsEthnicity", "demographics"), (6, "DemographicsIndexYear", "demographics"),
    (7, "DemographicsIndexMonth", "demographics"), (8, "DemographicsPriorObservationTime", "demographics"),
    (9, "DemographicsPostObservationTime", "demographics"), (10, "DemographicsTimeInCohort", "demographics"),
    (210, "ConditionGroupEraLongTerm", "condition"), (212, "ConditionGroupEraShortTerm", "condition"),
    (410, "DrugGroupEraLongTerm", "drug"), (412, "DrugGroupEraShortTerm", "drug"),
    (413, "DrugGroupEraOverlapping", "drug"),
    (502, "ProcedureOccurrenceLongTerm", "procedure"), (504, "ProcedureOccurrenceShortTerm", "procedure"),
    (602, "DeviceExposureLongTerm", "device"), (604, "DeviceExposureShortTerm", "device"),
    (702, "MeasurementLongTerm", "measurement"), (704, "MeasurementShortTerm", "measurement"),
    (710, "MeasurementRangeGroupLongTerm", "measurement"), (712, "MeasurementRangeGroupShortTerm", "measurement"),
    (714, "MeasurementValueAsConceptLongTerm", "measurement"),
    (716, "MeasurementValueAsConceptShortTerm", "measurement"),
    (802, "ObservationLongTerm", "observation"), (804, "ObservationShortTerm", "observation"),
    (806, "ObservationValueAsConceptLongTerm", "observation"),
    (808, "ObservationValueAsConceptShortTerm", "observation"),
    (901, "CharlsonIndex", "risk_score"), (902, "Dcsi", "risk_score"), (903, "Chads2", "risk_score"),
    (904, "Chads2Vasc", "risk_score"),
    (923, "VisitConceptCountLongTerm", "visit"), (925, "VisitConceptCountShortTerm", "visit"),
]
PRESETS = [name for _, name, _ in ANALYSES]
# OD-48: the extract's domains, in the order of its datasets and Setup tiles.
DOMAINS = ["demographics", "condition", "drug", "procedure", "device", "measurement", "observation",
           "risk_score", "visit"]
DOMAIN_ANALYSES = {d: [a for a, _, domain in ANALYSES if domain == d] for d in DOMAINS}
# OD-46: the analyses v1.2 runs that FeatureExtraction does not switch on by default.
NON_DEFAULT = [2, 8, 9, 10, 923, 925]
WINDOWS = {"longTermStartDays": -365, "mediumTermStartDays": -180, "shortTermStartDays": -30, "endDays": 0}

CDM_SCHEMA = "@cdm_database_schema"
SESSION_ID = "rwdfeatx"  # fixed, so the scratch table names (and the files) are reproducible
# Connection type (folder) -> SqlRender dialect, with the temp emulation schema where tables are real.
DIALECTS = {"snowflake": "snowflake", "databricks": "spark=@temp_database_schema", "redshift": "redshift"}
# createSql part -> file
PARTS = {
    "sqlConstruction": "construction.sql",
    "sqlQueryFeatures": "query_covariates.sql",
    "sqlQueryContinuousFeatures": "query_covariates_continuous.sql",
    "sqlQueryFeatureRef": "query_covariate_ref.sql",
    "sqlQueryAnalysisRef": "query_analysis_ref.sql",
    "sqlCleanup": "cleanup.sql",
}
# The non-aggregated mode has no continuous query: binary and continuous rows share the columns
# row_id, covariate_id, covariate_value.
PERSON_PARTS = {part: name for part, name in PARTS.items() if part != "sqlQueryContinuousFeatures"}
# Mode -> how createSql is called, where its files go (under each connection folder), its cohort table.
MODES = {
    "aggregated": {"aggregated": True, "row_id_field": "subject_id", "cohort_table": "@characterization_cohort",
                   "subfolder": "", "files": PARTS},
    "person": {"aggregated": False, "row_id_field": "row_id", "cohort_table": "@extraction_cohort",
               "subfolder": "person", "files": PERSON_PARTS},
}
# Person mode: the scratch table holding each analysis's rows (R9), by its bare name. The extract
# writes each preset's dataset from its table; the render fails if FeatureExtraction lays them out
# differently. Snowflake and Databricks prefix the name with SESSION_ID; Redshift keeps `#cov_N`.
PERSON_TABLES = {"cov_1": 210, "cov_2": 10, "cov_3": 1, "cov_4": 4, "cov_5": 9, "cov_6": 923, "cov_7": 901,
                 "cov_8": 3, "cov_9": 2, "cov_10": 8, "cov_11": 410}
# Person mode in `sql_next/` (OD-51): one construction per analysis, whose one scratch table is
# `cov_1`, and the OMOP tables each reads. `concept_relationship` (902, DCSI) becomes mandatory by
# OD-50; W4b.9 adds it to MANDATORY_VOCABULARY.
ANALYSIS_SCRATCH_TABLE = "cov_1"
ANALYSIS_TABLES = {
    1: ["concept", "person"], 2: ["person"], 3: ["person"], 4: ["concept", "person"], 5: ["concept", "person"],
    6: ["person"], 7: ["person"], 8: ["observation_period"], 9: ["observation_period"], 10: [],
    210: ["concept", "concept_ancestor", "condition_era"], 212: ["concept", "concept_ancestor", "condition_era"],
    410: ["concept", "concept_ancestor", "drug_era"], 412: ["concept", "concept_ancestor", "drug_era"],
    413: ["concept", "concept_ancestor", "drug_era"],
    502: ["concept", "procedure_occurrence"], 504: ["concept", "procedure_occurrence"],
    602: ["concept", "device_exposure"], 604: ["concept", "device_exposure"],
    702: ["concept", "measurement"], 704: ["concept", "measurement"], 710: ["concept", "measurement"],
    712: ["concept", "measurement"], 714: ["concept", "measurement"], 716: ["concept", "measurement"],
    802: ["concept", "observation"], 804: ["concept", "observation"], 806: ["concept", "observation"],
    808: ["concept", "observation"],
    901: ["concept_ancestor", "condition_era"], 902: ["concept", "concept_relationship", "condition_era"],
    903: ["concept_ancestor", "condition_era", "person"], 904: ["concept", "concept_ancestor", "condition_era", "person"],
    923: ["concept", "visit_occurrence"], 925: ["concept", "visit_occurrence"],
}
# What is rendered where: folder under solution/characterization -> analysis set and person layout
# ("flat": one person construction; "analysis": one per analysis, `person/<analysis_id>/`, OD-51).
RENDER_SETS = {
    "sql": {"presets": BUILT_PRESETS, "person_layout": "flat"},
    "sql_next": {"presets": PRESETS, "person_layout": "analysis"},
}
CHARACTERIZATION_DIR = os.path.dirname(OUT_DIR)
HEADER = ("-- Generated by tools/render_feature_extraction.py from FeatureExtraction %s and SqlRender %s\n"
          "-- (Apache-2.0, see %sNOTICE) for %s. Do not edit; rerun the tool.\n")
NOTICE = """FeatureExtraction SQL rendered for the RWD Cohort Discovery solution

The SQL files in this folder are generated by tools/render_feature_extraction.py from the SQL
templates of FeatureExtraction %s (https://github.com/OHDSI/FeatureExtraction) and translated with
SqlRender %s (https://github.com/OHDSI/SqlRender). Both are Copyright Observational Health Data
Sciences and Informatics and licensed under the Apache License, Version 2.0:
https://www.apache.org/licenses/LICENSE-2.0

Changes: the templates are rendered for the presets listed in MANIFEST.json, in the modes listed
there (aggregated, and non-aggregated in the person/ folders), with the placeholders described there
left for the solution to fill, and translated to each folder's dialect.
""" % (FEATURE_EXTRACTION, SQL_RENDER)


def settings(presets=BUILT_PRESETS):
    """FeatureExtraction's covariate settings, as its R function createCovariateSettings writes them."""
    value = {"temporal": False, "temporalSequence": False}
    value.update({name: True for name in presets})
    value.update(WINDOWS)
    value.update({"includedCovariateConceptIds": [], "addDescendantsToInclude": False,
                  "excludedCovariateConceptIds": [], "addDescendantsToExclude": False,
                  "includedCovariateIds": []})
    return value


def sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def jar_paths(fetch=False):
    paths = []
    for name, url, digest in JARS:
        path = os.path.join(JAR_DIR, name)
        if not os.path.exists(path):
            if not fetch:
                raise SystemExit("%s is missing; run with --fetch to download the pinned jars" % path)
            os.makedirs(JAR_DIR, exist_ok=True)
            with urllib.request.urlopen(url) as response, open(path + ".part", "wb") as fh:
                shutil.copyfileobj(response, fh)
            os.replace(path + ".part", path)
        if sha256(path) != digest:
            raise SystemExit("%s does not match its pinned SHA-256; delete it and run --fetch" % path)
        paths.append(path)
    return paths


def prespecified(jars):
    """{analysis id: (name, is default)} from PrespecAnalyses.csv inside the pinned FeatureExtraction jar."""
    with zipfile.ZipFile(jars[0]) as jar:
        text = jar.read("inst/csv/PrespecAnalyses.csv").decode("utf-8")
    return {int(r["analysisId"]): (r["analysisName"], r["isDefault"].strip().upper() == "TRUE")
            for r in csv.DictReader(io.StringIO(text))}


def check_analyses(jars):
    """Fail unless ANALYSES is FeatureExtraction's defaults plus NON_DEFAULT, by its ids and names (OD-46)."""
    known = prespecified(jars)
    for analysis_id, name, _ in ANALYSES:
        if known.get(analysis_id, (None,))[0] != name:
            raise SystemExit("analysis %d is %r in FeatureExtraction, not %r" % (analysis_id, known.get(analysis_id), name))
    defaults = sorted(a for a, (_, default) in known.items() if default)
    if sorted(a for a, _, _ in ANALYSES) != sorted(defaults + NON_DEFAULT):
        raise SystemExit("ANALYSES is not FeatureExtraction's %d defaults plus %s" % (len(defaults), NON_DEFAULT))
    if sorted(d for _, _, d in ANALYSES if d not in DOMAINS) or sorted(set(BUILT_PRESETS) - set(PRESETS)):
        raise SystemExit("ANALYSES names an unknown domain, or leaves out a built preset")


def render(jars, mode="aggregated", presets=BUILT_PRESETS, subfolder=None):
    """{folder relative to the set's folder: {file name: SQL}} from one run of the Java launcher in
    `mode` for `presets`. `subfolder` replaces the mode's own (person/<domain> for one domain)."""
    spec_mode = MODES[mode]
    subfolder = spec_mode["subfolder"] if subfolder is None else subfolder
    with tempfile.TemporaryDirectory() as tmp:
        settings_path = os.path.join(tmp, "settings.json")
        with open(settings_path, "w") as fh:
            json.dump(settings(presets), fh)
        cmd = ["java", "-cp", os.pathsep.join(jars), LAUNCHER, settings_path,
               "true" if spec_mode["aggregated"] else "false", spec_mode["row_id_field"],
               ",".join(spec_mode["files"]), spec_mode["cohort_table"], CDM_SCHEMA, SESSION_ID] + list(DIALECTS.values())
        done = subprocess.run(cmd, capture_output=True, text=True)
    if done.returncode != 0:
        raise SystemExit("rendering failed:\n" + done.stderr)
    out = json.loads(done.stdout)
    files = {}
    for folder, spec in DIALECTS.items():
        dialect = spec.split("=")[0]
        target = os.path.join(folder, subfolder) if subfolder else folder
        files[target] = {spec_mode["files"][part]: HEADER % (FEATURE_EXTRACTION, SQL_RENDER, "../" * (target.count(os.sep) + 1), target)
                         + sql.replace("\r\n", "\n").strip() + "\n" for part, sql in out[dialect].items()}
    return files


_COVARIATE_ID = re.compile(r"([^\n]*\b1000\s*\+\s*\d+[^\n]*?)\s+AS\s+covariate_id\b", re.I)
_ANALYSIS_ID = re.compile(r"INSERT\s+INTO\s+\S*analysis_ref\s*\(.*?SELECT\s+(\d+)\s+AS\s+analysis_id", re.I | re.S)


def id_signature(construction):
    """(covariate id expressions, analysis ids), in order, of a construction script. Two renders
    with the same signature write the same analysis and covariate ids."""
    expressions = [" ".join(e.split()) for e in _COVARIATE_ID.findall(construction)]
    return expressions, [int(a) for a in _ANALYSIS_ID.findall(construction)]


def person_tables(construction):
    """{scratch table: analysis id} of a person-mode construction script: each `cov_N` table is
    created, then its analysis registered, before the next one."""
    found = {}
    pattern = re.compile(r"CREATE\s+(?:TEMP\s+)?TABLE\s+(?:#|@temp_database_schema\.)?(?:%s)?(cov_\d+)\b" % SESSION_ID, re.I)
    starts = [(m.start(), m.group(1).lower()) for m in pattern.finditer(construction)]
    for (start, table), (end, _) in zip(starts, starts[1:] + [(len(construction), None)]):
        ids = _ANALYSIS_ID.findall(construction[start:end])
        if len(ids) != 1:
            raise SystemExit("person mode: %s registers %d analyses, not one" % (table, len(ids)))
        found[table] = int(ids[0])
    return found


def ids_by_analysis(construction):
    """{analysis id: sorted covariate id expressions} of a construction script."""
    found = {}
    for expression in id_signature(construction)[0]:
        analysis_id = int(re.search(r"\b1000\s*\+\s*(\d+)", expression).group(1))
        found.setdefault(analysis_id, []).append(expression)
    return {a: sorted(e) for a, e in found.items()}


def omop_tables(sql):
    return sorted(set(re.findall(r"@cdm_database_schema\.(\w+)", sql)))


def check_modes(files):
    """Fail unless each dialect's person render writes the aggregated render's ids, with one
    analysis per scratch table as PERSON_TABLES says (R9). `files`: one flat set, keyed by path in it."""
    for folder in DIALECTS:
        aggregated = files[os.path.join(folder, PARTS["sqlConstruction"])]
        person = files[os.path.join(folder, "person", PERSON_PARTS["sqlConstruction"])]
        if id_signature(person) != id_signature(aggregated):
            raise SystemExit("%s: the person render's analysis or covariate ids differ from the aggregated render's" % folder)
        if person_tables(person) != PERSON_TABLES:
            raise SystemExit("%s: person-mode scratch tables %s, expected %s" % (folder, person_tables(person), PERSON_TABLES))


def check_analysis_files(files, built):
    """Fail unless, in each dialect of the per-analysis set (`files`, keyed by path in it), the
    analyses' person constructions together write exactly the aggregated render's ids, each holds
    its own analysis in `cov_1` and reads the OMOP tables recorded, and the 11 built analyses keep
    the covariate ids of the flat set (`built`) (OD-46, OD-51; W4b.7)."""
    for folder in DIALECTS:
        aggregated = files[os.path.join(folder, PARTS["sqlConstruction"])]
        expressions, analyses = [], []
        for analysis_id, _, _ in ANALYSES:
            person = files[os.path.join(folder, "person", str(analysis_id), PERSON_PARTS["sqlConstruction"])]
            signature = id_signature(person)
            expressions += signature[0]
            analyses += signature[1]
            if person_tables(person) != {ANALYSIS_SCRATCH_TABLE: analysis_id}:
                raise SystemExit("%s/%d: scratch tables %s, expected %s: %d"
                                 % (folder, analysis_id, person_tables(person), ANALYSIS_SCRATCH_TABLE, analysis_id))
            if omop_tables(person) != ANALYSIS_TABLES[analysis_id]:
                raise SystemExit("%s/%d: reads %s, expected %s"
                                 % (folder, analysis_id, omop_tables(person), ANALYSIS_TABLES[analysis_id]))
        whole = id_signature(aggregated)
        if sorted(expressions) != sorted(whole[0]) or sorted(analyses) != sorted(whole[1]):
            raise SystemExit("%s: the analyses' person renders do not write the aggregated render's ids" % folder)
        if sorted(analyses) != sorted(a for a, _, _ in ANALYSES):
            raise SystemExit("%s: the render's analyses are not ANALYSES" % folder)
        old = ids_by_analysis(built[os.path.join(folder, PARTS["sqlConstruction"])])
        new = ids_by_analysis(aggregated)
        changed = sorted(a for a in old if new.get(a) != old[a])
        if changed:
            raise SystemExit("%s: the covariate ids of built analyses %s changed" % (folder, changed))


def manifest(set_folder="sql"):
    spec = RENDER_SETS[set_folder]
    value = {
        "feature_extraction": FEATURE_EXTRACTION, "sql_render": SQL_RENDER,
        "jars": {name: digest for name, _, digest in JARS},
        "presets": spec["presets"], "settings": settings(spec["presets"]),
        "min_characterization_mean": 0, "min_characterization_count": 0,
        "placeholders": {"cdm_database_schema": CDM_SCHEMA + " (every OMOP table; fixed, not the user's naming)",
                         "temp_database_schema": "@temp_database_schema (databricks only)",
                         "session_id": SESSION_ID},
        "dialects": DIALECTS,
        "modes": {
            "aggregated": dict(MODES["aggregated"], folder="<connection>/",
                               rows="one per cohort and covariate (characterization)"),
            "person": dict(MODES["person"], folder="<connection>/person/",
                           rows="one per cohort entry (row_id) and covariate (patient-level extract, R9)",
                           scratch_tables=PERSON_TABLES),
        },
    }
    if spec["person_layout"] == "analysis":
        value["status"] = "staged for W4b.9, which moves the engine onto it and retires sql/ (OD-46, OD-48, OD-51)"
        value["analyses"] = [{"analysis_id": a, "name": n, "domain": d, "default": a not in NON_DEFAULT,
                              "omop_tables": ANALYSIS_TABLES[a]} for a, n, d in ANALYSES]
        person = value["modes"]["person"]
        del person["scratch_tables"]
        person.update(subfolder="person/<analysis_id>", folder="<connection>/person/<analysis_id>/",
                      scratch_table=ANALYSIS_SCRATCH_TABLE, domains=DOMAIN_ANALYSES)
    return value


def render_set(jars, set_folder):
    """{path relative to the set's folder: text} for one entry of RENDER_SETS."""
    spec = RENDER_SETS[set_folder]
    out = {"NOTICE": NOTICE, "MANIFEST.json": json.dumps(manifest(set_folder), indent=1) + "\n"}
    runs = [("aggregated", spec["presets"], None)]
    if spec["person_layout"] == "flat":
        runs.append(("person", spec["presets"], None))
    else:
        runs += [("person", [n], os.path.join("person", str(a))) for a, n, _ in ANALYSES]
    for mode, presets, subfolder in runs:
        for folder, parts in render(jars, mode, presets, subfolder).items():
            for name, text in parts.items():
                out[os.path.join(folder, name)] = text
    return out


def expected_files(jars):
    """{path relative to solution/characterization: text} for everything the tool writes."""
    check_analyses(jars)
    sets = {folder: render_set(jars, folder) for folder in RENDER_SETS}
    check_modes(sets["sql"])
    check_analysis_files(sets["sql_next"], sets["sql"])
    return {os.path.join(folder, rel): text for folder, files in sets.items() for rel, text in files.items()}


def read_raw(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--fetch", action="store_true", help="download missing pinned jars, then render")
    mode.add_argument("--check", action="store_true", help="exit 1 unless the checked-in files match a rerun")
    args = ap.parse_args(argv)
    files = expected_files(jar_paths(fetch=args.fetch))
    if args.check:
        differ = []
        for rel, text in sorted(files.items()):
            path = os.path.join(CHARACTERIZATION_DIR, rel)
            if not os.path.exists(path) or read_raw(path) != text:
                differ.append(rel)
        print("\n".join("differs: " + d for d in differ) or "the rendered SQL matches a rerun (%d files)" % len(files))
        return 1 if differ else 0
    for rel, text in sorted(files.items()):
        path = os.path.join(CHARACTERIZATION_DIR, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
    print("wrote %d files to %s" % (len(files), os.path.relpath(CHARACTERIZATION_DIR, ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
