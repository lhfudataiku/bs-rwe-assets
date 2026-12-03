# v1.2 revision: records

> **Lifecycle:** Record (append-only) · **Part:** 2 · **Audience:** asset owner, auditors and coding
> agents reproducing a run · **Authority:** what each step of the v1.2 revision ran, on which project,
> with which results, commits and leftovers · **Update when:** a run completes; entries are appended
> or annotated, never rewritten.

Moved verbatim from `solution-revision-plan.md` (now [`scope.md`](scope.md)) on 2026-11-30. The text
keeps its original labels (step, part, stage, decision N); [`README.md`](README.md#old-to-new) maps
them to the current ids. Decisions recorded here have entries in [`decisions.md`](decisions.md).

## W0 Spike (step 0)

Run on 2026-11-20 on DSS 15.2.0, in the scratch project `TMP_RWD_SPIKE_R`, created for the spike with
the owner's approval and deleted afterwards. Nothing in `SOL_RWD_COHORT_DISCOVERY` or the `PREP_RWD_*`
projects changed; they were only read. The `bs-snowflake`, `bs-databricks` and `redshift-solutions`
connections were all usable by the owner's account; no OAuth grant was blocked. Python ran inside DSS as a
custom Python scenario step.

**R4: resolved table names.** On each connection, one external dataset pointed at the 1K prep `person`
table and one managed output was built by a group recipe on the in-database engine. The Redshift output
was given the mixed-case, hyphenated table name `${projectKey}_Out-RS`. The spike compared
`get_location_info()["info"]["quotedResolvedTableName"]` with the names in the build job's SQL and with
today's `set_table_variables()`:

| Connection | `quotedResolvedTableName` = job SQL | Today's `get_sql_path()` |
| --- | --- | --- |
| Snowflake | Yes, `"DKU_SOLUTION_DESIGN"."SOL_DESIGN"."PREP_RWD_SF_1K_PERSON_SF"` | Drops the database: `"SOL_DESIGN"."PREP_RWD_SF_1K_PERSON_SF"` |
| Databricks | Yes, `` `se-sandbox`.`business_solutions`.`PREP_RWD_DB_1K_person_db` `` | Drops the catalog: `` `business_solutions`.`PREP_RWD_DB_1K_person_db` `` |
| Redshift | Yes, `"PREP_RWD_RS_1K_person_rs"`, `"TMP_RWD_SPIKE_R_Out-RS"` | Unquoted: `TMP_RWD_SPIKE_R_Out-RS` |

- The key is present for all three connection types.
- `info` also carries `catalog` and `schema` only when the dataset sets them, plus `table`,
  `connectionName` and `databaseType`.
- `${projectKey}` is expanded in all three.
- The prep datasets set a catalog explicitly (`DKU_SOLUTION_DESIGN`, `se-sandbox`), so today's code works
  only because those catalogs are the connection defaults. The Databricks catalog contains a hyphen and
  needs the quoting.
- Redshift folds even quoted names to lowercase (`tmp_rwd_spike_r_out-rs`).

*Design consequence:* R4 unchanged.

**R5: session temporary tables through `pre_queries`.** `SQLExecutor2(connection=...).query_to_df(query,
pre_queries=..., post_queries=...)` was called on each connection, using names prefixed `rwdspike_`.

| Behaviour | Snowflake | Redshift | Databricks |
| --- | --- | --- | --- |
| Temp table created in `pre_queries` is visible to the count query | Yes (`CREATE TEMPORARY TABLE`) | Yes (`#table`) | `CREATE TEMPORARY TABLE` is rejected; `CREATE TEMPORARY VIEW` works, chained views too |
| Temp object visible in the next call | No | No | No |
| Failing statement | Exception naming it: `During pre-query '<statement>': ...` | Same | Same |
| Several statements in one string | Rejected (`Actual statement count 2 did not match the desired statement count 1`) | Accepted | Rejected (parse error) |
| DML in `pre_queries` without `COMMIT` | Lost (the DDL persists, the rows do not) | Lost (DDL rolled back too) | Kept (auto-commit) |
| `post_queries=["COMMIT"]` | Rows kept | Rows kept | Fails: `COMMIT` is not a statement |

Stretch on Snowflake: the solution's mapped E4 script for cohort 1 (Anemia) was split outside quotes and
comments into 22 statements. Its target table was redirected to `"SOL_DESIGN"."rwdspike_cohort"`; it read
the solution's imported tables only. It was run as `pre_queries` with `COMMIT`. The count in the same
call and in a new session was 611, equal to E4.

*Design consequences for R5:*

- Commit per dialect, as now written in R5: `post_queries=["COMMIT"]` on Snowflake and Redshift, none on
  Databricks.
- The statement splitter is required, not optional: Snowflake and Databricks reject multi-statement
  strings.
- Atomicity differs by dialect:
  - Redshift: a cohort's statements run as one transaction, so a failure keeps the previous rows.
  - Snowflake: each DDL commits. The `DELETE` and `INSERT` of the cohort rows are only committed by the
    `TRUNCATE` after them, so a failure before that keeps the previous rows too.
  - Databricks: every statement commits on its own. A failure after the `DELETE` leaves that cohort empty
    until the next run. `cohort_building_log` must record it as failed, which R5 already does.
- R6 unchanged. Atlas Databricks scripts `INSERT` into their temporary tables, so temporary views cannot
  replace them; the `rwdtmp_` Delta tables stay.

**R3: dashboard filters on statistics cards.** The DSS 15 documentation lists charts and dataset tables as
the filterable insights ([dashboard filters](https://doc.dataiku.com/dss/15/dashboards/filters.html)). The
15.x release notes add nothing on statistics cards. Live test:
- A synthetic 60-row Snowflake table `rwdspike_syn` (no SYNPUF data) with `GRP` A/B/C, `CAT2` X/Y and
  `V` numeric.
- A dashboard with one chart (count by `CAT2`) and one statistics card (frequency table on `CAT2`,
  summary of `V`).
- A dashboard filter on `GRP` = A, set by the owner on dataset `syn_sf`.

The chart changed, and the statistics card did not. The card has its own sample (`dataSpec`) and ignores
page filters. *Design consequence:* R3 as now written: charts for the distributions, and dataset-table
tiles for the frequency tables. Open question 4 is closed.

**R2: custom Setup tile that reads a dataset and writes a variable.** One `PROJECT_VARIABLES_EDIT` tile
(HTML/JS plus Python `do()`, the select-box pattern) was added to the scratch project's Setup:

- **Read.** `do()` read the first rows of `syn_sf` with `dataiku.Dataset(...).iter_tuples()` and the
  tile rendered them as an editable table.
- **Write.** "Save" sent the edited rows to `do()`, which wrote them as a JSON list to the `local`
  variable `rwdspike_submission` with `api_client().get_project(...).set_variables()`. The value showed
  after a page reload, and `dku project get-variables` read it back.
- **Validation.** A row without a name was refused through a returned `{"ok": false, "errors": [...]}`.
  The tile showed the message.
- **Exception.** An exception raised in `do()` reached the tile's failure callback as the full Python
  traceback from `dataiku/customui/server.py`, ending with the message.
- **Setup section.** A project only gets a Setup page through the App Designer action "Add a setup
  section". The public API cannot set it; `useAppHomepage` alone is not enough. This does not affect the
  solution, which already has one, nor its copies.

*Design consequences for R2:*
- The tile's `do()` catches its own errors and returns `{"ok": false, "errors": [...]}`, so the user sees
  a sentence and not a traceback.
- Saving through `do()` (read, merge, `set_variables`) is the write path, so the batch is validated in
  Python before it is stored.

**Scratch objects.** All were removed, and the removals were verified on 2026-11-20:
- **Project.** `TMP_RWD_SPIKE_R` was deleted, with no data dropped. It held:
  - datasets `src_sf`, `src_db`, `src_rs`, `out_sf`, `out_db`, `out_rs` and `syn_sf`;
  - recipes `grp_sf`, `grp_db` and `grp_rs`;
  - scenario `rwdspike`;
  - insights `dJru2KM` and `RIEbMKn`;
  - dashboard `4PsEojE`;
  - the R2 Setup tile, whose manifest was restored before deletion;
  - the variable `rwdspike_submission`.
- **Tables dropped by exact name, then checked absent:**
  - `TMP_RWD_SPIKE_R_out_sf` and `rwdspike_syn` (Snowflake);
  - `TMP_RWD_SPIKE_R_out_db` (Databricks);
  - `tmp_rwd_spike_r_out-rs` and an empty `tmp_rwd_spike_r_out_rs`, created when the dataset still had
    its first name (Redshift);
  - `rwdspike_commit_a`, `rwdspike_commit_b` and `rwdspike_cohort`, dropped in the probes themselves.
- **Prep data.** The three 1K prep `person` tables still hold 1,000 rows and show as built.

## W1–W3 Foundation, cohort build and Setup (steps 1–3)

**Step 1 status (2026-11-23): repo part done (`d0a11e9`, fix `e41c6d3`); DSS part done; E4 passed on SF, DB and RS. Step 1 is done.**

- **R4.** `get_sql_path()` returns `quotedResolvedTableName`, and `set_table_variables()` is gone. A
  dataset that is not on Snowflake, Databricks or Redshift raises with the supported list
  (`tests/test_sql_paths.py`).
- **R7.** `solution/utils/variables.py:get_setting(name, variables=None, default=None)` is the one
  reader. A key that is absent, None or `""` falls through to the next scope; `False`, `0` and `[]`
  count as values. All repo reads use it.
  - The contract (`STANDARD_DEFAULTS`, `LOCAL_KEYS`, `RETIRING_KEYS`) is in `solution/variables.py`.
    `tests/test_variables.py` fails on a key outside it and on direct scope access.
    `tools/app_manifest.py --check` also names Setup parameters outside it; the live manifest has none.
  - `write_cohorts()` no longer writes `cohort_build_error`.
  - `tools/app_manifest.py` inlines `get_setting` into the tiles, so the live tiles now differ from the
    repo until the manifest is reapplied.
- **R8.** `tests/test_imports.py` fails if `solution/` imports anything outside the standard library,
  `dataiku`, `dataikuapi`, `pandas`, `numpy` and the project libraries. The technical requirements
  draft (wiki 03) states the default-environment requirement.

DSS part, approved by the owner on 2026-11-23:

1. **Bundle export.** None separately; the owner leaves it to the project macro test.
2. **Library.** Resynced to `d0a11e9`.
   - **Manifest: reapplied.** Only the Python of the 4 tiles changed, and `tools/app_manifest.py --check`
     on the refetched manifest passes, variable contract included.
   - The deployed code of section 2 tiles 0, 3 and 5 was run outside DSS against the live project. It
     lists `PREP_RWD_SF_1K`, and the prep project's 15 Snowflake tables for both table tiles.
   - Not checked: the Setup page in the browser, and the cohort tile (section 8 tile 1), which needs
     DSS's own Python process.
3. **Scenarios: done.**
   - "Update project variables" is deleted, along with its call steps in "Build Cohort Dashboard",
     "Create Cohort Scripts", "Import Datasets from DataPrep Project" and "Reconfigure Connections".
   - Five scope reads now use `get_setting()`:
     - "Reconfigure Connections": `main_connection`, `folder_connection` and `enable_pipeline`;
     - "⚠️ Format Solution⚠️": the prep project key and the two import lists.
   - No scenario reads a scope directly any more.
4. **Variables: done.**
   - Only `days_prior_to_cohort_startdate` (4 recipes) and `cohort_definition_id` (1 recipe) are used
     as `${...}`. No dataset, recipe, scenario, insight, dashboard or folder uses any other key.
   - `standard` now holds `days_prior_to_cohort_startdate`, `enable_pipeline`,
     `cohort_script_table_naming`, `temp_schema`, `cdm_standard_tables_map` and `cohort_definition_id`.
   - `local` lost `cohort_build_error`, and nothing outside the contract remains.
   - The values from before the change are kept outside the repo.
5. **Verify: E4 passes on SF, DB and RS (2026-11-23).**
   - On `e41c6d3`, cohorts 1 / 2 / 3 give 611 / 593 / 247 on all three databases.
     - Checksums are identical everywhere and equal to 11-19: subject-id sums 321170 / 313922 / 129590,
       plus the summed start and end offsets.
     - Snowflake ran in SOL; Databricks and Redshift ran in TMP, whose `python/solution` now follows
       `solution-revision-v1-2`.
     - "Create Cohort Scripts", "Write Cohort to Datasets" and "Build Covariate Datasets" succeeded on
       each; the covariate build ends in WARNING on DB and RS (bad-date warnings below).
   - **The new mapped scripts use `quotedResolvedTableName`.** That is their only difference from the
     11-19 scripts:
     - Snowflake gains the database;
     - Databricks gains the catalog;
     - Redshift gains quotes.

     Atlas scratch names stay bare.
   - **First rerun on `d0a11e9` failed (R4 regression, fixed in `e41c6d3`).** "Create mapped scripts"
     raised `Dataset cohort cannot be used : declare it as input or output of your recipe`.
     - The mapping runs in the Python recipe `compute_lMM00YKr`, which declares no CDM or cohort
       tables. `get_sql_path()` now opens datasets with `ignore_flow=True`.
     - The spike had called `get_location_info()` from a scenario step, so it did not catch this.
   - **Databricks moved to `bs-databricks-per-user`.** `bs-databricks` refused every query (`403 API
     tokens are disabled for your organization`). With the owner's approval, `PREP_RWD_DB_1K` was
     repointed and rebuilt on `bs-databricks-per-user` (migration plan, B3).
     - The solution's DB run used `main_connection` = `bs-databricks-per-user`.
     - No Atlas or `rwdtmp_` scratch table was left behind.
     - TMP is back on `PREP_RWD_RS_1K` / `redshift-solutions`, with its variables restored.
   - **Open findings:**
     - `OUTPUT_DATA_BAD_DATE` warnings in the covariate build: 22,590 on DB and RS, 0 on SF (11,295 on
       11-19). Unexplained.
     - "Reconfigure Connections" moves datasets but does not drop their old tables. TMP's DB run left 34
       managed `tmp_rwd_sol_v112_test_*` tables in `business_solutions.default` on
       `bs-databricks-per-user`. Dropped with the owner's approval on 2026-11-23; each was then
       checked absent by name (`information_schema` still listed them for a while afterwards).
     - `map_cohort_script_paths.py` reports every per-cohort error as "Missing required OMOP tables
       across cohorts". R2 rewrites ingestion.

**Step 2 status (2026-11-23): repo part done (`0c4b88a`, error cleanup `a764faa`); DSS part done, both projects on `a764faa`; E4 and the Databricks forced failure passed. Step 2 is done.**

- **R5.** `solution/pipelines/build_cohorts.py:build_cohorts()` is the body of a static Python recipe
  `build_cohorts`. `write_cohorts.py` and its scenario helpers are gone.
  - It reads the batch from `uploaded_cohort_definition` and each mapped script from the folder.
  - Per cohort, one `SQLExecutor2.query_to_df(count, pre_queries=statements, post_queries=commit)`.
    `commit` is `["COMMIT"]` on Snowflake and Redshift and empty on Databricks.
  - A failed cohort is logged with the table's current count and the error (1,000 characters at most).
    The build continues, appends every row to `cohort_building_log` in one session, then raises.
  - `register_cohorts` is not in this step. It needs `cohort_submission` (R2), so it lands in step 3
    with the removal of `compute_cohort_definition` and "Build Cohort Metadata Dataset".
- **Splitter and literals.** `solution/recipes/sql_text.py` holds both, with no imports.
  - `split_statements()` splits on `;` outside quotes, backticks and comments. Tests cover every
    script in `cohort_scripts/{snowflake,databricks,redshift,postgre}`; the E4 Anemia script gives
    the spike's 21 statements.
  - `sql_literal()` doubles backslashes on all three dialects. It doubles quotes on Snowflake and
    Redshift and escapes them as `\'` on Databricks.
  - The ingestion (`map_cohort_script_paths.py`) already uses it for names, descriptions and
    filenames. The rest of R2 is unchanged.
- **R6.** Mapped scripts now keep `@temp_database_schema.<name>`. `build_cohorts` renders it:
  - the bare name on Snowflake and Redshift;
  - `<scratch>.rwdtmp_<project key>__c<id>_<name>` on Databricks.

  The scratch schema is `temp_schema` if set, else the schema of the `cohort` table. A cohort's
  scratch tables are dropped first and again in `finally`. Every build starts by dropping
  `rwdtmp_<project key>__c*` tables left by a crash, using `SHOW TABLES ... LIKE`; this sweep never
  fails the build. Scripts mapped before this change hold bare names and still run, but without R6.
  Rerun "Create Cohort Scripts" first.
- **Not tested offline:**
  - that DSS accepts a Python recipe whose SQL outputs are written only through `SQLExecutor2`;
  - `SHOW TABLES ... LIKE` through `SQLExecutor2` on Databricks.

  Both are checked in the DSS part.

DSS part, approved by the owner on 2026-11-23, on `SOL_RWD_COHORT_DISCOVERY` and `TMP_RWD_SOL_V112_TEST`:

1. **Library.** Both resynced to `0c4b88a`.
2. **Flow.**
   - `build_cohorts` is in zone "Cohorts" on the inherited code env.
     - Inputs: `lMM00YKr`, `uploaded_cohort_definition` and the 15 imported OMOP tables.
     - Outputs: `cohort` and `cohort_building_log`, both in append mode.
   - `create_cohort` and `compute_cohort_building_log` are deleted, and their datasets kept.
   - DSS accepts a Python recipe whose SQL outputs are written only through `SQLExecutor2`.
3. **Scenarios.**
   - "Write Cohort to Datasets" is one non-recursive forced build of the two outputs.
   - "Drop SQL Temporary Tables", "Build Cohort Dataset" and "Build Cohort Log Dataset" are deleted.
   - In "⚠️ Format Solution⚠️", step 8 deletes only `compute_cohort_definition`, and only if it exists.
     The step that cleared "Drop SQL Temporary Tables" is removed.
   - The pre-change definitions are kept outside the repo.
4. **Verify: E4 passes on SF, DB and RS.** Counts are 611 / 593 / 247, and checksums equal step 1 on
   every database. Every log row says SUCCESS with an empty error.
   - Snowflake ran in SOL; the covariate build after it succeeded.
   - Redshift ran in TMP, before and after the Databricks leg.
   - Databricks ran in TMP on `PREP_RWD_DB_1K` / `bs-databricks-per-user`; TMP is back on Redshift.
   - The mapped scripts keep `@temp_database_schema.`.
   - The start-of-build sweep ran `SHOW TABLES IN `business_solutions`.`default` LIKE
     'rwdtmp_tmp_rwd_sol_v112_test__c*'` through `SQLExecutor2` and found nothing to drop.
5. **Forced failure on Databricks.** `SELECT * FROM rwd_forced_failure_missing_table` was inserted
   into cohort 2's mapped script, right after its Codesets temp table was filled.
   - The build logged cohort 2 FAILED with the `TABLE_OR_VIEW_NOT_FOUND` error, and cohorts 1 and 3
     SUCCESS. The recipe then failed.
   - All 18 expected `rwdtmp_` tables of the three cohorts were probed by name. None exists.
   - Rerunning "Create Cohort Scripts" restored the script, and the next build gave 611 / 593 / 247.
6. **Findings.**
   - The stored error first kept the `None: b"..."` wrapper and Java stack lines. `clean_error()`
     removes them (`a764faa`, resynced; not yet seen in a live failure).
   - A FAILED row carries the cohort's current count. Cohort 2 kept 593 rows from the previous run,
     because the script failed before its `DELETE`.
   - **Open, for step 5.** "⚠️ Format Solution⚠️" step 8 still syncs `cohort` and
     `cohort_building_log` to the filesystem and back through a sync recipe. That would give them a
     second producer next to `build_cohorts`. The project macro test runs it.
   - "Reconfigure Connections" again left 34 managed `TMP_RWD_SOL_V112_TEST_*` tables in
     `business_solutions.default` on `bs-databricks-per-user`. Dropped with the owner's approval and
     checked absent by name.
   - TMP still has stale `sync_*` recipes reading `PREP_RWD_S3_1K`; they log graph errors in jobs.
     TMP is deleted in D3 step 6.

**Step 3 status (2026-11-23): repo part done (`e3ddcbf`); DSS part done on both projects, except the checks in a browser.**

- **R1.** `solution/setup/table_naming.py:key_map(naming, prefix)` builds the key map from
  `cohort_script_table_naming` (`atlas`, `plain` or `prefix`) and `cohort_script_table_prefix`.
  - The `atlas` and `plain` maps equal `omop_cdm_atlas.json` and `omop_cdm_standard.json`.
  - `unmapped_references()` names every `@schema.table` the choice does not cover, except
    `@temp_database_schema`. Every shipped script is covered under `atlas`.
  - `cdm_standard_tables_map` left the contract. `check_omop_table_names.py` and
    `utils/folder_utils.py` are gone.
- **R2, registration.** `solution/setup/registration.py` is import-free, so it can be inlined into the
  Setup tiles.
  - It builds the tile rows (*new*, *registered*, *changed*, or *submitted, not ingested*), checks a
    batch, and builds the "Built cohorts" listing.
  - The script and its SHA-256 are stored as JSON in `cohort_definition_syntax`. That is how a script
    is recognised as registered or changed. The cohort table's schema is unchanged.
  - **Deviation from the text above:** cohort id 0 is accepted (whole numbers, 0 or more), because
    the 45-cohort demo library uses it.
- **R2, ingestion.** `solution/pipelines/register_cohorts.py:register_cohorts()` is the body of one
  static Python recipe. It replaces the CSV copy, `compute_lMM00YKr`, `compute_cohort_definition` and
  `map_cohort_script_paths.py`.
  - It reads `cohort_submission` and checks the whole batch before writing anything: the tile's
    checks against `cohort_definition`, R1 coverage, and the OMOP tables.
  - Every error of the batch is reported at once, and each names its cohort. This also replaces the
    misleading "Missing required OMOP tables" message.
  - It then writes the mapped scripts and the escaped definitions in one session.
  - R5's separate `register_cohorts` and mapping steps are merged into this one recipe.
- **Tiles.** In `app_manifest/tiles/`:
  - `register_cohorts.{py,html,js}`: load and save. `save` writes `cohort_submission` through
    `set_local()`, the one writer next to `get_setting()`. Errors come back as sentences.
  - `built_cohorts.{py,html,js}`: read-only.
- **Manifest tool.** `tools/app_manifest.py` applies a declared layout. It finds tiles by module or
  first parameter, not position, and inlines any `solution.*` import. On the step 1 manifest it:
  - removes S3 and the CSV tile;
  - renames S5 and its button ("Ingest registered cohorts");
  - adds the naming, register and built tiles;
  - refreshes the 4 wrapper tiles, whose inlined variables module gained `set_local`.

  A second run makes no change.
- **Bulk path.** `tools/register_cohorts.py <metadata.csv>` prints the submission. With
  `--project KEY --apply` it writes it; the demo library gives 45 cohorts.
- **Not tested offline:**
  - the HTML and JS in DSS's Setup page;
  - the naming tile's `visibilityCondition` syntax;
  - folder and dataset access from a tile process.

DSS results (2026-11-23, library `e3ddcbf` in both projects):

- **Changes, as listed below, on SOL and TMP.**
  - Backups of the manifest, scenarios, recipes and variables are kept outside the repo.
  - `register_cohorts` is in the "Cohort SQL Scripts" zone. "Create Cohort Scripts" is one forced
    build, "Ingest registered cohorts".
  - The three scenarios, three recipes, two metadata datasets, folder `4ktqvA1F` and
    `cdm_standard_tables_map` (both scopes) are gone.
  - "Format Solution" no longer names `cohort_metadata_copy`, the mapping folder or
    `compute_cohort_definition`. "Reconfigure Connections" no longer names `cohort_metadata` or the
    mapping folder.
  - TMP's "Create Cohort Scripts" also lost its "Update project variables" step.
  - Setup was applied with `dku app-designer set-definition -P KEY -d @file`, and `--check` is clean.
    DSS adds `allowDuplicates: true` to each parameter, so the tool now writes it.
- **Snowflake (SOL).**
  - The E4 batch without Replace was refused, with all three ids named and nothing written.
  - With Replace it was accepted, and E4 gives 611 / 593 / 247 with the E4 checksums.
  - A second batch, cohort 4 "Anemia (Crohn's test)" (a copy of the Anemia script), was ingested and
    built alone; cohorts 1–3 kept their build.
  - The tile functions, run on the live tables, list all four scripts as *registered* and all four
    cohorts as built.
  - Cohort 4 and `step3_quote_test.sql` are left in SOL for the browser check.
- **Redshift (TMP):** E4 gives 611 / 593 / 247 with the checksums.
- **Databricks (TMP, `PREP_RWD_DB_1K` / `bs-databricks-per-user`):**
  - E4 gives 611 / 593 / 247 with the checksums.
  - Cohort 4 "Anemia (Crohn's test)" was written with `\'` and built (611).
  - TMP was then switched back to Redshift.
- **Not done: the browser checks.** The built-in browser cannot open the design instance
  (organisation policy). Still open for the owner, in SOL's Setup:
  - the prefix field shows only for "Custom prefix";
  - "Register cohorts" loads, saves and shows errors as sentences;
  - "Built cohorts" lists cohorts 1–4.
- **Finding:** "Reconfigure Connections" moves the "Original Scripts" folder with the other folders.
  Scripts uploaded under one connection are not seen under the other, so each switch needs a
  re-upload. TMP's folder was empty after the switch back to Redshift, and the E4 scripts were
  uploaded again; E4 on Redshift still gives 611 / 593 / 247.
- **Leftovers:** as in step 2, switching back left 33 TMP tables in `business_solutions.default` on
  `bs-databricks-per-user`, and no `rwdtmp_` scratch table. Dropped with the owner's approval on
  2026-11-24; each was then confirmed gone by name.

**Setup revision after the owner's review (2026-11-24).** Applied to both projects' Setup;
`--check` is clean. The library change, the `mapping` choice in `register_cohorts`, reaches DSS
with the next resync.

- **Table naming.**
  - Four choices: Atlas placeholders, plain names, one prefix for every table, and a custom
    mapping table. Atlas scripts use several prefixes, which one prefix cannot express.
  - The mapping table lists every OMOP table and starts from the Atlas names. A blank row means
    the scripts do not use that table. It is stored as `cohort_script_table_map`, which joins the
    variable contract.
  - The choice is now a custom tile, saved as it changes, in its own section "Cohort Script Table
    Naming", right after **Cohort Ingestion**. The section text explains what to choose and when.
- **Register cohorts.**
  - The table refreshes itself when the pointer returns to the tile or the window regains focus
    (at most every 3 seconds); edited rows keep their edits. The upload tile raises no event, so
    a "Refresh list" button at the top of the tile, next to the upload, covers a missed refresh.
    A refresh takes a few seconds: it starts the tile's Python, reads every script and
    `cohort_definition`. The tile shows "Reading the uploaded scripts…" meanwhile.
  - Columns have fixed widths inside the tile, and the name and description are text areas that
    grow with their text.
- **Wording: three verbs.** Scripts are *uploaded*, a batch is *registered*, and the batch is
  *written* to cohort definition; then cohorts are *built*.
  - Tile button: "Register batch". Ingestion button: "Write batch to cohort definition". Statuses: *New*,
    *In batch, not written*, *Written*, *Changed since written*.
  - The "Write Cohort to Datasets" section became "Build Cohorts" (button "Build cohorts"), and
    the folder "Mapped Scripts" (`lMM00YKr`) was renamed "Written Scripts", with "Format Solution"'s
    folder list, and its link became "View written scripts".
  - The Pipeline Configuration text no longer mentions a mapping file. The Cohort Ingestion text
    names the three sections in order.

## W3 DSS part as run (step 3)

DSS part as run, on `SOL_RWD_COHORT_DISCOVERY` and `TMP_RWD_SOL_V112_TEST`:

1. **Backups:** export the manifest, scenarios, recipes and variables.
2. **Library:** resync both projects.
3. **Flow:**
   - Create the Python recipe `register_cohorts`. Its input is "Original Scripts" (`PqOBn6B3`); its
     outputs are `lMM00YKr`, `cohort_definition` and `uploaded_cohort_definition`, in append mode.
   - Delete the recipes `compute_lMM00YKr`, `compute_cohort_definition` and the one that builds
     `cohort_metadata_copy`.
   - Delete the datasets `cohort_metadata` and `cohort_metadata_copy`, and the folder `4ktqvA1F`.
4. **Scenarios:**
   - "Create Cohort Scripts" becomes one non-recursive forced build of `register_cohorts`'s outputs.
   - Delete "Check OMOP Table Variables Mapping", "Check Uploaded Cohort Metadata Schema" and
     "Build Cohort Metadata Dataset".
   - Check "⚠️ Format Solution⚠️" for references to the removed objects.
5. **Variables:** remove `cdm_standard_tables_map`.
6. **Manifest:** build it with `tools/app_manifest.py --out`, apply it to SOL, and check it with
   `--check`.
7. **Verify on SOL (Snowflake):**
   - In the browser, the naming tile's prefix field shows only for "Custom prefix".
   - The E4 scripts come up as *new*. Ids 1–3 are refused without Replace and accepted with it.
     Ingest, write, then E4 must give 611 / 593 / 247.
   - A second batch, one more script named with a quote, ingests as a new id.
   - "Built cohorts" lists both batches.
8. **Verify on TMP:** E4 on Redshift and Databricks through `tools/register_cohorts.py --apply`.
   This covers the Databricks literal escaping.

## W4 Characterization and dashboard (step 4)

### W4 inputs: R3 first proposal and findings

**Proposal (superseded on 2026-11-24 by [R3 as decided](scope.md#r3-as-decided-owner-2026-11-24)).** Precompute
every cohort and filter on the dashboard.

- Drop the `${cohort_definition_id}` filter. Carry `COHORT_DEFINITION_ID` and `COHORT_DEFINITION_NAME`
  through the 30 downstream datasets. Four chart datasets lose the id today
  (`cohort_condition_group_prevalence_prepared`, `cohort_drug_group_prevalence_prepared`,
  `cohort_location_prepared`, `popoulation_cohort_charlson_score`). Recipes to change, at least:
  - groupings `compute_cohort_count`, `compute_cohort_location`,
    `compute_cohort_condition_group_first_by_CONCEPT_NAME`,
    `compute_cohort_condition_group_first_by_CONCEPT_NAME_1`, `compute_cohort_charlson_score`,
    `compute_population_cohort_charlson_event_count`: add the cohort id to the keys;
  - window `compute_population_w_cohort_first_occurrence`: partition by cohort id and `PERSON_ID`, since
    one person can belong to several cohorts;
  - joins that match on `PERSON_ID` alone: add the cohort id;
  - prevalence denominators: per cohort.
- Add a single-select, required dashboard filter on `COHORT_DEFINITION_NAME` to both pages.
- Build the dashboard datasets at the end of "Write Cohort" (R5), so a new cohort appears without a manual
  step. Rename "Build Cohort Dashboard" to "Refresh Dashboard" and keep it for manual use.
- Remove S7/S8, the `cohort_definition_id` variable and its select tile.

**Costs and checks.**

- Person-level datasets grow with total cohort membership (sum over cohorts), not with population size.
  This all runs in-database. If a full rebuild becomes slow at 2.3M with 45 cohorts, partition the
  datasets by cohort id and rebuild only new partitions.
- Dashboard filters do not filter statistics cards (spike, 2026-11-20). Replace the 5 statistics cards
  with charts on the same columns, and frequency tables with dataset-table tiles on a per-cohort summary
  dataset. Charts and dataset tables are the only filterable tile types in DSS 15.
- Prevalence and covariate figures must equal today's single-cohort results for the same cohort; compare
  the three E4 cohorts before and after.

**Step 4 findings (2026-11-24, read from SOL's flow, dashboard and 30 insights; nothing changed).**

- **Cohort against control needs the whole population per cohort.**
  - Five dashboard figures compare the cohort with everyone else in the population:
    - sex and race (`population_cohort_demographic_prepared`);
    - Charlson score (`popoulation_cohort_charlson_score`);
    - age (`population_w_cohort_first_occurrence`);
    - incidence by county (`cohort_location_prepared`).
  - Each is a left join of the population on the one filtered cohort, then `COHORT_FLAG`.
  - With every cohort precomputed, "control" differs per cohort. Carrying the cohort id through
    these joins means one copy of the population per cohort.
  - At 2.3M persons and 50 cohorts, that is over 100M rows per person-level dataset, several
    times that for the covariate rows. The cost estimate above ("grows with total cohort
    membership") holds only for the cohort-side datasets.
- **The charts sample.**
  - All 22 charts run on the DSS engine, 14 of them on a head sample of the dataset (the first
    10,000 rows by default) and 8 on the full dataset.
  - With all cohorts in one dataset, a head sample holds the first cohorts only, so a filtered
    chart would be wrong or empty for later cohorts.
  - On the 2.3M population the person-level charts already read only the first rows today.
- **Recommended design: per-cohort aggregates.** Each dashboard dataset becomes a small table
  keyed by cohort, for example (cohort id, cohort name, group, category, persons).
  - The population totals are computed once, the cohort counts per cohort, and control = total
    − cohort.
  - Rows grow with cohorts × categories, not with the population. The charts read the full
    dataset, so the filter is exact. The 5 statistics cards become charts or dataset tables on
    these aggregates.
  - Cohort-only figures (prevalence by quarter, condition, drug and visit covariates) keep
    person- or event-level rows with the cohort id added, as planned.
- **Alternative: per-cohort copies of the population (as R3 reads now).**
  - Fewer recipe changes, but the dataset size above applies.
  - The charts would have to move to the full dataset or to in-database aggregation.

### W4.1 Rendering toolchain (step 4 part 1)

*Done (2026-11-25):*
- **How it renders.** FeatureExtraction's own assembler, `FeatureExtraction.createSql`, does the
  rendering. It is the same Java call the FeatureExtraction R package makes, in aggregated mode
  with no minimum mean or count. SqlRender then translates the result.
  - A 50-line launcher, `tools/feature_extraction/Render.java`, makes both calls.
  - `tools/render_feature_extraction.py` runs it.
- **Pins.**
  - FeatureExtraction 3.14.0, with its templates inside its jar, and SqlRender 1.19.7.
  - The three jars (FeatureExtraction, its `json` dependency and SqlRender, 240 KB in all) come from
    OHDSI's GitHub tags. They are pinned by SHA-256 and kept in `~/.cache/bs-rwe-assets/jars/`,
    never committed. `--fetch` downloads them, with the owner's approval of 2026-11-25.
- **Output.**
  - `solution/characterization/sql/{snowflake,databricks,redshift}/`, six files each: construction,
    the four result queries (binary and continuous covariates, `covariate_ref`, `analysis_ref`),
    and cleanup.
  - `MANIFEST.json` (versions, jar hashes, presets, settings, placeholders) and `NOTICE`
    (Apache-2.0).
  - `--check` reruns the tool and compares bytes. Five reruns gave identical files.
- **Dialects.** Each `construction.sql` fingerprints as its folder's dialect (the step 3 check).
  The scratch tables take the forms of Atlas's exports:
  - Snowflake: `CREATE TEMP TABLE`;
  - Redshift: `#` tables with `DISTKEY`;
  - Databricks: Delta tables named `@temp_database_schema.rwdfeatx<name>`.

  The session id is fixed (`rwdfeatx`), so the names are reproducible.
- **Placeholders left:**
  - `@cdm_database_schema.<table>` for all seven OMOP tables read: `person`,
    `observation_period`, `visit_occurrence`, `condition_era`, `drug_era`, `concept` and
    `concept_ancestor`. This is FeatureExtraction's own form, kept as a fixed token of the
    solution's SQL (owner, 2026-11-25).
    - Customised schemas never reach the SQL. The project imports the OMOP tables as datasets
      with standard names, and each token becomes that dataset's resolved SQL name, which
      carries the user's catalog, schema, prefix or suffix.
    - The R1 setting `cohort_script_table_naming` describes only how uploaded cohort scripts
      spell table names, so it does not apply here. Tying this SQL to it would break it for any
      user who picks plain names or a prefix.
    - The token is kept rather than bare names, because the SQL also uses table names as
      aliases (`person.person_id`, `cohort.subject_id`) that a bare-name replacement would
      corrupt;
  - `@characterization_cohort`, the cohorts to characterize. All of its cohorts are characterized,
    and its rows per cohort are the denominator, so cohort entries, not persons, are counted
    (part 0);
  - `@temp_database_schema`, on Databricks only.
- **Tests.** `tests/test_characterization_sql.py` checks the folders, the manifest, that nothing
  is left unrendered, the placeholders, the dialects and the tables read. Reproduction needs Java,
  so it is `--check`, not a unit test.

### W4.2 Offline checks of the rendered SQL (step 4 part 2)

*Done (2026-11-25), in `tests/test_characterization_sql.py`:*
- **Statements.** Each construction script splits with the R5 splitter: 197 statements on
  Snowflake and Redshift, 221 on Databricks. Each of the four result queries is one `SELECT`,
  which the recipe wraps in `INSERT INTO <result table>`.
- **Scratch tables.** All 34 per dialect are created before any file reads them. Each is dropped
  in the construction script or in `cleanup.sql`, so a run leaves none behind. A test with a
  leaked table confirmed the check fails.
- **Databricks.** The scratch tables render through `render_temp_tables` (R6). They become
  `<scratch schema>.rwdtmp_<prefix>rwdfeatx<name>`, leaving only `@cdm_database_schema` and
  `@characterization_cohort`.
- **Dialects.** Each construction script fingerprints as its folder's dialect (part 1).
- **Tables read.** `person`, `observation_period`, `visit_occurrence`, `condition_era`, `drug_era`,
  `concept` and `concept_ancestor`.
  - `drug_era` was optional, imported only when chosen in Setup. It is now in
    `MANDATORY_TABLES` (`solution/variables.py`), so "Import Datasets" always brings it, and
    the schema check covers it.
  - Every active prep project has a v1.1-compliant `drug_era` (index), and SOL, TMP and
    `DEMO_SF_RWD` import it already.
  - The wiki's list of imported tables needs it (step 5).
- **For part 3.** The Databricks scratch prefix must be swept like the cohort build's
  (`rwdtmp_<key>__c<id>_`). The characterization is not per cohort, so it needs its own prefix
  that the sweep also matches.

### W4.3 Engine (step 4 part 3)

*Done offline (2026-11-25):*
- **Shared batch rules: `solution/setup/batch.py`.** It holds the whole-number id, the duplicate
  id, "Tick In batch on at least one …" and "already done: tick Replace". Registration now uses it;
  its messages and behaviour are unchanged, and the inlined Setup tiles still pass.
- **What to characterize: `solution/setup/characterization.py`.** It is pure, so the tile will
  inline it.
  - Rows: the population first, then every registered cohort whose latest build succeeded, with
    its status. A cohort whose latest characterization attempt failed shows "Characterization
    failed", even after an earlier success, since a failed redo on Databricks may already have
    deleted its rows.
  - Defaults: a cohort not characterized yet is ticked; a characterized one is not.
  - The batch check (characterized needs *Replace*, no successful build is refused) and the
    saved value, `characterization_submission` (added to the variable contract).
  - The population is needed when it was never characterized or "Import Datasets" succeeded
    since; that time comes from the scenario's last successful run.
- **The SQL of one run: `solution/characterization/statements.py`.** Pure; about 240 statements on
  Snowflake.
  - `CREATE TABLE IF NOT EXISTS` for the five result tables, with types per dialect. Part 5 still
    creates the DSS datasets over them.
  - The run's cohort table: the chosen cohorts from `cohort`, plus the population (first
    observation period of 365 days or more, index one year after its start).
  - The construction script, with every `@cdm_database_schema.<table>` replaced by its resolved
    name. A table it cannot resolve raises before anything runs.
  - Then delete and insert per cohort id for `covariate` and `covariate_continuous`, inserts of
    new ids only for `covariate_ref` and `analysis_ref`, and the cleanup. Everything that reads
    the data runs before the first delete, so a run that fails there changes no result.
- **The recipe body: `solution/pipelines/characterize_cohorts.py`.**
  - Checks the saved batch again, as the authority.
  - Runs everything in one session, then reads the entries per cohort from the run's cohort
    table, and appends to `characterization_log`. The log gets SUCCESS with counts, or FAILED
    with the error for every cohort of a failed run.
  - Clears the saved batch after a success, and does nothing, without failing, when there is
    nothing to do.
- **Databricks scratch tables** are `rwdtmp_<key>__ch_<name>`. The characterization sweeps only
  its own leftovers and the build only its own, so the two can run at the same time.
- **Tests: `tests/test_characterize_cohorts.py`** (20 tests; 125 in all).
- **Left for part 5:** the five DSS datasets, the recipe and scenario, the Setup section and tile,
  and the first run on SOL.

### W4.4 Standardized differences (step 4 part 4)

**Part 4 done (2026-11-25), offline.**
- **The SQL: `solution/compare/balance.py`.** One SELECT of `covariate_balance` rows (cohort,
  comparator, covariate, its name and analysis, binary or not, both means and standard
  deviations, the standardized difference and its absolute value), for one or many cohorts
  against one comparator. `pair_balance_sql(paths, a, b)` is the one-pair case. The text uses only
  what Snowflake, Databricks and Redshift share, so one text serves all three.
  - A covariate on one side only: binary is 0 (FeatureExtraction stores no row for a covariate
    nobody has); continuous is 0 when its analysis says `missing_means_zero = 'Y'` (Charlson,
    visit counts), and otherwise NULL, with no difference.
  - Both standard deviations 0: the difference is NULL.
  - Ids are checked as whole numbers, and a cohort compared with itself is refused.
- **Precomputed, inside "Characterize cohorts".** After the result inserts, the run deletes the
  cached pairs naming its cohorts and recomputes the balance against the population for its
  cohorts. When the population itself is recomputed, every cohort whose latest characterization
  succeeded is rebalanced, and the pairs are kept. `covariate_balance` joins the tables the run
  creates if missing.
- **Which pairs: `solution/compare/comparison.py`.** A pair can be compared when both sides'
  latest characterization succeeded; cohort A is never the population, nor the same as B.
  Re-characterizing a cohort drops its pairs until someone requests them again.
- **The webapp's services: `solution/compare/services.py`** (revised the same day, decision 10:
  no scenario).
  - The choices: cohort B defaults to the population.
  - The request: a cached pair answers at once. Otherwise the viewer's project rights are
    checked (owner, admin, write or run-scenarios), then the pair is computed in a background
    thread, in one session: `comparison_requests` gets the request (time, pair, who asked;
    created on first use), then the pair is deleted and inserted.
  - The state: running, done, or failed with the database error, each as a sentence for the
    tile. A second request for a pair being computed joins it; a lock keeps two computations of
    one pair from doubling its rows on Databricks, which commits per statement.
- **Tests: `tests/test_compare_cohorts.py`** (18 tests; 143 in all). The SQL runs in SQLite
  against a hand calculation of both formulas, plus the antisymmetry, the one-sided covariates,
  zero variance, and many cohorts in one statement against one at a time.
- **Left for part 5:** the `covariate_balance` and `comparison_requests` datasets, and the webapp
  itself (HTML, JS and a thin backend over these services).

### W4.5 Flow and scenarios (step 4 part 5)

**Part 5, repo side done (2026-11-25).**
- **Setup: the "Characterize Cohorts" section** (`tools/app_manifest.py`), placed after "Build
  Cohorts": a short text, the "Characterization batch" tile, the "Characterize cohorts" button
  (scenario `Characterize_Cohorts`) and a link to `characterization_log`. The Cohort Ingestion
  text now points to it.
- **The tile:** `app_manifest/tiles/characterization_batch.{py,html,js}`, built on "Register
  cohorts": the same fixed-height table, count line, refresh and kept edits. The population is a
  fixed, greyed first row, ticked automatically when it needs computing. "Save batch" checks and
  saves `characterization_submission`.
- **Inlining fix.** The tile inlines `characterization` and `registration` into one namespace,
  and both defined `submission()`, so registration's silently replaced the characterization's.
  The characterization's is now `batch_submission()`, and `tools/app_manifest.py` refuses any
  two inlined modules that share a top-level name.
- **Shared helpers** moved into `solution/setup/characterization.py` (the log columns,
  `imported_at`, `batch_ids`), so the tile and the recipe check against the same ids.
- **DSS code kept in the repo:** `dss/recipes/characterize_cohorts.py` (the recipe body) and
  `dss/webapps/compare_cohorts/` (HTML, JS, CSS and the Flask backend over
  `solution/compare/services.py`).
- **Tests:** 149 in all; the tile is run inlined, and the backend's routes with Flask stubbed.
- **Applying it to SOL needs, in order:** the backup (stage 2); the library resync; the six
  result datasets and `comparison_requests`; the `characterize_cohorts` recipe; the scenario;
  the Setup manifest; the webapp.

**Part 5 on SOL (owner-approved, 2026-11-25).**
- **Backup.** Saved outside the repo: the Setup manifest, the old dashboard (`4OpJPy0`) and the
  "Write Cohort to Datasets" scenario. No new bundle: SOL's bundle exports dataset data, two old
  dashboard datasets had no table (`cohort_condition_group_count`, `cohort_definition_filtered`;
  both built, with the owner's approval), and the bundle content still lists `cohort_metadata`,
  deleted in step 3. **Open, for step 5:** fix SOL's bundle content settings. A failed export
  left the id `step4-part5-pre-2026-11-25` in the list; it is not a usable backup. The owner
  chose to go on, since stage 3 only adds objects; `e4-rerun-pre-2026-11-19` is the last bundle.
- **Library** resynced to `5dfb54b`, then `69a9ec0` (the fix below).
- **Flow**, in zone "Cohorts": managed Snowflake datasets `covariate`, `covariate_continuous`,
  `covariate_ref`, `analysis_ref`, `characterization_log`, `covariate_balance` and
  `comparison_requests` on `bs-snowflake` (tables `${projectKey}_<NAME>`, upper case by the
  connection's naming rule); the Python recipe `characterize_cohorts` (inputs `cohort`,
  `cohort_definition`, `cohort_building_log` and the 7 OMOP tables it reads; the first six
  datasets as outputs, append mode).
- **Scenario** "Characterize Cohorts": one non-recursive forced build of those outputs, no
  trigger. DSS gave it the id `Characterize_Cohorts`, and the Setup button uses that id.
- **Setup** applied and checked: the "Characterize Cohorts" section, the Cohort Ingestion text,
  and the refreshed inlined code of "Register cohorts" and "Built cohorts".
- **First run: failed, fixed.** FeatureExtraction reads some tables without an alias and
  qualifies their columns by the bare table name (`condition_era.person_id`); the quoted full
  name broke that. Nothing was deleted: the run failed in the construction script, and the log
  recorded FAILED for 1, 2, 3 and −1. `fill()` now keeps the bare name as alias (`69a9ec0`), with a
  test over every dialect's rendered SQL.
- **Second run: success in about 3.5 minutes.** Entries 611 / 593 / 247 (the E4 counts) and 935
  for the population; the saved batch was cleared. DSS reads the new tables with their lowercase
  schemas, as for `cohort_building_log`, so no schema reload was needed.
- **Sizes.** About 15,000–19,000 binary and 11 continuous covariates per cohort, 20,605 in
  `covariate_ref` and 13 analyses: about ten times the 2,000 estimated above. `covariate_balance`
  holds about 20,000 rows per cohort against the population.
- **Independent SQL checks, cohort 1:** share of women 0.520458 and mean age 72.942717, both
  equal to the stored values; "Inflammatory disorder of the respiratory tract" in the long-term
  window, 267 people both ways.
- **Standardized differences by hand:** cohort 3 against the population (a covariate present on
  one side only, −0.11365), and the pair cohort 1 against cohort 2 through `pair_balance_sql`
  (age 0.0280, women 0.00888, the condition group above 0.1843), all equal.
- **Pair timing:** the full pair query (17,448 rows) takes about 0.3–1 s on Snowflake, measured
  against a 1.3 s client round trip.
- **Webapp** "Compare cohorts" (`c9UUBDz`): standard, Flask backend, single process, started
  automatically, running. Its backend cannot be called with an API key (API access is off, and
  stays off), so the request, the cache and "a second request computes nothing" are the owner's
  browser check.
- **Rerun after decisions 6 (revised) and 16** (owner-approved, 2026-11-25). Library at
  `b4b1400`; the six result tables emptied (rows only); cohorts 1–3 and the population
  characterized again in about 3 minutes.
  - Entries 611 / 593 / 247 and 935 again; the saved batch cleared.
  - 11 analyses; no any-time-prior row; the smallest stored count is 5, and no balance row shows
    a side held by 1 to 4 people.
  - Binary covariates stored: 4,872 for the population, 3,595 / 2,839 / 2,725 for the cohorts,
    down from about 15,000–19,000. Balance rows against the population: 3,611 / 2,987 / 2,923.
- **Browser check passed (owner, 2026-11-26).** The "Compare cohorts" webapp works as expected:
  a pair against the population answers at once, a new pair computes then reports done, and a
  repeat request computes nothing. The batch tile and the "Cohort Characterization" heading are
  in place. **Stage 3 gate passed.** The registry pins SOL's library at `b4b1400`.

### W4.6 Dashboard, and the TMP round trip (step 4 part 6, stages 4 and 5)

**Stage 4 inventory (read only, 2026-11-26).** Headless connected to the design instance
(profile "BS Design", DSS 15.2.0). Nothing changed on SOL.
- Old dashboard `4OpJPy0` "Cohort Discovery Insights": 2 pages, 45 tiles, version 390 (last
  modified 2025-06-25). It is checked against that version at the end of the stage.
- `covariate_balance`: per cohort against the population, 11 continuous and 2,912–3,600 binary
  rows (cohort 1: 425 with |d| ≥ 0.1, 7 with |d| ≥ 0.2); one cached pair (1 against 2).
  Analyses 1, 2, 3, 4, 8, 9, 10, 210, 410, 901, 923.
- `covariate` and `covariate_continuous` hold ids only; names come from `covariate_ref`.
  Covariate names carry FeatureExtraction's long prefix ("condition_era group
  (ConditionGroupEraLongTerm) during day -365 through 0 days relative to index: …").
- The physical Snowflake columns are upper case and the DSS schemas lower case: DSS reads them,
  but an in-database chart quotes the lower-case names and fails. `cohort_definition` is upper
  case in DSS too, so its column does not match `cohort_definition_id` for a dashboard filter.
- Quarterly prevalence and county incidence have no per-cohort table: `cohort_prevalence` and
  `cohort_location_prepared` are the old single-cohort datasets (the latter has no cohort id).
  Part 5 did not add them (decision 7 says "keyed by cohort").
- `cohort_definition` also lists cohort 4, which is not characterized.

**Decided (owner, 2026-11-26).** Page 1 reads tables the flow builds from the precomputed
characterization; nothing creates datasets from the backend. Page 2 reads `covariate_balance`
itself, so a pair the webapp writes shows at once (long covariate names and ids accepted there).
The quarterly prevalence and county incidence views are deferred to a repo change of the
characterization recipe (decision 7 still holds); page 1 leaves room for them. An interim
attempt with SQL query datasets, then with library-generated queries, was dropped (never
committed).

**Result tables: upper-case DSS schemas (owner, 2026-11-26).** The library creates `covariate`,
`covariate_continuous`, `covariate_ref`, `analysis_ref`, `characterization_log` and
`covariate_balance` with unquoted columns, which Snowflake stores in upper case; their DSS
schemas were lower case, so any SQL DSS generates on them (visual recipes, in-database charts)
quoted names Snowflake does not hold. Their DSS schemas are now upper case, as the OMOP tables'
are. Redshift and Databricks ignore the case. The library is unaffected: it writes with its own
SQL, and `read_rows` matches columns in any case. The previous definitions are kept outside the
repo.

**Display flow (`dku`, 2026-11-26)**, zone "Cohorts", every recipe on the SQL engine, outputs
managed on the main connection with lower-case columns:

| Recipe | Type | Input → output | What it does |
| --- | --- | --- | --- |
| `compute_covariate_ref_display` | Prepare | `covariate_ref` → `covariate_ref_display` | `covariate` label by pattern replacement: regex `^.* relative to index: ` → empty (condition, drug and visit groups), `^age group:\s+(\d+)\s+-\s+(\d+)$` → `Age $1-$2`; `domain` from `analysis_id` (Demographics ≤ 10, Condition group 210, Drug group 410, Charlson index 901, Visits 923) |
| `compute_cohort_label` | Prepare | `cohort_definition` → `cohort_label` | `cohort` = "id · name", lower-case columns |
| `compute_characterization_latest` | Top N | `characterization_log` → `characterization_latest` | latest SUCCESS row per cohort, population included |
| `compute_covariate_balance_display` | Join | `covariate_balance` + `covariate_ref_display` + `cohort_label` (twice) → `covariate_balance_display` | labels for covariate, cohort and comparator; `comparator` = "Population" for −1 |
| `compute_covariate_continuous_display` | Join | `characterization_latest` (cohort ids) × `covariate_continuous` (cross) + `covariate_ref_display` + `cohort_label` → `covariate_continuous_display` | long form: one row per shown cohort, covariate and group; post-filter keeps the cohort's own rows and the population's (−1), and `group_label` says "Cohort" or "Population". The population rows repeat under each cohort id, so the cohort filter keeps them (reshaped 2026-11-26; was one wide row with `cohort_*` and `population_*` columns) |
| `compute_cohort_filter` | Prepare | `cohort_summary` → `cohort_filter` | `cohort_definition_id` and `cohort` of characterized cohorts: the dashboard filter's values, read by no tile (added 2026-11-27) |
| `compute_cohort_summary` | Join | `cohort_label` + `characterization_latest` (inner) + `characterization_latest` (−1, cross) → `cohort_summary` | entries, population entries, last characterization |

- The three display datasets keep the names, and the columns, the insights read; they were
  turned from query datasets into managed tables (not deleted). Built on SOL: 13,203 / 33 / 3
  rows, every row labelled.
- Visual recipes generate their SQL for the connection they sit on, and "Reconfigure
  Connections" moves their outputs like any managed dataset.
- The "Characterize Cohorts" scenario has two more steps, each a forced non-recursive build (a
  recursive one could re-run the Python recipe): "Display: labels and latest runs", then
  "Display: dashboard datasets". Not run yet: the saved batch holds cohorts 4, 6 and 7, so a
  run would characterize them.
- Dashboard-only READ is granted on the three display datasets (Cobuild asked; the project
  grants it on every old dashboard dataset the same way).

**Page 1 insights (Cobuild, 2026-11-26).** All charts on the SQL engine, whole table:
`la2qdJ1` Cohort summary (table); `bQK6isp` Largest differences vs population (horizontal
bars, top 20 by max |d|, coloured by domain); `IiqXkfk` Demographics, `KqOCUkX` Condition
groups and `KpOrTiJ` Drug groups vs population (grouped columns, cohort and population side by
side; the last two top 20 by max |d|; DSS has no horizontal grouped bars); `Tuy4BOP` Covariate
balance table vs population; `3tuEGAn` Continuous covariates vs population (table). The old
dashboard is unchanged (version 390, 45 tiles).

**How insights are built (owner, 2026-11-26).** An insight on one dataset is built as a chart in
that dataset's Charts tab, then published. KPI figures use chart custom aggregations (as the old
Prevalence card does), not new flow columns; the flow changes only for data no single dataset
holds. Page 1 is mapped insight by insight from the old page 1 (approved).

**Page 1 mapping, built (Cobuild, 2026-11-26).** Dataset charts published as insights, SQL
engine, whole table; the old insight each replaces is in brackets.
- Cohort statistics, KPI on `cohort_summary`: `RGxgbsb` Cohort ID (`fomAco8`), `Wt8i6Hp` Cohort
  Name (`F5eprpJ`), `Kdk4yEF` Cohort Created Date (`tfptKTs`), `0iW8jiX` Cohort Entries
  (`L5X1u3e`), `3dXg8Nb` Population (`rWJ8sZP`), `9ffUAnI` Population Prevalence, custom
  aggregation `sum(entries)/sum(population_entries)` (`HLkoVom`). KPI on `cohort`: `B7pTaIj`
  Distinct Patients, COUNTD(`SUBJECT_ID`) (`GuQHWHu`); `cohort` is authorized for dashboard
  users. Its column is upper case (`COHORT_DEFINITION_ID`), so whether one dashboard cohort
  filter reaches it is checked with the layout.
- Demographics, grouped columns on `covariate_balance_display` (comparator −1, cohort share
  next to population share): `jA2lcxJ` Sex, analysis 1 (`KYmld44`, `APZqNnq`); `uZo0VHH` Race,
  analysis 4 (`wcP3ndC`, `zQjpyjn`); `xkqhHqa` Age groups, analysis 3 (`AJxSRT8`). KPI on
  `covariate_continuous_display`, analysis 2: `x37NrzF` mean age (cohort), `nJkGql3` median age
  (cohort), `OSezm7a` mean age (population) (`ca7H0gj`).
- `iszrTW6` Charlson index, analysis 901: P10, P25, median, P75, P90, cohort next to population
  (`IVpIey8`, `BBCEm32`); the preset has no score bins, so no histogram.
- `uEYMBcb` Observation time, pivot table, analyses 8–10 (`4iq4qRR`).
- Kept: `bQK6isp` Largest differences, `Tuy4BOP` Balance table. Move to page 2: `KqOCUkX`,
  `KpOrTiJ`. Unused, to retire: `IiqXkfk` (split into the three demographic charts), `3tuEGAn`
  (replaced by `uEYMBcb`), `la2qdJ1` (replaced by the KPI cards). Dropped: `t0koor2` (broken).
  Deferred: `Xxqqxab`, `BOifR20`, `g5qMw28`, `MLL8Fq0`.
- `dku insight validate` flags `Kdk4yEF` (MIN of a date), `9ffUAnI` (custom measure) and
  `uEYMBcb` (pivot rows in `yDimension`). The old dashboard renders all three patterns, so
  these are taken as validator limits; the owner's visual check decides.

**Page 1 review (owner, 2026-11-26).**
- **Observation time against the population says nothing.** The population's index is one year
  after the start of observation, so its prior observation is 365 days for everyone, and its post
  observation and time in cohort are both the rest of its observation (730 days on SYNPUF). Shown
  for the cohort only.
- **No box plots (owner, 2026-11-26).** DSS's box-plot chart computes quartiles from rows,
  which the display datasets do not hold. A matplotlib figure drawn from the precomputed
  statistics was tried locally, but a static insight cannot follow the dashboard's cohort filter,
  and refreshing it per selection would need a webapp and a scenario, with one image shared by
  every viewer. Dropped, never deployed; the statistics tables carry the distributions.
- **Statistics tables** (Cobuild, pivot tables, SQL engine, whole table): `mIgsl1z` and `ps9exwQ`
  Charlson (cohort, population); `vBKBS8Y` and `31npsjI` Age (cohort, population); `wKmqPnF`
  Observation time (cohort); `3k4rL4P` Sex, `Fz2AbQs` Race, `yEQwNOL` Age groups (cohort %,
  population %, std diff).
- **Cohort and population in one table (owner, 2026-11-26)** for Charlson and Age: `8Lg0Bno`
  Charlson index statistics and `U9D7ap3` Age statistics, on the long form of
  `covariate_continuous_display`. Pivot tables with rows = `group_label` (Cohort, then
  Population) and columns N, mean, SD, min, P10, P25, median, P75, P90, max. `wKmqPnF`
  Observation time: rows = covariate, cohort only. All three rely on the dashboard's single-select
  cohort filter; without it they average across cohorts.
- N is FeatureExtraction's `count_value`. For Charlson it is below the entry count (556 of 611 for
  cohort 1) while the minimum is 0: to confirm in step 8 whether it counts entries with a
  non-zero score.
- Replaced, to retire: `iszrTW6` (Charlson columns), `uEYMBcb` (observation pivot with the
  population), `x37NrzF`, `nJkGql3`, `OSezm7a` (age KPI cards), and `mIgsl1z`, `ps9exwQ`,
  `vBKBS8Y`, `31npsjI` (the separate cohort and population tables). After the reshape, Cobuild moved
  every chart on `covariate_continuous_display` to the long form (12 in its Charts tab, 9
  published insights): `cohort_<stat>` became `<stat>` filtered to group "Cohort", `population_<stat>`
  the same with "Population", and side-by-side charts use `group_label` as the dimension. No
  insight references a removed column; `3tuEGAn` (dataset table) follows the schema.

**Page 1 layout (2026-11-26).** New dashboard `yBMGZvP` "Cohort Characterization", page
`4khRR12` "Cohort vs Population", built next to `4OpJPy0` (unchanged: version 390, 45 tiles).
- Tiles (Cobuild, 28, `dku dashboard validate` passes): an introduction; Cohort Statistics (the
  7 KPI cards, then `bQK6isp`); Cohort Demographics (`U9D7ap3` with a note, then the age group,
  sex and race charts each beside its table); Cohort Disease Burden (`8Lg0Bno` with a note);
  Cohort Observation Duration (`wKmqPnF` with a note); All covariates (`Tuy4BOP`).
- Dropped (owner): the county views `g5qMw28` and `MLL8Fq0`. The quarterly views (`Xxqqxab`,
  `BOifR20`) stay deferred, with no tile.
- **Cohort filter** (`dku`, since Cobuild cannot write dashboard filters): one single-select
  page filter on `cohort` ("id · name"), values from `cohort_summary`, default "1 · Anemia".
  `cohort_summary`, `covariate_balance_display` and `covariate_continuous_display` all carry
  `cohort`; `cohort` (Distinct Patients, `B7pTaIj`) does not, so that card is expected not to
  follow the filter. To confirm visually.
- **Owner's first look (2026-11-26).** The KPI cards do not follow the cohort filter (Distinct
  Patients shows 849 for every cohort); `bQK6isp` removed from the page (`dku`, tiles below moved
  up; 27 tiles). The DSS 15 filter page names charts and dataset tables as filterable and says
  nothing on KPI charts. The cards on `cohort_summary` in fact show "Loading Failed", while their
  chart data computes correctly with and without the filter (Cobuild, read only). The filter
  panel ran on the DSS engine (`LINO`, copied from the page default) while the charts run in
  Snowflake; it is now set to SQL. To confirm visually.
- The Age statistics row (`U9D7ap3` and its note) removed from the page (owner; 25 tiles).
- **Everything in-database (owner, 2026-11-26).** Every chart and KPI on the page runs on the SQL
  engine over the whole table. The dataset table `Tuy4BOP` could not: it read the first 10,000
  rows and filtered and sorted them in DSS. It is replaced on the page by `1BC5xDO` "All
  covariates vs population", a pivot table on `covariate_balance_display` (SQL, whole table,
  comparator −1, rows domain then covariate by |std diff| descending, up to 5,000 per domain,
  columns cohort %, population %, std diff, |std diff|). `Tuy4BOP` joins the list to retire.
- **Second look (owner, 2026-11-27).** Distinct Patients (`B7pTaIj`) removed; the remaining three
  cards of that row widened to 12 columns (24 tiles). `9ffUAnI` renamed "Characterization:
  Incidence", tile "Incidence" (it is still entries over population entries). The KPI cards on
  `cohort_summary` still failed with the panel on SQL; as a test the filter panel now takes its
  values from `covariate_balance_display` (same `cohort` column), so no tile reads the panel's own
  dataset except the balance charts that already loaded.
- **Cause found (owner, 2026-11-27).** With the panel on `covariate_balance_display` the KPI cards
  loaded and the charts on that dataset failed instead. The `cohort` labels are byte-identical in
  every dataset, so the rule is: a tile fails when it reads the filter panel's own source
  dataset. The panel now takes its values from `cohort_label`, which no tile reads. It lists
  every registered cohort, so a cohort not yet characterized (4, 6, 7 today) showed empty tiles.
- **Filter source of its own.** A Prepare recipe `compute_cohort_filter` (SQL, zone "Dashboard")
  keeps `cohort_definition_id` and `cohort` from `cohort_summary` into `cohort_filter` (managed on
  the main connection, 3 rows today: characterized cohorts only). No tile reads it; the filter
  panel takes its values from it. The "Characterize Cohorts" scenario builds it in a fourth step,
  "Display: dashboard filter" (forced, non-recursive), after the display datasets.
  Dashboard-only users may need READ on `cohort_filter`; to check.
- **Page 1 accepted (owner, 2026-11-27):** every tile loads and follows the filter, which lists
  the characterized cohorts only. Rule for page 2: each page's filter takes its values from a
  dataset no tile on that page reads.

**Page 2 reads the display copy, rebuilt after each pair (owner, 2026-11-27).** Page 2's tables
read `covariate_balance_display` (labels, domain), not raw `covariate_balance`, which supersedes
the 2026-11-26 choice. So a pair the webapp writes must reach that copy before the tile says done.
- **Repo (`d17047c`):** `solution/compare/services.py` takes a `refresh` callable. After writing
  a pair it reports "Computed …; updating the dashboard", rebuilds, then "Done: select … in the
  page filters". A pair in `covariate_balance` but missing from the copy (a failed rebuild, or
  one written before this change) is rebuilt without being computed again. The population pair
  (cohort B left at "Population") is already in the copy, so nothing runs. Rebuilds take their
  own lock, since DSS refuses two jobs on the same outputs.
- `dss/webapps/compare_cohorts/backend.py` rebuilds, in order and each alone (forced,
  non-recursive), `covariate_balance_display` and `comparison_filter` (page 2's filter values, to
  create with page 2), as the webapp's run-as identity. `balance.display_pair_query` quotes the
  copy's lower-case columns per dialect.
- Tests: 161 offline, including a new pair (compute, then rebuild), a pair already shown (nothing
  runs), a cached pair missing from the copy (rebuild only; refused without rights), a failed
  rebuild as a sentence, and the backend's build order.
- **Applied on SOL (owner-approved, 2026-11-27).**
  - `compute_comparison_filter` (Group, SQL, zone "Dashboard"): distinct `cohort_definition_id`,
    `cohort`, `comparator_id`, `comparator` of `covariate_balance_display` into
    `comparison_filter` (4 rows: cohorts 1, 2 and 3 against the population, 1 against 2). The
    scenario's last step, now "Display: dashboard filters", builds `cohort_filter` and
    `comparison_filter`.
  - Library `python/solution` reset to `d17047c` (DSS's library reset, through the dataikuapi
    client `dku` ships with; `dku` has no command for it).
  - Webapp `c9UUBDz`: backend code replaced from the repo (the live code equalled the previous
    repo version; backup outside the repo), restarted; it started without errors.

**Page 2 (2026-11-27).** Page `kB8Z5m6` "Cohort vs Cohort" on `yBMGZvP`, 7 tiles,
`dku dashboard validate` passes; page 1 and `4OpJPy0` (version 390, 45 tiles) unchanged.
- `4JKB47c` "Characterization: Compare cohorts": the webapp insight for `c9UUBDz` (`dku`; Cobuild
  cannot create webapp insights), full width at the top, titled "Request a comparison".
- `4O5IvG9` Pair, binary covariates (rows domain then covariate by |std diff| descending; cohort %,
  comparator %, std diff, |std diff|) and `YgJfYlq` Pair, continuous covariates (cohort and
  comparator mean and SD, std diff): pivot tables on `covariate_balance_display`, SQL engine,
  whole table (Cobuild), each under a heading. An introduction says how to request a pair and
  select it.
- Filters (`dku`): single-select `cohort` (default "1 · Anemia") and `comparator` (default
  "Population"), values from `comparison_filter`, which no tile reads (page 1's rule). The
  comparator list shows only pairs already computed.
- **Owner's check (2026-11-27): the tables did not follow page 2's filters.** The definitions match
  page 1's working filter and the data supports them (Cobuild, read only: 3,600 binary rows for
  Anemia against the population, 3,671 against diabetes). Page 1's working filter carries a DSS id
  (`<epoch ms>_<n>`) because the owner re-created it in the UI; page 2's were hand-written
  (`p2_cohort`). They now carry DSS-style ids. If the tables still do not follow, the filters are
  re-created in the dashboard editor (Edit → page filters), as page 1's was. With DSS-style ids
  they follow (owner, 2026-11-27): hand-written filter ids must have DSS's form.
- **Webapp follows and sets the page (owner, 2026-11-27; `b89f27e`, on SOL: library reset,
  webapp HTML, JS and backend replaced from the repo, restarted without errors).** The rebuild is
  done by the backend through the API (two forced, non-recursive dataset builds), not a scenario.
  DSS 15 documents two hooks this uses:
  - a standard webapp in a dashboard receives the page filters as `message` events
    (`event.data.type === 'filters'`): the tile's cohort A and B lists now follow the page's
    `cohort` and `comparator` filters;
  - a dashboard URL takes `pageFilters` (`cohort:in("1 · Anemia");comparator:in("Population")`):
    once a pair is ready (`cached` or `done`) and the page does not already show it, the tile
    reloads the page with that pair selected, which also refreshes the comparator list. If the
    dashboard does not let the tile navigate it, a "Show this pair on the dashboard" link stays.
  - `comparison.filter_label` and `page_filters` give the dashboard's labels ("id · name",
    "Population"); `choices` and the `cached` and `done` answers carry them. The tile's sentences
    no longer say "select … in the page filters".
  - The message schema is not documented, so the tile accepts any object naming the column
    with one selected value. Tests: 162 offline; the two browser helpers were run in node.

