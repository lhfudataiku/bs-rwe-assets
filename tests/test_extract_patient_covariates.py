"""R9 as revised (OD-46–OD-58): what to extract, the SQL of one domain, and the domain recipe with
its own log (DSS stubbed)."""
import importlib.util
import json
import os
import re
import sqlite3
import unittest
from unittest import mock

import stubs

stubs.install()

from solution.characterization import extraction as ex  # noqa: E402
from solution.characterization import statements as st  # noqa: E402
from solution.pipelines import extract_patient_covariates as pc  # noqa: E402
from solution.recipes.sql_text import (  # noqa: E402
    extraction_scratch_prefix, is_characterization_scratch_table, is_extraction_scratch_table,
    is_project_scratch_table,
)
from solution.setup import extraction as xs  # noqa: E402
from solution.variables import EXTRACTION_DOMAINS, LOCAL_KEYS  # noqa: E402

T1, T2, T3 = "2026-11-20T10:00:00Z", "2026-11-21T10:00:00Z", "2026-11-22T10:00:00Z"
DEFINITIONS = [{"id": 1, "name": "Anemia"}, {"id": 2, "name": "Crohn's"}, {"id": 3, "name": "Sepsis"},
               {"id": 4, "name": "Failed build"}]
BUILDS = [{"run_timestamp": T1, "id": 1, "count": 611, "status": "SUCCESS"},
          {"run_timestamp": T1, "id": 2, "count": 593, "status": "SUCCESS"},
          {"run_timestamp": T1, "id": 3, "count": 247, "status": "SUCCESS"},
          {"run_timestamp": T1, "id": 4, "count": 0, "status": "FAILED"},
          {"run_timestamp": T1, "id": 9, "count": 5, "status": "SUCCESS"}]  # no longer registered
SQL_DIR = os.path.join(stubs.ROOT, "solution", "characterization", "sql")
PART3 = [1, 2, 9, 210, 410, 901, 923, 925]  # OD-49


def log(ts, cohort_id, domain="demographics", analyses="1,2,9", build_ts=T1, status="SUCCESS"):
    """One log row (`patient_cov_log_<domain>`, stacked into `patient_cov_log`), as the tile and recipes
    read it."""
    return {"run_timestamp": ts, "id": cohort_id, "build_timestamp": build_ts, "domain": domain,
            "analyses": analyses, "count": 1, "rows": 1, "status": status}


def by_id(rows):
    return {r["id"]: r for r in rows}


