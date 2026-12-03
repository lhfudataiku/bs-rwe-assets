"""The checked-in FeatureExtraction SQL (W4.1 and W4.2; W4b.1; W4b.7; W4b.9).

Part 1: complete, rendered, in its folder's dialect. Part 2: it fits the build machinery (R5, R6):
it splits into statements, its scratch tables are created before use and dropped, Databricks scratch
tables render, and every OMOP table it reads is one the project always imports. All of it holds for
both modes: aggregated (`<connection>/`, the characterization) and person (`<connection>/person/
<analysis_id>/`, the extract, R9 and OD-51), whose analysis and covariate ids equal the aggregated
render's. The analyses are the 35 of OD-46.

Reproducing it needs Java and the pinned jars, so that is `tools/render_feature_extraction.py --check`,
not a unit test.
"""
import importlib.util
import json
import os
import re
import unittest

import stubs

stubs.install()

from solution.recipes.sql_text import render_temp_tables, split_statements  # noqa: E402
from solution.setup.sql_dialect import DATABRICKS, REDSHIFT, SNOWFLAKE, detect_dialect  # noqa: E402
from solution.variables import MANDATORY_TABLES, MANDATORY_VOCABULARY  # noqa: E402

SQL_DIR = os.path.join(stubs.ROOT, "solution", "characterization", "sql")
BUILT_IDS = [1, 2, 3, 4, 8, 9, 10, 210, 410, 901, 923]
FOLDER_DIALECT = {"snowflake": SNOWFLAKE, "databricks": DATABRICKS, "redshift": REDSHIFT}
TEMPLATE_SYNTAX = re.compile(r"\{\s*@|\}\s*\?\s*\{")  # SqlRender's {@x} ? {...} : {...}
# How each dialect names a scratch table: session temp tables (Snowflake, Redshift), Delta tables (R6).
SCRATCH = {"snowflake": r"\b(rwdfeatx\w+)", "redshift": r"#(\w+)", "databricks": r"@temp_database_schema\.(\w+)"}
CREATE = {"snowflake": r"CREATE\s+TEMP\s+TABLE\s+", "redshift": r"CREATE\s+TABLE\s+", "databricks": r"CREATE\s+TABLE\s+"}
DROP = r"DROP\s+TABLE\s+(?:IF\s+EXISTS\s+)?"
COMMENTS = re.compile(r"--[^\n]*|/\*.*?\*/", re.S)