**Stage 4 gate passed (owner, 2026-11-27).** Both pages accepted visually. From page 2 the tile
follows the page filters, a pair is requested, computed, added to the dashboard and selected by
the page reload; with cohort B at "Population" nothing runs. The old dashboard `4OpJPy0` is
unchanged (version 390, 45 tiles). Left for stage 6 (retirement, from an approved list): the
insights replaced during this stage (`IiqXkfk`, `3tuEGAn`, `la2qdJ1`, `iszrTW6`, `uEYMBcb`,
`x37NrzF`, `nJkGql3`, `OSezm7a`, `mIgsl1z`, `ps9exwQ`, `vBKBS8Y`, `31npsjI`, `Tuy4BOP`, and the
tiles dropped from page 1: `bQK6isp`, `B7pTaIj`, `U9D7ap3`). Next: stage 5, the TMP round trip on
Redshift and Databricks.

**Part 6 closed (owner, 2026-11-27).**
- **Dashboard-only access.** `cohort_filter`, `comparison_filter` and the webapp `c9UUBDz` were
  not authorized for dashboard-only users (read from the project permissions); READ is now
  granted on all three, the other 35 grants unchanged (backup outside the repo). The READ on
  `cohort`, needed only by the dropped Distinct Patients card, goes in part 7.
