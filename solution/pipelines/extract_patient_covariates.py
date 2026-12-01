"""The extract's recipes behind "Extract patient covariates" (R9; OD-47, OD-48, OD-51, OD-54, OD-56).

Run on request from the "Extract Patient Covariates" section of Project Setup, on the batch saved by
the "Extraction batch" tile in `extraction_submission`. The scenario builds the nine domain datasets
in one step, so DSS runs their recipes in parallel, then `record_patient_covariates` in a step that
runs whatever the first step's outcome.

`extract_domain(domain)`, the recipe `extract_patient_covariates_<domain>` (nine of them):
- the batch is checked again here, as the authority: every cohort must have a successful latest
  build, and a chosen analysis already extracted for a cohort needs *Replace*. Entries a run already
  extracted after they were saved are dropped first (`live_extraction_submission`): an open Setup page
  can write the batch just run back;
- one session runs the person-mode SQL of each analysis chosen in the domain
  (`extraction.domain_statements`) and writes one row per cohort entry, analysis and covariate into
  `patient_cov_<domain>`, and the new covariates' names into `patient_cov_ref_<domain>`. Complete
  cohorts: no sampling, matching, trimming or minimum cell count (OD-20). With nothing chosen in the
  domain it only creates its tables. A failure fails the recipe; nothing else is written.

`record_patient_covariates()`, the tenth recipe (OD-54):
- reads each domain's outcome from DSS (the domain dataset's last build, if it started after the
  batch was saved) and the rows each wrote;
- rebuilds `patient_cov_ref` from the nine domain refs, each row naming its domain dataset;
- appends to `patient_cov_log` one row per cohort and domain with a choice: SUCCESS with the rows
  written, or FAILED with the reason; clears the saved batch when every domain succeeded, and fails
  otherwise. Characterization's tables are never read or written.

Inputs, declared for lineage: `cohort`, `cohort_definition`, `cohort_building_log` and the OMOP tables
the SQL reads (domain recipes); the nine domain datasets and their refs (the record). On Databricks a
domain's scratch tables are `rwdtmp_<project key>__pc_<domain>_<name>`; any left by an earlier crash
of that domain are dropped first, and no other's are touched.
"""
import datetime
import logging
import time

import dataiku
from dataiku import SQLExecutor2

from solution.characterization.extraction import (
    LOG_TABLE, REF_TABLE, domain_dataset, domain_ref_dataset, domain_statements, record_count_query,
    record_statements,
)
from solution.characterization.statements import OMOP_TABLES
from solution.pipelines.build_cohorts import clean_error, drop_tables, run, scratch_schema
from solution.recipes.sql_script_function import cohort_connection_type, get_sql_path
from solution.recipes.sql_text import extraction_scratch_prefix, is_extraction_scratch_table
from solution.setup.batch import latest_by_id
from solution.setup.characterization import SUCCESS, utc_timestamp
from solution.setup.extraction import (  # noqa: F401 (re-exported for the recipes and tests)
    DOMAINS, EXTRACTION_LOG_COLUMNS, EXTRACTION_SUBMISSION, domain_selection, extraction_batch_ids,
    live_extraction_submission, selected_extraction,
)
from solution.setup.registration import DEFINITION_COLUMNS, LOG_COLUMNS, read_rows
from solution.utils.variables import get_setting, set_local

logger = logging.getLogger(__name__)


def read_batch():
    """(saved batch, its live entries, {cohort id: chosen analyses}, latest build per cohort), checked."""
    definitions = read_rows(dataiku.Dataset("cohort_definition", ignore_flow=True), DEFINITION_COLUMNS)
    build_logs = read_rows(dataiku.Dataset("cohort_building_log", ignore_flow=True), LOG_COLUMNS)
    extraction_logs = read_rows(dataiku.Dataset(LOG_TABLE, ignore_flow=True), EXTRACTION_LOG_COLUMNS)
    built_ids, extracted = extraction_batch_ids(definitions, build_logs, extraction_logs)
    saved = get_setting(EXTRACTION_SUBMISSION, default=[]) or []
    live = live_extraction_submission(saved, extraction_logs)
    if len(live) != len(saved):
        logger.info("Ignored %d entries of the saved batch already extracted since they were saved.",
                    len(saved) - len(live))
    return saved, live, selected_extraction(live, built_ids, extracted), latest_by_id(build_logs)


def sweep_extraction_scratch_tables(executor, schema, project_key, domain):
    """Drop one domain's scratch tables left by an earlier crash. Never fails the run."""
    prefix = extraction_scratch_prefix(project_key, domain)
    try:
        listed = executor.query_to_df("SHOW TABLES IN %s LIKE '%s*'" % (schema, prefix))
        names = [n for n in listed["tableName"] if is_extraction_scratch_table(n, project_key, domain)]
        drop_tables(executor, ["%s.`%s`" % (schema, n) for n in names], "Databricks")
        if names:
            logger.warning("Dropped %d scratch tables left by an earlier run: %s", len(names), ", ".join(names))
    except Exception as e:
        logger.warning("Could not sweep scratch tables in %s: %s", schema, e)


