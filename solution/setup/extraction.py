"""Which cohorts and analyses to extract patient-level covariates for (docs/solution_v1-2/scope.md, R9).

The "Choose Patient Covariates" tiles, the "Extraction batch" tile and the extract's recipes all use
these definitions and rules; the recipes repeat every check and are the authority, as for the
characterization.

- The 35 analyses of OD-46, each in one of the nine domains of OD-48 (ANALYSES, DOMAINS). Each
  domain's Setup tile saves its chosen analyses to `extraction_analyses_<domain>`; a tile never
  saved gives the Part 3 set of OD-49 (DEFAULT_SELECTION).
- One row per cohort whose latest build succeeded, with its extraction status and the analyses
  already extracted for it. There is no population row: an extract is requested for the cohorts of
  a study.
- Nothing is ticked by default (R9 decision 1: on request).
- "Save batch" copies the current choice of analyses into every entry of the batch, so a tile
  changed after saving does not change the run. An analysis already extracted for a ticked cohort is
  redone only with *Replace*; adding an analysis to an extracted cohort needs none.
- Each domain recipe logs one row per cohort it ran, in `patient_cov_log_<domain>`; `patient_cov_log`
  stacks the nine (OD-58). An analysis counts as extracted for a cohort once a SUCCESS row of its
  domain lists it.
- Each saved entry carries when it was saved. An analysis of an entry is pending until its domain
  logs SUCCESS for it at or after that time; the entry expires when none is left. So nothing clears
  the batch, and a run after a failure redoes only the domains that failed. The saved time also
  guards against an open Setup page writing its old copy of the project variables back while a
  scenario it started runs (`solution.setup.characterization`).

Pure apart from what it imports from `characterization` (itself pure but for `imported_at`), so
`tools/app_manifest.py` inlines it into the tile. Its top-level names must not repeat
characterization's: the inliner puts both in one namespace and refuses a shared name.
"""
from solution.setup.batch import as_int, batch_errors, latest_by_id
from solution.setup.characterization import SUCCESS, utc_timestamp

EXTRACTION_SUBMISSION = "extraction_submission"
EXTRACTION_LOG_COLUMNS = {"run_timestamp": "RUN_TIMESTAMP", "id": "COHORT_DEFINITION_ID",
                          "build_timestamp": "BUILD_TIMESTAMP", "domain": "DOMAIN", "analyses": "ANALYSIS_IDS",
                          "count": "ENTRY_COUNT", "rows": "ROW_COUNT", "status": "STATUS"}

# OD-48: the extract's domains, in the order of their datasets and Setup tiles (equal to
# solution.variables.EXTRACTION_DOMAINS), with the label of each tile.
DOMAINS = ["demographics", "condition", "drug", "procedure", "device", "measurement", "observation",
           "risk_score", "visit"]
DOMAIN_LABELS = {"demographics": "Demographics", "condition": "Conditions", "drug": "Drugs",
                 "procedure": "Procedures", "device": "Devices", "measurement": "Measurements",
                 "observation": "Observations", "risk_score": "Risk scores", "visit": "Visits"}