- **Readability items of the stage brief.** Ranking is kept: every covariate table is sorted by
  |std diff| descending. The top-N chart was dropped by the owner (`bQK6isp`), and no prevalence
  filter is added. Accepted as covered by the ranking.
- **Moved out of part 6.** Quarterly prevalence (decision 7, a change of the characterization
  recipe) to the open questions; the county views are dropped. The meaning of Charlson's N to
  part 8. The replaced insights to part 7.
- **`Tuy4BOP`**: a "keep comparator_id = −1" step in its table script and a sort by
  `abs_std_diff` descending (`dku`), so cached pairs do not appear on page 1.

**Stage 5 on TMP (owner-approved, 2026-11-27).** On `TMP_RWD_SOL_V112_TEST` only, without the
Setup, the webapp or the dashboard.
- **Objects.** Library resynced to `8d4d282`; the 7 datasets, the recipe `characterize_cohorts`
  and the scenario "Characterize Cohorts" (id `Characterize_Cohorts`, its first step only) created
  as on SOL. The E4 batch was saved in `characterization_submission` directly; each run cleared it.
  Variables and scenarios were saved outside the repo first.
- **Redshift** (`PREP_RWD_RS_1K`): cohorts 1–3 and the population characterized in 50 s.
- **Databricks** (`PREP_RWD_DB_1K` on `bs-databricks-per-user`, switched as in step 2): the E4
  cohorts rebuilt to 611 / 593 / 247 with the step 2 checksums, then characterized in about 6
  minutes. No `rwdtmp_` table was left. TMP is back on Redshift; "Reconfigure Connections" empties
  the script folders, so the Redshift E4 scripts were registered and built again (same counts and
  checksums).
