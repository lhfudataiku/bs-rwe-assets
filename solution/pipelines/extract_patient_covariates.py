"""The extract's recipes behind "Extract patient covariates" (R9; OD-47, OD-48, OD-51, OD-58).

Run on request from the "Extract Patient Covariates" section of Project Setup, on the batch saved by
the "Extraction batch" tile in `extraction_submission`. The scenario builds the nine domain datasets
in one step, so DSS runs their recipes in parallel, then, in a step that runs whatever the first
step's outcome, the two Stack recipes that make `patient_cov_ref` and `patient_cov_log` from the
nine domain refs and logs.

`extract_domain(domain)`, the recipe `extract_patient_covariates_<domain>` (nine of them), as
`characterize_cohorts` does for the characterization:
- reads its own log, `patient_cov_log_<domain>`, and takes from the saved batch the analyses of the
  domain still pending (`live_extraction_submission`): those not logged SUCCESS since the entry was
  saved. So nothing clears the batch, and a run after a failure redoes only the failed domains;
- checks them again, as the authority: every cohort must have a successful latest build, and an
  analysis the domain already extracted for a cohort needs *Replace*;
- one session runs the person-mode SQL of each pending analysis (`extraction.domain_statements`) and
  writes one row per cohort entry, analysis and covariate into `patient_cov_<domain>`, and the new
  covariates' names into `patient_cov_ref_<domain>`. Complete cohorts: no sampling, matching,
  trimming or minimum cell count (OD-20);
- appends one row per cohort to `patient_cov_log_<domain>`: SUCCESS with its entries and the rows
  written, or FAILED with the error; then fails if the SQL failed. With nothing pending it only
  creates its tables. Characterization's tables are never read or written.

Inputs, declared for lineage: `cohort`, `cohort_definition`, `cohort_building_log` and the OMOP tables
the domain's SQL reads. On Databricks a domain's scratch tables are
`rwdtmp_<project key>__pc_<domain>_<name>`; any left by an earlier crash of that domain are dropped
first, and no other's are touched.
"""
import logging
import time

import dataiku
from dataiku import SQLExecutor2

from solution.characterization.extraction import (
    LOG_COLUMNS, domain_count_query, domain_dataset, domain_log_dataset, domain_ref_dataset, domain_statements,
    domain_table_statements,
)
from solution.characterization.statements import OMOP_TABLES, log_statement
from solution.pipelines.build_cohorts import clean_error, drop_tables, run, scratch_schema
from solution.recipes.sql_script_function import cohort_connection_type, get_sql_path
from solution.recipes.sql_text import extraction_scratch_prefix, is_extraction_scratch_table
from solution.setup.batch import latest_by_id
from solution.setup.characterization import SUCCESS, utc_timestamp
from solution.setup.extraction import (  # noqa: F401 (re-exported for the recipes and tests)
    DOMAINS, EXTRACTION_LOG_COLUMNS, EXTRACTION_SUBMISSION, extraction_batch_ids, live_extraction_submission,
    selected_extraction,
)
from solution.setup.registration import DEFINITION_COLUMNS, LOG_COLUMNS as BUILD_LOG_COLUMNS, read_rows
from solution.utils.variables import get_setting

logger = logging.getLogger(__name__)


def domain_paths(domain):
    """{the domain's three tables and "cohort": resolved SQL name}."""
    return {t: get_sql_path(t) for t in (domain_dataset(domain), domain_ref_dataset(domain),
                                          domain_log_dataset(domain), "cohort")}


def read_batch(domain):
    """({cohort id: the domain's pending analyses}, latest build per cohort), checked; raises on an error."""
    definitions = read_rows(dataiku.Dataset("cohort_definition", ignore_flow=True), DEFINITION_COLUMNS)
    build_logs = read_rows(dataiku.Dataset("cohort_building_log", ignore_flow=True), BUILD_LOG_COLUMNS)
    domain_logs = read_rows(dataiku.Dataset(domain_log_dataset(domain), ignore_flow=True), EXTRACTION_LOG_COLUMNS)
    built_ids, extracted = extraction_batch_ids(definitions, build_logs, domain_logs)
    saved = get_setting(EXTRACTION_SUBMISSION, default=[]) or []
    live = live_extraction_submission(saved, domain_logs, domain)
    return selected_extraction(live, built_ids, extracted), latest_by_id(build_logs)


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


def run_domain(executor, connection_type, project_key, schema, domain, paths, selection):
    """Run one domain's SQL for `selection` ({cohort id: analyses}); raises on failure."""
    tables = {t: get_sql_path(t) for t in OMOP_TABLES}
    prefix = extraction_scratch_prefix(project_key, domain) if schema else None
    statements, scratch, _ = domain_statements(connection_type, domain, tables, paths, selection, prefix, schema)
    try:
        run(executor, ["DROP TABLE IF EXISTS %s" % t for t in scratch] + statements, connection_type)
    finally:
        try:
            drop_tables(executor, scratch, connection_type)
        except Exception as e:
            logger.warning("Could not drop the extract's scratch tables: %s", e)


def log_rows(run_timestamp, domain, selection, build_times, counts, status, error, seconds):
    """`patient_cov_log_<domain>` rows, one per cohort of `selection`, in LOG_COLUMNS order."""
    rows = []
    for cohort_id in sorted(selection):
        entries, written = counts.get(cohort_id, (0, 0))
        rows.append([run_timestamp, cohort_id, build_times.get(cohort_id, ""), domain,
                     ",".join(str(a) for a in selection[cohort_id]), entries,
                     written if status == SUCCESS else 0, status, error, seconds])
    return rows


def extract_domain(domain):
    """The recipe `extract_patient_covariates_<domain>`. Returns the log rows it wrote."""
    if domain not in DOMAINS:
        raise ValueError("Unknown extract domain %r" % domain)
    connection_type = cohort_connection_type()
    project_key = dataiku.default_project_key()
    executor = SQLExecutor2(connection=get_setting("main_connection"))
    schema = scratch_schema(connection_type)
    paths = domain_paths(domain)
    run(executor, domain_table_statements(connection_type, domain, paths), connection_type)
    selection, built = read_batch(domain)
    if not selection:
        logger.info("Nothing to extract in %s: no analysis of it is pending in the batch.", domain)
        return []
    if schema:
        sweep_extraction_scratch_tables(executor, schema, project_key, domain)
    run_timestamp, started = utc_timestamp(), time.time()
    status, error, counts = SUCCESS, "", {}
    try:
        run_domain(executor, connection_type, project_key, schema, domain, paths, selection)
        for cohort_id, entries, written in run(executor, [], connection_type,
                                               domain_count_query(paths, domain, selection)).itertuples(index=False):
            counts[int(cohort_id)] = (int(entries), int(written))
    except Exception as e:
        logger.error("Extraction of %s for %s failed: %s", domain, sorted(selection), e)
        status, error = "FAILED", clean_error(e)
    seconds = int(round(time.time() - started))
    build_times = {i: str((built.get(i) or {}).get("run_timestamp") or "") for i in selection}
    rows = log_rows(run_timestamp, domain, selection, build_times, counts, status, error, seconds)
    run(executor, log_statement(paths[domain_log_dataset(domain)], rows, connection_type, LOG_COLUMNS),
        connection_type)
    if status != SUCCESS:
        raise ValueError("Extraction of %s failed for cohorts %s (see %s): %s"
                         % (domain, ", ".join(str(i) for i in sorted(selection)), domain_log_dataset(domain), error))
    logger.info("Extracted %s for %d cohort(s) in %d s.", domain, len(selection), seconds)
    return rows