# OD-46: (analysis id, label in the Setup tile, domain). Long term is the 365 days up to and including
# the index date, short term the 30 days (MANIFEST.json, settings). Checked against MANIFEST.json.
ANALYSES = [
    (1, "Gender (1)", "demographics"), (2, "Age at index (2)", "demographics"),
    (3, "Age group, 5 years (3)", "demographics"), (4, "Race (4)", "demographics"),
    (5, "Ethnicity (5)", "demographics"), (6, "Index year (6)", "demographics"),
    (7, "Index month (7)", "demographics"), (8, "Observation time before index (8)", "demographics"),
    (9, "Observation time after index (9)", "demographics"), (10, "Time in cohort (10)", "demographics"),
    (210, "Condition groups, 365 days before index (210)", "condition"),
    (212, "Condition groups, 30 days before index (212)", "condition"),
    (410, "Drug groups, 365 days before index (410)", "drug"),
    (412, "Drug groups, 30 days before index (412)", "drug"),
    (413, "Drug groups overlapping the index date (413)", "drug"),
    (502, "Procedures, 365 days before index (502)", "procedure"),
    (504, "Procedures, 30 days before index (504)", "procedure"),
    (602, "Devices, 365 days before index (602)", "device"),
    (604, "Devices, 30 days before index (604)", "device"),
    (702, "Measurements, 365 days before index (702)", "measurement"),
    (704, "Measurements, 30 days before index (704)", "measurement"),
    (710, "Measurement range groups (below, within, above normal), 365 days before index (710)", "measurement"),
    (712, "Measurement range groups (below, within, above normal), 30 days before index (712)", "measurement"),
    (714, "Measurement values as concepts, 365 days before index (714)", "measurement"),
    (716, "Measurement values as concepts, 30 days before index (716)", "measurement"),
    (802, "Observations, 365 days before index (802)", "observation"),
    (804, "Observations, 30 days before index (804)", "observation"),
    (806, "Observation values as concepts, 365 days before index (806)", "observation"),
    (808, "Observation values as concepts, 30 days before index (808)", "observation"),
    (901, "Charlson comorbidity index, Romano adaptation (901)", "risk_score"),
    (902, "Diabetes Complications Severity Index, DCSI (902)", "risk_score"),
    (903, "CHADS2 (903)", "risk_score"), (904, "CHA2DS2-VASc (904)", "risk_score"),
    (923, "Visit counts by visit type, 365 days before index (923)", "visit"),
    (925, "Visit counts by visit type, 30 days before index (925)", "visit"),
]
ANALYSIS_DOMAIN = {analysis_id: domain for analysis_id, _, domain in ANALYSES}
# OD-49: what each domain tile starts with, the Part 3 set.
DEFAULT_SELECTION = {"demographics": [1, 2, 9], "condition": [210], "drug": [410], "procedure": [], "device": [],
                     "measurement": [], "observation": [], "risk_score": [901], "visit": [923, 925]}

NOT_EXTRACTED, EXTRACTION_IN_BATCH, EXTRACTED = "not extracted", "in batch", "extracted"
REBUILT_SINCE_EXTRACTED, REIMPORTED_SINCE_EXTRACTED, EXTRACTION_FAILED = \
    "rebuilt since extracted", "data re-imported since extracted", "extraction failed"
EXTRACTION_STATUS_LABELS = {
    NOT_EXTRACTED: "Not extracted", EXTRACTION_IN_BATCH: "In batch, not run yet", EXTRACTED: "Extracted",
    REBUILT_SINCE_EXTRACTED: "Rebuilt since extracted",
    REIMPORTED_SINCE_EXTRACTED: "Data re-imported since extracted", EXTRACTION_FAILED: "Extraction failed"}


def selection_key(domain):
    """The project variable of one domain's Setup tile."""
    return "extraction_analyses_" + domain


def analysis_ids(value):
    """Analysis ids from a selection or a log cell: a list (the tile saves strings) or "1,2,9"."""
    if value is None:
        return []
    items = value.split(",") if isinstance(value, str) else value
    ids = [as_int(item) for item in items]
    return sorted({i for i in ids if i is not None})


def chosen_analyses(setting):
    """The analysis ids chosen in the nine tiles, sorted. setting(key) returns a project variable or
    None when unset; an unset tile gives its OD-49 default, an emptied one nothing. Ids outside the
    tile's domain are ignored."""
    chosen = set()
    for domain in DOMAINS:
        value = setting(selection_key(domain))
        for analysis_id in analysis_ids(DEFAULT_SELECTION[domain] if value is None else value):
            if ANALYSIS_DOMAIN.get(analysis_id) == domain:
                chosen.add(analysis_id)
    return sorted(chosen)


def domain_selection(selection, domain):
    """{cohort id: its chosen analyses in `domain`} for the cohorts with any there."""
    found = {}
    for cohort_id, ids in (selection or {}).items():
        mine = [a for a in analysis_ids(ids) if ANALYSIS_DOMAIN.get(a) == domain]
        if mine:
            found[int(cohort_id)] = mine
    return found


def _run_succeeded(log):
    return str(log.get("status") or "").upper() == SUCCESS