def run_domain(executor, connection_type, project_key, schema, domain, selection):
    """Run one domain's extract. Returns its selection; raises with a readable error on failure."""
    tables = {t: get_sql_path(t) for t in OMOP_TABLES}
    paths = {t: get_sql_path(t) for t in (domain_dataset(domain), domain_ref_dataset(domain), "cohort")}
    prefix = extraction_scratch_prefix(project_key, domain) if schema else None
    statements, scratch, mine = domain_statements(connection_type, domain, tables, paths, selection, prefix, schema)
    try:
        run(executor, ["DROP TABLE IF EXISTS %s" % t for t in scratch] + statements, connection_type)
    except Exception as e:
        logger.error("Extraction of %s for %s failed: %s", domain, sorted(mine), e)
        raise ValueError("Extraction of %s failed for cohorts %s: %s"
                         % (domain, ", ".join(str(i) for i in sorted(mine)), clean_error(e)))
    finally:
        try:
            drop_tables(executor, scratch, connection_type)
        except Exception as e:
            logger.warning("Could not drop the extract's scratch tables: %s", e)
    return mine


def extract_domain(domain):
    """The recipe `extract_patient_covariates_<domain>`."""
    if domain not in DOMAINS:
        raise ValueError("Unknown extract domain %r" % domain)
    connection_type = cohort_connection_type()
    project_key = dataiku.default_project_key()
    executor = SQLExecutor2(connection=get_setting("main_connection"))
    schema = scratch_schema(connection_type)
    _, _, selection, _ = read_batch()
    if not domain_selection(selection, domain):
        logger.info("Nothing to extract in %s: no analysis of it is chosen for the batch.", domain)
    elif schema:
        sweep_extraction_scratch_tables(executor, schema, project_key, domain)
    started = time.time()
    mine = run_domain(executor, connection_type, project_key, schema, domain, selection)
    logger.info("Extracted %s for %d cohort(s) in %d s.", domain, len(mine), round(time.time() - started))
    return mine


def _iso_from_ms(ms):
    """DSS milliseconds as the logs' ISO UTC text (`%Y-%m-%dT%H:%M:%SZ`)."""
    return datetime.datetime.utcfromtimestamp(ms / 1000.0).strftime("%Y-%m-%dT%H:%M:%SZ") if ms else ""


def domain_outcome(project, domain, since):
    """(status, error, seconds) of the domain's recipe in this run, from its dataset's last build in
    DSS. A build that started before the batch was saved (`since`) is not this run's."""
    dataset = domain_dataset(domain)
    try:
        last = project.get_dataset(dataset).get_info().get_raw().get("lastBuild") or {}
    except Exception as e:
        return "FAILED", "Could not read the last build of %s: %s" % (dataset, clean_error(e)), 0
    started, ended = last.get("buildStartTime"), last.get("buildEndTime")
    if not started or _iso_from_ms(started) < since:
        return "FAILED", "%s was not built in this run." % dataset, 0
    seconds = int(round((ended - started) / 1000.0)) if ended else 0
    if last.get("buildSuccess"):
        return SUCCESS, "", seconds
    return "FAILED", "The build of %s failed; see job %s." % (dataset, last.get("jobId") or "unknown"), seconds


def log_rows(run_timestamp, selection, build_times, outcomes, counts):
    """`patient_cov_log` rows, one per cohort and domain with a choice, in LOG_COLUMNS order."""
    rows = []
    for cohort_id in sorted(selection):
        for domain in DOMAINS:
            mine = domain_selection({cohort_id: selection[cohort_id]}, domain).get(cohort_id)
            if not mine:
                continue
            status, error, seconds = outcomes[domain]
            done = counts.get(cohort_id, {})
            rows.append([run_timestamp, cohort_id, build_times.get(cohort_id, ""), domain,
                         ",".join(str(a) for a in mine), done.get("entries", 0),
                         done.get(domain, 0) if status == SUCCESS else 0, status, error, seconds])
    return rows


def record_patient_covariates():
    """The tenth recipe: rebuild `patient_cov_ref`, log the run, clear the batch after a success."""
    project = dataiku.api_client().get_default_project()
    connection_type = cohort_connection_type()
    executor = SQLExecutor2(connection=get_setting("main_connection"))
    saved, live, selection, built = read_batch()
    paths = {t: get_sql_path(t) for t in [REF_TABLE, LOG_TABLE, "cohort"] +
             [domain_dataset(d) for d in DOMAINS] + [domain_ref_dataset(d) for d in DOMAINS]}
    rows = []
    if selection:
        since = min(str(entry.get("saved") or "") for entry in live)
        chosen = [d for d in DOMAINS if domain_selection(selection, d)]
        outcomes = {d: domain_outcome(project, d, since) for d in chosen}
        counts = {}
        for cohort_id, what, n in run(executor, [], connection_type,
                                      record_count_query(paths, selection)).itertuples(index=False):
            counts.setdefault(int(cohort_id), {})[str(what)] = int(n)
        build_times = {i: str((built.get(i) or {}).get("run_timestamp") or "") for i in selection}
        rows = log_rows(utc_timestamp(), selection, build_times, outcomes, counts)
    else:
        logger.info("Nothing to log: no cohort in the batch. The covariate reference is rebuilt.")
    run(executor, record_statements(connection_type, paths, rows), connection_type)
    failed = [r for r in rows if r[7] != SUCCESS]
    if failed:
        raise ValueError("Extraction failed for %s (see %s): %s"
                         % (", ".join(sorted({"%s/%s" % (r[1], r[3]) for r in failed})), LOG_TABLE, failed[0][8]))
    if saved:
        set_local(project, EXTRACTION_SUBMISSION, [])
    return rows