def load_tool():
    path = os.path.join(stubs.ROOT, "tools", "render_feature_extraction.py")
    spec = importlib.util.spec_from_file_location("render_feature_extraction", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def mode_folders(tool):
    """(mode, connection folder, folder relative to `sql/`, {part: file}) for every rendered folder:
    the aggregated one and one person folder per analysis, per connection."""
    for mode, mode_spec in tool.MODES.items():
        subfolders = [""] if mode == "aggregated" else [os.path.join("person", str(a)) for a, _, _ in tool.ANALYSES]
        for folder in FOLDER_DIALECT:
            for sub in subfolders:
                yield mode, folder, os.path.join(folder, sub) if sub else folder, mode_spec["files"]


def sql_files(rel):
    return sorted(n for n in os.listdir(os.path.join(SQL_DIR, rel)) if n.endswith(".sql"))


def read(*parts):
    with open(os.path.join(SQL_DIR, *parts), encoding="utf-8", newline="") as fh:
        return fh.read()


def checked_in(tool):
    """{path relative to `sql/`: text} of every rendered SQL file."""
    files = {}
    for _, _, rel, parts in mode_folders(tool):
        for name in parts.values():
            files[os.path.join(rel, name)] = read(rel, name)
    return files


class RenderedSql(unittest.TestCase):
    def setUp(self):
        self.tool = load_tool()
        self.manifest = json.loads(read("MANIFEST.json"))

    def test_manifest_matches_the_tool(self):
        self.assertEqual(self.manifest, self.tool.manifest())
        self.assertEqual(self.manifest["presets"], self.tool.PRESETS)
        self.assertIn("VisitConceptCountLongTerm", self.manifest["presets"])
        # Dropped (owner, 2026-11-25): biased against a population with one year of history.
        self.assertFalse([p for p in self.manifest["presets"] if p.endswith("AnyTimePrior")])
        person = self.manifest["modes"]["person"]
        self.assertEqual(person["folder"], "<connection>/person/<analysis_id>/")
        self.assertEqual(person["scratch_table"], "cov_1")
        self.assertNotIn("status", self.manifest)  # no longer staged

    def test_both_modes_are_recorded(self):
        modes = self.manifest["modes"]
        self.assertEqual(sorted(modes), ["aggregated", "person"])
        self.assertTrue(modes["aggregated"]["aggregated"])
        self.assertFalse(modes["person"]["aggregated"])
        self.assertEqual(modes["person"]["row_id_field"], "row_id")

    def test_the_35_analyses(self):
        ids = [a for a, _, _ in self.tool.ANALYSES]
        self.assertEqual(len(ids), 35)
        self.assertEqual(len(set(ids)), 35)
        self.assertEqual(sorted(self.tool.NON_DEFAULT), [2, 8, 9, 10, 923, 925])
        self.assertEqual(len([a for a in self.manifest["analyses"] if a["default"]]), 29)
        self.assertLessEqual(set(self.tool.BUILT_PRESETS), set(self.tool.PRESETS))
        self.assertFalse([p for p in self.tool.PRESETS if p.endswith("AnyTimePrior")])  # OD-06
        self.assertEqual(sorted(self.tool.ANALYSIS_TABLES), sorted(ids))
        # OD-48's table, in its order.
        self.assertEqual(self.tool.DOMAIN_ANALYSES, {
            "demographics": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10], "condition": [210, 212], "drug": [410, 412, 413],
            "procedure": [502, 504], "device": [602, 604], "measurement": [702, 704, 710, 712, 714, 716],
            "observation": [802, 804, 806, 808], "risk_score": [901, 902, 903, 904], "visit": [923, 925]})
        self.assertEqual(list(self.tool.DOMAIN_ANALYSES), self.tool.DOMAINS)
        self.assertEqual(self.manifest["modes"]["person"]["domains"], self.tool.DOMAIN_ANALYSES)

    def test_every_folder_has_every_part(self):
        self.assertEqual(sorted(os.listdir(SQL_DIR)), ["MANIFEST.json", "NOTICE", "databricks", "redshift", "snowflake"])
        for folder in FOLDER_DIALECT:
            self.assertEqual(sorted(os.listdir(os.path.join(SQL_DIR, folder))),
                             sorted(list(self.tool.PARTS.values()) + ["person"]))
            self.assertEqual(sorted(os.listdir(os.path.join(SQL_DIR, folder, "person")), key=int),
                             [str(a) for a, _, _ in self.tool.ANALYSES])
        for _, _, rel, files in mode_folders(self.tool):
            self.assertEqual(sql_files(rel), sorted(files.values()), rel)

    def test_fully_rendered_with_only_the_documented_placeholders(self):
        for mode, folder, rel, files in mode_folders(self.tool):
            allowed = {"@cdm_database_schema", self.tool.MODES[mode]["cohort_table"]}
            if folder == "databricks":
                allowed.add("@temp_database_schema")
            for name in files.values():
                sql = read(rel, name)
                self.assertTrue(sql.startswith("-- Generated by tools/render_feature_extraction.py"), name)
                self.assertNotIn("\r", sql, name)
                self.assertIsNone(TEMPLATE_SYNTAX.search(sql), "%s/%s" % (rel, name))
                self.assertLessEqual(set(re.findall(r"@\w+", sql)), allowed, "%s/%s" % (rel, name))

    def test_construction_is_in_its_folders_dialect(self):
        for mode, folder, rel, _ in mode_folders(self.tool):
            sql = read(rel, "construction.sql")
            detected = detect_dialect(sql)
            if detected is None and mode == "person":
                # A one-analysis file can be too short to fingerprint (no date arithmetic): its scratch
                # table must still take its folder's form.
                self.assertRegex(sql, CREATE[folder] + {"snowflake": "rwdfeatxcov_1", "redshift": "#cov_1",
                                                        "databricks": r"@temp_database_schema\.rwdfeatxcov_1"}[folder], rel)
                continue
            self.assertEqual(detected, FOLDER_DIALECT[folder], rel)

    def test_omop_tables_read(self):
        # One fixed token for every OMOP table, vocabulary included; not the user's script naming.
        from solution.characterization.statements import OMOP_TABLES
        recorded = set()
        for analysis in self.manifest["analyses"]:
            recorded |= set(analysis["omop_tables"])
        self.assertEqual(set(OMOP_TABLES), recorded | {"observation_period"})
        for folder in FOLDER_DIALECT:
            sql = read(folder, "construction.sql")
            self.assertEqual(set(re.findall(r"@cdm_database_schema\.(\w+)", sql)), recorded, folder)