def extracted_analyses(extraction_logs):
    """{cohort id: sorted analysis ids} that a SUCCESS log row lists."""
    found = {}
    for log in extraction_logs or []:
        cohort_id = as_int(log.get("id"))
        if cohort_id is not None and _run_succeeded(log):
            found.setdefault(cohort_id, set()).update(analysis_ids(log.get("analyses")))
    return {cohort_id: sorted(ids) for cohort_id, ids in found.items()}


def latest_domain_logs(extraction_logs):
    """{cohort id: {domain: its latest log row}}."""
    found = {}
    for log in sorted(extraction_logs or [], key=lambda r: str(r.get("run_timestamp") or "")):
        cohort_id = as_int(log.get("id"))
        if cohort_id is not None:
            found.setdefault(cohort_id, {})[str(log.get("domain") or "")] = log
    return found


def extraction_batch_ids(definitions, build_logs, extraction_logs):
    """(built ids, {cohort id: extracted analyses}): registered cohorts whose latest build succeeded,
    and what each cohort has extracted. What `validate_extraction` and `selected_extraction` check
    against."""
    registered = {as_int(d.get("id")) for d in definitions}
    built = sorted(i for i, log in latest_by_id(build_logs).items()
                   if _run_succeeded(log) and i in registered and i >= 0)
    return built, extracted_analyses(extraction_logs)


def pending_analyses(entry, extraction_logs):
    """The analyses of a saved entry not yet logged SUCCESS for its cohort at or after it was saved."""
    cohort_id, saved = as_int(entry.get("id")), str(entry.get("saved") or "")
    done = set()
    for log in extraction_logs or []:
        if as_int(log.get("id")) == cohort_id and _run_succeeded(log) and \
                str(log.get("run_timestamp") or "") >= saved:
            done.update(analysis_ids(log.get("analyses")))
    return [a for a in analysis_ids(entry.get("analyses")) if a not in done]


def live_extraction_submission(submission, extraction_logs, domain=None):
    """The saved entries with analyses still pending, each with only those (and only `domain`'s, when
    given). An entry saved before entries carried analyses has none, and is dropped."""
    live = []
    for entry in submission or []:
        pending = [a for a in pending_analyses(entry, extraction_logs)
                   if domain is None or ANALYSIS_DOMAIN.get(a) == domain]
        if pending:
            live.append(dict(entry, analyses=pending))
    return live


def overlapping_ids(extracted, chosen):
    """Cohorts that already hold one of the `chosen` analyses: a batch redoes them only with *Replace*."""
    return sorted(cohort_id for cohort_id, ids in (extracted or {}).items() if set(ids) & set(chosen))


def extraction_rows(definitions, build_logs, extraction_logs, submission=None, imported_at=None):
    """The tile's rows: each cohort whose latest build succeeded, with its extraction status.

    definitions: [{"id", "name"}] from `cohort_definition`; build_logs: [{"run_timestamp", "id",
    "count", "status"}] from `cohort_building_log`; extraction_logs: rows of `patient_cov_log` as read
    with EXTRACTION_LOG_COLUMNS; submission: the saved `extraction_submission` ([{"id", "replace",
    "saved", "analyses"}]), whose expired entries are ignored; imported_at: when "Import Datasets"
    last succeeded, or None. `extracted_analyses` and `detail` give the analyses extracted for the
    cohort (not `analyses`, which on a row means the analyses to extract).
    """
    names = {as_int(d.get("id")): d.get("name") or "" for d in definitions}
    built = latest_by_id(build_logs)
    done = latest_by_id(extraction_logs or [], keep=_run_succeeded)
    latest = latest_domain_logs(extraction_logs)
    extracted = extracted_analyses(extraction_logs)
    pending = {as_int(r.get("id")): r for r in live_extraction_submission(submission, extraction_logs)}
    rows = []
    for cohort_id in sorted(i for i in built if i is not None and i >= 0):
        build = built[cohort_id]
        if not _run_succeeded(build) or cohort_id not in names:
            continue  # not offered: its latest build failed, or it is no longer registered
        extract = done.get(cohort_id)
        if any(not _run_succeeded(log) for log in latest.get(cohort_id, {}).values()):
            status = EXTRACTION_FAILED  # a domain's latest run failed
        elif extract is None:
            status = NOT_EXTRACTED
        elif str(build.get("run_timestamp") or "") > str(extract.get("build_timestamp") or ""):
            status = REBUILT_SINCE_EXTRACTED
        elif imported_at and str(imported_at) > str(extract.get("run_timestamp") or ""):
            status = REIMPORTED_SINCE_EXTRACTED
        else:
            status = EXTRACTED
        ids = extracted.get(cohort_id, [])
        row = {"id": cohort_id, "name": names[cohort_id], "subjects": build.get("count"),
               "built": build.get("run_timestamp") or "", "extracted": extract.get("run_timestamp") if extract else "",
               "entries": extract.get("count") if extract else None, "extracted_analyses": ids,
               "detail": "Analyses extracted: %s" % ", ".join(str(i) for i in ids) if ids else "",
               "status": status, "submit": False, "replace": False}
        if cohort_id in pending:
            row.update(status=EXTRACTION_IN_BATCH, submit=True, replace=bool(pending[cohort_id].get("replace")))
        rows.append(row)
    return rows


