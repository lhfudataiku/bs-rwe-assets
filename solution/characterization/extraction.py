"""The SQL of the patient-level extract (docs/solution_v1-2/scope.md, R9; OD-48, OD-51, OD-54, OD-56).

Builds, as plain statement lists, what the extract's recipes run, each in one session.

One domain (`domain_statements`, the recipe `extract_patient_covariates_<domain>`):

1. create the domain's two tables if they do not exist yet: `patient_cov_<domain>` (one row per
   cohort entry, analysis and covariate) and `patient_cov_ref_<domain>` (its covariates' names);
2. one scratch table holding every entry of the cohorts that chose an analysis of the domain,
   numbered by `row_id` (FeatureExtraction's non-aggregated mode writes one row per `row_id`);
3. per chosen analysis, FeatureExtraction's person-mode construction
   (`sql/<connection>/person/<analysis_id>/construction.sql`); its rows and covariate names are
   copied to two staging tables, then its cleanup runs, since every analysis uses the same scratch
   names (`cov_1`, `cov_ref`, `analysis_ref`);
4. per cohort and chosen analysis, delete its rows from the domain dataset and insert the new ones,
   joined back to the entry (cohort, subject, start date); complete cohorts, no minimum cell count
   (OD-20); the domain's ref gains the ids it does not hold yet.

Everything that reads the data (2, 3) runs before the first delete, so a run that fails there
changes no output. Nothing here reads or writes the characterization's tables.

The record (`record_statements`, the recipe `record_patient_covariates`, after the nine): rebuild
`patient_cov_ref` from the nine domain refs, each row naming its domain dataset, and append the run's
rows to `patient_cov_log`, one per cohort and domain.

Import-free apart from the pure SQL text helpers, `statements` and the analysis catalogue, so it is
tested offline.
"""
from solution.characterization.statements import _ids, _strip_header, fill, read_sql
from solution.recipes.sql_text import render_temp_tables, split_statements, sql_literal
from solution.setup.extraction import DOMAINS, domain_selection

PERSON_FOLDER = "person"
EXTRACTION_TOKEN = "@extraction_cohort"
SESSION_ID = "rwdfeatx"  # tools/render_feature_extraction.py SESSION_ID
REF_TABLE, LOG_TABLE = "patient_cov_ref", "patient_cov_log"


def domain_dataset(domain):
    return "patient_cov_" + domain


def domain_ref_dataset(domain):
    return "patient_cov_ref_" + domain


DATE, BIG, INT, NUM, TEXT, SHORT = "date", "bigint", "int", "float", "text", "short"
TYPES = {
    "Snowflake": {DATE: "DATE", INT: "INTEGER", BIG: "BIGINT", NUM: "FLOAT", TEXT: "VARCHAR", SHORT: "VARCHAR(255)"},
    "Redshift": {DATE: "DATE", INT: "INTEGER", BIG: "BIGINT", NUM: "FLOAT8", TEXT: "VARCHAR(65535)",
                 SHORT: "VARCHAR(255)"},
    "Databricks": {DATE: "DATE", INT: "INT", BIG: "BIGINT", NUM: "DOUBLE", TEXT: "STRING", SHORT: "STRING"},
}
COVARIATE_COLUMNS = [("cohort_definition_id", BIG), ("subject_id", BIG), ("cohort_start_date", DATE),
                     ("analysis_id", INT), ("covariate_id", BIG), ("covariate_value", NUM)]
DOMAIN_REF_COLUMNS = [("covariate_id", BIG), ("covariate_name", TEXT), ("concept_id", BIG), ("analysis_id", INT),
                      ("analysis_name", SHORT), ("domain_id", SHORT), ("start_day", INT), ("end_day", INT),
                      ("is_binary", SHORT)]