- **Same results as Snowflake.** Compared through aggregates computed in each database (no rows
  left the instances):
  - binary covariates: the same ids, counts and sums per cohort (4,872 / 3,595 / 2,839 / 2,725);
    `covariate_ref` 10,292 rows and 11 analyses everywhere;
  - balance against the population: the same rows (3,611 / 2,987 / 2,923, same covariate ids);
    the pairs 1–2 and 2–3 computed on Redshift with `pair_balance_sql` give SOL's cached rows
    (3,682 and 3,147);
  - continuous covariates: the same counts and means.
- **Rounding differs by dialect, accepted (owner, 2026-11-27).** FeatureExtraction writes
  `1.0 * x`, a decimal literal, and SqlRender keeps it. Snowflake stores binary prevalences to 6
  decimals; Redshift divides to 4 decimals before the square root of a variance, so its standard
  deviations of count covariates are low by up to 0.12% (checked against an exact recomputation);
  Databricks casts results to its 32-bit `FLOAT`. A standardized difference moves by about 10⁻⁵
  for a binary covariate and by up to about 0.1% for a count covariate on Redshift. The rendered
  SQL stays exactly SqlRender's output; a cast to double, tried in the renderer, was reverted.
- **The 9 `DEMO_SF_RWE` inputs** (read from `DEMO_DB_RWD2`): schemas unchanged against the
  snapshot of 2026-11-18.