def _extraction_label(row):
    return (row.get("name") or "").strip() or "Cohort %s" % row.get("id")


def new_analyses(row, wanted, extracted):
    """The analyses a ticked row extracts: all of `wanted` with *Replace*, else those its cohort does not
    hold yet (adding an analysis needs no *Replace*)."""
    if row.get("replace"):
        return list(wanted)
    held = set((extracted or {}).get(as_int(row.get("id")), []))
    return [a for a in wanted if a not in held]


def validate_extraction(rows, built_ids, extracted, chosen):
    """Errors in the ticked rows, as sentences. Empty when the batch can be extracted.

    extracted: {cohort id: extracted analyses}; chosen: the analyses of the batch, used for a row
    without its own `analyses` (the tile's rows; the saved entries carry theirs). Without *Replace* a
    row is refused only when its cohort already holds every analysis it would extract.
    """
    ticked = [r for r in rows if r.get("submit")]
    wanted = {id(r): analysis_ids(r["analyses"]) if "analyses" in r else analysis_ids(chosen) for r in ticked}
    done_ids = [as_int(r.get("id")) for r in ticked
                if wanted[id(r)] and not new_analyses(dict(r, replace=False), wanted[id(r)], extracted)]
    errors, valid = batch_errors(rows, done_ids, _extraction_label, "cohort",
                                 "already holds every chosen analysis", "extract them again")
    built_ids = {as_int(i) for i in built_ids}
    for row, cohort_id in valid:
        if not wanted[id(row)]:
            errors.append("%s: no analysis is chosen. Choose analyses in Choose Patient Covariates, then save "
                          "the batch again." % _extraction_label(row))
        if cohort_id not in built_ids:
            errors.append("%s: cohort %d has no successful build. Build it in Build Cohorts first."
                          % (_extraction_label(row), cohort_id))
    return errors


def extraction_submission(rows, chosen, saved=None, extracted=None):
    """The `extraction_submission` value for the ticked rows, each stamped with when it was saved and
    the analyses it extracts: the chosen ones, less those its cohort holds unless *Replace* is ticked."""
    saved = saved or utc_timestamp()
    wanted = analysis_ids(chosen)
    return [{"id": as_int(r.get("id")), "replace": bool(r.get("replace")), "saved": saved,
             "analyses": new_analyses(r, wanted, extracted)} for r in rows if r.get("submit")]


def selected_extraction(submission_value, built_ids, extracted):
    """{cohort id: sorted analysis ids} the run extracts, checked again as the authority. Raises on any
    error. An entry without *Replace* drops the analyses its cohort holds by now, and is skipped when
    none is left; an entry with no analyses at all is refused."""
    rows = []
    for r in submission_value or []:
        wanted = analysis_ids(r.get("analyses"))
        keep = new_analyses(r, wanted, extracted)
        if wanted and not keep:
            continue  # every analysis is held already: nothing to do for this cohort
        rows.append({"id": r.get("id"), "submit": True, "replace": bool(r.get("replace")), "analyses": keep})
    if not rows:
        return {}
    errors = validate_extraction(rows, built_ids, {}, [])
    if errors:
        raise ValueError("The extraction batch cannot run:\n- " + "\n- ".join(errors))
    return {as_int(r["id"]): r["analyses"] for r in rows}