def load_tool():
    path = os.path.join(stubs.ROOT, "tools", "render_feature_extraction.py")
    spec = importlib.util.spec_from_file_location("render_feature_extraction", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Catalogue(unittest.TestCase):
    """The analyses offered per domain match the render (OD-46, OD-48) and OD-49's defaults."""

    def test_domains_and_analyses_match_the_render(self):
        tool = load_tool()
        with open(os.path.join(SQL_DIR, "MANIFEST.json")) as fh:
            manifest = json.load(fh)
        self.assertEqual(xs.DOMAINS, tool.DOMAINS)
        self.assertEqual(xs.DOMAINS, EXTRACTION_DOMAINS)
        self.assertEqual([(a, d) for a, _, d in xs.ANALYSES], [(a, d) for a, _, d in tool.ANALYSES])
        self.assertEqual([(a["analysis_id"], a["domain"]) for a in manifest["analyses"]],
                         [(a, d) for a, _, d in xs.ANALYSES])
        for analysis_id, label, _ in xs.ANALYSES:
            self.assertTrue(label.endswith("(%d)" % analysis_id), label)
        self.assertEqual(sorted(xs.DOMAIN_LABELS), sorted(xs.DOMAINS))
        self.assertEqual(ex.SESSION_ID, tool.SESSION_ID)
        self.assertEqual(ex.EXTRACTION_TOKEN, tool.MODES["person"]["cohort_table"])

    def test_defaults_are_the_part_3_set(self):
        self.assertEqual(list(xs.DEFAULT_SELECTION), xs.DOMAINS)
        self.assertEqual(sorted(a for ids in xs.DEFAULT_SELECTION.values() for a in ids), PART3)
        for domain, ids in xs.DEFAULT_SELECTION.items():
            self.assertTrue(all(xs.ANALYSIS_DOMAIN[a] == domain for a in ids), domain)

    def test_chosen_analyses(self):
        self.assertEqual(xs.chosen_analyses(lambda key: None), PART3)  # nothing saved: OD-49
        chosen = {"extraction_analyses_drug": ["412", "413"], "extraction_analyses_visit": [],
                  "extraction_analyses_condition": ["210", "410"]}  # 410 is not a condition analysis
        # Unsaved tiles keep their defaults (demographics, risk score); an emptied one gives nothing.
        self.assertEqual(xs.chosen_analyses(chosen.get), [1, 2, 9, 210, 412, 413, 901])
        everything = {xs.selection_key(d): [str(a) for a, _, dom in xs.ANALYSES if dom == d] for d in xs.DOMAINS}
        self.assertEqual(len(xs.chosen_analyses(everything.get)), 35)

    def test_contract_and_names_apart_from_characterization(self):
        self.assertIn(xs.EXTRACTION_SUBMISSION, LOCAL_KEYS)
        for domain in xs.DOMAINS:
            self.assertIn(xs.selection_key(domain), LOCAL_KEYS)
        # The tile inlines both modules into one namespace, which refuses a shared top-level name.
        import solution.setup.characterization as ch
        mine = {n for n in vars(xs) if not n.startswith("__")} - {"as_int", "batch_errors", "latest_by_id",
                                                                   "SUCCESS", "live_submission", "utc_timestamp"}
        self.assertEqual(mine & set(vars(ch)), set())


class ExtractionRows(unittest.TestCase):
    def test_built_cohorts_offered_none_ticked(self):
        rows = xs.extraction_rows(DEFINITIONS, BUILDS, [])
        self.assertEqual([r["id"] for r in rows], [1, 2, 3])  # 4 failed, 9 not registered, no population
        self.assertFalse(any(r["submit"] for r in rows))  # on request: nothing by default
        self.assertEqual({r["status"] for r in rows}, {xs.NOT_EXTRACTED})

    def test_statuses_after_runs(self):
        builds = BUILDS + [{"run_timestamp": T3, "id": 2, "count": 600, "status": "SUCCESS"}]
        logs = [log(T2, 1), log(T2, 1, "condition", "210"), log(T2, 2),
                log(T2, 3), log(T2, 3, "drug", "410", status="FAILED")]  # one domain of cohort 3 failed
        rows = by_id(xs.extraction_rows(DEFINITIONS, builds, logs))
        self.assertEqual(rows[1]["status"], xs.EXTRACTED)
        self.assertEqual(rows[1]["extracted"], T2)
        self.assertEqual(rows[1]["extracted_analyses"], [1, 2, 9, 210])
        self.assertEqual(rows[1]["detail"], "Analyses extracted: 1, 2, 9, 210")
        self.assertEqual(rows[2]["status"], xs.REBUILT_SINCE_EXTRACTED)
        self.assertEqual(rows[3]["status"], xs.EXTRACTION_FAILED)
        self.assertEqual(rows[3]["extracted_analyses"], [1, 2, 9])  # its successful domain counts (OD-58)
        # The failed domain redone later: the cohort is extracted again.
        rows = by_id(xs.extraction_rows(DEFINITIONS, BUILDS, logs + [log(T3, 3, "drug", "410")]))
        self.assertEqual((rows[3]["status"], rows[3]["extracted_analyses"]), (xs.EXTRACTED, [1, 2, 9, 410]))
        rows = by_id(xs.extraction_rows(DEFINITIONS, BUILDS, [log(T2, 1)], imported_at=T3))
        self.assertEqual(rows[1]["status"], xs.REIMPORTED_SINCE_EXTRACTED)

    def test_analyses_add_up_over_runs(self):
        logs = [log(T1, 1), log(T2, 1, "procedure", "502,504")]
        self.assertEqual(xs.extracted_analyses(logs), {1: [1, 2, 9, 502, 504]})

    def test_saved_batch_and_written_back_batch(self):
        saved = [{"id": 1, "replace": True, "saved": T3, "analyses": PART3}]
        rows = by_id(xs.extraction_rows(DEFINITIONS, BUILDS, [log(T2, 1)], saved))
        self.assertEqual((rows[1]["status"], rows[1]["submit"], rows[1]["replace"]), (xs.EXTRACTION_IN_BATCH, True, True))
        # Every analysis of the entry logged SUCCESS since it was saved: it expired (nothing clears the
        # batch; an open Setup page may also write an old copy back).
        done = [{"id": 1, "replace": False, "saved": T1, "analyses": [1, 2, 9]}]
        self.assertEqual(xs.live_extraction_submission(done, [log(T2, 1)]), [])
        self.assertFalse(by_id(xs.extraction_rows(DEFINITIONS, BUILDS, [log(T2, 1)], done))[1]["submit"])
        # A success logged before it was saved does not count; a failed run leaves it pending.
        self.assertEqual(xs.live_extraction_submission(done, [log(T1[:-1] + "0Z", 1)]), done)
        self.assertEqual(xs.live_extraction_submission(done, [log(T2, 1, status="FAILED")]), done)

    def test_only_the_failed_domains_stay_pending(self):
        entry = {"id": 1, "replace": True, "saved": T1, "analyses": PART3}
        logs = [log(T2, 1), log(T2, 1, "condition", "210", status="FAILED")]
        self.assertEqual(xs.pending_analyses(entry, logs), [210, 410, 901, 923, 925])
        self.assertEqual(xs.live_extraction_submission([entry], logs, "condition"), [dict(entry, analyses=[210])])
        self.assertEqual(xs.live_extraction_submission([entry], logs, "demographics"), [])
        # Entries saved before they carried analyses have nothing pending.
        self.assertEqual(xs.live_extraction_submission([{"id": 1, "saved": T1}], []), [])


class ReplacePerAnalysis(unittest.TestCase):
    EXTRACTED = {1: [1, 2, 9]}

    def test_only_a_cohort_holding_every_chosen_analysis_needs_replace(self):
        rows = [{"id": 1, "name": "Anemia", "submit": True}]
        self.assertEqual(xs.validate_extraction(rows, [1, 2], self.EXTRACTED, [1, 9]),
                         ["Anemia: cohort 1 already holds every chosen analysis. Tick Replace to extract them "
                          "again."])
        rows[0]["replace"] = True
        self.assertEqual(xs.validate_extraction(rows, [1, 2], self.EXTRACTED, [1, 9]), [])

    def test_an_overlap_saves_only_the_new_analyses(self):
        # The owner's case: cohort 1 holds some of the chosen analyses and 806 is added.
        rows = [{"id": 1, "name": "Anemia", "submit": True}, {"id": 2, "submit": True, "replace": True}]
        self.assertEqual(xs.validate_extraction(rows, [1, 2], self.EXTRACTED, [1, 2, 806]), [])
        saved = xs.extraction_submission(rows, [1, 2, 806], T3, self.EXTRACTED)
        self.assertEqual([e["analyses"] for e in saved], [[806], [1, 2, 806]])
        rows[0]["replace"] = True
        self.assertEqual(xs.extraction_submission(rows, [1, 2, 806], T3, self.EXTRACTED)[0]["analyses"], [1, 2, 806])

    def test_adding_an_analysis_needs_no_replace(self):
        rows = [{"id": 1, "name": "Anemia", "submit": True}]
        self.assertEqual(xs.validate_extraction(rows, [1], self.EXTRACTED, [502, 504]), [])
        self.assertEqual(xs.overlapping_ids(self.EXTRACTED, [502]), [])
        self.assertEqual(xs.overlapping_ids(self.EXTRACTED, [2, 502]), [1])

    def test_other_refusals(self):
        self.assertEqual(xs.validate_extraction([{"id": 4, "name": "X", "submit": True}], [1], {}, PART3),
                         ["X: cohort 4 has no successful build. Build it in Build Cohorts first."])
        self.assertEqual(xs.validate_extraction([], [1], {}, PART3), ["Tick In batch on at least one cohort."])
        self.assertEqual(xs.validate_extraction([{"id": 1, "name": "A", "submit": True}], [1], {}, []),
                         ["A: no analysis is chosen. Choose analyses in Choose Patient Covariates, then save the "
                          "batch again."])

    def test_the_batch_keeps_the_choice_made_when_saved(self):
        rows = [{"id": 2, "submit": True}, {"id": 3}]
        saved = xs.extraction_submission(rows, ["901", 210], T3)
        self.assertEqual(saved, [{"id": 2, "replace": False, "saved": T3, "analyses": [210, 901]}])
        # The run reads the batch's own choice, not the tiles as they are now.
        self.assertEqual(xs.selected_extraction(saved, [1, 2], {}), {2: [210, 901]})
        self.assertEqual(xs.selected_extraction([], [1], {}), {})
        # Without Replace the run drops what the cohort holds by now, and skips it when nothing is left.
        self.assertEqual(xs.selected_extraction([{"id": 1, "saved": T3, "analyses": [2, 806]}], [1],
                                                self.EXTRACTED), {1: [806]})
        self.assertEqual(xs.selected_extraction([{"id": 1, "saved": T3, "analyses": [2]}], [1], self.EXTRACTED), {})
        self.assertEqual(xs.selected_extraction([{"id": 1, "replace": True, "saved": T3, "analyses": [2]}], [1],
                                                self.EXTRACTED), {1: [2]})
        with self.assertRaises(ValueError):  # saved before entries carried analyses
            xs.selected_extraction([{"id": 2, "saved": T3}], [2], {})

    def test_domain_selection(self):
        selection = {1: [1, 2, 210, 901], 2: [410], 3: [9]}
        self.assertEqual(xs.domain_selection(selection, "demographics"), {1: [1, 2], 3: [9]})
        self.assertEqual(xs.domain_selection(selection, "drug"), {2: [410]})
        self.assertEqual(xs.domain_selection(selection, "device"), {})


TABLES = {t: "DB.CDM.%s" % t.upper() for t in st.OMOP_TABLES}
PATHS = {t: "DB.RES.%s" % t.upper() for t in
         [f(d) for d in xs.DOMAINS for f in (ex.domain_dataset, ex.domain_ref_dataset, ex.domain_log_dataset)] +
         ["cohort"]}
CHARACTERIZATION_TABLES = [t.upper() for t in st.TABLES]
SELECTION = {1: [1, 2, 9, 210, 901], 2: [2, 212]}


class DomainStatements(unittest.TestCase):
    def statements(self, connection_type, domain, selection=None):
        args = ("rwdtmp_sol__pc_%s_" % domain, "`cat`.`scratch`") if connection_type == "Databricks" else (None, None)
        return ex.domain_statements(connection_type, domain, TABLES, PATHS, selection or SELECTION, *args)

    def test_every_dialect_is_fully_resolved_and_ordered(self):
        for ct in st.FOLDERS:
            statements, scratch, mine = self.statements(ct, "condition")
            self.assertEqual(mine, {1: [210], 2: [212]})
            text = "\n".join(statements)
            self.assertEqual(re.findall(r"@\w+", text), [], ct)
            first_delete = next(i for i, s in enumerate(statements) if s.startswith("DELETE"))
            before, after = statements[:first_delete], statements[first_delete:]
            # Everything that reads the data runs before any output is deleted.
            self.assertEqual([s.split("(")[0] for s in before[:3]],
                             ["CREATE TABLE IF NOT EXISTS DB.RES.PATIENT_COV_CONDITION ",
                              "CREATE TABLE IF NOT EXISTS DB.RES.PATIENT_COV_REF_CONDITION ",
                              "CREATE TABLE IF NOT EXISTS DB.RES.PATIENT_COV_LOG_CONDITION "], ct)
            self.assertTrue(any("ROW_NUMBER()" in s and "IN (1, 2)" in s for s in before), ct)
            for analysis_id in (210, 212):
                self.assertTrue(any(s.startswith("INSERT INTO") and "SELECT f.row_id, %d," % analysis_id in s
                                    for s in before), (ct, analysis_id))
            # Per cohort and chosen analysis: delete, insert the new rows, add new names; drop staging.
            pairs = "((cohort_definition_id = 1 AND analysis_id IN (210)) OR (cohort_definition_id = 2 AND " \
                    "analysis_id IN (212)))"
            self.assertEqual(after[0], "DELETE FROM DB.RES.PATIENT_COV_CONDITION WHERE %s" % pairs, ct)
            self.assertTrue(after[1].startswith("INSERT INTO DB.RES.PATIENT_COV_CONDITION ("), ct)
            self.assertIn("entry.cohort_definition_id = 1 AND s.analysis_id IN (210)", after[1], ct)
            self.assertTrue(after[2].startswith("INSERT INTO DB.RES.PATIENT_COV_REF_CONDITION ("), ct)
            self.assertIn("NOT IN (SELECT covariate_id FROM DB.RES.PATIENT_COV_REF_CONDITION)", after[2], ct)
            self.assertIn("'patient_cov_condition'", after[2], ct)
            self.assertEqual({s.split()[0] for s in after[3:]}, {"DROP"}, ct)
            # No minimum cell count (OD-20); the characterization's tables and the other domains untouched.
            self.assertNotIn("< 5", text, ct)
            for name in CHARACTERIZATION_TABLES + ["PATIENT_COV_DRUG", "PATIENT_COV_REF", "PATIENT_COV_LOG"]:
                self.assertIsNone(re.search(r"DB\.RES\.%s\b(?!_)" % name, text), (ct, name))

    def test_only_the_chosen_analyses_run(self):
        statements, _, mine = self.statements("Snowflake", "demographics")
        self.assertEqual(mine, {1: [1, 2, 9], 2: [2]})
        ran = sorted(int(a) for a in re.findall(r"SELECT f\.row_id, (\d+),", "\n".join(statements)))
        self.assertEqual(ran, [1, 2, 9])  # 2 once for both cohorts

    def test_a_domain_without_a_choice_only_creates_its_tables(self):
        statements, scratch, mine = self.statements("Redshift", "device")
        self.assertEqual(mine, {})
        self.assertEqual(scratch, [])
        self.assertEqual(len(statements), 3)
        self.assertTrue(all(s.startswith("CREATE TABLE IF NOT EXISTS") for s in statements))

    def test_every_analysis_renders_in_every_dialect(self):
        everything = {1: [a for a, _, _ in xs.ANALYSES]}
        for ct in st.FOLDERS:
            for domain in xs.DOMAINS:
                statements, _, mine = self.statements(ct, domain, everything)
                self.assertEqual(sorted(mine[1]), [a for a, _, d in xs.ANALYSES if d == domain])
                self.assertEqual(re.findall(r"@\w+", "\n".join(statements)), [], (ct, domain))

    def test_every_qualified_omop_column_has_its_table_in_scope(self):
        # W4.5: `condition_era.person_id` fails once the table has a quoted full name.
        everything = {1: [a for a, _, _ in xs.ANALYSES]}
        for ct in st.FOLDERS:
            for domain in xs.DOMAINS:
                for statement in self.statements(ct, domain, everything)[0]:
                    for name in set(re.findall(r"\b(%s)\.\w+" % "|".join(st.OMOP_TABLES), statement)):
                        in_scope = re.search(r"%s\s+(AS\s+)?%s\b" % (re.escape(TABLES[name]), name), statement)
                        self.assertTrue(in_scope, "%s: %s.<column> without %s in scope" % (ct, name, name))

    def test_databricks_scratch_tables(self):
        statements, scratch, _ = self.statements("Databricks", "risk_score")
        prefix = "`cat`.`scratch`.`rwdtmp_sol__pc_risk_score_"
        for kind in ("cohort", "rows", "ref"):
            self.assertIn(prefix + kind + "`", scratch)
        self.assertTrue(all(t.startswith(prefix) for t in scratch), scratch)
        self.assertIn(prefix + "rwdfeatxcov_1`", scratch)
        with self.assertRaises(ValueError):
            ex.domain_statements("Databricks", "drug", TABLES, PATHS, SELECTION)
        with self.assertRaises(ValueError):
            ex.domain_statements("Snowflake", "genes", TABLES, PATHS, SELECTION)

    def test_scratch_prefixes_do_not_cross(self):
        self.assertEqual(extraction_scratch_prefix("SOL"), "rwdtmp_sol__pc_")
        self.assertEqual(extraction_scratch_prefix("SOL", "drug"), "rwdtmp_sol__pc_drug_")
        name = "rwdtmp_sol__pc_drug_rwdfeatxcov_1"
        self.assertTrue(is_extraction_scratch_table(name, "SOL", "drug"))
        self.assertFalse(is_extraction_scratch_table(name, "SOL", "device"))  # parallel domains
        self.assertFalse(is_project_scratch_table(name, "SOL"))
        self.assertFalse(is_characterization_scratch_table(name, "SOL"))
        self.assertFalse(is_extraction_scratch_table("rwdtmp_sol__ch_rwdfeatxcov_1", "SOL"))
        self.assertFalse(is_extraction_scratch_table("rwdtmp_sol__c3_codesets", "SOL"))

    def test_tables(self):
        create = ex.create_table("t", ex.COVARIATE_COLUMNS, "Redshift")
        self.assertIn("cohort_start_date DATE", create)
        self.assertIn("analysis_id INTEGER", create)
        self.assertIn("covariate_value DOUBLE", ex.create_table("t", ex.COVARIATE_COLUMNS, "Databricks"))
        self.assertEqual([c for c, _ in ex.DOMAIN_REF_COLUMNS][-1], "dataset")
        self.assertEqual([c for c, _ in ex.LOG_COLUMNS],
                         ["run_timestamp", "cohort_definition_id", "build_timestamp", "domain", "analysis_ids",
                          "entry_count", "row_count", "status", "error", "seconds"])
        self.assertEqual(sorted(v.lower() for v in xs.EXTRACTION_LOG_COLUMNS.values()),
                         sorted(c for c, _ in ex.LOG_COLUMNS if c not in ("error", "seconds")))


class OutputSqlRuns(unittest.TestCase):
    """The SQL this module writes (not FeatureExtraction's), run in SQLite on stand-in staging tables."""

    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.paths = {t: t for t in PATHS}
        self.db.execute("CREATE TABLE cohort (cohort_definition_id, subject_id, cohort_start_date, cohort_end_date)")
        for statement in ex.domain_table_statements("Snowflake", "demographics", self.paths):
            self.db.execute(statement)

    def load(self, entries, rows, names):
        """entries: [(row_id, cohort, subject, start)]; rows: [(row_id, analysis, covariate, value)];
        names: [(covariate, analysis)] for the staged ref."""
        for t in ("rwdpcov_cohort", "rwdpcov_rows", "rwdpcov_ref"):
            self.db.execute("DROP TABLE IF EXISTS %s" % t)
        self.db.execute("CREATE TABLE rwdpcov_cohort (row_id, cohort_definition_id, subject_id, cohort_start_date, "
                        "cohort_end_date)")
        self.db.execute(ex.create_staging_statements("Snowflake", "rwdpcov_rows", ex.STAGED_COLUMNS)[1]
                        .replace("TEMP ", ""))
        self.db.execute(ex.create_staging_statements("Snowflake", "rwdpcov_ref", ex.STAGED_REF_COLUMNS)[1]
                        .replace("TEMP ", ""))
        self.db.executemany("INSERT INTO rwdpcov_cohort VALUES (?, ?, ?, ?, '2020-12-31')", entries)
        self.db.executemany("INSERT INTO rwdpcov_rows VALUES (?, ?, ?, ?)", rows)
        self.db.executemany("INSERT INTO rwdpcov_ref VALUES (?, ?, ?, ?, 'A', 'Demographics', -365, 0, 'Y')",
                            [(c, "C%d" % c, c // 1000, a) for c, a in names])

    def run_outputs(self, selection):
        statements, _, _ = ex.domain_statements("Snowflake", "demographics", TABLES, self.paths, selection)
        first_delete = next(i for i, s in enumerate(statements) if s.startswith("DELETE"))
        for statement in statements[first_delete:]:
            if not statement.startswith("DROP"):
                self.db.execute(statement)

    def rows(self, table):
        return sorted(self.db.execute("SELECT * FROM %s" % table).fetchall())

    def test_one_row_per_entry_and_chosen_analysis(self):
        # Subject 7 has two entries in cohort 1: each keeps its own rows (OD-19). Cohort 2 chose only 2,
        # so its gender row, computed because cohort 1 chose 1, is not written.
        self.load([(1, 1, 7, "2020-01-01"), (2, 1, 7, "2020-06-01"), (3, 2, 8, "2020-02-01")],
                  [(1, 1, 8507001, 1), (2, 1, 8507001, 1), (3, 1, 8532001, 1), (1, 2, 1002, 71), (3, 2, 1002, 40)],
                  [(8507001, 1), (8532001, 1), (1002, 2)])
        self.run_outputs({1: [1, 2], 2: [2]})
        self.assertEqual(self.rows("patient_cov_demographics"),
                         [(1, 7, "2020-01-01", 1, 8507001, 1.0), (1, 7, "2020-01-01", 2, 1002, 71.0),
                          (1, 7, "2020-06-01", 1, 8507001, 1.0), (2, 8, "2020-02-01", 2, 1002, 40.0)])
        self.assertEqual([(r[0], r[-1]) for r in self.rows("patient_cov_ref_demographics")],
                         [(1002, "patient_cov_demographics"), (8507001, "patient_cov_demographics"),
                          (8532001, "patient_cov_demographics")])

    def test_replace_redoes_only_the_chosen_pairs_and_keeps_reference_ids(self):
        self.load([(1, 1, 7, "2020-01-01"), (2, 2, 8, "2020-02-01")],
                  [(1, 1, 8507001, 1), (2, 1, 8532001, 1), (1, 2, 1002, 50)], [(8507001, 1), (8532001, 1), (1002, 2)])
        self.run_outputs({1: [1, 2], 2: [1]})
        # Cohort 1's gender redone: now subject 9 only. Its age and cohort 2's rows stay; no duplicates.
        self.load([(1, 1, 9, "2020-03-01")], [(1, 1, 8532001, 1)], [(8532001, 1)])
        self.run_outputs({1: [1]})
        self.assertEqual(self.rows("patient_cov_demographics"),
                         [(1, 7, "2020-01-01", 2, 1002, 50.0), (1, 9, "2020-03-01", 1, 8532001, 1.0),
                          (2, 8, "2020-02-01", 1, 8532001, 1.0)])
        self.assertEqual([r[0] for r in self.rows("patient_cov_ref_demographics")], [1002, 8507001, 8532001])

    def test_counts_and_log(self):
        self.load([(1, 1, 7, "2020-01-01")], [(1, 1, 8507001, 1)], [(8507001, 1)])
        self.run_outputs({1: [1]})
        self.db.executemany("INSERT INTO cohort VALUES (?, ?, '2020-01-01', '2020-12-31')", [(1, 7), (1, 8), (2, 9)])
        counts = self.db.execute(ex.domain_count_query(self.paths, "demographics", {1: [1, 2], 2: [2]})).fetchall()
        self.assertEqual(sorted(counts), [(1, 2, 1), (2, 1, 0)])  # entries, rows written
        row = [T2, 1, T1, "demographics", "1,2", 2, 1, "SUCCESS", "", 3]
        for statement in st.log_statement("patient_cov_log_demographics", [row], "Snowflake", ex.LOG_COLUMNS):
            self.db.execute(statement)
        self.assertEqual(self.rows("patient_cov_log_demographics"), [tuple(row)])


class FakeFrame:
    def __init__(self, rows):
        self.rows = rows

    def itertuples(self, index=False):
        return iter(self.rows)


class Recipes(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(pc, "get_sql_path", side_effect=lambda t: "R.%s" % t.upper())
        p.start()
        self.addCleanup(p.stop)

    def run_domain(self, domain, submission, logs=(), counts=(), fail=False):
        """Run the recipe with DSS stubbed. Returns (log rows or the error, every session's statements)."""
        reads = {"cohort_definition": DEFINITIONS, "cohort_building_log": BUILDS,
                 ex.domain_log_dataset(domain): list(logs)}
        values = {pc.EXTRACTION_SUBMISSION: submission, "main_connection": "conn"}
        sessions = []

        def query(q, pre_queries=None, post_queries=None):
            sessions.append(pre_queries)
            if fail and any("SELECT f.row_id" in s for s in pre_queries):
                raise Exception("boom")
            return FakeFrame(list(counts) if "COALESCE" in q else [])
        exe = mock.MagicMock()
        exe.query_to_df.side_effect = query
        with mock.patch.object(pc.dataiku, "Dataset", side_effect=lambda name, **k: name), \
                mock.patch.object(pc, "read_rows", side_effect=lambda ds, cols: reads[ds]), \
                mock.patch.object(pc, "cohort_connection_type", return_value="Snowflake"), \
                mock.patch.object(pc, "scratch_schema", return_value=None), \
                mock.patch.object(pc, "get_setting", side_effect=lambda n, default=None: values.get(n, default)), \
                mock.patch.object(pc, "utc_timestamp", return_value=T3), \
                mock.patch.object(pc, "SQLExecutor2", return_value=exe):
            try:
                return pc.extract_domain(domain), sessions
            except ValueError as e:
                return e, sessions

    def test_a_domain_runs_its_pending_analyses_in_one_session_then_logs(self):
        batch = [{"id": 1, "saved": T1, "analyses": [1, 2, 210]}, {"id": 2, "saved": T1, "analyses": [212]}]
        rows, sessions = self.run_domain("condition", batch, counts=[(1, 611, 9000), (2, 593, 4000)])
        create, extract, count, write_log = sessions
        self.assertEqual(len(create), 3)
        self.assertTrue(extract[0].startswith("CREATE TABLE IF NOT EXISTS R.PATIENT_COV_CONDITION"))
        self.assertIn("R.CONDITION_ERA condition_era", "\n".join(extract))
        self.assertEqual(count, [])
        self.assertEqual(rows, [[T3, 1, T1, "condition", "210", 611, 9000, "SUCCESS", "", 0],
                                [T3, 2, T1, "condition", "212", 593, 4000, "SUCCESS", "", 0]])
        (insert,) = write_log
        self.assertTrue(insert.startswith("INSERT INTO R.PATIENT_COV_LOG_CONDITION (run_timestamp, "))
        # Nothing else is written: no other domain's tables, no stacked ref or log, no project variable.
        text = "\n".join(s for session in sessions for s in session)
        self.assertIsNone(re.search(r"R\.PATIENT_COV_(REF|LOG)\b(?!_)", text))

    def test_a_domain_with_nothing_pending_creates_its_tables_only(self):
        rows, sessions = self.run_domain("device", [{"id": 1, "saved": T1, "analyses": [1]}])
        self.assertEqual((rows, len(sessions), len(sessions[0])), ([], 1, 3))

    def test_a_failed_domain_logs_then_fails_its_recipe(self):
        error, sessions = self.run_domain("demographics", [{"id": 1, "saved": T1, "analyses": [1]}], fail=True)
        self.assertIsInstance(error, ValueError)
        self.assertIn("Extraction of demographics failed for cohorts 1 (see patient_cov_log_demographics): boom",
                      str(error))
        self.assertIn("'demographics', '1', 0, 0, 'FAILED', 'boom'", sessions[-1][0])

    def test_the_batch_is_checked_again(self):
        # Extracted, then saved again without Replace: the held analysis is dropped, nothing runs.
        rows, sessions = self.run_domain("demographics", [{"id": 1, "saved": T3, "analyses": [1]}], [log(T2, 1)])
        self.assertEqual((rows, len(sessions)), ([], 1))
        # A batch that cannot run (no successful build) still fails the recipe.
        error, _ = self.run_domain("demographics", [{"id": 4, "saved": T3, "analyses": [1]}])
        self.assertIsInstance(error, ValueError)
        # Logged SUCCESS since it was saved: nothing pending, nothing runs.
        rows, sessions = self.run_domain("demographics", [{"id": 1, "saved": T1, "analyses": [1]}], [log(T2, 1)])
        self.assertEqual((rows, len(sessions)), ([], 1))

    def test_a_rerun_redoes_only_the_failed_domain(self):
        batch = [{"id": 1, "saved": T1, "analyses": [1, 210]}]
        logs = {"demographics": [log(T2, 1, analyses="1")],
                "condition": [log(T2, 1, "condition", "210", status="FAILED")]}
        rows, _ = self.run_domain("demographics", batch, logs["demographics"])
        self.assertEqual(rows, [])
        rows, _ = self.run_domain("condition", batch, logs["condition"], counts=[(1, 611, 9000)])
        self.assertEqual([r[4] for r in rows], ["210"])


if __name__ == "__main__":
    unittest.main()