class PersonMode(unittest.TestCase):
    """R9, OD-51: one person construction per analysis, writing the characterization's ids."""

    def setUp(self):
        self.tool = load_tool()
        self.manifest = json.loads(read("MANIFEST.json"))

    def test_ids_equal_in_both_modes(self):
        for folder in FOLDER_DIALECT:
            aggregated = self.tool.id_signature(read(folder, "construction.sql"))
            self.assertEqual(sorted(aggregated[1]), sorted(a for a, _, _ in self.tool.ANALYSES), folder)
            expressions, analyses = [], []
            for analysis_id, _, _ in self.tool.ANALYSES:
                person = self.tool.id_signature(read(folder, "person", str(analysis_id), "construction.sql"))
                expressions += person[0]
                analyses += person[1]
                self.assertEqual(person[1], [analysis_id], (folder, analysis_id))
            self.assertEqual(sorted(expressions), sorted(aggregated[0]), folder)
            self.assertEqual(sorted(analyses), sorted(aggregated[1]), folder)

    def test_each_file_holds_its_analysis_and_reads_its_tables(self):
        mandatory = set(MANDATORY_TABLES + MANDATORY_VOCABULARY)
        recorded = {a["analysis_id"]: a["omop_tables"] for a in self.manifest["analyses"]}
        for folder in FOLDER_DIALECT:
            for analysis_id, _, _ in self.tool.ANALYSES:
                sql = read(folder, "person", str(analysis_id), "construction.sql")
                self.assertEqual(self.tool.person_tables(sql), {"cov_1": analysis_id}, (folder, analysis_id))
                tables = set(re.findall(r"@cdm_database_schema\.(\w+)", sql))
                self.assertEqual(sorted(tables), recorded[analysis_id], (folder, analysis_id))
                self.assertEqual(tables - mandatory, set(), (folder, analysis_id))  # OD-46, OD-50
                self.assertIn("@extraction_cohort cohort", sql, (folder, analysis_id))
                self.assertIn("cohort.row_id", sql, (folder, analysis_id))
                self.assertNotIn("@characterization_cohort", sql, (folder, analysis_id))
                query = read(folder, "person", str(analysis_id), "query_covariates.sql")
                self.assertEqual(set(re.findall(r"cov_\d+\b", query)), {"cov_1"}, (folder, analysis_id))

    def test_the_check_fails_on_a_changed_or_moved_id(self):
        files = checked_in(self.tool)
        self.tool.check_analysis_files(files, files)  # passes as checked in
        changed = dict(files)
        key = os.path.join("snowflake", "construction.sql")
        changed[key] = changed[key].replace("* 1000 + 410", "* 1000 + 411", 1)
        with self.assertRaises(SystemExit):
            self.tool.check_analysis_files(files, changed)  # a built analysis's id moved
        moved = dict(files)
        key = os.path.join("redshift", "person", "412", "construction.sql")
        moved[key] = moved[key].replace("* 1000 + 412", "* 1000 + 411", 1)
        with self.assertRaises(SystemExit):
            self.tool.check_analysis_files(moved, files)

    def test_the_built_analyses_are_all_there(self):
        for folder in FOLDER_DIALECT:
            ids = self.tool.ids_by_analysis(read(folder, "construction.sql"))
            self.assertLessEqual(set(BUILT_IDS), set(ids), folder)