REF_COLUMNS = DOMAIN_REF_COLUMNS + [("dataset", SHORT)]
# One row per cohort, domain and run: when, which build, the analyses chosen in the domain, the
# cohort's entries, the rows written, outcome, error and the domain recipe's time (OD-54).
LOG_COLUMNS = [("run_timestamp", SHORT), ("cohort_definition_id", BIG), ("build_timestamp", SHORT),
               ("domain", SHORT), ("analysis_ids", SHORT), ("entry_count", BIG), ("row_count", BIG),
               ("status", SHORT), ("error", TEXT), ("seconds", BIG)]
STAGED_COLUMNS = [("row_id", BIG), ("analysis_id", INT), ("covariate_id", BIG), ("covariate_value", NUM)]
RECORD_TABLES = {REF_TABLE: REF_COLUMNS, LOG_TABLE: LOG_COLUMNS}


def create_table(path, columns, connection_type):
    body = ",\n  ".join("%s %s" % (name, TYPES[connection_type][kind]) for name, kind in columns)
    return "CREATE TABLE IF NOT EXISTS %s (\n  %s)" % (path, body)


def domain_table_statements(connection_type, domain, paths):
    """Create the domain's dataset and ref tables if they do not exist yet."""
    return [create_table(paths[domain_dataset(domain)], COVARIATE_COLUMNS, connection_type),
            create_table(paths[domain_ref_dataset(domain)], DOMAIN_REF_COLUMNS, connection_type)]


def extraction_cohort_name(connection_type, scratch_prefix=None, scratch_schema=None):
    """The run's entries: a session temp table, or a Delta scratch table on Databricks (R6)."""
    return staging_name(connection_type, "cohort", scratch_prefix, scratch_schema)


def staging_name(connection_type, kind, scratch_prefix=None, scratch_schema=None):
    """A table of the extract's own (`cohort`, `rows`, `ref`): a session temp table, or a Delta
    scratch table named with the domain's prefix on Databricks."""
    if connection_type == "Databricks":
        return "%s.`%s%s`" % (scratch_schema, scratch_prefix, kind)
    return ("#rwdpcov_" if connection_type == "Redshift" else "rwdpcov_") + kind


def create_staging_statements(connection_type, name, columns):
    body = ", ".join("%s %s" % (c, TYPES[connection_type][kind]) for c, kind in columns)
    create = {"Snowflake": "CREATE TEMP TABLE %s (%s)", "Redshift": "CREATE TABLE %s (%s)",
              "Databricks": "CREATE TABLE %s (%s) USING DELTA"}[connection_type] % (name, body)
    return ["DROP TABLE IF EXISTS %s" % name, create]


def extraction_cohort_statements(connection_type, name, cohort_table, cohort_ids):
    """Create the run's entry table from `cohort`, one `row_id` per entry."""
    if not cohort_ids:
        raise ValueError("An extraction run needs at least one cohort")
    create = {"Snowflake": "CREATE TEMP TABLE %s AS\n", "Redshift": "CREATE TABLE %s AS\n",
              "Databricks": "CREATE TABLE %s USING DELTA AS\n"}[connection_type] % name
    select = ("SELECT CAST(ROW_NUMBER() OVER (ORDER BY cohort_definition_id, subject_id, cohort_start_date,\n"
              "    cohort_end_date) AS BIGINT) AS row_id,\n"
              "  cohort_definition_id, subject_id, cohort_start_date, cohort_end_date\n"
              "FROM %s\nWHERE cohort_definition_id IN (%s)" % (cohort_table, _ids(cohort_ids)))
    return ["DROP TABLE IF EXISTS %s" % name, create + select]


def selection_predicate(selection, cohort_column="cohort_definition_id", analysis_column="analysis_id"):
    """SQL true for exactly the chosen (cohort, analysis) pairs of {cohort id: [analysis ids]}."""
    return "(%s)" % " OR ".join("(%s = %d AND %s IN (%s))" % (cohort_column, c, analysis_column, _ids(ids))
                                for c, ids in sorted(selection.items()))


def _person_file(analysis_id, name):
    return "%s/%d/%s" % (PERSON_FOLDER, analysis_id, name)