- **2.3M timing deferred to D1** (owner): no project reads `DEMO_SF_PREP_OMOP_2M3` with this flow
  yet; it is measured when the demo copy is made from this branch.
- **Left on Databricks:** 39 managed `tmp_rwd_sol_v112_test_*` tables in
  `business_solutions.default` (33 of the flow's datasets plus the characterization's 6), as in
  step 2. Dropping them waits for the owner.

### W4.7 Retirement (step 4 part 7)

**Part 7 on SOL (owner-approved list, 2026-11-27).** With `dku`, on SOL only.
- **Backup.** No bundle: the owner leaves the export to the project macro test. Saved outside the
  repo: the definitions of every retired recipe, dataset, insight and scenario step, both
  dashboards, the Setup manifest, the variables and the permissions.
- **Flow.** 30 recipes (the plan's 29 and `compute_cohort_definition_filtered`, whose output went
  too) and 30 datasets, everything downstream of it; the 4 zones they left empty ("Covariate
  Visualisation", "Cohort Features", "Cohort Selection", "Cohort Visualization"). Nothing kept read
  them. The flow check passes (104 OK, 2 unchecked, no error).
- **Dashboard.** `4OpJPy0` and its 30 insights, and the 18 insights on no dashboard (part 6's 16,
  plus `KpOrTiJ` and `KqOCUkX`, owner). The 18 left are exactly those of `yBMGZvP`.
- **Scenarios.** "Update Dashboard Metrics" deleted. "Build Cohort Dashboard" (id kept) is now
  "Refresh Dashboard": the SQL-engine step and a chart-cache refresh of `cohort_summary`,
  `covariate_balance_display` and `covariate_continuous_display`; a refresh by dashboard fails on
  `yBMGZvP` ("Cannot read field selection"), so it names the datasets. It ran: SUCCESS. "Format
  Solution" lost its 5 steps on the old zones and datasets; "Reconfigure Connections" no longer
  materializes the 4 retired intermediates.
- **Setup.** The "Dashboard Creation" heading and "Create Cohort Dashboard" section removed through
  `tools/app_manifest.py`; `--check` passes on the live manifest. `section8_tile1.py`,
  `cohort_definition_choices` and `cohort_definition_id` are gone; `RETIRING_KEYS` is empty.
- **Permissions.** 15 dashboard READ grants removed: `cohort` and the 14 retired datasets that
  still had one. 23 remain.
- **Registry.** SOL's library pin corrected to `b89f27e`, which DSS had since part 6.
- **Snowflake tables.** Deleting the datasets did not drop their tables; the 30 retired
  `SOL_RWD_COHORT_DISCOVERY_<name>` tables in `DKU_SOLUTION_DESIGN.SOL_DESIGN` were dropped by name
  (owner). None remains; SOL keeps 48 tables there.

### W4.8 Verification (step 4 part 8)

**Part 8 on SOL (owner-approved, 2026-11-27).** Setup tile and webapp checks in the owner's
browser; tables and logs read with `dku` after each step.
- **Across databases:** stage 5 (above). TMP was not run again after the fixes below; they do not
  change a run that characterizes the population with its cohorts, as stage 5's did.
- **Independent SQL, cohort 1:** women 0.520458, mean age 72.942717, "Inflammatory disorder of
  the respiratory tract" in the long-term window 267: equal to the stored values.
- **Standardized differences by hand:** every balance row, against the population and for the
  cached pairs, equals the formula on the stored covariates (largest difference 2×10⁻¹⁶).
- **Multi-batch:** the tile ticked cohorts 4 (built 2026-11-24 15:04) and 6, 7 (15:43); one run
  characterized the three in 191 s, the population untouched. Cohort 4, a copy of cohort 1,
  gave cohort 1's covariates exactly. A run with nothing ticked characterized nothing (30 s).
- **Refusal:** cohort 1 ticked without *Replace* was refused with a sentence; nothing was saved.
- **Rebuild and Replace:** cohort 3 rebuilt with *Replace* (247 again) showed "Rebuilt since
  characterized" and kept its figures; ticked *In batch* and *Replace*, it was characterized
  alone, and its cached pairs 2–3 and 3–2 left `covariate_balance`. `comparison_requests` keeps
  the request history; the cache is `covariate_balance`.
- **Cache and webapp:** pair 2–3 requested from the dashboard computed once; the repeat
  computed nothing (one new request row). The filter lists cohorts 1–4, 6, 7.
- **A failed build is not offered:** test cohort 8 ("Failing build (part 8 test)",
  `part8_failing_build.sql`, a first statement reading a missing column) failed at build with 0
  subjects and no `cohort` rows, and the tile does not list it. It stays registered, with test
  cohort 4, until they are removed.
- **The 9 `DEMO_SF_RWE` inputs:** SOL's columns and types equal those of `DEMO_DB_RWD2`, which
  `DEMO_SF_RWE` reads.
- **Timing (1K, whole scenario with its display steps):** the population (935) and 6 cohorts in
  one run, 203 s; 3 cohorts, 191 s; cohort 3 alone, 182 s. Most of it is fixed cost.
- **Found and fixed during part 8:**
  - *An open Setup page writes its old copy of the project variables back* while a scenario it
    started runs (seen 14:16:25 and 14:16:28 after the recipe cleared the batch at 14:16:22), so
    the next run would have refused the batch just run. Saved entries now carry `saved` and
    expire once their cohort is characterized after it (`90a35f7`).
  - *"Refresh list" kept a clicked row whole*, so cohort 3 kept its old build time and status;
    it now keeps only the ticks (`09ed6ae`).
  - *Balance against the population depended on the order of runs.* A cohort characterized
    after the population read its trimmed rows, so a covariate held there by 1 to 4 people read
    as 0 instead of hiding the row (cohort 4 had 32 rows cohort 1 did not, |std diff| up to
    0.20). Owner's choice: hide them everywhere. Each run records the ids it trims in the new
    dataset `covariate_censored` (SOL and TMP, an output of `characterize_cohorts`), and every
    balance, requested pairs included, leaves out a binary row whose side is listed (`09ed6ae`).
    SOL's result tables were emptied and everything characterized again; recomputing every
    balance against the population from the stored rows now gives the run's 21,691 rows
    exactly. Pairs lose the approximation noted in step 4 part 4: pair 2–3 has 2,453 rows
    (3,147 before), equal to a recomputation, none with a trimmed side.
- **Libraries:** SOL and TMP at `09ed6ae`; SOL's webapp restarted.

## W4b Patient-level covariates (step 4b)

### W4b offline render trial (before W4b.1)

**Before stage 1: offline render trial (2026-11-27, scratchpad only).** FeatureExtraction 3.14.0's
`createSql` in non-aggregated mode (`rowIdField = row_id`), with the same settings:
- returns five parts, not six: construction, one query over all covariates (a `UNION ALL` of the
  scratch tables), `covariate_ref`, `analysis_ref` and cleanup. There is no continuous query; binary
  and continuous rows share the columns `row_id`, `covariate_id`, `covariate_value`;
- builds `rwdfeatxcov_1` to `rwdfeatxcov_11` in the aggregated render's order, one analysis each
  (210, 10, 1, 4, 9, 923, 901, 3, 2, 8, 410), with the same covariate id expressions, so the ids are
  the characterization's;
- does not filter by cohort id, and joins on `cohort.row_id`, which the engine adds with
  `ROW_NUMBER()`.

### W4b.1 Rendering (step 4b stage 1)

*Done (2026-11-27), repo only:*
- **Launcher.** `tools/feature_extraction/Render.java` takes the mode (aggregated or not), the
  row id field and the parts to translate; the tool runs it once per mode.
- **Output.** 15 new files, `solution/characterization/sql/<dialect>/person/`: construction (87
  statements in each dialect), `query_covariates.sql` (the union of the 11 scratch tables, kept
  for reference), the two reference queries and cleanup. Their cohort table is
  `@extraction_cohort`, which needs `row_id`. The 18 aggregated SQL files are unchanged byte for
  byte; only `MANIFEST.json` and `NOTICE` changed.
- **Scratch tables.** Redshift keeps FeatureExtraction's bare `#cov_N`; Snowflake and Databricks
  prefix the session id (`rwdfeatxcov_N`). So `MANIFEST.json` records them by bare name, under
  `modes.person.scratch_tables`: `cov_1` 210, `cov_2` 10, `cov_3` 1, `cov_4` 4, `cov_5` 9,
  `cov_6` 923, `cov_7` 901, `cov_8` 3, `cov_9` 2, `cov_10` 8, `cov_11` 410.
- **Ids.** Before writing, the tool checks, for each dialect, that the person render has the
  aggregated render's covariate id expressions and analysis ids in the same order, and one
  analysis per scratch table as recorded; a mismatch stops it.
- **`MANIFEST.json`** now has `modes` (aggregated and person: call, folder, cohort table, files)
  in place of the top-level `aggregated`, `files` and `placeholders.cohort_table`. Nothing in
  `solution/` reads it.
- **Tests.** `tests/test_characterization_sql.py` runs every check on both modes and adds the
  ids, the scratch table map, a changed id that fails the check, and the rows keyed by `row_id`
  (169 tests in all). `--check` passes (35 files), twice.

### W4b.2 Engine (step 4b stage 2)

*Done (2026-11-27), repo only:*
- **What to extract: `solution/setup/extraction.py`.** Pure, for the tile to inline. Rows of
  built cohorts (no population row) with their status and, once extracted, their entries;
  nothing ticked by default; the batch check (an extracted cohort needs *Replace*; no successful
  build is refused); `extraction_submission` entries stamped with `saved` and expired through
  characterization's `live_submission`. Its top-level names differ from characterization's, which
  the inliner requires.
- **The SQL of one extract: `solution/characterization/extraction.py`.** 151 statements in each dialect:
  `CREATE TABLE IF NOT EXISTS` for the 13 outputs; the entry table (`rwdpcov_cohort`, `#` on
  Redshift, `rwdtmp_<key>__pc_cohort` on Databricks) with `row_id` from `ROW_NUMBER()`; the
  person-mode construction; per preset, delete the run's cohorts then insert from its scratch
  table joined on `row_id`; new ids into `patient_cov_ref` (FeatureExtraction's covariate and
  analysis references joined, with the dataset name); the cleanup. Every read runs before the
  first delete. No minimum cell count, and no statement names a characterization table.
  `statements.fill()` takes the cohort token as a parameter; the characterization's calls are
  unchanged.
- **Columns.** Preset datasets: `cohort_definition_id`, `subject_id`, `cohort_start_date` (date),
  `covariate_id`, `covariate_value` (float). `patient_cov_ref`: `covariate_id`, `covariate_name`,
  `concept_id`, `analysis_id`, `analysis_name`, `domain_id`, `start_day`, `end_day`, `is_binary`,
  `dataset`. `patient_cov_log`: `run_timestamp`, `cohort_definition_id`, `build_timestamp`,
  `entry_count`, `status`, `error`, `seconds` (whole seconds of the run), and `rows_<preset>` for
  each of the 11 datasets, read back from the outputs in the same session.
- **The recipe body: `solution/pipelines/extract_patient_covariates.py`** (recipe code in
  `dss/recipes/extract_patient_covariates.py`). Checks the saved batch again as the authority, runs
  everything in one session, logs SUCCESS with counts or FAILED with the error for every cohort,
  clears the batch after a success, and does nothing, without failing, when nothing is ticked.
  Databricks scratch tables `rwdtmp_<key>__pc_<name>` (`sql_text.extraction_scratch_prefix`),
  swept before a run; the build's and the characterization's sweeps never match them.
- **Tests: `tests/test_extract_patient_covariates.py`** (22 tests; 191 in all). Rows, statuses,
  *Replace*, expired entries; the presets, scratch tables and token against the renderer and
  `MANIFEST.json`; the kinds against FeatureExtraction's `is_binary`; statement order per
  dialect; the scratch names against what the construction creates; OMOP columns in scope; the
  prefixes apart. The SQL this module writes runs in SQLite on stand-in scratch tables: one row
  per entry (two entries of one subject kept apart), each in its preset's dataset, the reference
  with its dataset, a redo that replaces only its cohort without duplicates, and the counts and
  log row.

### W4b.3 Setup (step 4b stage 3)

*Done (2026-11-27), repo only:*
- **One template for both batch tiles:** `app_manifest/tiles/batch_tile.template.{html,js}`, filled
  by `tools/app_manifest.py` from `BATCH_TILES` (controller, column and button names, the status
  labels read from each tile's library module). `characterization_batch.{html,js}` are no longer
  checked in: the template renders them byte for byte as deployed on SOL (part 8), and a test pins
  their SHA-256. Both tiles share the part 8 "Refresh list" merge that keeps only the ticks.
- **The "Extraction batch" tile:** `app_manifest/tiles/extraction_batch.py` over
  `solution/setup/extraction.py`, inlined with characterization, registration, batch and variables
  (no shared top-level name). One row per built cohort with its status, when it was extracted and
  its entries; nothing ticked; "Save batch" saves `extraction_submission` or lists every problem.
- **Setup layout:** after "Characterize Cohorts", the heading **Patient Covariates** and the section
  "Extract Patient Covariates": its text, the tile, the "Extract patient covariates" button
  (scenario `Extract_Patient_Covariates`) and "Review Extraction Log" (`patient_cov_log`, new tab).
- **Tests:** 196 in all. The extraction tile loads, refuses an empty batch and an extracted cohort
  without *Replace*, and saves stamped entries; its HTML and JS hold no characterization wording
  or unfilled key; a missing template value is refused.
- **Against SOL's live Setup** (fetched read-only, 2026-11-27), `--check` lists only the new
  section with its tile and the new heading; the characterization tile shows no difference.

### W4b.4 SOL (step 4b stage 4)

*Done (2026-11-30): gate passed on SOL_RWD_COHORT_DISCOVERY.*
- **Objects (2026-11-27).** Backup in `~/Documents/bs-rwe-assets-backups/step4b-stage4-2026-11-27/`
  (Setup manifest, variables, the 9 scenarios, fingerprints). Library at `b15b6ff`. Zone "Patient
  Covariates" with the 13 datasets (explicit upper-case schemas), the recipe (10 inputs, 13 outputs
  in append mode) and the inactive scenario. Setup applied; `--check` matches the repo. Creating
  the zone turned on the flow display setting "Show flow zone descriptions".
- **Extract of cohorts 1–3** (owner, from Setup): 107 s for the scenario, 96 s for the SQL. One
  SUCCESS log row per cohort with 611, 593 and 247 entries and the build time of each; 190,417
  condition and 158,466 drug rows; 9,461 covariates in `patient_cov_ref`. The saved batch was
  cleared.
- **Ids:** every row's covariate id ends in its dataset's analysis id and is in `patient_cov_ref`
  under that dataset; no duplicate, no null value, no entry outside `cohort`.
- **Binary:** all 9,159 covariates in `covariate` for cohorts 1–3 have exactly `sum_value` rows;
  the 13,611 other ids are all in `covariate_censored` with 1 to 4 rows; nothing on one side only.
- **Continuous:** all 33 covariates match `covariate_continuous`: rows equal `count_value`, the sum
  over the cohort's entries equals `average_value` (missing Charlson and visit counts as 0), and
  the minimum and maximum agree.
- **Characterization unchanged:** count and `HASH_AGG` of `analysis_ref`, `characterization_log`,
  `covariate`, `covariate_balance`, `covariate_censored`, `covariate_continuous` and
  `covariate_ref` equal before and after both runs.
- **Replace (owner, 2026-11-30):** cohort 1 without *Replace* was refused; with it, the run took
  141 s (126 s SQL), logged one new SUCCESS row, and left every per-cohort fingerprint of the 11
  datasets and `patient_cov_ref` identical (no duplicates, cohorts 2 and 3 untouched). A run with
  nothing ticked took 9 s and logged nothing. The saved batch is empty after both.

### W4b.5 TMP: Redshift, then Databricks (step 4b stage 5)

*Done (2026-11-30): gate passed on TMP_RWD_SOL_V112_TEST.*
- **Objects.** Variables and the 12 scenarios saved in
  `~/Documents/bs-rwe-assets-backups/step4b-stage5-2026-11-30/`. Library resynced from `09ed6ae`
  to `b15b6ff`. The 13 datasets (managed on `redshift-solutions`, SOL's schemas and
  descriptions), the recipe and the inactive scenario, as on SOL but in no zone, like TMP's
  characterization objects. The batch was saved in `extraction_submission` directly; each run
  cleared it.
- **Redshift** (`PREP_RWD_RS_1K`): 31 s for the scenario, 17 s for the SQL.
- **Databricks** (`PREP_RWD_DB_1K` on `bs-databricks-per-user`, switched as in step 4): the E4
  cohorts rebuilt to 611 / 593 / 247 with Snowflake's subject sums; the extract took 269 s
  (247 s SQL) on a cold warehouse. No `rwdtmp_` table was left.
- **Same results as Snowflake.** One aggregate query per database over the 11 datasets per cohort
  and `patient_cov_ref`: rows, distinct covariates and subjects, sums of subject ids, covariate
  ids and values, and a subject-by-covariate checksum. All 34 rows are identical on SF, RS and
  DB. Unlike the characterization, the extract has no rounding difference by dialect.
- **Back on Redshift.** Variables restored from the backup, "Reconfigure Connections" and
  "Import Datasets" run, the Redshift E4 scripts registered and built again (same counts and
  sums). The Redshift extract tables were untouched by the round trip.
- **Left on Databricks:** 52 managed `tmp_rwd_sol_v112_test_*` tables in
  `business_solutions.default`, the 39 of step 4 and the 13 of the extract. Dropping them waits
  for the owner.

### W4b.7 Render and measure the 35 analyses

*Done (2026-11-30), repo only; gate G4b.7 waiting for the owner.*
- **Where the render goes.** The engine reads the checked-in SQL directly: characterization resolves 7
  OMOP tables, the extract reads `person/construction.sql` and its 11 scratch tables. Rendering the
  35 over those files would break both before W4b.9 changes them. So
  `tools/render_feature_extraction.py` renders two sets (`RENDER_SETS`), each with its own
  `MANIFEST.json` and `NOTICE`:
  - `solution/characterization/sql/`: the 11 built presets (`BUILT_PRESETS`), unchanged byte for
    byte, which the engine keeps running;
  - `solution/characterization/sql_next/`: the 35 of OD-46 (`ANALYSES`, `PRESETS`), staged for
    W4b.9, which moves the engine onto it and retires `sql/`. Aggregated: one construction per
    dialect (402 statements; Databricks 442). Person: one construction per domain of OD-48 under
    `<connection>/person/<domain>/` (274 statements over the nine domains). 155 files.
- **Checks in the tool**, run before anything is written: the 35 are FeatureExtraction 3.14.0's 29
  defaults plus 2, 8, 9, 10, 923, 925 by id and name (`PrespecAnalyses.csv`, read from the pinned
  jar); the nine domains' person constructions together write exactly the aggregated render's
  covariate id expressions and analysis ids; each domain holds its own analyses in the scratch
  tables recorded (`DOMAIN_SCRATCH_TABLES`) and reads the OMOP tables recorded (`DOMAIN_TABLES`);
  the 11 built analyses' covariate id expressions equal `sql/`'s. `--check` covers both sets
  (190 files) and passed twice.
- **Tables read.** Every person file reads only today's mandatory tables, the four of OD-46 and its
  domain's scratch tables, with one exception: **902 (DCSI) reads `concept_relationship`**, which
  `MANDATORY_VOCABULARY` does not list and no SQL prep project (SF 1K, SF 100K, RS 1K, DB 1K,
  DEMO 2M3) imports. Raised as Q7.
- **Tests.** `tests/test_characterization_sql.py` runs every existing check on both sets and adds
  `StagedAnalysisSet`: the manifests, the 35 and OD-48's table, ids equal in both modes, the 11 ids
  unchanged, each domain's analyses and tables (only 902's `concept_relationship` outside the
  mandatory ones), and the check failing on a changed or moved id. 202 tests pass;
  `build_index.py --check` passes.