class FitsTheBuildMachinery(unittest.TestCase):
    """Part 2: what the characterization recipe (part 3) relies on."""

    def scratch(self, folder, pattern_prefix, sql):
        return {name.lower() for name in re.findall(pattern_prefix + SCRATCH[folder].lstrip("\\b"), sql, re.I)}

    def setUp(self):
        self.tool = load_tool()

    def test_statements_split(self):
        for _, _, rel, _ in mode_folders(self.tool):
            # A one-domain person construction can be short (procedure: 10 statements).
            self.assertGreater(len(split_statements(read(rel, "construction.sql"))), 50 if "person/" not in rel else 5, rel)
            self.assertGreater(len(split_statements(read(rel, "cleanup.sql"))), 10 if "person/" not in rel else 2, rel)

    def test_each_result_query_is_one_select(self):
        """The recipes wrap each in `INSERT INTO <result table> (...)`."""
        for _, _, rel, files in mode_folders(self.tool):
            for name in files.values():
                if not name.startswith("query_"):
                    continue
                statements = split_statements(read(rel, name))
                self.assertEqual(len(statements), 1, "%s/%s" % (rel, name))
                self.assertEqual(COMMENTS.sub(" ", statements[0]).split()[0].upper(), "SELECT", "%s/%s" % (rel, name))

    def test_scratch_tables_are_created_before_use_and_all_dropped(self):
        for _, folder, rel, _ in mode_folders(self.tool):
            construction, cleanup = read(rel, "construction.sql"), read(rel, "cleanup.sql")
            created = self.scratch(folder, CREATE[folder], construction)
            self.assertGreater(len(created), 10 if "person/" not in rel else 2, rel)  # cov_ref, analysis_ref, cov_1
            used = set()
            for name in sql_files(rel):
                used |= {n.lower() for n in re.findall(SCRATCH[folder], read(rel, name), re.I)}
            self.assertEqual(used - created, set(), rel)
            dropped = self.scratch(folder, DROP, construction) | self.scratch(folder, DROP, cleanup)
            self.assertEqual(created - dropped, set(), "%s leaves scratch tables behind" % rel)

    def test_databricks_scratch_tables_render(self):
        for mode, _, rel, _ in mode_folders(self.tool):
            if not rel.startswith("databricks"):
                continue
            rendered, tables = render_temp_tables(read(rel, "construction.sql"), "Databricks",
                                                  "rwdtmp_sol__x_", "`catalog`.`scratch`")
            self.assertEqual(len(tables), len(set(tables)))
            self.assertTrue(all(t.startswith("`catalog`.`scratch`.`rwdtmp_sol__x_rwdfeatx") for t in tables))
            # Analysis 10 (time in cohort) reads only the cohort table, no OMOP table.
            self.assertIn(self.tool.MODES[mode]["cohort_table"], rendered, rel)
            self.assertLessEqual(set(re.findall(r"@\w+", rendered)),
                                 {"@cdm_database_schema", self.tool.MODES[mode]["cohort_table"]}, rel)

    def test_every_omop_table_read_is_always_imported(self):
        always = set(MANDATORY_TABLES + MANDATORY_VOCABULARY)
        for _, _, rel, _ in mode_folders(self.tool):
            for name in sql_files(rel):
                read_tables = set(re.findall(r"@cdm_database_schema\.(\w+)", read(rel, name)))
                self.assertEqual(read_tables - always, set(), "%s/%s" % (rel, name))


if __name__ == "__main__":
    unittest.main()