def _query(connection_type, analysis_id, name, cohort_name, scratch_prefix, scratch_schema):
    query = fill(read_sql(connection_type, _person_file(analysis_id, name)), {}, cohort_name, EXTRACTION_TOKEN)
    query, _ = render_temp_tables(query, connection_type, scratch_prefix, scratch_schema)
    (query,) = split_statements(_strip_header(query))
    return query


def analysis_statements(connection_type, analysis_id, tables, cohort_name, rows_name, ref_name,
                        scratch_prefix=None, scratch_schema=None):
    """One analysis: its construction, its rows and names copied to the staging tables, its cleanup.
    Returns (statements, Databricks scratch tables)."""
    construction = fill(read_sql(connection_type, _person_file(analysis_id, "construction.sql")), tables,
                        cohort_name, EXTRACTION_TOKEN)
    construction, scratch = render_temp_tables(construction, connection_type, scratch_prefix, scratch_schema)
    statements = split_statements(construction)
    covariates = _query(connection_type, analysis_id, "query_covariates.sql", cohort_name, scratch_prefix,
                        scratch_schema)
    statements.append("INSERT INTO %s (%s)\nSELECT f.row_id, %d, f.covariate_id, f.covariate_value\nFROM (\n%s\n) f"
                      % (rows_name, ", ".join(c for c, _ in STAGED_COLUMNS), analysis_id, covariates))
    names = _query(connection_type, analysis_id, "query_covariate_ref.sql", cohort_name, scratch_prefix,
                   scratch_schema)
    analyses = _query(connection_type, analysis_id, "query_analysis_ref.sql", cohort_name, scratch_prefix,
                      scratch_schema)
    statements.append(
        "INSERT INTO %s (%s)\n"
        "SELECT c.covariate_id, c.covariate_name, c.concept_id, c.analysis_id, a.analysis_name, a.domain_id,\n"
        "  a.start_day, a.end_day, a.is_binary\n"
        "FROM (\n%s\n) c\nINNER JOIN (\n%s\n) a ON c.analysis_id = a.analysis_id"
        % (ref_name, ", ".join(c for c, _ in DOMAIN_REF_COLUMNS), names, analyses))
    cleanup, more = render_temp_tables(read_sql(connection_type, _person_file(analysis_id, "cleanup.sql")),
                                       connection_type, scratch_prefix, scratch_schema)
    statements += split_statements(cleanup)
    return statements, scratch + [t for t in more if t not in scratch]