- **Per domain or per analysis (for W4b.8).** Rendered one person file per analysis (scratchpad
  only) and compared, in all three dialects. A domain's person construction is exactly 4 setup
  statements (the `cov_ref` and `analysis_ref` tables) followed by one block per analysis; no block
  reads another's tables. The `concept_ancestor` groups are **not** shared: 210 and 212, and 410,
  412 and 413, each rebuild their own `groups` table. So cutting a domain to the chosen analyses
  loses nothing. Per-analysis files repeat the 4 setup statements: 378 statements for all 35 against
  274, and on Snowflake 1K, cohorts 1–3, 191 s against 169 s summed when every analysis runs. They
  wrote exactly the domain files' rows, covariates and entries for every analysis. With the default
  Part 3 set (OD-49) the per-analysis files run 53 s in all (longest 901, 24 s); the domain files of
  those five domains run 123 s (longest risk score, 64 s, of which 902–904 take about 35 s by their own files and
  nobody asked for them). Proposal for W4b.8: one person file per analysis, `person/<analysis_id>/`, run one after
  another in the domain recipe's session; the scratch table is then always `cov_1`.
- **Measurement on Snowflake** (`bs-snowflake`, warehouse `BS_SOLUTION_INTERNAL`, Large),
  2026-11-30. One `dku sql query` per run: a Snowflake Scripting block that builds the cohort table
  and runs the rendered construction with session temporary tables only, times it, counts each
  scratch table, runs the cleanup. No DSS project, dataset or recipe changed; no `RWDFEATX`/`RWDM`
  table was left afterwards. Seconds are the construction alone (writing the outputs comes on
  top). Tables:
  - 1K: SOL's imported tables `SOL_RWD_COHORT_DISCOVERY_<table>` (from `PREP_RWD_SF_1K`; the
    prep tables themselves have lower-case quoted columns, which FeatureExtraction's unquoted SQL
    cannot read), cohorts 1–3 (1,451 entries) and the population (935).
  - 100K: `PREP_RWD_SF_100K_<TABLE>_SF`, population only (87,019 entries; no cohorts are built
    there). **Not all upper case:** `concept`, `concept_ancestor`, `observation_period` (and
    `drug_exposure`, not read here) have lower-case quoted columns. The runs read session copies of
    those three with upper-case names, made before the timer starts.
  - `concept_relationship` for 902: a session copy of the vocabulary table
    `PUBLIC."CONCEPT_RELATIONSHIP_…_DEMO_SF_OMOP100KDATAPREP"` (38.6M rows); vocabulary, not
    patient data.
  - The harness was checked against W4b.4: the 11-analysis person construction on cohorts 1–3
    wrote 362,873 rows, 190,417 condition and 158,466 drug, as the extract did (59 s).

  Characterization (aggregated construction, the cohorts above together):

  | Run | Statements | Seconds | Covariate rows (before the minimum cell count) |
  | --- | --- | --- | --- |
  | 1K, cohorts 1–3 and population, 11 analyses | 183 | 112 | 32,536 |
  | 1K, same, 35 analyses | 402 | 240 | 63,402 |
  | 100K population, 11 analyses | 183 | 121 | 14,425 |
  | 100K population, 35 analyses | 402 | 247 | 45,385 |

  Extract (person construction per domain):

  | Domain | Statements | 1K cohorts 1–3: rows, s | 1K population: rows, s | 100K population: rows, s |
  | --- | --- | --- | --- | --- |
  | demographics | 34 | 14,341, 24.5 | 9,243, 32.1 | 864,743, 25.8 |
  | condition | 18 | 248,686, 10.4 | 161,535, 12.0 | 15,075,626, 12.3 |
  | drug | 25 | 265,148, 17.3 | 195,802, 22.3 | 21,603,322, 17.1 |
  | procedure | 10 | 23,437, 5.3 | 15,954, 5.5 | 3,196,342, 6.4 |
  | device | 10 | 483, 5.7 | 349, 5.3 | 32,459, 6.9 |
  | measurement | 38 | 3,094, 19.8 | 2,202, 19.7 | 960,106, 20.2 |
  | observation | 32 | 6,280, 15.8 | 4,436, 40.8 | 449,297, 19.4 |
  | risk score | 97 | 5,595, 64.2 | 3,154, 68.3 | 308,377, 61.5 |
  | visit | 10 | 3,926, 6.2 | 2,012, 5.5 | 223,803, 7.0 |
  | **all nine** | 274 | **570,990**; 169 s summed, 64 s longest | 394,687; 211, 68 | **42,714,075**; 177, 61 |

  Per analysis, 1K cohorts 1–3 (rows, covariates, entries with a row) and 100K population (rows):
  1–10 one row per entry (4 race 1,352; 5 ethnicity 1,381; 100K: 87,019, race 81,572);
  210 190,417 / 7,318 / 1,451 and 13,516,112; 212 58,269 / 4,920 / 1,451 and 1,559,514;
  410 158,466 / 2,112 / 1,105 and 14,976,616; 412 67,124 / 1,600 / 951 and 4,257,713;
  413 39,558 / 1,383 / 850 and 2,368,993; 502 18,337 and 2,879,852; 504 5,100 and 316,490;
  602 388 and 29,446; 604 95 and 3,013; 702 1,200 and 870,249; 704 347 and 89,857;
  **710 1,200 and 0; 712 347 and 0**; 714, 716, 806, 808 0 and 0; 802 4,943 and 405,883;
  804 1,337 and 43,414; 901 1,374 and 67,825; 902 1,319 and 66,514; 903 and 904 one per entry;
  923 2,558 and 177,619; 925 1,368 and 46,184.
