# v1.2 revision: scope

> **Lifecycle:** Planning (Reference once phase 4 of the migration plan closes) · **Part:** 2 ·
> **Audience:** asset owner, solution developers, D1 and Part 3 readers, coding agents ·
> **Authority:** what the 1.2 revision of `SOL_RWD_COHORT_DISCOVERY` delivers and how it works ·
> **Update when:** a requirement's design or verification changes.

Formerly `solution-revision-plan.md`, renamed on 2026-11-30 after its decisions, work plan and run
records moved to [`decisions.md`](decisions.md), [`workplan.md`](workplan.md) and
[`records.md`](records.md). The text keeps its original labels; [`README.md`](README.md#old-to-new)
maps them to the current ids.

## Summary

`SOL_RWD_COHORT_DISCOVERY` passes the migration plan's E gate: it runs the `v1-2` library from this
repo, Project Setup shows no errors, and E4 gave identical cohort counts on `PREP_RWD_SF_1K`,
`PREP_RWD_DB_1K` and `PREP_RWD_RS_1K` (611, 593, 247). It is not ready to release. Three backlog tickets
change Project Setup, and the review behind this plan found defects in how the solution writes cohorts.

This revision is phase 4 of the [migration plan](../migration-revision-plan.md#sequencing-gates-and-risks),
between the data layer (phase 3) and the demo suite (phase 5). D1 copies the released solution into
`DEMO_SF_RWD`, so revising first avoids building the demo twice. D2 steps 3–7 (the RWE Cox report) do not
depend on this work and can run in parallel. `v1-2` is merged into `main` and closed (2026-11-20). The
revision is on branch `solution-revision-v1-2`, cut from `main` at `c0a1b01`, and ships as 1.2.0, which
has not been released yet. The solution pulls `python/solution` from `solution-revision-v1-2` (public
repo, no stored credentials since 2026-11-23); each resync needs the owner's approval.

A later v2.0, the Cohort Workbench webapp, is proposed separately in
[`proposal-v2-cohort-workbench.md`](../proposal-v2-cohort-workbench.md). It builds on R4–R7 and would
supersede R2 and R3. This file stays the scope of 1.2 until the owner decides otherwise.

| Item | Topic | Source |
| --- | --- | --- |
| [R1](#r1-cohort-script-table-naming-ticket-1) | Cohort script table naming replaces the custom JSON mapping | Ticket 1 |
| [R2](#r2-cohort-registration-ticket-2) | Cohort registration: repeated submissions, list of built cohorts, guard against id overwrite | Ticket 2 |
| [R3](#r3-dashboard-for-all-cohorts-ticket-3) | Cohort characterization in FeatureExtraction's format, each cohort precomputed against the population, two chosen cohorts compared on request, with standardized differences; dashboard filtered by cohort; dashboard section removed from Setup (revised 2026-11-24) | Ticket 3 |
| [R4](#r4-resolved-table-paths) | `sql_script_function.py`: table paths resolved by DSS | Review |
| [R5](#r5-cohort-build-as-one-static-recipe) | Cohort build as one static recipe instead of the `create_cohort` scenario chain | Review |
| [R6](#r6-databricks-temporary-tables) | Databricks temporary tables left behind | Review |
| [R7](#r7-project-variables) | Project variables: one scope per purpose | Review |
| [R8](#r8-code-environment) | Code environment: instance default | Review |
| [R9](#r9-patient-level-covariates) | Patient-level covariates: `extract_patient_covariates`, on request, from the same FeatureExtraction analyses as characterization; one dataset per domain and an own reference, shareable to Part 3 (added 2026-11-26; widened to 35 analyses, analyses chosen per batch, 2026-11-30) | Owner |

The review read the live Setup manifest, all 16 scenarios, the library references, the project variables,
the flow (64 recipes, 66 datasets, 30 insights) and this repo's `solution/` code on 2026-11-20. Nothing in
DSS was changed for it.

## Current Project Setup

| Section (v1.1 #) | Tiles | What the user does today |
| --- | --- | --- |
| Connection Reconfiguration (S1) | connections, SQL pipeline toggle, "Reconfigure" | One-time |
| Connect OMOP CDM Standard Tables (S2) | prep project, table multiselects, 30 table selects, "Import" | One-time |
| OMOP CDM Custom Table Name Mapping, optional (S3) | upload a JSON file, type its filename, "Verify" | One-time, by hand |
| Upload Cohort SQL Scripts & Cohort Metadata (S5) | upload scripts, upload a 4-column CSV, "Create cohort definition and scripts", link to mapped scripts | Per submission |
| Write Cohort to Datasets (S6) | "Write Cohort", links to explore `cohort`, `cohort_definition`, `cohort_building_log` | Per submission |
| Create Cohort Dashboard (S8) | pick one cohort, "Rebuild Cohort Dashboard", dashboard link | Per cohort viewed |

## R1. Cohort script table naming (ticket 1)

**Today.** The rewriting step needs to know how uploaded scripts name OMOP tables. The user uploads a JSON
file mapping 37 table keys to placeholders (the shipped `omop_cdm_atlas.json`), types its filename into
`cdm_standard_tables_map`, and runs "Verify OMOP Table Variables Mapping", which only checks that every key
is present. Without a file, scripts must use bare table names. In practice there are two styles: Atlas
placeholders (`@cdm_database_schema.<table>`, `@vocabulary_database_schema.<table>`,
`@target_database_schema.@target_cohort_table`) and bare OMOP names.

**Proposal.** A one-time choice in Connect OMOP CDM Standard Tables, next to the table mapping:

- `cohort_script_table_naming` (SELECT): **OHDSI Atlas placeholders** (default), **Plain OMOP table
  names**, or **Custom prefix**; with `cohort_script_table_prefix` (STRING) for the third, applied to every
  CDM table (for example `cdm.`).
- `solution/setup/table_naming.py` (new, pure, unit-tested) builds the key map from the choice. The Atlas
  style reproduces `omop_cdm_atlas.json` exactly; a test compares them.
- Script ingestion (R2) scans each script for `@<schema>.<table>` references the map does not cover and
  names them in the error, so a wrong choice fails with a readable message before any SQL runs.
- Remove OMOP CDM Custom Table Name Mapping, the "OMOP CDM table variable mapping" folder (`4ktqvA1F`), `cdm_standard_tables_map` and the
  "Check OMOP Table Variables Mapping" scenario (and its call from "Create Cohort Scripts").

**As built (2026-11-24).** Four choices instead of three: Atlas placeholders, plain names, one prefix,
and a custom mapping table stored as `cohort_script_table_map`, since Atlas scripts use several
prefixes. The choice is a custom tile in its own section, "Cohort Script Table Naming", after Cohort
Ingestion ([OD-30](decisions.md#od-30-setup-revision-of-2026-11-24)).

**Not proposed.** Per-table overrides. No script in `cohort_scripts/` needs one. If a customer does, a
MAP parameter can be added to the same tile later.

## R2. Cohort registration (ticket 2)

**Today.** Scripts go into "Original Scripts" (`PqOBn6B3`); a CSV with `cohort_definition_id`,
`cohort_definition_name`, `cohort_definition_description` and `cohort_sql_script_filename` goes into the
uploaded dataset `cohort_metadata`. "Create Cohort Scripts" copies it, checks columns, nulls and filenames,
writes mapped scripts and rewrites the runtime SQL recipe `compute_cohort_definition`. Its SQL does
`DELETE FROM cohort_definition WHERE id IN (...)` then inserts, and recreates `uploaded_cohort_definition`
with the current batch only. "Write Cohort" then builds that batch.

What this means for repeated submissions:

- They mostly work: `cohort_definition`, `cohort` and `cohort_building_log` accumulate across batches.
- **A reused id silently replaces a cohort.** Its definition row is deleted and reinserted, and each Atlas
  script starts with `DELETE FROM @target_database_schema.@target_cohort_table WHERE cohort_definition_id
  = @target_cohort_id`, so the old cohort's rows go too. Re-uploading a file with an existing name
  overwrites it in "Original Scripts" with no warning either.
- **Names and descriptions are pasted into SQL inside single quotes without escaping**
  (`map_cohort_script_paths.py`, `write_cohorts.py`). A cohort named "Crohn's disease" breaks the
  definition and log SQL.
- Nothing in Setup shows which cohorts already exist; the Write Cohort to Datasets links open the raw datasets.

**Proposal.** Replace the CSV upload with two custom tiles (the HTML/JS + Python `do()` pattern the
prep-project select box already uses; the Python is inlined by `tools/app_manifest.py`, since tiles
cannot import the project library on DSS 15.2).

1. **Upload cohort SQL scripts** (unchanged).
2. **Register cohorts** (new). `do()` lists the scripts in "Original Scripts" and matches them against
   `cohort_definition` and the last submission. One row per script:

   | Column | Behaviour |
   | --- | --- |
   | File | Read-only. Marked *new*, *registered as cohort N* or *changed since registration* |
   | Cohort id | Suggested: the next free id. Editable |
   | Name | Prefilled from a `-- name:` comment in the script, else from the filename. Required |
   | Description | Prefilled from `-- description:` if present. Optional |
   | Submit | Ticked for new files, unticked for registered ones |
   | Replace | Only offered when the id already exists. Unticked by default |

   Inline checks: unique ids in the batch, whole numbers of 0 or more ([OD-29](decisions.md#od-29-cohort-id-0-accepted)), a name on every submitted row, and a
   conflicting id needs **Replace**. Saving writes the batch to the project variable `cohort_submission`
   (JSON). Then the existing button runs ingestion.
3. **Built cohorts** (new, read-only). `do()` reads `cohort_definition` and the latest
   `cohort_building_log` row per id: id, name, description, script, subject count, status, last built. This
   answers "can we display the built cohorts' metadata": yes, the same way the cohort select box reads
   `cohort_definition` today.

Ingestion repeats every check against the data, because the tile is a convenience and the scenario is the
authority. An id that exists in `cohort_definition` without **Replace** fails the run and names the
conflicting cohorts. A Python recipe materialises `cohort_submission` into a dataset, replacing the
uploaded `cohort_metadata` and its copy. Every literal written into SQL goes through one dialect-aware
helper (`''` on Snowflake and Redshift, `\'` on Databricks), with unit tests on names containing quotes.

**Metadata CSV.** Dropped: [OD-28](decisions.md#od-28-metadata-csv-dropped).

**Dialect check (2026-11-24).** `solution/setup/sql_dialect.py` tells which SQL dialect an Atlas
script was exported for, from markers Atlas always writes.

- **Markers.** They were sampled from five atlas-demo cohorts (1791177, 1662241, 1770910, 99278,
  2978) rendered by WebAPI 2.14 for each dialect:
  - Snowflake: `CREATE TEMP TABLE` with `DATEADD(day, ...)`;
  - Databricks: `USING DELTA` or `date_add(...)`;
  - Redshift: `#` tables with `DISTKEY`, `DISTSTYLE` or `ANALYZE`;
  - not supported: the untranslated template (`SELECT ... INTO #t`), and PostgreSQL (`INTERVAL`
    without `DATEADD`).
- **Accuracy.** It classifies all 111 shipped scripts and all 20 sampled renderings correctly.
- **Where it applies.**
  - The tile marks such a script in its status column and leaves it unticked.
  - The batch check and the ingestion refuse it, naming the dialect it was exported for.
  - Hand-written SQL without markers is not judged.
- **Shared structure.** The three dialects share one statement skeleton and the same Atlas
  placeholders. The sampled scripts render with no placeholder left in our build code.

## R3. Dashboard for all cohorts (ticket 3)

**Today.** One recipe, `compute_cohort_definition_filtered`, keeps the cohort chosen in
`${cohort_definition_id}`. 30 datasets depend on it; the dashboard "Cohort Discovery Insights" (2 pages)
shows 25 charts and 5 statistics cards from 11 of them. Switching cohorts means picking one in Create Cohort Dashboard and
force-rebuilding about 20 datasets.

**First proposal and step 4 findings** (superseded on 2026-11-24 by [R3 as decided](#r3-as-decided-owner-2026-11-24)): moved to [records](records.md#w4-inputs-r3-first-proposal-and-findings).

### R3 as decided (owner, 2026-11-24)

**Discussion summary (2026-11-24).**

- **Dialect check.** Registration did not check that a script's SQL fits the connection. It now does
  (step 3, `solution/setup/sql_dialect.py`).
- **Atlas sample.** Five atlas-demo cohorts were rendered for Snowflake, Databricks and Redshift.
  - The three dialects share one statement skeleton and the same placeholders. They differ only in
    scratch tables, date arithmetic and a few clauses.
  - A cohort built here is therefore exactly an Atlas cohort, and Atlas-style characterization
    applies to it.
- **Pairwise comparison (owner's point 1).** Atlas recomputes for each characterization job, but
  the standardized difference itself is arithmetic on two cohorts' stored figures. Stored per
  cohort, any pair is a join, with nothing rebuilt.
- **Our covariates against Atlas's (point 2).** Today's dashboard is a hand-built subset of what
  FeatureExtraction, the covariate library behind Atlas, computes:

  | Today | FeatureExtraction preset |
  | --- | --- |
  | Sex, race | DemographicsGender, DemographicsRace |
  | Age | DemographicsAge, DemographicsAgeGroup |
  | Cohort duration, prior and follow-up observation | DemographicsTimeInCohort, DemographicsPriorObservationTime, DemographicsPostObservationTime |
  | Charlson score (own categories; fewer than 2 occurrences counts 0) | CharlsonIndex (Romano adaptation) |
  | Condition groups | ConditionGroupEra, in windows before index |
  | Drug groups | DrugGroupEra, in windows before index |
  | Visits by type | VisitConceptCount, in windows before index |
  | Before and after cohort start | no preset looks after index |

- **Downstream (point 3).** `DEMO_SF_RWE` reads 9 datasets, today from `DEMO_DB_RWD2` and after D2
  from `DEMO_SF_RWD`:
  - `cohort`, `cohort_definition`, `concept` and `concept_ancestor`;
  - the 5 person-level covariate tables `charlson_score_occurrence`, `condition_group_occurrence`,
    `drug_class_exposure`, `person_location_joined` and `visit_occurrence_labeled`.

  It reads none of the 30 dashboard datasets. Its propensity and Cox models need person-level
  features, which FeatureExtraction's aggregated output does not give.
- **v2.0 (point 4).** The v2.0 proposal already plans FeatureExtraction presets, results stored per
  cohort and a two-cohort comparison. Tables in that format let v2.0 change only what fills them.

**Decisions (owner, 2026-11-24).**

1. [OD-01](decisions.md#od-01-reference-group-the-population) Reference group: the population.
2. [OD-02](decisions.md#od-02-format-and-definitions-featureextractions) Format and definitions: FeatureExtraction's.
3. [OD-03](decisions.md#od-03-standardized-differences-against-the-population) Standardized differences against the population.
4. [OD-04](decisions.md#od-04-covariates-featureextraction-presets-only) Covariates: FeatureExtraction presets only.
5. [OD-05](decisions.md#od-05-the-population) The population.
6. [OD-06](decisions.md#od-06-presets-and-windows) Presets and windows.
7. [OD-07](decisions.md#od-07-prevalence-by-quarter-and-incidence-by-county-stay) Prevalence by quarter and incidence by county stay.
8. [OD-08](decisions.md#od-08-standardized-differences-between-two-cohorts) Standardized differences between two cohorts.
9. [OD-09](decisions.md#od-09-what-is-precomputed-and-what-is-computed-on-request) What is precomputed and what is computed on request.
10. [OD-10](decisions.md#od-10-a-requested-comparison-is-computed-by-the-webapp-backend-and-cached) A requested comparison is computed by the webapp backend and cached.
11. [OD-11](decisions.md#od-11-project-setup-has-no-dashboard-section) Project Setup has no dashboard section.
12. [OD-12](decisions.md#od-12-a-code-webapp-requests-comparisons) A code webapp requests comparisons.
13. [OD-13](decisions.md#od-13-cohort-b-defaults-to-the-population) Cohort B defaults to the population.
14. [OD-14](decisions.md#od-14-characterization-has-its-own-setup-section) Characterization has its own Setup section.
15. [OD-15](decisions.md#od-15-a-characterized-cohort-is-never-recomputed-without-an-explicit-request) A characterized cohort is never recomputed without an explicit request.
16. [OD-16](decisions.md#od-16-minimum-cell-count-of-5) Minimum cell count of 5.

**Design.**

- **Engine.** FeatureExtraction's SQL templates (Apache-2.0) for the chosen presets are rendered
  offline, once per dialect, and checked into the repo like `cohort_scripts/`.
  - The table names stay as one fixed token, `@cdm_database_schema.<table>`, resolved to the project's
    datasets. The R1 naming setting does not apply: it describes only the uploaded cohort scripts
    ([OD-31](decisions.md#od-31-featureextraction-keeps-the-cdm_database_schema-token)).
  - They run with the R5 build machinery: statement splitter, Databricks scratch tables, one
    session with its commit.
  - No SQL renderer runs inside DSS; the renderer port stays in v2.0 (its M3).
  - Rendering needs Java (available locally, OpenJDK 21) and the SqlRender jar.
- **When** (decisions 14 and 15). Everything is computed by "Characterize cohorts", in the
  "Characterize Cohorts" section of Setup. It runs one FeatureExtraction pass (about 200 statements)
  over:
  - the saved batch (`characterization_submission`): the cohorts ticked *In batch*, by default
    every built cohort with no characterization yet, and characterized ones only with *Replace*
    (delete and insert by cohort id);
  - the population, when it has none yet or the data was re-imported since. The population is not a
    user cohort and follows the data. When it changes, every cohort's balance against it is
    recomputed from the stored aggregates (arithmetic only, no FeatureExtraction run), so balances
    always use the current population.

  Standardized differences against the population come with each cohort characterized.
- **Precomputed (reused by every comparison), incrementally:**

  | Result | Computed | Size |
  | --- | --- | --- |
  | Covariates of each cohort (`covariate`, `covariate_continuous`) | once per cohort, by "Characterize cohorts"; again only when ticked | cohorts × covariates |
  | Covariates of the population | by "Characterize cohorts", first time and after each import | covariates |
  | Balance of each cohort against the population (`covariate_balance`, comparator −1) | with the cohort's covariates | cohorts × covariates |
  | `covariate_ref`, `analysis_ref` | added to as new covariates appear | covariates |

  - A cohort is never recomputed unless the user ticks *In batch* and *Replace* (decision 15). The
    population is recomputed only when the data was re-imported.
  - `characterization_log` records each run: run time, cohort id, the build time of the cohort
    characterized, entries counted, status and error. Setup compares it with
    `cohort_building_log` to show what is out of date.
  - Everything grows linearly with the number of cohorts. Measured on SOL (part 5): about
    15,000–19,000 covariates per cohort before the minimum cell count, so about a million rows per
    table at 50 cohorts.
- **On request: a comparison between two chosen cohorts.**
  - The standardized differences of a pair are arithmetic on the two cohorts' stored aggregates:
    one SQL statement that joins the two cohorts' stored rows (17,448 for the pair 1–2 on SOL). It never reads person-level data.
  - One library function builds that statement, `pair_balance_sql(cohort_a, cohort_b)`. The 1.2
    webapp backend runs it, and the v2.0 Cohort Workbench can call the same function.
  - Time: about 0.3–1 s on Snowflake, measured on SOL in part 5 ([record](records.md#w45-flow-and-scenarios-step-4-part-5)). Estimated
    under a second on Redshift and one to three seconds on a running Databricks SQL warehouse. A cold
    warehouse adds its start-up time.
  - The backend runs it directly, with no scenario, and caches the result in `covariate_balance`
    (decision 10 as revised). The request does not come from Setup (decision 11).
  - **One balance table.** `covariate_balance` has one row per cohort, comparator and covariate:
    the two values and the standardized difference. The comparator is −1 for the population
    (precomputed) or a cohort id (computed on request). Every comparison, the default one
    included, is read the same way.
  - **Request: the "Compare cohorts" webapp** (decision 12). It is a standard DSS code webapp: HTML
    and JS, with a Python backend. It is inserted into dashboard page 2.
    - It lists the built cohorts from `cohort_definition` and `cohort_building_log`. The user
      picks cohort A, and cohort B, which defaults to "Population" (decision 13).
    - If the pair is already in `covariate_balance`, as the population always is, the webapp says
      so, and nothing runs.
    - Otherwise the backend checks the viewer's project rights, then computes the pair in the
      background, in one session: it records the request in `comparison_requests` (who asked, and
      when), then deletes and inserts the pair. The tile polls the backend and shows "computing",
      then "done: select the pair in the page filter", or the database error as a sentence.
    - One backend process serves every viewer. A lock lets each pair be computed once at a time, and
      a second request for a pair being computed joins it.
    - The logic lives in the project library (`solution/compare/`). Webapp backends, unlike Setup
      tiles, can import it.
    - The backend stays thin, so the v2.0 Cohort Workbench (FastAPI) can reuse the same services.
  - **Cache.**
    - The backend computes a requested pair only when it is missing from `covariate_balance`, and
      writes it by delete and insert.
    - When a cohort is re-characterized, its rows against the population are recomputed with it,
      and its rows against other cohorts are deleted, to be recomputed on the next request.
      Rebuilding a cohort alone changes nothing here: its stored figures, and the pairs computed
      from them, stay consistent until it is re-characterized.
    - When the population is recomputed, all population rows are recomputed and the pairs are
      kept, since pairs do not involve the population.
- **Dashboard.**
  - One single-select filter on the cohort. Its page shows the cohort against the population
    (precomputed). The county incidence views were dropped and quarterly prevalence deferred
    ([OD-39](decisions.md#od-39-county-views-dropped-quarterly-deferred)).
  - A second page shows the requested comparison of two cohorts.
  - Every chart reads a small table in full, so no chart samples.
  - The 5 statistics cards become charts or dataset tables.
  - "Build Cohort Dashboard" becomes "Refresh Dashboard", for manual use.
- **Removed.**
  - The 29 recipes and 30 datasets downstream of `compute_cohort_definition_filtered`, after a
    backup; as retired, 30 recipes, with `compute_cohort_definition_filtered` itself
    ([record](records.md#w47-retirement-step-4-part-7));
  - Setup's dashboard section;
  - `cohort_definition_id` and its tile wrapper `section8_tile1.py`.
- **Kept, then removed.** The 5 person-level covariate tables stayed as the contract with
  `DEMO_SF_RWE` until W4b.14, which dropped them from the solution ([OD-60](decisions.md#od-60-the-part-3-covariate-zones-leave-the-solution-a-part-3-baseline-project-rebuilt-on-23m-owns-them)). The Part 3 baseline
  project builds them.
- **For the decision register** (meets its admission rule; to add when the owner agrees): the
  FeatureExtraction result format as the contract between 1.2, the demo copy and v2.0, and the 5
  person-level tables as the contract with `DEMO_SF_RWE`.
- **Patient-level covariates** for studies downstream: see [R9](#r9-patient-level-covariates).

### Step 4 part 0: today's figures mapped to the presets (2026-11-25)

Read from SOL's dashboard "Cohort Discovery Insights", its 30 insights and the recipes behind them,
and compared with FeatureExtraction's `PrespecAnalyses.csv`, `DomainConceptGroup.sql`,
`CharlsonIndex.sql`, `DemographicsTime.sql` and `DemographicsAgeGroup.sql` from its `main` branch.
Part 1 pins a release, and part 2 checks these findings again against it. Nothing was changed.
`${days_prior_to_cohort_startdate}` is 365 on SOL.

**Page 1, "Cohort Descriptive Statistics".**

| Today's figure (dataset) | How it is computed today | Becomes | Differs because |
| --- | --- | --- | --- |
| Sex, chart and frequency card (`population_cohort_demographic_prepared`, `population_cohort_sex`) | distinct persons per gender concept, cohort against control (everyone else) | DemographicsGender (1): share per gender concept | the reference is the population (decision 5), not "everyone else"; FeatureExtraction counts cohort entries, today persons |
| Race, chart and frequency card (same datasets, `population_cohort_race`) | as sex, per race concept | DemographicsRace (4) | as sex. Ethnicity is computed today but shown nowhere; no preset is chosen for it |
| Age, chart and summary card (`population_w_cohort_first_occurrence`) | years from birth to the start of the person's observation period, first cohort entry per person | DemographicsAge (2), continuous; DemographicsAgeGroup (3), 5-year groups | FeatureExtraction takes the age at cohort start (year of index minus year of birth). Today's figure is the age at the start of observation, which is not the cohort's age |
| Cohort duration, prior observation, follow-up: one 3-variable summary card (`cohort_observation`) | cohort start to end; cohort start minus observation start; observation end minus cohort start, each floored at 0 | DemographicsTimeInCohort (10), DemographicsPriorObservationTime (8), DemographicsPostObservationTime (9) | same definitions, but FeatureExtraction uses the observation period that contains the index date. Today joins every period of the person, so a person with two periods counts twice |
| Charlson Comorbidity Index, chart and summary card (`popoulation_cohort_charlson_score`) | 17 categories, weights 1–6; a category counts only with at least 2 condition occurrences; all eras, with no time limit | CharlsonIndex (901, Romano adaptation), eras up to index | same 17 concept sets (identical ancestor lists) and weights. FeatureExtraction counts a category from one era and ignores eras after index; today's "at least 2" rule and post-index eras go |
| Dataset Population, card (`population_w_cohort_prepared`) | distinct persons with an observation period | population size: the count of the population pseudo-cohort (−1) | the population needs 365 days of observation (decision 5), so it is smaller |
| Population Prevalence, card | cohort persons over all persons | cohort-level view: cohort persons over the population | the denominator is the population (decision 5) |
| Cohort ID, Created Date, Name, Total Occurrence, Distinct Patient Count: 5 statistics cards | from `cohort_definition_filtered` and `cohort_observation`, on a head sample | a per-cohort summary table (id, name, created, entries, persons), shown as a dataset table | not covariates. Cards are not filtered by the dashboard filter (spike, 2026-11-20), so they become a table |
| Cohort Prevalence by Quarter and Ave Quarterly Occurrence (`cohort_prevalence`) | per quarter, distinct cohort persons spanning it over persons observed in it | kept (decision 7), keyed by cohort; deferred, no tile in 1.2 ([OD-39](decisions.md#od-39-county-views-dropped-quarterly-deferred)) | the same figures per cohort |
| Incidence by County, chart and table (`cohort_location_prepared`) | per county, cohort persons over observed person-years, × 1,000 | kept (decision 7), keyed by cohort; person-years per county computed once; dropped 2026-11-26 ([OD-39](decisions.md#od-39-county-views-dropped-quarterly-deferred)) | the same figures per cohort. It counts cohort members, not new cases, so it is closer to a rate of membership than an incidence; the name stays |
| One tile whose insight `t0koor2` no longer exists | — | dropped | broken today |

**Page 2, "Cohort Covariates".**

| Today's figure (dataset) | How it is computed today | Becomes | Differs because |
| --- | --- | --- | --- |
| Condition Group Prevalence, chart and table (`cohort_condition_group_prevalence_prepared`) | from `condition_occurrence`, grouped under SNOMED clinical finding (441840); the condition starts before cohort start and ends at most 365 days before it; share of cohort entries | ConditionGroupEraLongTerm (210) and ConditionGroupEraAnyTimePrior (209) | FeatureExtraction reads `condition_era`, includes the index day, and has an any-time-prior window too. Its groups take levels of separation `> 2` (today `>= 2`) and 3 fewer name exclusions (`%at anatomical site`, `%of specific body system%`, `%of specific body organ%`), so its group list differs slightly |
| Drug Group Prevalence, chart and table (`cohort_drug_group_prevalence_prepared`) | from `drug_exposure`, grouped under ATC classes (code length 1, 3, 4, 5) and ingredients; the same 365-day window | DrugGroupEraLongTerm (410) and DrugGroupEraAnyTimePrior (409) | the same group rule (FeatureExtraction's `drug_era` variant). FeatureExtraction reads `drug_era`, whose eras merge exposures, and includes the index day |
| Visit Occurrence in Relation to Cohort, pivot table (`cohort_visit_joined`) | visits per visit type, before cohort start, during the cohort and after it ends | VisitConceptCountLongTerm (923): visits per visit concept in the 365 days up to index, as a continuous covariate | only the before-index part has a preset; "during" and "after" go (decision 4). See the open point below |
| Cohort ID, Created Date, Name, Total Occurrence, Distinct Patient Count: 5 cards | as on page 1 | the per-cohort summary table | as on page 1 |

**New, with no figure today.** Each covariate gets its standardized difference against the
population (decision 3) and, on request, against another cohort (decision 8).

**Decided (owner, 2026-11-25).** Visits in the long-term window only, recorded on [OD-06](decisions.md#od-06-presets-and-windows);
Charlson by the preset's rules, recorded on [OD-04](decisions.md#od-04-covariates-featureextraction-presets-only).

## R4. Resolved table paths

**Today.** `get_sql_path()` and `set_table_variables()` in `solution/recipes/sql_script_function.py`
rebuild each table's SQL name from dataset parameters by hand:

| Connection | Defect |
| --- | --- |
| Snowflake | Ignores the dataset's database (`catalog`); only `${TENANT}`, `${NODE}`, `${projectKey}` expanded |
| Databricks | Ignores `catalog`; `${catalog}` read from a project variable that does not exist |
| Redshift | Ignores the schema and does not quote, so mixed-case or hyphenated names fail |
| Any other | Returns the raw table name, so failures surface later as SQL errors |

E4 passed because all three test connections use their default database, catalog and schema.

**Proposal.** Ask DSS for the name it uses itself:
`dataiku.Dataset(name).get_location_info()["info"]["quotedResolvedTableName"]`. This resolves catalog,
schema, variables and quoting per dialect. `set_table_variables()` goes. An unsupported connection type
raises with the supported list. Unit tests stub the location info. The spike confirmed that, on all three
connections, the returned names equal what DSS's own recipes generate (see Spike results).

## R5. Cohort build as one static recipe

**Today.** For each cohort in the batch, `write_cohorts()`:

1. rewrites the inputs and script of a single runtime SQL recipe, `create_cohort`, created on first use;
2. rewrites the steps of the "Drop SQL Temporary Tables" scenario and runs it, polling every 5 s;
3. runs "Build Cohort Dataset" and polls it;
4. counts the cohort with a separate query and appends a log row.

At the end it rewrites the runtime SQL recipe `compute_cohort_building_log` and builds it.
`compute_cohort_definition` is created the same way. The flow therefore changes at run time, scenarios
start other scenarios, and every cohort rewrites the same shared objects.

**Proposal.** Two static Python recipes. The solution stays single-user per project; this design makes
that explicit instead of fragile.

- `register_cohorts`: input `cohort_submission`. Outputs `cohort_definition` and
  `uploaded_cohort_definition`, written in-database through `SQLExecutor2` with escaped literals (R2).
  As built (step 3), it also maps the scripts: its input is the "Original Scripts" folder and its
  outputs are the mapped scripts folder (`lMM00YKr`), `cohort_definition` and
  `uploaded_cohort_definition` ([record](records.md#w1w3-foundation-cohort-build-and-setup-steps-13)).
- `build_cohorts`:
  - inputs: the mapped scripts folder, the batch, and every imported OMOP table (declared for lineage);
  - outputs: `cohort` (written in-database by the scripts) and `cohort_building_log` (appended).
  - For each cohort it splits the mapped script into statements (outside quotes and comments; tested on
    all scripts in `cohort_scripts/`) and runs them in one session with `SQLExecutor2.query_to_df(count
    query, pre_queries=statements, post_queries=commit)`, where `commit` is `["COMMIT"]` on Snowflake and
    Redshift and empty on Databricks. Session temporary tables (Snowflake `TEMP`, Redshift `#`) live until
    the count is read.
  - It records status, count and error per cohort, continues past failures, writes the log, then fails
    the recipe if any cohort failed.
- "Write Cohort" becomes: build `build_cohorts`'s outputs, then refresh the dashboard (R3).
- Remove `create_cohort`, `compute_cohort_definition`, `compute_cohort_building_log`, "Drop SQL Temporary
  Tables", "Build Cohort Dataset", "Build Cohort Metadata Dataset" and "Build Cohort Log Dataset", and the
  "Move recipe to zone" steps.

**What this gives.**

- The flow is fixed at design time, so bundles and copies match what runs.
- No nested scenarios or polling loops.
- DSS refuses a second job that writes the same dataset while one is running, which is the right
  behaviour for a single-user project: a concurrent run is rejected instead of corrupting shared objects.

**Cost.** Per-cohort lineage is no longer a recipe; `cohort_building_log` carries it (cohort, script,
input tables, status, count). The spike confirmed that `pre_queries` share the session on all three
dialects, and that an E4 script run this way gives the E4 count (see Spike results).

## R6. Databricks temporary tables

**Today.** Atlas renders Databricks temporary tables as real Delta tables
(`CREATE TABLE @temp_database_schema.<random8><name> USING DELTA`). `@temp_database_schema.x` becomes a
bare `x` in the connection's default schema. Each script drops its tables at the end, and a pre-run step
drops those of the same script. A run that fails midway leaves them until that cohort runs again. Snowflake
(`CREATE TEMP TABLE`) and Redshift (`#table`) use session tables and are not affected.

**Proposal**, inside `build_cohorts` (R5):

- Map `@temp_database_schema.<name>` to `<scratch schema>.rwdtmp_<project key>__c<cohort id>_<name>`. The
  scratch schema is the main connection's default schema unless the optional variable `temp_schema` names
  another. Names are then attributable and unique per project and cohort.
- Drop that cohort's tables before the run, and again in a `finally` block after it.
- At the start of every build, drop any `rwdtmp_<project key>__c*` table left in the scratch schema by an
  earlier crash (`SHOW TABLES IN <schema> LIKE 'rwdtmp_<project key>__c*'`). The characterization
  (`__ch_`) and the extract (`__pc_`) use their own prefixes and sweeps, and none touches another's.
- Note for later: Databricks SQL has a temporary-table feature in preview. When it is generally available,
  rendering Databricks scripts with session temp tables would remove the problem at source.

## R7. Project variables

**Today.**

- Project Setup writes the `local` scope, and the repo code reads `local`.
- "Update project variables" copies `local` into `standard`. Four scenarios call it, and two scenarios then
  read `standard` (`enable_pipeline`, the two import lists).
- `${...}` references in recipes already resolve with `local` overriding `standard`, so the copy is not
  needed for them.
- `standard` also carries keys nothing reads:
  - `advanced_file_format` and `condition_count_for_charlson_score`;
  - `connection_type` (set to "PostgreSQL");
  - `cohort_build_error`, which is written but never read;
  - 22 OMOP table keys that Setup never maps, `cost` among them with the value `"cost table:"`.

**Proposal.**

| Scope | Holds | Keys after the revision |
| --- | --- | --- |
| `standard` | Shipped defaults and tunables, documented in the wiki | `days_prior_to_cohort_startdate` (365), `enable_pipeline` (false), `cohort_script_table_naming` (atlas), `temp_schema` (empty) |
| `local` | Whatever Project Setup writes | connections, prep project, import lists, table mapping, `cohort_script_table_prefix`, `cohort_submission` |

- Values stay in the project's variables: [OD-27](decisions.md#od-27-values-stay-in-project-variables).
- One reader, `solution/utils/variables.py:get_setting(name)` (moved from `setup/choices.py:scoped_variable`):
  `local`, then `standard`. Use it in all repo code and scenario steps.
- Delete "Update project variables" and its four call sites.
- Delete the unused keys. `cohort_definition_id` and `cdm_standard_tables_map` go with R3 and R1.
- `tests/test_variables.py` fails when code or the Setup manifest uses a key that is not in the table above.

**Decided 2026-11-23 (owner).** `condition_count_for_charlson_score` is dropped: [OD-26](decisions.md#od-26-condition_count_for_charlson_score-dropped).

## R8. Code environment

The project inherits the instance default Python environment, and the one Python recipe also inherits.
Every third-party module the solution loads is `dataiku`, `dataikuapi`, `pandas` or `numpy`. That covers:

- the repo code;
- the 16 scenarios;
- the Python recipe;
- the 18 `dku_utils` modules reached from those imports in `bs-commons` `v2-3-1`.

`bs-commons` also imports `PIL`, `cv2`, `skimage` and Google client libraries, but only in modules the
solution never loads. **Keep the instance default.** The DSS built-in environment provides pandas and
numpy. State that requirement in the wiki's technical requirements article. `tests/test_imports.py` gains a
check that `solution/` imports nothing outside the standard library and those four packages.

## R9. Patient-level covariates

**Today.** `characterize_cohorts` renders FeatureExtraction in aggregated mode
(`solution/characterization/sql/MANIFEST.json`, `"aggregated": true`): it writes one row per cohort
and covariate. The per-person rows exist only in its scratch tables (`rwdfeatxcov_N`), which
`cleanup.sql` drops. `DEMO_SF_RWE` reads person-level features from the 5 hand-built tables
(`charlson_score_occurrence`, `condition_group_occurrence`, `drug_class_exposure`,
`person_location_joined`, `visit_occurrence_labeled`), whose definitions differ from the presets.

**What a study downstream needs** (LEGEND-HTN, Suchard et al., *Lancet* 2019;394:1816–26, author
manuscript NIHMS1546136, Methods):
- Every eligible new user in each database; nothing is sampled, and no sample size is set
  beforehand. Power is reported afterwards as a minimum detectable relative risk.
- A regularized propensity model per comparison over 7,515 to 70,784 baseline characteristics,
  stratification or variable-ratio matching, Cox models, then calibration with 76 negative-control
  outcomes.
- Estimates are trusted on diagnostics: empirical equipoise (most patients with preference scores
  between 0.3 and 0.7) and every characteristic's absolute standardized difference below 0.1 after
  adjustment. The unadjusted difference (its Table 2 "before") is what `covariate_balance` holds.
- So effect estimation is Part 3's work. Part 2 supplies complete cohorts, their patient-level
  covariates, feasibility counts and unadjusted balance.

**Decided (owner, 2026-11-26).**

1. [OD-17](decisions.md#od-17-a-separate-function-extract_patient_covariates) A separate function, `extract_patient_covariates`.
2. [OD-18](decisions.md#od-18-option-a-for-12-it-runs-in-sol) Option A for 1.2: it runs in SOL.
3. [OD-19](decisions.md#od-19-one-row-per-cohort-entry) One row per cohort entry.
4. [OD-20](decisions.md#od-20-no-minimum-cell-count-for-the-extract) No minimum cell count for the extract.
5. [OD-21](decisions.md#od-21-geolocation-is-not-a-preset) Geolocation is not a preset.
6. [OD-22](decisions.md#od-22-presets-todays-11-fixed) Presets: today's 11, fixed. *Superseded by OD-46, OD-47.*
7. [OD-23](decisions.md#od-23-one-output-dataset-per-preset) One output dataset per preset. *Superseded by OD-48.*
8. [OD-24](decisions.md#od-24-its-own-reference-dataset) Its own reference dataset.
9. [OD-25](decisions.md#od-25-setup-its-own-part) Setup: its own part.

**Revised (owner, 2026-11-30).**

10. [OD-46](decisions.md#od-46-characterization-runs-featureextractions-defaults-plus-6) 35 analyses: FeatureExtraction's 29 defaults plus 2, 8, 9, 10, 923 and 925; characterization runs all of them.
11. [OD-47](decisions.md#od-47-the-extract-runs-the-analyses-chosen-for-its-batch) The extract runs the analyses chosen for its batch.
12. [OD-48](decisions.md#od-48-one-output-dataset-per-domain-each-built-by-its-own-recipe) One output dataset per domain, each built by its own recipe.

**W4b.8 (owner, 2026-12-01).** [OD-52](decisions.md#od-52-part-3-keeps-its-vocabulary-reads-and-pivots-per-domain) Part 3 keeps its vocabulary reads and pivots per domain;
[OD-53](decisions.md#od-53-710-and-712-kept-their-1k-rows-documented) 710 and 712 kept and documented;
[OD-54](decisions.md#od-54-a-tenth-recipe-writes-patient_cov_ref-and-patient_cov_log) a tenth recipe writes the ref and the log;
[OD-55](decisions.md#od-55-the-dashboards-covariate-tables-show-all-35-analyses) the dashboard's covariate tables show all 35.

**W4b.9 (owner, 2026-12-01).** [OD-56](decisions.md#od-56-each-domain-recipe-writes-its-own-covariate-reference) each domain recipe writes its own covariate reference;
[OD-57](decisions.md#od-57-a-cohort-characterized-with-other-analyses-is-ticked-with-replace) a cohort characterized with other analyses is ticked with *Replace*.

**W4b.10 (owner, 2026-12-02).** [OD-58](decisions.md#od-58-each-domain-recipe-logs-its-own-runs-stack-recipes-make-the-reference-and-the-log) each domain recipe logs its own runs; Stack recipes make the reference and the log (replaces OD-54).

The design below is R9 as first built in W4b.1–W4b.6 (11 presets, one dataset each). R9 as built for
1.2 is [R9 revised](#r9-revised-35-analyses-chosen-per-batch-one-dataset-per-domain-2026-11-30),
built in W4b.9–W4b.11; work and gates in [W4b.7–W4b.12](workplan.md#w4b-patient-level-covariates-step-4b).

**Design.**

- **Rendering.** `tools/render_feature_extraction.py` renders the same 11 presets a second time in
  FeatureExtraction's non-aggregated mode, for each dialect, into
  `solution/characterization/sql/<dialect>/person/`. `MANIFEST.json` records both modes, and
  `--check` covers both.
  - Analysis ids come from FeatureExtraction's `PrespecAnalyses.csv`, and covariate ids are concept
    id × 1000 + analysis id, so they equal the characterization's ids. Checked on the rendered SQL
    before the engine changes.
  - The non-aggregated mode needs a `row_id` on the scratch cohort table; the engine adds it with
    `ROW_NUMBER()`.
- **Engine.** `solution/pipelines/extract_patient_covariates.py`, the body of one static recipe, like
  `characterize_cohorts`. It builds the scratch cohort table for the batch, runs the
  non-aggregated construction, then writes each preset's rows from that preset's scratch table, all
  in-database.
  - Complete cohorts only: no sampling, matching or trimming. Those belong to the analysis.
  - Rows are replaced per extracted cohort (delete, then insert) in every output.
- **Outputs**, zone "Patient Covariates", managed on the main connection, all with the prefix
  `patient_cov_` so the set reads as one:
  - **One dataset per preset**, named after FeatureExtraction's analysis name in snake case:

    | Dataset | Preset (analysis id) | Kind |
    | --- | --- | --- |
    | `patient_cov_demographics_gender` | DemographicsGender (1) | binary |
    | `patient_cov_demographics_age` | DemographicsAge (2) | continuous |
    | `patient_cov_demographics_age_group` | DemographicsAgeGroup (3) | binary |
    | `patient_cov_demographics_race` | DemographicsRace (4) | binary |
    | `patient_cov_demographics_prior_observation_time` | DemographicsPriorObservationTime (8) | continuous |
    | `patient_cov_demographics_post_observation_time` | DemographicsPostObservationTime (9) | continuous |
    | `patient_cov_demographics_time_in_cohort` | DemographicsTimeInCohort (10) | continuous |
    | `patient_cov_condition_group_era_long_term` | ConditionGroupEraLongTerm (210) | binary |
    | `patient_cov_drug_group_era_long_term` | DrugGroupEraLongTerm (410) | binary |
    | `patient_cov_charlson_index` | CharlsonIndex (901) | continuous |
    | `patient_cov_visit_concept_count_long_term` | VisitConceptCountLongTerm (923) | continuous |

    Each has `cohort_definition_id`, `subject_id`, `cohort_start_date`, `covariate_id` and
    `covariate_value`. Binary covariates are present only where true (value 1); continuous ones carry
    their value. Each dataset's description names its preset, window and kind.
  - **`patient_cov_ref`**, the extract's own reference: one row per covariate found in an extracted
    cohort, with `covariate_id`, `covariate_name`, `concept_id`, `analysis_id`, `analysis_name`,
    `domain_id`, `start_day`, `end_day`, `is_binary` and `dataset` (the per-preset dataset that holds
    it). It joins FeatureExtraction's covariate and analysis references into one table, so analysts
    search one place and go to the dataset it names. New ids are inserted; existing ones are kept.
  - **`patient_cov_log`**: one row per cohort and run, with row counts per preset, status and timing.
  - Sharing to Part 3 covers the 11 datasets and `patient_cov_ref`; the log stays in SOL.
  - Size grows with entries × covariates (about 50 to 500 rows per entry with today's presets), most
    of it in the condition and drug group datasets. Partition those by cohort id if 2.3M needs it.
- **Setup: "Patient Covariates".**
  - A part heading **Patient Covariates** with a short text, after "Cohort Characterization"
    (`HEADINGS` in `tools/app_manifest.py`).
  - A section "Extract Patient Covariates":
    - a short text: what is extracted, for which use, that results are kept until redone;
    - an "Extraction batch" custom tile on the "Characterization batch" pattern: built cohorts with
      their extraction status, *In batch* and *Replace*. Nothing is ticked by default, since an
      extract is requested for a study. "Save batch" checks it and saves `extraction_submission`
      (added to the variable contract), or lists every problem;
    - an "Extract patient covariates" button that runs the new scenario `Extract_Patient_Covariates`
      on the saved batch, and a link to `patient_cov_log`.
  - Shared parts of the two batch tiles move to the one template the characterization part
    anticipated (step 4 part 5).
- **Part 3 in 1.2.** `DEMO_SF_RWE` keeps reading the 5 hand-built tables, which leave the solution:
  a Part 3 baseline project builds them ([OD-60](decisions.md#od-60-the-part-3-covariate-zones-leave-the-solution-a-part-3-baseline-project-rebuilt-on-23m-owns-them), replacing OD-44). Moving it to the `patient_cov_` datasets is Part 3 work after 1.2, with its models checked on
  the new features. In 1.2 the boundary is project sharing only: whoever can read the shared
  datasets reads every extracted cohort.

**Verification.**

- The renderer reproduces every file byte for byte, in both modes; analysis and covariate ids in the
  non-aggregated render equal the aggregated render's.
- An extract of one E4 cohort is identical on SF, DB and RS.
- Every covariate in a per-preset dataset belongs to that preset's analysis id, and every one appears
  in `patient_cov_ref` with that dataset's name.
- Aggregate parity: per binary covariate, the count of rows with value 1 equals `covariate.sum_value`
  for that cohort (before the minimum cell count); per continuous covariate, the mean of
  `covariate_value` taken over all the cohort's entries equals `covariate_continuous`'s mean.
  FeatureExtraction writes no row where a Charlson or visit count is 0, so a missing row counts as 0.
- An extracted cohort is redone only with *Replace*; a run with nothing ticked extracts nothing.
- Characterization's outputs and `covariate_ref` are unchanged by an extraction.

### R9 revised: 35 analyses, chosen per batch, one dataset per domain (2026-11-30)

As built (2026-12-02), on OD-46–OD-58: W4b.7 measured the design, W4b.8–W4b.10 settled what was
open, W4b.9 built it in the repo, W4b.10 on SOL (Snowflake) and W4b.11 on TMP (Redshift and
Databricks), with the same results on all three.

- **Analyses.** The 35 of OD-46, listed by domain in [Covariate presets](#covariate-presets).
  `tools/render_feature_extraction.py` renders them:
  - aggregated mode, for characterization: one construction for all 35, as today;
  - person mode, for the extract: **one construction per analysis** (OD-51, revised from one per
    domain), so each domain's recipe runs only its chosen analyses. Whether a domain file can be cut further to the analyses chosen (one file per
    analysis, joined by the engine) is measured in W4b.7; the domain file is the fallback, with the
    unchosen analyses' rows simply not written. *W4b.7:* it can. A domain file is 4 setup statements
    plus independent per-analysis blocks (210/212 and 410/412/413 share no statement), and
    per-analysis files give the same rows; chosen by OD-51
    ([record](records.md#w4b7-render-and-measure-the-35-analyses)). Rendered as
    `sql/<connection>/person/<analysis_id>/`; staged in `sql_next/` in W4b.7, moved into `sql/` by
    W4b.9.
  - Covariate ids of the 11 current analyses stay the same, so `covariate_ref` and existing extracts
    keep their meaning.
- **Mandatory tables.** `procedure_occurrence`, `device_exposure`, `measurement` and `observation`
  join `MANDATORY_TABLES` (`solution/variables.py`) and the recipes' inputs. Every prep project
  passes the v1.1 check on all four (`.index/schema_compliance.tsv`, 2026-11-30). *W4b.7:* 902 (DCSI)
  also reads `concept_relationship`, which no prep project imports yet: it becomes a mandatory
  vocabulary table (OD-50), imported by every prep project.
- **Characterization.** Unchanged in shape (`covariate`, `covariate_continuous`, `covariate_ref`,
  `analysis_ref`, `covariate_balance`, `covariate_censored`). Every cohort and the population need
  characterizing again; the "Characterization batch" tile offers them with a new status, *Analyses
  changed since characterized*, ticked with *Replace* (OD-57): `characterization_log.analysis_set`
  records the set each run used, and a log created earlier gains the column on the next run. The dashboard's charts and filters are checked against the new
  domains; the dashboard's covariate tables show all 35 analyses (OD-55).
- **Outputs: one dataset per domain** (OD-48), each in its zone "Patient Covariates: <domain>", managed on the main
  connection, each written by its own recipe:

  | Dataset | Analyses |
  | --- | --- |
  | `patient_cov_demographics` | 1–10 |
  | `patient_cov_condition` | 210, 212 |
  | `patient_cov_drug` | 410, 412, 413 |
  | `patient_cov_procedure` | 502, 504 |
  | `patient_cov_device` | 602, 604 |
  | `patient_cov_measurement` | 702, 704, 710, 712, 714, 716 |
  | `patient_cov_observation` | 802, 804, 806, 808 |
  | `patient_cov_risk_score` | 901–904 |
  | `patient_cov_visit` | 923, 925 |

  Columns: `cohort_definition_id`, `subject_id`, `cohort_start_date`, `analysis_id`, `covariate_id`,
  `covariate_value`. A domain can mix binary and continuous analyses (demographics does);
  `patient_cov_ref.is_binary` says which. `patient_cov_ref` keeps its columns, its
  `dataset` now names the domain dataset.
- **Recipes and parallel builds** (as built in W4b.10, OD-58). Nine recipes
  `extract_patient_covariates_<domain>` share one library function with the domain as parameter,
  each in its own flow zone "Patient Covariates: <domain>". Each reads its own log and takes from the
  saved batch the domain's analyses still pending, builds its own scratch cohort table (`row_id`),
  runs the person file of each, copying its rows and names to two staging tables, then deletes and
  inserts per cohort and analysis, adds the new names to `patient_cov_ref_<domain>` (each naming its
  domain dataset) and appends one row per cohort to `patient_cov_log_<domain>` (`domain`,
  `analysis_ids`, `entry_count`, `row_count`, `status`, `error`, `seconds`), as
  `characterize_cohorts` logs. The scenario builds the nine datasets in one step, so DSS runs them in
  parallel; a second step, run always, builds `patient_cov_ref` and `patient_cov_log` with two Stack
  recipes. Nothing clears the batch: an analysis is pending until its domain logs SUCCESS for it
  after the entry was saved, so a run after a failure redoes only the failed domains.
  - Databricks scratch tables carry the domain in their prefix (`rwdtmp_<key>__pc_<domain>_`), and
    each recipe sweeps only its own.
- **Selection** (OD-47, OD-49). A Setup section **Choose Patient Covariates**, before "Extract Patient
  Covariates", holds nine native tiles, one per domain in the order of the table above, built like
  "Select OMOP CDM standard tables to import": a `PROJECT_VARIABLES_EDIT` tile with one `MULTISELECT`
  of the domain's analyses (labels such as "Drug groups, 30 days before index (412)"), saved on change
  to the local variable `extraction_analyses_<domain>`. No custom HTML or JS, so no inlined library
  code. Defaults (OD-49): 1, 2, 9; 210; 410; 901; 923, 925; procedure, device, measurement and
  observation start empty. The section text says that 710, 712, 714, 716, 806 and 808 return nothing
  on SYNPUF (710 and 712 on 100K; on 1K they give a spurious "within normal range" row per
  measurement, kept and documented by OD-53), and that characterization always runs all 35.
  - "Save batch" copies the nine selections into `extraction_submission`, so a tile changed between
    saving and running does not change the run; the recipes read that copy, and `patient_cov_log`
    records it per cohort.
  - The "Extraction batch" tile reads the selections when it saves: an analysis already extracted for
    a ticked cohort is redone only with *Replace*; adding an analysis to an extracted cohort needs no
    *Replace*. A domain with nothing selected writes nothing.
  - The nine keys join `LOCAL_KEYS` in `solution/variables.py`, so `tools/app_manifest.py --check`
    and the tests cover them.
- **Retiring the 11 datasets.** The `patient_cov_*` datasets of W4b.4 and W4b.5 were deleted with
  their data, with the owner's approval: on SOL in W4b.10, on TMP in W4b.11.
- **Part 3 mapping (Q6).** What `DEMO_SF_RWE` would read instead of its 5 tables:

  | `DEMO_SF_RWE` input | From | Analyses |
  | --- | --- | --- |
  | `person_location_joined` | `patient_cov_demographics` | 1 gender, 2 age, 9 post observation (censoring) |
  | `condition_group_occurrence` | `patient_cov_condition` | 210 (Part 3 keeps the level-3 and 1% filters) |
  | `drug_class_exposure` | `patient_cov_drug` | 410 (ATC 3rd level, 1%) |
  | `charlson_score_occurrence` | `patient_cov_risk_score` | 901 (Romano; scores change) |
  | `visit_occurrence_labeled` | `patient_cov_visit` | **925** for the propensity model's 30 days, 923 for the 365-day table: the 30-day gap closes |

  Decided by OD-52 (closes Q6): Part 3 keeps `concept` and `concept_ancestor` for its level
  filters, so `patient_cov_ref` gains no hierarchy level or concept class; one pivot recipe per
  domain; the newly available analyses (212, 412, 413, 502/504, 902–904) are evaluated for the
  propensity model. When `DEMO_SF_RWE` moves stays Q4.

### Part 2/3 boundary and replacing the 5 tables (analysis, 2026-11-30)

Input to the team discussion in the open questions; nothing here is decided. Written for the 11 presets; the 30-day gap and the dataset names are updated in [R9 revised](#r9-revised-35-analyses-chosen-per-batch-one-dataset-per-domain-2026-11-30). Read from
`DEMO_SF_RWE`'s live flow (48 recipes, the propensity model's columns), the R9 design and the v2.0
[option C](../proposal-v2-cohort-workbench.md#study-extraction-option-c). No change to the repo or DSS.

**Where the boundary sits today.** Part 2 hands over event rows; Part 3 builds its covariates in
about 25 of its 48 recipes, then estimates:
- each event table is joined to the target entries on `SUBJECT_ID` and kept in the 1 to 365 days
  before index (30 days for visits);
- condition groups: SNOMED descendants of 441840 at separation level 3, held by at least 1% of the
  target cohort; drug groups: ATC 3rd level, at least 1%;
- each is pivoted to one presence column per group; Charlson weights are summed.

With R9, Part 2 hands over each entry's covariates as FeatureExtraction ids, and Part 3 keeps the
study-specific work: choosing features, pivoting, propensity and Cox. That is the split R9 draws from
LEGEND-HTN.

**Each input against its replacement.**

| `DEMO_SF_RWE` input | What the flow uses | Replacement | Fit |
| --- | --- | --- | --- |
| `person_location_joined` | Gender, age, observation end (censors `TIME_TO_EVENT`). `STATE` and `COUNTY` reach no model | `patient_cov_demographics_gender` (1), `_age` (2), `_post_observation_time` (9), which gives the censoring time directly | Full; geography stays in SOL, unused by Part 3 |
| `condition_group_occurrence` | About 200 condition groups, selected as above | `patient_cov_condition_group_era_long_term` (210), same selection in Part 3 | Close: condition eras, not occurrences; the window includes the index day |
| `drug_class_exposure` | About 80 ATC 3rd-level classes at 1% or more | `patient_cov_drug_group_era_long_term` (410), filtered to ATC 3rd | Close: drug eras, not exposures; same index-day difference |
| `charlson_score_occurrence` | The hand-built Charlson score | `patient_cov_charlson_index` (901, Romano) | Different method, scores change (as R3 decision 4 accepted for the dashboard) |
| `visit_occurrence_labeled` | Visit types in the 30 days before index (propensity model); 365 days (characteristics table) | `patient_cov_visit_concept_count_long_term` (923), as count > 0 | 365 days only. **No preset of the 11 covers 30 days** |
| `cohort`, `cohort_definition` | Treatment, outcome and the 36 feature cohorts | Unchanged | — |
| `concept`, `concept_ancestor` | The separation-level and ATC-class filters | Still needed: `patient_cov_ref` has no hierarchy level or concept class | Not needed if the ref gains both |

The 30-day visit gap has three ways out: keep sharing `visit_occurrence_labeled` for it; move the model
to 365-day visits (a method change); or add VisitConceptCountShortTerm, which breaks R9 decision 6
until v2.0's preset selection.

**Also found.**
- The features join on `SUBJECT_ID` alone, so a person with several target entries would repeat;
  `patient_cov_` rows are keyed per entry.
- `TREATMENT` is hard-coded to cohort ids 10 and 0, and cohorts are selected by name: D1 must keep the
  library's ids and names.

**For the team.**
1. **The contract after 1.2:** `cohort`, `cohort_definition`, the 11 `patient_cov_` datasets and
   `patient_cov_ref`; `concept` and `concept_ancestor` until the ref carries class and level; perhaps
   `visit_occurrence_labeled` for the 30-day visits. The v2.0 proposal's data-contract row, which
   still lists the 5 tables, changes once Part 3 has moved.
2. **Feature selection belongs to Part 3:** the 1% and level filters depend on the study's target cohort.
3. **Who starts an extract:** the data team, from SOL's Setup, in 1.2.
4. **Access:** option A shares project-wide, so a reader of the shared datasets sees every extracted
   cohort. Acceptable for the internal demo; not for several studies with different analysts, which
   is the case for option C.

**Proposed order.**
1. 1.2: option A as built; the 5 tables leave the solution for a Part 3 baseline project ([OD-60](decisions.md#od-60-the-part-3-covariate-zones-leave-the-solution-a-part-3-baseline-project-rebuilt-on-23m-owns-them)).
2. D1, then D2: repoint the 9 inputs unchanged and reproduce the Cox report through a flow build, which
   fixes the baseline.
3. The replacement, as Part 3 work after D2: about 20 join, window, count and pivot recipes become
   one filter and pivot per preset; the propensity and Cox models are rerun and their hazard ratios
   compared with D2's. Shifts from Charlson and the index day are expected.
4. v2.0: option C, carrying this contract into the per-study extract.

**Work plan.** R9's stages, gates and status (W4b) are in [workplan.md](workplan.md#w4b-patient-level-covariates-step-4b).

## Covariate presets

**Covariate presets: what v1.2 runs, and what FeatureExtraction's defaults would cost** (2026-11-30)

**Revised the same day (OD-46):** 1.2 runs 35 of FeatureExtraction 3.14.0's 118 prespecified
analyses: its 29 defaults, the 5 non-default ones W4 chose for the v1.1 dashboard figures (2, 8, 9,
10, 923) and 925 for `DEMO_SF_RWE`'s 30-day visits. Characterization runs all 35; an extract runs the
ones chosen for its batch (OD-47). W4b.1–W4b.6 built and verified the first 11 (marked *built*); the
other 24 were built in W4b.9–W4b.11 and give the same results on Snowflake, Redshift and
Databricks (G4b.10, G4b.11). Windows: long term is the 365 days before index, medium 180, short
30. Analyses FeatureExtraction switches on by default are marked **(default)**; *empty* means no rows
on SYNPUF: no measurement has `range_low`, `range_high` and `value_as_number` together, and no
measurement or observation has a `value_as_concept_id` other than 0. Counted on `PREP_RWD_SF_1K`
(2,858 measurements, 13,481 observations), `PREP_RWD_SF_100K` (2,909,229 and 1,655,312) and
`DEMO_SF_PREP_OMOP_2M3` (74,128,429 and 37,531,051), 2026-11-30.

| Domain (extract dataset) | In v1.2 | Not in v1.2 |
| --- | --- | --- |
| Demographics (`patient_cov_demographics`) | 1 gender **(default)** *built*, 2 age *built*, 3 age group **(default)** *built*, 4 race **(default)** *built*, 5 ethnicity **(default)**, 6 index year **(default)**, 7 index month **(default)**, 8 prior observation *built*, 9 post observation *built*, 10 time in cohort *built* | 11 index year-month, 12 care site |
| Condition occurrence, era | — | 101–108, 201–208 |
| Condition group era (`patient_cov_condition`) | 210 long term **(default)** *built*, 212 short term **(default)** | 209 any time prior, 211 medium, 213 overlapping, 214–216 era start by window |
| Drug exposure, era | — | 301–304, 401–408 |
| Drug group era (`patient_cov_drug`) | 410 long term **(default)** *built*, 412 short term **(default)**, 413 overlapping the index day **(default)** | 409 any time prior, 411 medium, 414–416 era start by window |
| Procedure (`patient_cov_procedure`) | 502 long, 504 short **(default)** | 501, 503 |
| Device (`patient_cov_device`) | 602 long, 604 short **(default)** | 601, 603 |
| Measurement (`patient_cov_measurement`) | 702, 704 **(default)**; 710, 712 range groups **(default)**, *empty* on 100K, spurious on 1K (W4b.7); 714, 716 value as concept **(default)**, *empty* | 701, 703, 705–709, 711, 713, 715 |
| Observation (`patient_cov_observation`) | 802, 804 **(default)**; 806, 808 value as concept **(default)**, *empty* | 801, 803, 805, 807, 809–812 |
| Risk scores (`patient_cov_risk_score`) | 901 Charlson **(default)** *built*, 902 DCSI, 903 CHADS2, 904 CHA2DS2-VASc **(default)** | 926 HFRS |
| Distinct counts | — | 905–919 |
| Visits (`patient_cov_visit`) | 923 long term *built*, 925 short term | 920–922 visit counts; 924 medium |

The rest of this section is the measurement that led to OD-46, written for the 11 presets.

Six of the 11 are defaults; the other five (2, 8, 9, 10, 923) cover what the v1.1 dashboard showed.
The "any time prior" analyses were dropped on purpose (owner, 2026-11-25): the population has one
year of history. Analysis 925 (visits in the 30 days before index) is the one `DEMO_SF_RWE`'s
propensity model would need ([Part 2/3 boundary analysis](#part-23-boundary-and-replacing-the-5-tables-analysis-2026-11-30)).

*Cost of the 35, measured in the solution (W4b.10 and W4b.11, 2026-12-02).* Scenario runs on the
1K cohorts 1–3 (1,451 entries), with the analyses chosen in Setup: 29 on Snowflake (all but 710–716,
806 and 808), 30 on Redshift and Databricks (806 added, which has no row on SYNPUF). Records:
[W4b.10](records.md#w4b10-sol-snowflake), [W4b.11](records.md#w4b11-tmp-redshift-then-databricks).
It replaces the construction-only estimate of W4b.7
([record](records.md#w4b7-render-and-measure-the-35-analyses)), whose 100K figures (42,714,075 rows
for the population, 491 per entry) were not rerun.

| | 11 analyses (W4b.4, W4b.5) | 35 analyses |
| --- | --- | --- |
| Characterization, SOL, cohorts 1–3 and population | 182–203 s (2026-11-27) | 388 s |
| Extract rows, cohorts 1–3 | 362,873 | 569,443 (+57%) |
| Extract, Snowflake (SOL) | one recipe | 179 s; the nine recipes five at a time (DSS's limit per job); longest demographics 111 s, risk scores 106 s |
| Extract, Redshift (TMP) | 31 s | 42 s; longest risk scores 15 s |
| Extract, Databricks (TMP, `bs-databricks-per-user`) | 269 s, cold warehouse | 370 s; longest risk scores 215 s, demographics 212 s |
| Adding one analysis to an extracted cohort (806, SOL) | — | 58 s, one domain |
| Redoing a cohort with *Replace* (cohort 1, 30 analyses, SOL) | — | 185 s |

- **Patient-level extract:** rows per domain on 1K cohorts 1–3: demographics 14,341, condition
  248,686, drug 265,148, procedure 23,437, device 483, measurement 1,547 (3,094 in W4b.7, with 710 and
  712's spurious rows), observation 6,280, risk score 5,595, visit 3,926. The group-era analyses (210, 212, 410, 412, 413) are 90% of the rows. On
  2.3M a cohort of 188,113 entries would give about 74M rows at 1K's rate per entry, about 92M at
  100K's (not run; OD-41).
- **Characterization:** before the minimum cell count, 63,402 covariate rows against 32,536 on 1K
  (22,654 distinct covariates against 10,292), 45,385 against 14,425 on the 100K population.
- **Time** follows the statement count, not the data (W4b.7: each domain took about the same seconds
  on 1K and on 100K). Characterization doubles. The extract's domains run in parallel (OD-48), at
  most five at a time in one DSS job, so a full extract is bounded by the slowest domains
  (demographics and risk scores everywhere); adding analyses runs only their domains (OD-58).
- **Beyond size:** `procedure_occurrence`, `device_exposure`, `measurement` and `observation`
  become mandatory tables (schema check, every prep project), and 902 (DCSI) also reads
  `concept_relationship`, which becomes mandatory (OD-50); every cohort needs characterizing again.
  Existing covariate ids do not change (checked by the renderer). 714, 716, 806 and 808 are empty on
  SYNPUF; 710 and 712 are empty on 100K but give a spurious "within normal range" row for every 1K
  measurement, whose ranges are 0 and 0 with no value (W4b.7).
- **A narrower set** that fits SYNPUF and the RWE study: 212, 412, 502, 504, 902–904 and 925, about
  +40% rows. A candidate for v2.0's preset selection, to be measured by rendering it before any choice.

## Accepted as is

By the owner's decision, these stay unchanged. The built-in project macro test run before publication
covers part of them.

- Library sources: `python/solution` from this repo (`solution-revision-v1-2`, repointed), `bs-commons`
  and the previews.
- Scenario run-as user.
- Shipped variable values. R7 changes which keys exist, not this.
- The "⚠️ Format Solution⚠️" scenario. Its two reads of `standard` switch to `get_setting()` so it keeps
  working after R7. No other change.
- Bundle and Project Setup export settings.
