# v1.2 revision: work plan

> **Lifecycle:** Planning · **Part:** 2 · **Audience:** asset owner, whoever runs W5 and D1 ·
> **Authority:** order, gates and status of the v1.2 revision (phase 4, E5) · **Update when:** a step
> or gate changes status, or a question opens or closes.

Moved verbatim from `solution-revision-plan.md` (now [`scope.md`](scope.md)) on 2026-11-30. The text
keeps its original labels (step, part, stage); [`README.md`](README.md#old-to-new) maps them to the
current ids. What each step ran is in [`records.md`](records.md), the owner's decisions in
[`decisions.md`](decisions.md).

## Steps

| Step | Work | Verified by |
| --- | --- | --- |
| 0. Spike (about 2 days) | `get_location_info()` names on SF, DB and RS; `pre_queries` session temp tables on all three; dashboard filter on statistics cards; a custom tile that reads datasets and writes a variable | Done 2026-11-20: [Spike results](records.md#w0-spike-step-0) |
| 1. Foundation | R4, R7, R8 | Offline tests; E4 counts unchanged |
| 2. Cohort build | R5, R6 | Offline tests (statement splitter on every script in `cohort_scripts/`, literal escaping); E4 rerun; a forced failure on Databricks leaves no `rwdtmp_` table |
| 3. Setup | R1, R2; regenerate tiles with `tools/app_manifest.py` | Two submissions in a row; a reused id is refused without **Replace** and accepted with it; "Built cohorts" lists both batches |
| 4. Characterization and dashboard | R3 as decided | Same results on SF, DB and RS for the E4 cohorts; independent SQL checks of a binary, a continuous and a concept covariate; standardized differences (precomputed against the population, on request between two cohorts) equal a hand calculation; a batch computes only its own cohorts; all cohorts selectable by filter; the 9 `DEMO_SF_RWE` inputs unchanged. See the [step 4 work session](#w4-characterization-and-dashboard-step-4) |
| 4b. Patient-level covariates | R9 (after step 4's gate); widened to 35 analyses (OD-46–OD-48) | W4b.1–W4b.6 done 2026-11-30 for 11 presets; reopened 2026-11-30 for 35 analyses; **W4b.7–W4b.14 done 2026-12-02** (G4b.10 on SOL, G4b.11 on TMP: the same 116 aggregates on SF, RS and DB; G4b.13: the domain datasets cover all 342 features of `DEMO_SF_RWE`'s models; G4b.14: the Part 3 covariate zones dropped from SOL): [step 4b execution sequence](#w4b-patient-level-covariates-step-4b). Rendering check in both modes; one E4 extract identical on SF, DB and RS; per-preset datasets match `patient_cov_ref`; aggregate parity with `covariate` and `covariate_continuous`; *Replace* rule; characterization unchanged |
| 5. Wiki revision | The articles of `wiki-revision.md` (21 changed, 7 retired, 6 new) and Release Notes 1.2.0, pushed with the owner's approval. Narrowed 2026-12-03: the release check (macro test, packaging) moves to D1 | [Gate G5](#w5-wiki-revision-step-5) |

Steps 1–3 are done; what was run and found is in [records](records.md#w1w3-foundation-cohort-build-and-setup-steps-13).

## W0–W3 Spike, foundation, cohort build and Setup (steps 0–3)

All four are done. The plan defined them only by their row in the [steps table](#steps); each is
restated here with its gate and record.

- **W0 Spike (step 0).** Four checks on live DSS: `get_location_info()` names on SF, DB and RS;
  `pre_queries` session temp tables on all three; a dashboard filter on statistics cards; a custom
  tile that reads datasets and writes a variable. Done 2026-11-20.
  [Record](records.md#w0-spike-step-0).
- **W1 Foundation (step 1).** R4, R7, R8. Gate: offline tests; E4 counts unchanged.
  [Record](records.md#w1w3-foundation-cohort-build-and-setup-steps-13).
- **W2 Cohort build (step 2).** R5, R6. Gate: offline tests (the statement splitter on every script
  in `cohort_scripts/`, literal escaping); E4 rerun; a forced failure on Databricks leaves no
  `rwdtmp_` table. [Record](records.md#w1w3-foundation-cohort-build-and-setup-steps-13).
- **W3 Setup (step 3).** R1, R2; tiles regenerated with `tools/app_manifest.py`. Gate: two
  submissions in a row; a reused id is refused without **Replace** and accepted with it; "Built
  cohorts" lists both batches. [Record](records.md#w1w3-foundation-cohort-build-and-setup-steps-13),
  and [the DSS part as run](records.md#w3-dss-part-as-run-step-3).

## W4 Characterization and dashboard (step 4)

The repo part comes first, with offline tests. The DSS part follows, with the owner's approval.

### W4.0 Map today's figures to the decided presets (step 4 part 0)

**Map today's figures to the decided presets.** Decisions 5–8 settle the open items. Output: a
mapping table in this plan, from each of today's figures to its preset and window (or to the
quarterly and county views), noting where figures will differ and why.
*Drafted 2026-11-25:* [part 0 mapping](scope.md#step-4-part-0-todays-figures-mapped-to-the-presets-2026-11-25),
accepted by the owner on 2026-11-25 with its two points (visits long-term only, the preset's
Charlson rules).

### W4.1 Rendering toolchain (step 4 part 1)

**Rendering toolchain.**
- `tools/render_feature_extraction.py` pins a FeatureExtraction release (templates and
  `PrespecAnalyses.csv`) and the SqlRender jar.
- It renders the chosen presets with fixed parameters and translates them to Snowflake, Spark
  and Redshift.
- It writes `solution/characterization/sql/<dialect>/` with a NOTICE. A rerun reproduces the
  files byte for byte.

*Done (2026-11-25):* [record](records.md#w41-rendering-toolchain-step-4-part-1).

### W4.2 Offline checks of the rendered SQL (step 4 part 2)

**Offline checks of the rendered SQL.**
- Every file splits into statements, every `@cdm_database_schema.<table>` names an OMOP table the
  project imports as a dataset, and its scratch tables render.
- The dialect fingerprint matches its folder.

*Done (2026-11-25):* [record](records.md#w42-offline-checks-of-the-rendered-sql-step-4-part-2).

### W4.3 Engine (step 4 part 3)

**Engine.** `solution/pipelines/characterize_cohorts.py`, the body of one static recipe:
- choose what to characterize (decisions 14, 15): the saved batch, `characterization_submission`
  (cleared after a successful run), checked again against the data as the cohort ingestion
  does, and the population pseudo-cohort (reserved id −1, never written to `cohort`) when it
  has none or the data was re-imported since;
- copy their rows into one scratch cohort table, the `@characterization_cohort`, and run the
  rendered SQL once for all of them;
- replace each `@cdm_database_schema.<table>` with the resolved name of that table's dataset
  (`get_sql_path`), through a fixed map, never the user's `cohort_script_table_naming`;
- write `covariate`, `covariate_continuous`, `covariate_ref`, `analysis_ref`;
- delete and insert by cohort id, in one session, and append to `characterization_log`. One
  set-based run cannot fail per cohort as the build does, so a failed run writes nothing,
  logs every cohort it held as failed, and leaves them to the next click;
- give the Databricks scratch tables their own prefix, which the crash sweep also matches
  (part 2);
- the status of each built cohort for Setup: Not characterized, In batch (saved, not run yet),
  Characterized (when), Rebuilt since characterized, Data re-imported since characterized,
  Characterization failed. A cohort whose latest build failed is not offered.
- **Shared with registration.** `solution/setup/registration.py` already builds rows with a
  status and the two ticks, checks a batch ("already exists: tick Replace") and turns it into a
  submission. That logic moves to one module used by both tiles, so the two batches follow the
  same rules and sentences; each keeps only what is its own (scripts and dialect for
  registration, build and characterization logs here).

*Done offline (2026-11-25):* [record](records.md#w43-engine-step-4-part-3).

### W4.4 Standardized differences (step 4 part 4)

**Standardized differences.**
- Precomputed: `covariate_balance`, each cohort of the batch against the population.
- On request: `pair_balance_sql(cohort_a, cohort_b)`, which builds one statement over the stored
  aggregates, run by the webapp backend (decision 10 as revised).
- `solution/compare/` also holds the webapp's services: the list of characterized cohorts, the
  cache lookup, the rights check, and computing a pair in the background and reporting its
  state. Each is unit-tested with DSS stubbed.
- Unit tests cover the formulas, zero variance, the antisymmetry of A–B against B–A, and a
  covariate present in only one of the two cohorts.

*Done offline (2026-11-25):* [record](records.md#w44-standardized-differences-step-4-part-4).

### W4.5 Flow and scenarios (step 4 part 5)

**Flow and scenarios.** Setup's dashboard section goes (part 7). A "Characterize Cohorts"
section comes after "Build Cohorts" (decision 14):
- a short text: what is characterized, that existing results are kept, how to redo one;
- a "Characterization batch" custom tile, built on the "Register cohorts" tile (decision 14):
  - the same table: fixed height with a scrollbar and a sticky header, a count line
    ("N cohort(s), M in batch"), a "Refresh list" button, and refresh on hover and focus that
    keeps the user's edits;
  - one row per built cohort: id, name, subjects, built on, status (part 3), *In batch* and
    *Replace*. The population is a fixed first row, ticked automatically when it needs
    computing;
  - a "Save batch" button that checks the batch (a characterized cohort needs *Replace*; a
    cohort whose latest build failed cannot be included) and saves it to the local variable
    `characterization_submission` (added to the variable contract), or lists every problem;
- the "Characterize cohorts" button, which runs the new scenario on the saved batch.
- The HTML and JS start from `register_cohorts.{html,js}`. If the two tiles stay alike, the
  shared parts move to one template that `tools/app_manifest.py` fills for each.
- New:
  - the `comparison_requests` table (appended by the webapp);
  - `covariate_balance`, holding both the population rows and the cached pairs;
  - the "Compare cohorts" code webapp, with its backend started automatically. It computes
    requested pairs itself; there is no "Compare cohorts" recipe or scenario (decision 10).
- Re-characterizing a cohort deletes its cached pairs (part 4).
- New recipe and scenario: "Characterize cohorts" (reads `cohort`, `cohort_building_log` and the
  OMOP tables; writes the four FeatureExtraction tables, the population rows of
  `covariate_balance` and `characterization_log`), run from Setup only.
- "Build cohorts" and "Import Datasets" are unchanged: neither characterizes.
- "Refresh Dashboard" refreshes the dashboard's datasets only; it never characterizes.

*Done (repo 2026-11-25; SOL, stage 3 gate passed 2026-11-26):* [record](records.md#w45-flow-and-scenarios-step-4-part-5).

### W4.6 Dashboard (step 4 part 6)

**Dashboard.** *Done (2026-11-27): stage 4 gate passed, part closed below.*
- A new "Cohort Characterization" dashboard.
- Page 1, filtered by cohort: the cohort against the population. It shows prevalence of binary
  covariates, distributions of continuous covariates, the covariates with the largest absolute
  standardized differences, and the quarterly prevalence and county incidence views.
- Page 2: the "Compare cohorts" webapp tile at the top, with cohort B set to "Population" by
  default. Below it, the charts of `covariate_balance`, filtered by cohort and comparator.
- Every chart reads a small table in full.
- It is built first, next to the old dashboard.

*Records of the dashboard (stage 4 gate passed 2026-11-27) and of stage 5 on TMP:* [record](records.md#w46-dashboard-and-the-tmp-round-trip-step-4-part-6-stages-4-and-5).

### W4.7 Retirement (step 4 part 7)

**Retirement**, after a backup:
- the 29 recipes and 30 datasets, and the old dashboard and its 30 insights (30 recipes as retired,
  with `compute_cohort_definition_filtered`);
- Setup's dashboard section, `cohort_definition_id` and `section8_tile1.py`;
- `RETIRING_KEYS` empties.

*Done on SOL (2026-11-27):* [record](records.md#w47-retirement-step-4-part-7).

### W4.8 Verification (step 4 part 8)

**Verification.**
- E4 on SOL (Snowflake) and TMP (Redshift, Databricks): identical results across the three.
- Independent SQL checks: share of women, mean age, one condition group in the long-term
  window.
- Standardized differences against a hand calculation, for the population and for one pair of
  E4 cohorts requested on demand.
- After two build batches, the tile ticks every new cohort *In batch*, and one run
  characterizes both batches, which is checked in `characterization_log` and the job log. Run
  again with nothing ticked, it characterizes nothing.
- A characterized cohort ticked *In batch* without *Replace* is refused with a sentence, and
  nothing is saved.
- Rebuilding a characterized cohort with Replace shows it as "Rebuilt since characterized" and
  leaves its figures. Ticked *In batch* and *Replace*, it is re-characterized alone, and its
  cached pairs are deleted.
- A cohort whose build failed is not offered.
- The cache: a second request for the same pair computes nothing, and re-characterizing one of
  its cohorts makes the next request recompute it.
- The webapp, from the dashboard: request a pair, see it computed, then select it in the filter.
  An unbuilt cohort is not offered. With cohort B left at "Population", nothing runs and the
  result shows at once.
- The filter shows each E4 cohort.
- The schemas of the 9 `DEMO_SF_RWE` inputs are unchanged.
- Timing of one batch, with population size and cohort count recorded.

*Done on SOL (2026-11-27):* [record](records.md#w48-verification-step-4-part-8).

### W4.9 Write-up (step 4 part 9)

**Write-up.** Results in this plan; wiki articles listed for step 5.

### W4 risks

- **Speed at 2.3M with 50 cohorts.** The population is characterized once per import, and cohorts
  once per batch. Partition the result tables by cohort id if needed.
- **Waiting for a comparison.** The arithmetic takes about a second and runs in the backend, with
  no scenario (decision 10 as revised). A cold warehouse adds its start-up time; the tile polls, so
  the request does not time out. The time from request to chart is measured in part 8.
- **The webapp backend acts for the viewer.** It runs as one configured identity. A dashboard reader
  without the right to change the project could still have a pair written through it, so the
  backend checks the caller's rights on the project before it writes anything, and records who
  asked. The webapp's "run as" user must be able to write `covariate_balance` and
  `comparison_requests` on the main connection.
- **The backend must be running.** It is set to start automatically. If it is down, the tile says so
  in a sentence, and the dashboard's precomputed page 1 is unaffected.
- **The presets differ from today's figures** (Charlson variant, windows). Part 0's mapping
  documents each difference rather than hiding it.
- **The renderer is an offline dependency.** It is pinned, and its output is checked in, so DSS
  never needs it.

### W4 execution sequence, gates G4.1–G4.6

**Execution sequence (2026-11-25; done 2026-11-27).** Each stage ends at a gate. The next stage starts only
after the gate passes and the owner approves it.

- **Tools.**
  - The repo and `dku` carry parts 1–5 and 7. The library, the rendered SQL, the recipes, the
    scenarios and the webapp code live in the repo with offline tests. They reach DSS as in step 3
    and E4: library resync, recipe code, scenario steps.
  - Dataiku Headless (the `dataiku-headless@dataiku` plugin, through Cobuild) carries part 6: the
    charts and dataset tables, the two dashboard pages, their filters and the webapp tile. Its read
    tools (`list_dashboards`, `get_dashboard_settings`, `list_insights`, `get_insight_settings`)
    change nothing. Every change goes through a Cobuild conversation.
  - Neither tool renders the dashboard, and the organisation's browser policy blocks
    `design.solutions.dataiku-dss.io` in both Claude browsers (built-in and Claude in Chrome,
    2026-11-25). The owner checks every page visually. `dku dashboard validate` pre-checks a layout.
  - Cobuild is not used for the flow: it prefers visual recipes, and Headless forbids falling back
    to raw API calls.
- **Stages.**
  1. **Repo only (parts 0–4).** Nothing changes on DSS.
     Gate: the owner accepts the mapping table, the tests pass, and the rendering reproduces byte
     for byte. Commit with the owner's approval.
  2. **Backup.**
     Gate: a bundle export of SOL, and saved copies of its Setup and its old dashboard definition.
     Not met: the export failed, and the owner chose to go on, since stage 3 only adds objects
     ([record](records.md#w45-flow-and-scenarios-step-4-part-5), [OD-43](decisions.md#od-43-no-separate-bundle-export)).
  3. **Flow on SOL only (part 5).** Each new object is named before it is created, and sits next to
     the old ones; nothing is deleted. "Characterize cohorts" runs once on the E4 batch, and one
     pair is requested through the webapp.
     Gate: the independent SQL checks and the hand-calculated standardized differences (population
     and one pair) match, and a second request for the same pair computes nothing.
  4. **Dashboard with Cobuild, on SOL (part 6).** One unit of work per Cobuild turn, in this order:
     page 1 insights; page 1 layout and cohort filter; the webapp insight; page 2 and its filters.
     - Each turn names the datasets and insights read beforehand.
     - Inspection turns use `allow_edit_project=false`, building turns `true`.
     - A deletion confirmation from Cobuild is never answered: it goes to the owner, since this
       stage deletes nothing.
     - After each turn the dashboard definition is read again, and the owner looks at the page.
     - Cobuild conversations live only in the Headless server process, so the stage runs in one
       session. Nobody builds in the UI on SOL meanwhile.
     Gate: the owner accepts both pages visually, and the webapp works from the dashboard: request a
     pair, see it computed, filter to it; with cohort B left at "Population", nothing runs.
  5. **TMP: Redshift, then Databricks.** The E4 round trip, without the dashboard.
     Gate: the same results as Snowflake, and the 9 `DEMO_SF_RWE` input schemas unchanged.
  6. **Retirement (part 7).** With `dku`, from an explicit list the owner approves, not through
     Cobuild.
     Gate: the gate to exit phase 4 above.
- **Before stage 4.** The owner enables the plugin (it is registered as the `dataiku` marketplace but
  not enabled) and starts a new session, whose setup skill connects it to the design instance.
  Stages 1–3 do not need it.

Then D1 copies the solution on the head of `solution-revision-v1-2`.

## W4b Patient-level covariates (step 4b)

**Step 4b status (2026-11-30): reopened.** W4b.1–W4b.6 built and verified R9 for the 11 presets:
repo part `cb94a16`, `1b70539`, `b15b6ff`; DSS part on SOL and TMP, both on `b15b6ff`. The owner then
widened the set to 35 analyses, chosen per batch for the extract, with one dataset per domain
([OD-46](decisions.md#od-46-characterization-runs-featureextractions-defaults-plus-6)–[OD-48](decisions.md#od-48-one-output-dataset-per-domain-each-built-by-its-own-recipe),
[design](scope.md#r9-revised-35-analyses-chosen-per-batch-one-dataset-per-domain-2026-11-30)).
W4b.7–W4b.14 did that and retired the Part 3 covariate zones (done 2026-12-02); W5 follows. Part 3 keeps its 5 tables and moves to the
domain datasets in a separately scoped revision ([OD-59](decisions.md#od-59-demo_sf_rwe-stays-the-baseline-w4b-checks-coverage-only-part-3-is-revised-as-a-new-project)).

Each stage ends at a gate. The next stage starts only after the gate passes and the owner approves
it. Every DSS change names its project and objects first; every commit and push is approved
separately. Tools as in step 4: the repo and `dku`; Setup and tile checks in the owner's browser.

**Before stage 1:** offline render trial, [record](records.md#w4b-offline-render-trial-before-w4b1).

### W4b.1 Rendering (step 4b stage 1)

**Rendering (repo only).**
- `tools/render_feature_extraction.py` also renders the 11 presets in non-aggregated mode into
  `solution/characterization/sql/<dialect>/person/`.
- `MANIFEST.json` records both modes and, for the person mode, the analysis id each scratch table
  holds; `--check` covers both.
- Tests: ids equal in both modes; the 20 aggregated files unchanged byte for byte; the person
  files split, render their scratch tables and read only the 7 OMOP tables.

Gate: `--check` passes in both modes, the aggregated files are unchanged, the tests pass.
Commit with the owner's approval.

*Done (2026-11-27):* [record](records.md#w4b1-rendering-step-4b-stage-1).

### W4b.2 Engine (step 4b stage 2)

**Engine (repo only).**
- `solution/setup/extraction.py`: the batch rules on `solution/setup/batch.py`. Rows of built
  cohorts with their extraction status (Not extracted, In batch, Extracted, Rebuilt since
  extracted, Data re-imported since extracted, Extraction failed); nothing ticked by default; an
  extracted cohort is redone only with *Replace*; saved entries carry `saved` and expire once
  extracted after it (the part 8 rule of `live_submission`).
- The SQL of one run, in one session: the scratch cohort table with `row_id`, the person-mode
  construction, then per preset delete and insert by cohort id from that preset's scratch table
  joined on `row_id`; `patient_cov_ref` gains new ids only, with its `dataset` column; the
  cleanup. Every read runs before the first delete. No minimum cell count (decision 4).
- `solution/pipelines/extract_patient_covariates.py` and `dss/recipes/extract_patient_covariates.py`:
  the saved batch checked again as the authority, `patient_cov_log` (one row per cohort and run:
  status, error, timing, a row count per preset), the batch cleared after a success.
- Databricks scratch tables `rwdtmp_<key>__pc_<name>`, with a sweep that leaves the build's and
  the characterization's alone.
- `extraction_submission` added to the variable contract.

Gate: offline tests pass. Commit with the owner's approval.

*Done (2026-11-27):* [record](records.md#w4b2-engine-step-4b-stage-2).

### W4b.3 Setup (step 4b stage 3)

**Setup (repo only).**
- A part heading **Patient Covariates** after "Cohort Characterization"; a section "Extract
  Patient Covariates" with its text, the "Extraction batch" tile, the "Extract patient
  covariates" button (scenario `Extract_Patient_Covariates`) and a link to `patient_cov_log`
  (`HEADINGS`, `OWN_SECTIONS`, `CUSTOM_TILES`).
- "Refresh list" keeps only the user's ticks; status and times are read fresh (part 8).
- The shared parts of the two batch tiles move to one template filled by `tools/app_manifest.py`.

Gate: the inlined tiles run in the tests; the characterization tile behaves as before. Commit and
push with the owner's approval.

*Done (2026-11-27):* [record](records.md#w4b3-setup-step-4b-stage-3).

### W4b.4 SOL (Snowflake) (step 4b stage 4)

**SOL (Snowflake).**
- Backup outside the repo: Setup manifest, variables, scenarios. Library resync.
- Zone "Patient Covariates": the 11 `patient_cov_*` datasets, `patient_cov_ref` and
  `patient_cov_log`, managed on `bs-snowflake` (`managed: true` and a sibling's params); the recipe
  `extract_patient_covariates`; the scenario "Extract Patient Covariates" (one forced,
  non-recursive build, no trigger). Setup applied with `app-designer`, then `--check`.
- The owner saves cohorts 1–3 in the tile and runs the extract.

Gate, read with `dku`:
- every row of a per-preset dataset has that preset's analysis id, and every covariate is in
  `patient_cov_ref` with that dataset's name;
- binary: rows per covariate equal `covariate.sum_value`; ids in `covariate_censored` have 1 to
  4 rows; no other ids;
- continuous: the mean over the cohort's entries equals `covariate_continuous`'s mean;
- characterization unchanged: aggregate fingerprints of `covariate`, `covariate_continuous`,
  `covariate_ref`, `analysis_ref`, `covariate_balance` and `covariate_censored` equal before and
  after;
- *Replace*: cohort 1 ticked without it is refused and nothing is saved; with it, its rows are
  replaced without duplicates; a run with nothing ticked extracts nothing; the saved batch has
  expired after the run;
- timing recorded.

*Done (2026-11-30): gate passed on SOL_RWD_COHORT_DISCOVERY.* [Record](records.md#w4b4-sol-step-4b-stage-4).

### W4b.5 TMP: Redshift, then Databricks (step 4b stage 5)

**TMP: Redshift, then Databricks.** Objects as on SOL, without Setup; the E4 batch saved in
`extraction_submission` directly. Extract cohorts 1–3 on Redshift; switch to Databricks as in
stage 5 of step 4, rebuild E4, extract, check no `rwdtmp_` table is left; switch back and
register and build the Redshift E4 scripts again.

Gate: identical to Snowflake, compared only through aggregates computed in each database
(rows, distinct ids, value sums per dataset and cohort; `patient_cov_ref` rows).

*Done (2026-11-30): gate passed on TMP_RWD_SOL_V112_TEST.* [Record](records.md#w4b5-tmp-redshift-then-databricks-step-4b-stage-5).

### W4b.6 Write-up (step 4b stage 6)

**Write-up.** Results in this plan, the step table row, the registry pin. Commit and push with
the owner's approval.

### W4b.7 Render and measure the 35 analyses (repo only)

- `tools/render_feature_extraction.py`: the 35 analyses of OD-46 in `PRESETS`, with the
  short-term window already in `WINDOWS`. Aggregated mode: one construction, as today. Person mode:
  one construction per domain of OD-48, under `person/<domain>/`; `MANIFEST.json` records each
  domain's analyses and scratch tables, and `--check` covers all of them.
- Also try one person-mode file per analysis, to see whether a domain file can be cut to the chosen
  analyses: shared statements (the `concept_ancestor` groups of 210/212, 410/412/413) and statement
  counts decide. The result goes to W4b.8.
- Checks: covariate ids equal in both modes; the 11 current analyses keep their ids; every person
  file reads only OMOP tables now mandatory (the 9 of today plus the four of OD-46) and its domain's
  scratch tables.
- Measure on SOL 1K with read-only runs of the rendered SQL (session temporary tables only, no
  project change): statements, rows and seconds per domain, aggregated and person mode, cohorts 1–3
  and the population. This replaces the estimates in [Covariate presets](scope.md#covariate-presets).

Gate G4b.7: `--check` passes; the tests pass; the 11 analyses' ids are unchanged; the measurement is
recorded. Commit with the owner's approval.

*Done (2026-11-30), waiting for the owner at G4b.7:* the 35 are staged in
`solution/characterization/sql_next/` (the engine keeps `sql/` until W4b.9); measured on SOL 1K and
`PREP_RWD_SF_100K`; 710/712 giving spurious rows on 1K raised. Decided after the gate: Q7 by OD-50
(`concept_relationship` mandatory) and one person file per analysis by OD-51; `sql_next/` rendered
again that way. [Record](records.md#w4b7-render-and-measure-the-35-analyses).

### W4b.8 Owner decisions

From W4b.7's figures: Q6 (the Part 3 mapping), Q7 (decided: OD-50), one person file per
domain or per analysis (decided: per analysis, OD-51), what to do with 710/712 on 1K, whether
`patient_cov_ref` and `patient_cov_log` are written by the nine
recipes or by a tenth after them, whether the dashboard shows any new analysis. Each answer becomes an
OD entry.

Gate G4b.8: no open item blocks W4b.9.

*Done (2026-12-01):* Q6 by [OD-52](decisions.md#od-52-part-3-keeps-its-vocabulary-reads-and-pivots-per-domain)
(Part 3 keeps `concept` and `concept_ancestor`, one pivot per domain, the new analyses evaluated for
its propensity model with Q4); 710/712 kept and documented,
[OD-53](decisions.md#od-53-710-and-712-kept-their-1k-rows-documented); a tenth recipe writes
`patient_cov_ref` and `patient_cov_log`,
[OD-54](decisions.md#od-54-a-tenth-recipe-writes-patient_cov_ref-and-patient_cov_log); the dashboard's
covariate tables show all 35,
[OD-55](decisions.md#od-55-the-dashboards-covariate-tables-show-all-35-analyses). Nothing open blocks W4b.9.

### W4b.9 Engine and Setup (repo only)

- Prep projects (Part 1, each named for the owner's approval first): `concept_relationship` built in
  the S3 projects and imported into every SQL prep project (OD-50).
- `solution/variables.py`: the four tables in `MANDATORY_TABLES` and `concept_relationship` in
  `MANDATORY_VOCABULARY` (OD-50); the schema check and the recipes' inputs follow.
- Characterization: the 35 analyses; the batch status *Analyses changed since characterized*;
  dashboard queries checked against the new domains; the dashboard's covariate tables show all 35
  analyses (OD-55).
- Extract: `solution/characterization/extraction.py` keyed by domain (`PRESETS` gains the domain, the
  nine datasets replace the eleven); the library function takes the domain and runs the
  `person/<analysis_id>/` files of its chosen analyses one after another (OD-51); nine recipes
  `extract_patient_covariates_<domain>` in `dss/recipes/`; per cohort and analysis delete and insert;
  the selection read from `extraction_submission`; Databricks scratch prefix with the domain. The
  nine recipes write only their domain dataset; a tenth recipe after them writes `patient_cov_ref`
  and `patient_cov_log` with its new columns (OD-54); the batch cleared by the scenario after the
  tenth succeeds.
- Setup: a section "Choose Patient Covariates" with nine native `MULTISELECT` tiles, one per domain,
  saving `extraction_analyses_<domain>` with the defaults of OD-49 (`HEADINGS`, `OWN_SECTIONS` in
  `tools/app_manifest.py`); the nine keys in `LOCAL_KEYS`. The "Extraction batch" tile copies the
  selections into `extraction_submission` on "Save batch" and shows status per analysis; *Replace*
  per cohort and analysis. The section text documents 710/712's spurious rows on 1K (OD-53). Tiles
  regenerated with `tools/app_manifest.py`.
- Tests: the selection rules, a run of one domain with part of its analyses, *Replace* per analysis,
  a tile changed after "Save batch" does not change the run, the inlined tiles.

Gate G4b.9: offline tests pass; `app_manifest.py --check` against a fetched manifest shows only the
intended changes. Commit with the owner's approval.

*Done (2026-12-01), waiting for the owner at G4b.9:* the engine runs the 35 from `sql/` (`sql_next/`
retired); nine domain recipes and `record_patient_covariates`; "Choose Patient Covariates" in Setup.
Decided on the way: [OD-56](decisions.md#od-56-each-domain-recipe-writes-its-own-covariate-reference)
(a ref dataset per domain) and [OD-57](decisions.md#od-57-a-cohort-characterized-with-other-analyses-is-ticked-with-replace)
(*Analyses changed since characterized*, ticked with *Replace*). The prep-project step was done
under OD-50; the index's OMOP table set waits for W4b.10.
[Record](records.md#w4b9-engine-and-setup).

### W4b.10 SOL (Snowflake)

- Named for approval first: the four tables and `concept_relationship` imported from
  `PREP_RWD_SF_1K`; the eleven `patient_cov_*` datasets of W4b.4 and the recipe
  `extract_patient_covariates` deleted (their data goes); `patient_cov_ref` and `patient_cov_log`
  dropped and recreated with their new columns (the log's rows of W4b.4 go); the nine recipes
  `extract_patient_covariates_<domain>`, each in its own zone "Patient Covariates: <domain>" and
  writing `patient_cov_<domain>`, `patient_cov_ref_<domain>` and `patient_cov_log_<domain>`, and in
  zone "Patient Covariates" the Stack recipes making `patient_cov_ref` and `patient_cov_log` (OD-58,
  which replaced the tenth recipe of OD-54); the scenario "Extract Patient Covariates" changed to
  build the nine domain datasets in one step, then the ref and log in a step that runs always; `characterize_cohorts` given the five new OMOP inputs and
  `characterization_log` the column `analysis_set` in its DSS schema; the dashboard's covariate
  tables checked for all 35 (OD-55). Library resync, Setup applied, `--check`; then
  `tools/build_index.py` and `registry/` gain `concept_relationship`.
- Characterize every cohort and the population again; the owner saves cohorts 1–3 with the Part 3
  set and runs the extract, then adds one analysis to cohort 1 without *Replace*.

Gate G4b.10, read with `dku`: the W4b.4 checks per domain dataset and analysis (binary rows per
covariate equal `covariate.sum_value`; continuous means equal `covariate_continuous`); an independent
SQL check of one procedure covariate (502) and one risk score (903) against the OMOP tables; the 11
original analyses give the same figures as in W4b.4; *Replace* per analysis; the nine recipes ran in
parallel (job log); timing per domain recorded.

### W4b.11 TMP: Redshift, then Databricks

As W4b.5, on the nine datasets: Redshift, then Databricks with no `rwdtmp_` table left, then back.
The eleven old datasets deleted with the owner's approval.

Gate G4b.11: aggregates equal across SF, RS and DB per domain and analysis.

*Done (2026-12-02): gate passed; 116 aggregates equal on SF, RS and DB; TMP back on Redshift.*
[Record](records.md#w4b11-tmp-redshift-then-databricks).

### W4b.12 Write-up

Records, the step table row, `scope.md`'s "as built", the registry pin; the cost section of
[Covariate presets](scope.md#covariate-presets) replaced by the measurement. Commit and push with the
owner's approval.

*Done (2026-12-02).* [Record](records.md#w4b12-write-up).

### W4b.13 Part 3 coverage check

The domain datasets are checked against every feature used by `DEMO_SF_RWE`'s current models
(OD-59). It is read-only: on design, the saved models' features and SOL's vocabulary and extract;
on production (profile `prod`), the deployed `DEMO_SF_RWE`. Nothing in Part 3 is changed.

Gate G4b.13: each model feature is mapped to an analysis of the 35, or listed as a gap, with the
method differences named.

*Done (2026-12-02): every one of the 342 features is covered; three method differences, no gap.*
[Record](records.md#w4b13-part-3-coverage-check).

### W4b.14 Retire the Part 3 covariate zones (OD-60)

On SOL_RWD_COHORT_DISCOVERY. Parts 1 and 2 are read-only. Part 3 changes
DSS, and each object is named for the owner's approval first.

1. **Production baseline figures**, read with profile `prod`, aggregates only:
   - cohort sizes, treated and untreated, outcomes;
   - the two models' active versions and metrics;
   - the Cox coefficients and hazard ratios, if the `survival` notebook's last output can be read.
2. **Backup of the two zones**:
   - Outside the repo: recipes with their payloads, dataset settings and schemas, the
     `charlson_scoring` reference data, the scenario "Build Covariate Datasets" (`BUILDCOVARIATEDATASETS`),
     and the steps of "Import Datasets from DataPrep Project", "Reconfigure Connections" and
     "⚠️ Format Solution⚠️" that name them.
   - In the repo, under `dss/part3_baseline/`: the recipe definitions only, no data, so the
     baseline project can recreate the zones.
3. **Drop** the 29 objects, each with its table:
   - "Covariates: Clinical Concepts": 9 recipes and 10 datasets, `charlson_scoring` among them;
   - "Covariates: Demography": 5 recipes and 5 datasets.

   Then:
   - delete "Build Covariate Datasets" and its call in "Import Datasets";
   - remove `charlson_scoring` from "Reconfigure Connections"' input list;
   - remove the zones' datasets from "⚠️ Format Solution⚠️";
   - delete the two empty zones.
4. **Docs**: the wiki revision (articles 02, 14, 15, 22 and 28 for SOL; articles 14 and 15 leave),
   `scope.md` (R3 "Kept"), and the release notes ("removed in 1.2: the five Part 3 tables").
   The proposal's data-contract row is also updated.

No solution code reads these datasets. The `charlson_scoring` in the rendered SQL is
FeatureExtraction's own temporary table.

Gate G4b.14:
- the production figures are recorded and the backup is complete;
- after the drop, "Import Datasets", "Reconfigure Connections" and "Create Cohort Scripts" succeed
  on SOL;
- characterization, the dashboard and the extract are unchanged;
- SOL is refreshed in the index, `--check` passes, and `tools/app_manifest.py --check` matches.

TMP keeps its copies: it is retired in D3 step 6.

*Done (2026-12-02): both zones, their scenario and its steps dropped on SOL; the gate passes. The
first "Create Cohort Scripts" run failed on a stale W4.8 test submission, not on the drop.*
[Record](records.md#w4b14-retire-the-part-3-covariate-zones).

**Migration plan changes (for D1 and D2, to apply in `docs/dwe_asset_v1-2/migration-revision-plan.md`
once its move lands):**
- **D1 step 7** checks `cohort` and `cohort_definition` only. The solution no longer has the
  other 7 inputs of `DEMO_SF_RWE`.
- **D2** becomes "Build the Part 3 baseline project". It is a copy of `DEMO_SF_RWE` (key named by
  the owner) whose two zones are recreated from `dss/part3_baseline/` reading
  `DEMO_SF_PREP_OMOP_2M3`, with `cohort` and `cohort_definition` from `DEMO_SF_RWD`. Both models are
  retrained with the same specifications, and the Cox report is built in the flow (today's D2 steps
  3–7).
  - The results are compared with W4b.14's production figures and recorded. Differences are
    expected (data version).
  - This project is the baseline of the Part 3 revision (OD-59).
- **D3** retires `DEMO_SF_RWE` and its production deployment only after the Part 3 revision
  replaces it.

### W4b for the owner

- Sharing the nine domain datasets and `patient_cov_ref` to Part 3: not in the gate. The 5 tables
  left the solution (OD-60); the Part 3 revision reads the domain datasets. Proposed for step 5 or D1.

## W5 Wiki revision (step 5)

*Planned (2026-12-03). Narrowed by the owner to the wiki revision: the release check (project macro
test, packaging, bundle) is not part of W5.* On SOL_RWD_COHORT_DISCOVERY's wiki only; the push is
approved separately.

**Owner decisions (2026-12-03):**
- W5 covers the full list of [`wiki-revision.md`](wiki-revision.md): 21 articles to change, 7 to
  retire (07, 10, 11, 13, 17, and now 14 and 15) and 6 to add. This answers its open point 11.
- The 1.2.0 Release Notes header is "Upgrade Release" (open point 7).
- DSS 15.2 or later is stated as the requirement (8). The 7 retired articles are deleted at the
  push, and the 6 new ones get new ids (9). The Walkthrough is a short guided path (10). Article
  22 says the extract is available to share; no sharing is set up (14). Charlson's N was checked
  on SOL (6).
- The drafts are written locally first. The push goes through Dataiku Headless (the
  `dataiku-headless@dataiku` plugin), not `tools/push_wiki.py --push`, once the owner approves.

**W5.1 Remaining text decisions.** *Done (2026-12-03)*, above. Q1 and Q2 are written as open
(points 4 and 5).

**W5.2 Drafts.** Write the articles from the as-built records (W4.x, W4b.x), not from the 1.1 text:
- the _pending_ items of open point 1 resolved from the W4b.12 and W4b.14 records;
- the 1.2.0 Release Notes from the [draft](wiki-revision.md#release-notes-120-draft), with the
  header and the release month;
- the Overview naming version 1.2.0;
- no patient-level figures, only the aggregates the dashboard shows.

Drafts live in the repo for the owner's review before anything is pushed.

**W5.3 Screenshots.** About 30 images, taken in the owner's browser. The test cohorts 4 and 8 are
kept out of frame; removing them is a DSS change, and the owner decides it.

**W5.4 Push.** With the owner's approval, through Dataiku Headless: update the changed articles,
create the 6 new ones, replace the `article:NEW-<nn>` placeholder links with their ids, place them in
the taxonomy, then delete the 7 retired articles, each named first. `tools/push_wiki.py` stays the
read-only drift report. The flow zone descriptions (open point 13)
are pushed with the articles if the owner approves the DSS change.

Gate G5: `tools/push_wiki.py` reports no drift after the push; every article of the list is
written, retired or reused; the macro test's wiki checks (user manual names 1.2.0, release note has
a 1.2.0 section) pass, run check only.

**Not in W5: the project macro test findings (2026-12-03), for the release in D1.** The test is the
dss-greffon macro "check-solution", run on SOL with version 1.2.0, type `solution`, no fixes and no
bundle. 31 checks pass, 15 fail and 3 warn; 12 are skipped (most run only with `prod`). The log is
kept outside the repo.
- Release work:
  - the version property is still 1.1.0, `dss_compatibility` (15.2.0) is missing, and the Version
    tag says 1.1.0;
  - the bundle export settings miss 46 datasets and still list `cohort_metadata`;
  - an unused chart on `cohort` and an unused notebook;
  - 18 insights and dashboard `yBMGZvP` are not promoted.
- Reset by "⚠️ Format Solution⚠️" at packaging: 65 datasets on `bs-snowflake`, and the local
  variables.
- Against an earlier decision or the catalog: scenarios and the webapp do not run as `admin` (the
  scope accepted the run-as user as is); the line-of-business and solution-type tags and meta;
  `supportedInstanceType` is missing.

Carry-overs:

Also noted, no action in this revision:

- `PREP_RWD_S3_1K` and `PREP_RWD_S3_100K` still repeat visit ids; 2.3M has one row per visit since
  2026-11-20.
- Setup tiles carry an inlined copy of `solution/setup/`. `tools/app_manifest.py --check` belongs in the
  release check.

Open items found in the records, with no open question of their own (collected 2026-11-30):

- **TMP tables on Databricks:** none left. The 80 managed `tmp_rwd_sol_v112_test_*` tables in
  `business_solutions.default` (W4, W4b.5, W4b.11) were dropped with the owner's approval on 2026-12-02
  ([W4b.12 record](records.md#w4b12-write-up)).
- **Sharing the extract to Part 3:** see [W4b for the owner](#w4b-for-the-owner).
- **SOL's bundle content settings** still list `cohort_metadata`, deleted in W3; a failed export
  left the unusable id `step4-part5-pre-2026-11-25`. `e4-rerun-pre-2026-11-19` is the last bundle
  ([W4.5 record](records.md#w45-flow-and-scenarios-step-4-part-5), [OD-43](decisions.md#od-43-no-separate-bundle-export)).
- **"⚠️ Format Solution⚠️" step 8** syncs `cohort` and `cohort_building_log` through a sync recipe, a
  second producer next to `build_cohorts`; the project macro test runs it ([record](records.md#w1w3-foundation-cohort-build-and-setup-steps-13)).
- **`OUTPUT_DATA_BAD_DATE` warnings** in the covariate build on DB and RS, unexplained
  ([record](records.md#w1w3-foundation-cohort-build-and-setup-steps-13)).
- **Charlson's N on the dashboard.** W4.6 asked whether FeatureExtraction's `count_value` counts only
  entries with a non-zero score; W4.8 did not answer. W4b.4's parity check reads a missing Charlson
  row as 0, which suggests it does. To confirm, and to say so on the dashboard
  ([W4.6 record](records.md#w46-dashboard-and-the-tmp-round-trip-step-4-part-6-stages-4-and-5), [W4b.4 record](records.md#w4b4-sol-step-4b-stage-4)).
- **Test cohorts 4 and 8** (`step3_quote_test.sql`, `part8_failing_build.sql`) are still registered on
  SOL ([W4.8 record](records.md#w48-verification-step-4-part-8)).
- **W3's browser checks** were recorded as not done; W4.8's Setup checks in the owner's browser
  probably cover them. To confirm ([record](records.md#w1w3-foundation-cohort-build-and-setup-steps-13)).
- **2.3M timing:** in D1 ([OD-41](decisions.md#od-41-23m-timing-deferred-to-d1)).
- **Wiki:** the list of imported tables needs `drug_era` ([W4.2 record](records.md#w42-offline-checks-of-the-rendered-sql-step-4-part-2)).

## Exit gate E5

Cited by the migration plan as the gate of E5 (`G-E5`).

**Gate to exit phase 4:**

- E4 rerun gives identical counts on SF, DB and RS and equals 611, 593 and 247;
- the multi-submission test passes;
- the dashboard shows every built cohort against the population without a rebuild, and a requested
  comparison of two cohorts;
- the project macro test passes (moved to the release in D1 when W5 was narrowed, 2026-12-03);
- Setup has no custom-mapping, metadata-CSV or dashboard section, and has a "Characterize Cohorts"
  section whose batch tile includes new cohorts by default and redoes a characterized one only
  with *Replace*;
- characterization runs the 35 analyses of OD-46 for every characterized cohort and the population;
- Setup has a "Patient Covariates" part whose "Extract Patient Covariates" section extracts the
  batch's cohorts, for the analyses chosen, into the nine domain datasets and `patient_cov_ref`, built
  in parallel (R9, OD-47, OD-48).

## Open questions

- [x] Closed questions (R3 design, population, presets, views, pairs, comparison, webapp,
  metadata CSV, `condition_count_for_charlson_score`, statistics cards) moved to their
  entries: [OD-01](decisions.md#od-01-reference-group-the-population)–[OD-13](decisions.md#od-13-cohort-b-defaults-to-the-population), [OD-26](decisions.md#od-26-condition_count_for_charlson_score-dropped), [OD-28](decisions.md#od-28-metadata-csv-dropped), [OD-45](decisions.md#od-45-statistics-cards-become-charts-and-dataset-tables)
- [ ] **Q1.** Databricks scratch schema: the connection default, or a dedicated `temp_schema`
- [ ] **Q2.** Boundary between Part 2 and Part 3 (R9): option A in 1.2, option C reserved for v2.0; to
  discuss with the team before the decision register. Analysis for that discussion:
  [Part 2/3 boundary](scope.md#part-23-boundary-and-replacing-the-5-tables-analysis-2026-11-30)
- [ ] **Q3.** Quarterly prevalence per cohort (R3 decision 7): a change of the characterization recipe; the
  dashboard has no tile for it yet (part 6 closed without it, 2026-11-27). The county views are dropped
- [x] **Q4.** *Replaced by [OD-59](decisions.md#od-59-demo_sf_rwe-stays-the-baseline-w4b-checks-coverage-only-part-3-is-revised-as-a-new-project)
  (2026-12-02): `DEMO_SF_RWE` stays the baseline; a separately scoped Part 3 revision, built as a new
  project, makes the move.* When `DEMO_SF_RWE` moves from the 5 hand-built tables to the `patient_cov_` datasets, and with which
  presets for its propensity models (LEGEND used thousands of characteristics; today's 11 presets
  are a review set). Proposed after D2, against its Cox baseline; the 30-day visits have no preset
  among the 11; 925 closes that gap in the 35 ([analysis](scope.md#part-23-boundary-and-replacing-the-5-tables-analysis-2026-11-30))
- [x] **Q5.** Which analyses an extract ticks by default: the Part 3 set, as the domain tiles' defaults
  ([OD-49](decisions.md#od-49-default-selection-the-part-3-set))
- [x] **Q6.** How `DEMO_SF_RWE` maps the domain datasets: it keeps `concept` and `concept_ancestor`,
  pivots per domain, and evaluates the new analyses for its propensity model with Q4
  ([OD-52](decisions.md#od-52-part-3-keeps-its-vocabulary-reads-and-pivots-per-domain))
- [x] **Q7.** Analysis 902 (DCSI) reads `concept_relationship`: it becomes mandatory and every prep
  project imports it ([OD-50](decisions.md#od-50-concept_relationship-becomes-a-mandatory-vocabulary-table))