def domain_statements(connection_type, domain, tables, paths, selection, scratch_prefix=None, scratch_schema=None):
    """Every statement of one domain's extract, in order, and the Databricks scratch tables it uses.

    tables: {OMOP table: resolved name}; paths: {the domain's two tables and "cohort": resolved name};
    selection: {cohort id: chosen analysis ids}, of every domain (only this domain's count).
    Returns (statements, scratch tables, the domain's selection). With nothing chosen in the domain,
    the statements only create its tables.
    """
    if domain not in DOMAINS:
        raise ValueError("Unknown extract domain %r" % domain)
    if connection_type == "Databricks" and not (scratch_prefix and scratch_schema):
        raise ValueError("Databricks needs a scratch prefix and schema")
    mine = domain_selection(selection, domain)
    statements = domain_table_statements(connection_type, domain, paths)
    if not mine:
        return statements, [], mine
    dataset, ref = paths[domain_dataset(domain)], paths[domain_ref_dataset(domain)]
    cohort_name = extraction_cohort_name(connection_type, scratch_prefix, scratch_schema)
    rows_name = staging_name(connection_type, "rows", scratch_prefix, scratch_schema)
    ref_name = staging_name(connection_type, "ref", scratch_prefix, scratch_schema)
    statements += extraction_cohort_statements(connection_type, cohort_name, paths["cohort"], sorted(mine))
    statements += create_staging_statements(connection_type, rows_name, STAGED_COLUMNS)
    statements += create_staging_statements(connection_type, ref_name, DOMAIN_REF_COLUMNS)
    scratch = []
    for analysis_id in sorted(set().union(*mine.values())):
        more, used = analysis_statements(connection_type, analysis_id, tables, cohort_name, rows_name, ref_name,
                                         scratch_prefix, scratch_schema)
        statements += more
        scratch += [t for t in used if t not in scratch]
    columns = ", ".join(c for c, _ in COVARIATE_COLUMNS)
    statements.append("DELETE FROM %s WHERE %s" % (dataset, selection_predicate(mine)))
    statements.append(
        "INSERT INTO %s (%s)\n"
        "SELECT entry.cohort_definition_id, entry.subject_id, entry.cohort_start_date, s.analysis_id,\n"
        "  s.covariate_id, s.covariate_value\n"
        "FROM %s s\nINNER JOIN %s entry ON s.row_id = entry.row_id\nWHERE %s"
        % (dataset, columns, rows_name, cohort_name,
           selection_predicate(mine, "entry.cohort_definition_id", "s.analysis_id")))
    ref_columns = ", ".join(c for c, _ in DOMAIN_REF_COLUMNS)
    statements.append("INSERT INTO %s (%s)\nSELECT %s\nFROM %s\nWHERE covariate_id NOT IN (SELECT covariate_id FROM %s)"
                      % (ref, ref_columns, ref_columns, ref_name, ref))
    statements += ["DROP TABLE IF EXISTS %s" % t for t in (rows_name, ref_name, cohort_name)]
    if connection_type == "Databricks":
        scratch += [cohort_name, rows_name, ref_name]
    return statements, scratch, mine


def record_count_query(paths, selection):
    """(cohort id, what, count) rows: entries per cohort ("entries"), and per domain with a choice, the
    rows its dataset holds for the cohort's chosen analyses."""
    ids = sorted(int(i) for i in selection)
    parts = ["SELECT cohort_definition_id, 'entries' AS what, COUNT(*) AS n FROM %s\n"
             "WHERE cohort_definition_id IN (%s) GROUP BY cohort_definition_id" % (paths["cohort"], _ids(ids))]
    for domain in DOMAINS:
        mine = domain_selection(selection, domain)
        if mine:
            parts.append("SELECT cohort_definition_id, '%s' AS what, COUNT(*) AS n FROM %s\nWHERE %s\n"
                         "GROUP BY cohort_definition_id" % (domain, paths[domain_dataset(domain)],
                                                            selection_predicate(mine)))
    return "\nUNION ALL\n".join(parts)


def record_statements(connection_type, paths, log_rows):
    """Rebuild `patient_cov_ref` from the nine domain refs, then append `log_rows` (LOG_COLUMNS order)."""
    statements = [create_table(paths[t], columns, connection_type) for t, columns in RECORD_TABLES.items()]
    statements += [create_table(paths[domain_ref_dataset(d)], DOMAIN_REF_COLUMNS, connection_type) for d in DOMAINS]
    columns = ", ".join(c for c, _ in DOMAIN_REF_COLUMNS)
    union = "\nUNION ALL\n".join("SELECT %s, %s FROM %s" % (columns, sql_literal(domain_dataset(d), connection_type),
                                                         paths[domain_ref_dataset(d)]) for d in DOMAINS)
    statements.append("DELETE FROM %s" % paths[REF_TABLE])
    statements.append("INSERT INTO %s (%s)\n%s" % (paths[REF_TABLE], ", ".join(c for c, _ in REF_COLUMNS), union))
    if log_rows:
        values = ",\n".join("(" + ", ".join(sql_literal(v, connection_type) for v in row) + ")" for row in log_rows)
        statements.append("INSERT INTO %s (%s)\nVALUES\n%s"
                          % (paths[LOG_TABLE], ", ".join(c for c, _ in LOG_COLUMNS), values))
    return statements