- **What the figures say.**
  - The extract on 1K grows from 362,873 to 570,990 rows (+57%, 394 per entry; the estimate was
    about 536,000). On 100K the population gives 491 rows per entry; two thirds are 210 and 410.
  - Time follows the statement count, not the data: each domain takes about the same seconds on
    1K and on 100K (87 times the entries). Characterization roughly doubles (112 to 240 s on 1K,
    121 to 247 s on 100K), below the estimate of 7–9 min. Run in parallel, the nine extract recipes
    are bounded by the risk-score domain (about 65 s) plus each recipe's own overhead; run one after
    another they take about 170–210 s, against 59 s today.
  - **710 and 712 are not empty on 1K.** Every 1K measurement has `range_low = range_high = 0` and
    no `value_as_number`; FeatureExtraction needs only the two ranges to be non-null, so it files
    each one as "within normal range". On 100K the ranges are null and both are empty. The scope's
    "empty on SYNPUF" holds for 714, 716, 806, 808 everywhere, for 710 and 712 only on 100K. For
    W4b.8.
  - Observation on the 1K population (41 s against 16–19 s elsewhere) was a single run; not
    repeated.
- **After the gate (owner, 2026-11-30).** Q7 closed by
  [OD-50](decisions.md#od-50-concept_relationship-becomes-a-mandatory-vocabulary-table)
  (`concept_relationship` mandatory, imported by every prep project) and the per-analysis files chosen
  by [OD-51](decisions.md#od-51-one-person-mode-file-per-analysis). `sql_next/` was rendered again
  with one person construction per analysis, `<connection>/person/<analysis_id>/`, each with the one
  scratch table `cov_1` (`ANALYSIS_SCRATCH_TABLE`) and the OMOP tables recorded per analysis
  (`ANALYSIS_TABLES`, in `MANIFEST.json`'s `analyses`); the domain files above and
  `DOMAIN_SCRATCH_TABLES`/`DOMAIN_TABLES` are gone. These are the files the per-analysis runs
  measured. `--check` covers 580 files; `sql/` is unchanged; 202 tests pass.

### W4b.9 Engine and Setup

*Repo only, 2026-12-01; waiting for the owner at G4b.9. No DSS object changed.*
- **Rendering.** `tools/render_feature_extraction.py` renders the 35 analyses into `sql/`, one
  person construction per analysis; `sql_next/` is gone. The new `sql/` is byte for byte the staged
  `sql_next/` (only `MANIFEST.json`'s staging note and `NOTICE`'s wording differ). The 11 built
  analyses are rendered in memory only, to check their covariate ids. `--check` also fails on a file a
  rerun would not write; a rerun deletes it (the 15 flat person files went). 545 files.
- **Variables.** `MANDATORY_TABLES` gains `procedure_occurrence`, `device_exposure`, `measurement` and
  `observation` (OD-46); `MANDATORY_VOCABULARY` gains `concept_relationship` (OD-50); `LOCAL_KEYS`
  gains the nine `extraction_analyses_<domain>`.
- **Characterization.** It runs the 35 and resolves the 12 OMOP tables they read
  (`statements.OMOP_TABLES`). `characterization_log` gains `analysis_set` (OD-57): a run first adds
  the column to a log created earlier (Snowflake `ADD COLUMN IF NOT EXISTS`; Redshift and Databricks
  try and ignore the failure). The tile shows *Analyses changed since characterized*, ticked with
  *Replace*; the population is redone in that case too.
- **Extract.** `solution/setup/extraction.py` holds the analyses with their Setup labels, the
  domains, the OD-49 defaults and the batch rules: *Replace* per cohort and analysis; the batch's
  entries carry the analyses chosen when saved; a cohort's run counts only when every domain
  succeeded. `solution/characterization/extraction.py` builds one domain's SQL (all reads before
  the first delete: entry table, each analysis's construction copied to two staging tables, its
  cleanup; then delete and insert per chosen pair) and the record's. Recipes in `dss/recipes/`: nine
  `extract_patient_covariates_<domain>` and `record_patient_covariates` (OD-54, OD-56); the old
  `extract_patient_covariates` is gone. The log column is `row_count`, not `rows` (a Snowflake
  reserved word).
- **Setup.** A section "Choose Patient Covariates", before "Extract Patient Covariates", with nine
  native `MULTISELECT` tiles; its text documents the empty analyses and 710/712 on 1K (OD-53). The
  "Extraction batch" tile shows the analyses chosen above and, per cohort, those extracted;
  section and heading texts follow. The shared batch template gained the `note` and `detail` lines,
  so the characterization tile's pinned digests changed deliberately.
- **Checks.** 209 offline tests pass (SQLite runs of the domain output and the record SQL, both
  recipes with DSS stubbed, the inlined tiles). `tools/app_manifest.py --check` against SOL's Setup
  fetched on 2026-12-01 lists six differences, all intended: the texts of "Characterize Cohorts",
  "Extract Patient Covariates" and "**Patient Covariates**", the two batch tiles, and the new
  section. `build_index.py --check` passes.
- **Not done here.** The prep-project step was done under OD-50. The index's OMOP set
  (`tools/build_index.py`, `registry/`) gains `concept_relationship` in W4b.10, once SOL imports
  it: adding it now would report it missing on every solution project. The dashboard (OD-55) lives
  in DSS only and is W4b.10's. The DSS schemas of `characterization_log`, `patient_cov_log` and
  `patient_cov_ref` change in W4b.10.

### W4b.10 SOL (Snowflake)

*Objects in place on SOL_RWD_COHORT_DISCOVERY (2026-12-01), started on the owner's "start W4b.10".
G4b.10 read on 2026-12-02: every item passes, Replace per analysis included, after the batch-rule
fix (933ea82).*
- **Backup** in `~/Documents/bs-rwe-assets-backups/step4b-w4b10-2026-12-01/`: variables, Setup
  manifest, the three scenarios touched, the old recipe and `characterize_cohorts`, every
  `patient_cov_*` dataset and `characterization_log`, the zones, the row count of each old table and
  the 4 rows of the old `patient_cov_log` (run metadata only).
- **Library** resynced from `b15b6ff` to `f8ba93b`.
- **`concept_relationship`.** The import scenario could not add it: it looks up each table's source
  dataset in a variable named after the table (`concept` → `concept_sf`), and SOL's variables hold
  none of them (TMP's do). Built the way the import does: `concept_relationship_sf` shared from
  `PREP_RWD_SF_1K`, a prepare recipe `format_concept_relationship` (columns upper-cased, `bigint` read
  as `int`) writing `concept_relationship` (table `${projectKey}_concept_relationship`, as
  `concept_ancestor`) in zone "OMOP Standardised Vocabulary". 12 s in-database; 38,570,316 rows,
  4,402,858 "Maps to", as in the prep project.
- **Removed.** The recipe `extract_patient_covariates` and its 11 datasets with their tables (W4b.4
  data). No other recipe, insight or dashboard read them. The old `patient_cov_log` table dropped.
- **Created**, in zone "Patient Covariates": nine Python recipes `extract_patient_covariates_<domain>`
  (inputs `cohort`, `cohort_definition`, `cohort_building_log` and only the OMOP tables the domain's
  SQL reads; outputs `patient_cov_<domain>` and `patient_cov_ref_<domain>`, append mode) and
  `record_patient_covariates` (those 18 plus the three cohort datasets; outputs `patient_cov_ref`
  and `patient_cov_log`, append mode). Explicit upper-case schemas and descriptions;
  `patient_cov_log` has the new columns, `patient_cov_ref` kept its (unchanged) ones.
- **Scenario** "Extract Patient Covariates": step 1 builds the nine domain datasets in one job; step 2,
  run always, builds `patient_cov_ref` and `patient_cov_log`.
- **Characterization.** `characterize_cohorts` gained `procedure_occurrence`, `device_exposure`,
  `measurement`, `observation` and `concept_relationship` as inputs. `characterization_log` gained
  `ANALYSIS_SET` in its DSS schema and its table (`ADD COLUMN IF NOT EXISTS`, as the recipe does), so
  the Setup tiles can read it before the next run; `compute_characterization_latest` selects its
  columns and is unaffected.
- **Dashboard (OD-55).** The covariate tables ("All covariates vs population", the two pair tables)
  filter on comparator and `is_binary` only, so they list every analysis characterized. Their domain
  label (`compute_covariate_ref_display`) named only the 11 analyses and would have shown the 24 new
  ones as "Other": it now maps every analysis (Procedure, Device, Measurement, Observation, Risk
  score added; 212 Condition group, 412/413 Drug group, 925 Visits); existing labels unchanged.
- **Setup** applied; `tools/app_manifest.py --check` matches the repo.
- **Smoke run** with an empty batch (47 s, SUCCESS): all 20 tables created and empty; the nine
  domain recipes ran in parallel, five at a time (DSS's activity limit per job).
- **Index.** `tools/build_index.py` and `registry/` map `concept_relationship` (16 tables; each set
  names the dataset beside its `concept_ancestor`); SOL and `PREP_RWD_RS_1K` refreshed; SOL's
  library pin moved to `f8ba93b`. Four new issues, none on SOL: TMP's variable
  `concept_relationship` names `concept_relationship` instead of `concept_relationship_rs` in
  `PREP_RWD_RS_1K`; `SYNPUFOMOP1KREDSHIFTDATAPREPARATION`'s `concept_relationship` fails v1.1; and
  `SYNPUFOMOP1KDATAPREPRWDV11` has none in its Redshift and Databricks sets. Baselined with the
  owner's approval (2026-12-02): TMP's under W4b.11, the Redshift project's under D3 step 4, the two
  others under D3 step 5.
- **Owner review (2026-12-02), applied.**
  - *Setup:* every mandatory table (`drug_era`, the four OD-46 tables, `concept_relationship`) has its
    source picker shown and required in "Connect OMOP Common Data Model Standard Tables"; DSS had hidden
    them until chosen in the multiselect. `tools/app_manifest.py` sets this from
    `solution.variables`.
  - *OD-58:* `record_patient_covariates` removed. Each domain recipe also writes
    `patient_cov_log_<domain>` (append mode; the nine tables created ahead with the recipes' DDL, and
    the nine ref tables, still empty, recreated with `DATASET`); Stack recipes `stack_patient_cov_ref`
    and `stack_patient_cov_log` (in-database) make `patient_cov_ref` and `patient_cov_log`, which were
    deleted and recreated as their outputs. The scenario's second step ("Stack the reference and the
    log", run always) builds the two.
  - *Zones:* "Patient Covariates" holds the two stacks and their outputs; each domain has its zone
    "Patient Covariates: <domain>" with its recipe and three datasets.
  - *Applied:* library resynced to `6f2c5ff`, Setup applied (`--check` matches). Smoke run with an
    empty batch, 43 s, SUCCESS: the 29 tables exist and are empty; `patient_cov_ref` and
    `patient_cov_log` carry the stacked columns, `DATASET` included.

- **Owner runs (2026-12-02).** The table pickers of "Connect OMOP Common Data Model Standard
  Tables" saved. Characterization of cohorts 1–3 and the population: SUCCESS, entries 611 / 593 /
  247 and 935 as before, each row with `analysis_set`. Extract of cohorts 1–3 with 29 analyses
  (all but 710–716, 806, 808): one scenario run, 179 s, 27 SUCCESS log rows (3 cohorts × 9 domains).
- **G4b.10, read with SQL against the characterization of the same day:**
  - *Binary, all nine domains:* 15,911 (cohort, covariate) pairs have exactly `sum_value` rows; the
    28,717 others are all in `covariate_censored` with 1 to 4 rows; none unexplained, none missing.
  - *Continuous* (2, 8, 9, 10, 901–904, 923, 925): all 60 pairs match `covariate_continuous` on
    rows, mean over the cohort's entries, minimum and maximum.
  - *Integrity:* no duplicate (entry, covariate), no row outside `cohort`, every covariate id ends in
    its analysis id and is in `patient_cov_ref`; no null value.
  - *Independent, against the OMOP tables:* procedure 502, the two most frequent covariates of
    cohort 1 (concepts 2414397, 2108115): 961 and 938 entries with the procedure in the 365 days
    before index, the same entries as extracted. CHADS2 (903), recomputed from `condition_era`,
    `concept_ancestor` (the five categories) and `person`: equal for all 1,451 entries, total 3,887.
  - *The 11 original analyses* give W4b.4's figures: 1,451 rows each for 1, 2, 3, 8, 9, 10; 1,352
    for 4; 190,417 for 210; 158,466 for 410; 1,374 for 901; 2,558 for 923; 9,461 covariate names.
  - *Parallel:* the nine recipes ran in one job, five at a time (DSS's activity limit per job): the
    first five from 0 s, the others as slots freed. Time per domain: demographics 111 s, risk
    scores 106 s, drug 59 s, condition 50 s, procedure 45 s, device 43 s, visit 33 s, measurement
    29 s, observation 29 s; the two stacks 5 s.
  - *Nothing pending:* the batch is still saved (OD-58); a second run extracted and logged nothing
    (27 log rows, 248,686 condition rows before and after).
  - *Replace per analysis:* Cohorts 1–3 held nothing before this run, so no Replace was needed.
    The owner tested it after the batch-rule fix (below).
- **Batch rule fixed (2026-12-02).** The owner's first Replace test was refused. The test added 806 for
  cohort 1 without *Replace*, and the refusal read "already holds some of the chosen analyses",
  because *Save batch* takes every analysis chosen in the tiles and cohort 1 held 29 of them. That
  contradicted the Setup text ("adding an analysis needs no *Replace*"). The fix:
  - Without *Replace*, an entry is saved with only the analyses its cohort does not hold yet. It is
    refused only when the cohort holds every chosen analysis.
  - The recipes, which are the authority, drop analyses that the cohort holds by the time they run,
    and skip an entry that has none left.
- **Replace per analysis (owner, 2026-12-02, on 933ea82):**
  - *Adding 806 without Replace:* the batch saved, and the run extracted 806 alone. Cohort 1 got
    one `observation` log row with analyses `806`, 611 entries and 0 rows. The other eight
    domains logged nothing. The 0 is correct: every `value_as_concept_id` in the SYNPUF
    `observation` table is 0, as is every one in the 365-day window before index for cohort 1. So
    806 has no covariate and no reference row.
  - *With Replace:* the entry kept all 30 chosen analyses, and each of the nine domains logged
    SUCCESS for cohort 1. Each domain's rows and entries equal the earlier run's (condition
    110,312, drug 112,695, procedure 10,191, demographics 6,035, observation 2,826, risk scores
    2,304, visit 1,685, measurement 675, device 213; 611 entries each). There are no duplicate
    (subject, analysis, covariate) rows in any domain table.
  - Cohorts 2 and 3 are unchanged. The stacked `patient_cov_log` holds 37 rows (27 + 1 + 9).

### W4b.11 TMP: Redshift, then Databricks

*Done (2026-12-02), started on the owner's "start W4b.11" after the change list was approved: gate
G4b.11 passed on TMP_RWD_SOL_V112_TEST.*
- **Backup** in `~/Documents/bs-rwe-assets-backups/step4b-w4b11-2026-12-02/`: the variables,
  every scenario, the old recipe and `characterize_cohorts`, each `patient_cov_*` dataset and
  `characterization_log`, and the row count of each old table.
- **Library** resynced from `b15b6ff` to `b940bbc`. The registry pin follows.
- **`concept_relationship`:**
  - `concept_relationship_rs` of `PREP_RWD_RS_1K` is shared to TMP. It is formatted by
    `format_concept_relationship` into `concept_relationship`, in "OMOP Standardised Vocabulary",
    as SOL does it.
  - The variable now names `concept_relationship_rs` in both scopes.
  - The table has 38,570,316 rows and 324 relationship ids, as on SOL.
  - The baselined `MAPPING_BROKEN:TMP_RWD_SOL_V112_TEST` is fixed and deleted.
- **Objects:**
  - Deleted, with their tables: the recipe `extract_patient_covariates`, the eleven old
    `patient_cov_*` datasets, and `patient_cov_ref` and `patient_cov_log`.
  - Created on `redshift-solutions` as on SOL (inputs, scripts, schemas and descriptions copied):
    the nine domain recipes with their 27 datasets, the two Stack recipes with `patient_cov_ref`
    and `patient_cov_log`, and the scenario's two steps. Like TMP's other test objects, they are
    in no zone and the scenario stays inactive.
  - `characterize_cohorts` has SOL's 15 inputs.
- **Redshift** (`PREP_RWD_RS_1K`):
  - Cohorts 1–3 were batched with the 30 analyses of SOL's cohort 1, written directly to
    `extraction_submission`.
  - The scenario succeeded in 42 s. Seconds per domain: risk scores 15, demographics 12, drug 11,
    condition 6, procedure 6, device 6, observation 5, visit 3, measurement 3.
- **Databricks** (`PREP_RWD_DB_1K` on `bs-databricks-per-user`):
  - Switched the same way as before: variables, "Reconfigure Connections" (371 s), "Import
    Datasets" (WARNING, the known bad-date warnings), then the E4 scripts uploaded, registered with
    `tools/register_cohorts.py --replace`, ingested and built.
  - E4 gives 611 / 593 / 247 with subject sums 321170 / 313922 / 129590. Import repointed
    `format_concept_relationship` to `concept_relationship_db`.
  - The extract succeeded in 370 s. Seconds per domain: risk scores 215, demographics 212, drug
    109, observation 83, condition 78, procedure 67, device 67, measurement 60, visit 58.
  - No `rwdtmp_` table was left.
- **Same results on SF, RS and DB.** Each database computed one aggregate query; no rows left it.
  - Per domain table, cohort and analysis: rows, distinct subjects and covariates, sums of subject
    ids, covariate ids and values, a subject-by-covariate checksum, and the first and last start
    date.
  - Per domain reference and analysis: rows, distinct names, sums of covariate and concept ids,
    and the dataset.
  - All 116 keys are equal on the three databases. Analysis 806 has no rows on any of them.
- **Back on Redshift:**
  - Same steps: "Reconfigure Connections" (31 s), "Import Datasets" (WARNING), then the Redshift
    E4 scripts registered and built again. E4 gives the same counts and sums.
  - The Redshift extract tables were untouched by the round trip: still 27 log rows, and the 116
    aggregates still equal Snowflake.
  - The variables equal the backup, except the new `concept_relationship`.
  - `extraction_submission` was removed, as before the run.
- **Index:** TMP refreshed. Its pin moved to `b940bbc`. 16 known issues, none new.
- **Left on Databricks:** 80 managed `tmp_rwd_sol_v112_test_*` tables in
  `business_solutions.default`: the 52 listed in the workplan's open items, plus those of this
  run. Dropping them waits for the owner.

### W4b.12 Write-up

*Done (2026-12-02), started on the owner's "start W4b.12. drop the tables". Step 4b is done.*
- **Databricks tables dropped.** All 80 managed `tmp_rwd_sol_v112_test_*` tables in
  `business_solutions.default` on `bs-databricks-per-user` were dropped, with the owner's approval:
  39 from W4, 13 from W4b.5 and 28 from W4b.11. Before the drop, no TMP dataset used that connection.
  Afterwards each table was probed by name, and none exists. The list of names is kept outside the
  repo.
- **Docs:**
  - the step table row of 4b in the workplan;
  - in `scope.md`, R9 revised is marked as built;
  - the cost section of Covariate presets now uses the scenario runs of W4b.10 and W4b.11. With
    35 analyses, characterization took 388 s, against 182–203 s with 11. The extract took 179 s on
    Snowflake, 42 s on Redshift and 370 s on Databricks;
  - the workplan's open item on the TMP tables is closed.
- **Registry pin:** SOL refreshed; its library pin moved from `f8ba93b` to `933ea82`. TMP's moved
  to `b940bbc` in W4b.11. 16 known issues, none new.

### W4b.13 Part 3 coverage check

*Done (2026-12-02), on the owner's decision OD-59: read-only, nothing in Part 3 changed. Every
feature of the current models is covered.*
- **What the models use.** Both saved models are logistic regressions trained on
  `cohort_data_prepared`: "Propensity score estimation" (target `TREATMENT`) and "Causal model for
  Firstline ACEi use" (target `OUTCOME_1Y_CV_IP`, treatment `TREATMENT`). Their active versions
  take the same 342 input features, on design and on production. By source:

  | Features | Source in `DEMO_SF_RWE` | Analysis | Coverage |
  | --- | --- | --- | --- |
  | 250 condition groups, 365 days | `condition_group_occurrence`: SNOMED level 3 below 441840, held by at least 1% of the target | 210 | All 250. Each is a level-3 descendant of 441840, which FeatureExtraction's group rule includes (more than 2 levels, none of the excluded names) |
  | 83 drug groups, 365 days | `drug_class_exposure`: ATC 3rd level, at least 1% | 410 | All 83. Each is an ATC code of length 4, which 410 includes |
  | 6 visit types, 30 days | `visit_occurrence_labeled` | 925 (count > 0) | All 6, by the names in SOL's 925 reference |
  | `GENDER_CONCEPT_ID` | `person_location_joined` | 1 | Full |
  | `AGE_BIN`, 5-year bins | `person_location_joined.AGE` | 3, or 2 binned | Full, with a different age (below) |
  | `CHARLSON_SCORE` | `charlson_score_occurrence` | 901 | Full, with a different method (below) |

  Not features: `TREATMENT` and the outcome come from `cohort` and `cohort_definition`, which Part 3
  keeps. The censoring date (`OBSERVATION_PERIOD_END_DATE`) is analysis 9's post-index observation
  time.
- **How it was checked:**
  - The feature names are the pivots' slugs of concept names. Each was matched to the vocabulary on
    SOL (exact slug, hyphens kept), so names only, no patient data.
  - The conditions and drugs were tested against the group rules of the rendered 210 and 410 SQL.
  - The visits were matched to the covariate names of SOL's 925 reference.
- **Method differences:**
  - Conditions and drugs come from eras rather than occurrences or exposures, and FeatureExtraction's
    window (day −365 to 0) includes the index day.
  - Age is at index in FeatureExtraction. Today `AGE` is `diff(OBSERVATION_PERIOD_START_DATE,
    BIRTH_DATETIME, 'year')`, the age at the start of observation.
  - Charlson changes from the hand-built score to Romano's (901).

  The selection, the 1% threshold, the levels and the pivots stay Part 3 work (OD-52).
- **Production (profile `prod`), as the baseline:**
  - `DEMO_SF_RWE` comes from bundle `v0-1-0` and reads its 9 inputs from production's `DEMO_SF_RWD`
    (`drug_exposure_grouped`, not `drug_class_exposure`).
  - The propensity model was trained 2025-02-11 and the causal model 2025-03-13, both on 9,900
    rows. The propensity AUC is 0.728.
  - `cohort_data_prepared` has 12,401 rows: 3,739 treated and 8,662 untreated. The group-selection
    intermediates are not built.
  - *Finding:* production's `visit_occurrence_db` holds 4,710,958 rows for 78,247 visits. It has
    two visit concepts carrying 54 labels, most of them concept ids, which points to a fanned-out
    concept join. `cohort_data_prepared` still has the 6 clean visit features, so it was built
    before that. A rebuild on production would change the visit features. This is for the Part 3
    revision's baseline, not fixed here.
  - On design, `DEMO_SF_RWE`'s tables are not built, so production is the only baseline with data.

### W4b.14 Retire the Part 3 covariate zones

*Done (2026-12-02), on OD-60 and the owner's "Yes, drop them". SOL only; Parts 1 and 2 untouched;
TMP keeps its copies until D3 step 6.*
- **Production baseline (profile `prod`, aggregates only).** What the Part 3 baseline project is
  compared with:
  - `cohort_data_prepared`: treated ("Firstline monotherapy ACE inhibitors") 3,739, with 189
    `OUTCOME_1Y_CV_IP`, 212 `OUTCOME` and mean `TIME_TO_EVENT` 333.43; untreated ("Untreated
    hypertension") 8,662, with 572, 711 and 358.14.
  - Propensity model, version 1739284225510: train 9,900, test 2,501; AUC 0.7280, log loss 0.5443,
    lift 1.541, calibration loss 0.0319, average precision 0.5026.
  - Causal model, version 1741872016737: test ATE 0.00978; normalized AUUC 0.487, Qini 0.480, net
    uplift 0.610; its propensity check AUC 0.7305, accuracy 0.719.
  - Cox, notebook `survival` (fitted 2025-02-12): 23,154.1 weighted observations, 1,676.9 events;
    `TREATMENT` coefficient −0.28 (se 0.05, z −5.57, p < 0.005), HR 0.75 (0.68–0.83); concordance
    0.53; partial AIC 32,138.65; likelihood-ratio test 31.44 on 1 df.
  - `cohort_data_scored_prepared` today: 12,142 rows, 3,634 treated, 923 events, sum of time
    4,348,949, sum of IPW 23,122.4.
- **Backup.**
  - Outside the repo (`bs-rwe-assets-backups/step4b-w4b14-2026-12-02/`): the inventory, every
    recipe and dataset of both zones with their settings, the zones' settings, `charlson_scoring`'s
    data, the scenarios `BUILDCOVARIATEDATASETS`, `IMPORTDATASETSFROMDATAPREPPROJECT`,
    `RECONFIGURECONNECTIONS` and `REBOOTSOLUTION` as they were, and the project variables.
  - In the repo, [`dss/part3_baseline/`](../../dss/part3_baseline/README.md): 14 recipe definitions,
    15 dataset schemas, and the 17 Charlson weights. No patient data.
- **Dropped on SOL:**
  - "Covariates: Clinical Concepts" (9 recipes, 10 datasets) and "Covariates: Demography" (5
    recipes, 5 datasets), each table checked gone, then the two empty zones;
  - the scenario "Build Covariate Datasets", and its call in "Import Datasets from DataPrep
    Project" (3 steps → 2);
  - `charlson_scoring` from "Reconfigure Connections"' `input_datasets` (now empty);
  - "Switch covariates datasets to filesystem" and "Datasets for covariates" from "⚠️ Format
    Solution⚠️" (6 steps → 4).

  Afterwards no recipe, scenario or insight names a dropped dataset.
- **Gate G4b.14:**
  - "Import Datasets": SUCCESS in 26 s. It was WARNING before, from the covariate zones' bad-date
    warnings.
  - "Create Cohort Scripts": the first run failed, not because of the drop. SOL's stored
    `cohort_submission` was still the W4.8 test row (cohort 8, `part8_failing_build.sql`,
    Replace unticked), and the register step refused it as designed. After the E4 library was
    registered again with Replace (`tools/register_cohorts.py … --apply --replace`; the old value is
    in the backup), "Create Cohort Scripts" succeeded in 13 s and "Write Cohort to Datasets" in 68 s.
  - Extract and characterization unchanged: `cohort` 4,009 rows, `PATIENT_COV_LOG` 37,
    `PATIENT_COV_CONDITION` 248,686, `COVARIATE` 36,507, `CHARACTERIZATION_LOG` 11, before and
    after. The dashboard reads none of the dropped datasets.
  - "Reconfigure Connections" was not run. Its folder step empties the script folders. The edit is
    one line of its script, which now has no input dataset to switch.
  - Index: SOL refreshed, `--check` passes (16 known issues, none new).
  - `tools/app_manifest.py --check` on SOL's live Setup: matches the repo, every Setup variable in
    the contract. The Setup names none of the dropped objects.

### W5 Wiki revision

*In progress (2026-12-03).*
- **Setup: "Open Dashboard" tile (owner's request).** A link tile after "Review Characterization
  Log" in "Characterize Cohorts" opens the dashboard "Cohort Characterization" (`yBMGZvP`) in a new
  tab. Like the other link tiles, it builds the URL from the page's project key. The dashboard id is
  kept by bundles. It is in `tools/app_manifest.py` with a test, and was applied to SOL from a fresh
  fetch (the Setup was unchanged since 2026-12-02; the earlier manifest is in the backups folder).
  `--check` matches after the change. The link itself is checked in the owner's browser.
- **Dashboard: index year row (owner's request).** Page "Cohort vs Population", Cohort Demographics
  section: "Index year vs population" (`kjNjq0j`) and "Index year statistics" (`FwI8Qc2`), a new row
  after Race (top 38; the tiles below moved down by 7). Both are copies of the Race pair on
  `covariate_balance_display`, filtered to `comparator_id` −1 and analysis 6 (FeatureExtraction's
  index year, already characterized), so the page's cohort filter applies and no recipe was added.
  The owner first stopped a version with two new recipes; they were deleted before any build. The
  layout passes `dku dashboard validate`. `dku insight validate` flags the statistics table, as it
  flags the live Race table: a false positive for tables with a row dimension. The dashboard before
  the change is in the backups folder.
- **Setup texts of the two parts (owner's review, 2026-12-03).** The headings **Cohort
  Characterization** and **Patient Covariates** and the sections Characterize Cohorts, Choose Patient
  Covariates and Extract Patient Covariates were rewritten in plain language: what each part is for,
  what it needs, then short steps. Characterization is the cohort overview, for validation and for
  discussion between the clinical and analytic teams. Patient Covariates prepares per-entry data for
  analyses outside the project. The two are independent after Build Cohorts. The **Cohort
  Ingestion** heading now points to both. Technical details (analysis ids, dataset names, parallel
  runs, status labels) moved to the wiki, and the RWE demo wording was dropped. A test checks that
  no section names the demo. Applied to SOL from a fresh fetch (the earlier Setup is in the backups
  folder); `--check` matches.
- **Setup texts of Pipeline Configuration and Cohort Ingestion (owner's request, 2026-12-03).** The
  same treatment: the headings say what the part is for and what it needs, and each section gives
  short numbered steps. Details moved to the wiki: the `-- name:` comments, the folder names, the
  Built cohorts columns. The two Pipeline sections (Connection Reconfiguration, Connect OMOP …)
  still had their 1.1 text and are now owned by the repo, found by the scenario button they hold.
  The Connection Reconfiguration text warns that running it again empties the cohort script
  folders; a test checks it. Both changes were applied to SOL from fresh fetches (the earlier Setups
  are in the backups folder).
- **Who uses the solution (owner, 2026-12-03).** The data and informatics team is the only user.
  The solution grants no access to analytic teams: they receive only the curated cohorts and
  covariates of their study, through access granted outside the solution. Version 1.2 prepares for
  the v2 governance framework. The wiki drafts say so (01, 24, 29, 30, 22, 27), and the RWE demo
  wording is gone from them.
- **Drafts.** 20 articles revised, 6 new, 7 retired, written locally from the as-built records
  (see [wiki-revision.md](wiki-revision.md)). Charlson's N was checked on SOL (open point 6).
- **Troubleshooting sections (owner, 2026-12-03).** The code still raises every message quoted in
  the Setup articles (08, 23, 29, 30), so none was dropped. In each article the section is now "If something goes wrong":
  one heading per problem, the message without the exception name, and a one-sentence fix. The
  Databricks scratch-table entries moved to a "Good to know" note. Entry 08 "missing OMOP table"
  now says it concerns optional tables, since the required ones are always imported.

### OD-50 Prep projects: `concept_relationship` (2026-11-30)

*Run with the owner's approval (2026-11-30). All eight prep projects done.*
- **Canonical S3 projects.** Each already had the recipe `compute_concept_relationship` (date
  parsing of the Athena file) and an unbuilt output. Built `concept_relationship` in
  `PREP_RWD_S3_1K`, `PREP_RWD_S3_100K` and `PREP_RWD_S3_2M3` (about 4.5 min each). In
  `PREP_RWD_S3_2M3` the output was named `concept_relationship_db`: renamed to
  `concept_relationship` and its managed path set to match (it had never been built); its recipe keeps
  the name `compute_concept_relationship_db`. Each is shared to its variants, as `concept_ancestor`
  is (1K to SF, RS and DB 1K; 100K to SF 100K; 2M3 to DEMO 2M3).
- **Variants.** One sync recipe `sync_concept_relationship` (STRICT_SYNC) per variant, writing
  `concept_relationship_<sf|rs|db>` with its `concept_ancestor_<…>` sibling's connection, table
  naming and description; columns lowercase, as DEC-RWD-001 requires.

  | Project | Dataset | Rows | Time |
  | --- | --- | --- | --- |
  | `PREP_RWD_SF_1K` | `concept_relationship_sf` | 38,570,316 | 109 s |
  | `PREP_RWD_SF_100K` | `concept_relationship_sf` | 38,570,316 | 106 s |
  | `DEMO_SF_PREP_OMOP_2M3` | `concept_relationship_sf` | 38,570,316 | 107 s |
  | `PREP_RWD_RS_1K` | `concept_relationship_rs` | 38,570,316 | second run; the first failed on a Redshift I/O error |
  | `PREP_RWD_DB_1K` | `concept_relationship_db` | 38,570,316 | 324 s, after the owner renewed the expired OAuth grant on `bs-databricks-per-user` |

  On Snowflake: 324 relationship types, 4,402,858 "Maps to" rows.
- **Not changed, found on the way.** `PREP_RWD_S3_100K` shares `concept` without a target project
  and `concept_ancestor` not at all, yet `PREP_RWD_SF_100K` syncs from both. The description of
  `PREP_RWD_SF_100K.concept_ancestor_sf` says "upper case (DEC-RWD-001)", but the table's columns
  are lowercase; the new dataset's description says lowercase. `PREP_RWD_SF_100K`'s `person`,
  `condition_era`, `measurement` and most other tables have upper-case columns, against
  DEC-RWD-001 (W4b.7). The index's 15-table OMOP set (`tools/build_index.py`, `registry/`) does not
  list `concept_relationship` yet: W4b.9, with `MANDATORY_VOCABULARY`.
