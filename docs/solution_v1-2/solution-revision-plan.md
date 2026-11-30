# RWD Cohort Discovery — Solution Revision Plan (E5)

> **Lifecycle:** Planning (active until phase 4 of the migration plan closes) · **Part:** 2 ·
> **Audience:** solution developers, asset owners and coding agents · **Authority:** scope, design and
> order of the `SOL_RWD_COHORT_DISCOVERY` revision before the demo suite is recreated · **Update when:**
> an item's design, status or verification changes.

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
supersede R2 and R3. This plan stays the scope of 1.2 until the owner decides otherwise.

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
| [R9](#r9-patient-level-covariates) | Patient-level covariates: `extract_patient_covariates`, on request, from the same 11 FeatureExtraction presets; one dataset per preset and an own reference, shareable to Part 3 (added 2026-11-26) | Owner |

The review read the live Setup manifest, all 16 scenarios, the library references, the project variables,
the flow (64 recipes, 66 datasets, 30 insights) and this repo's `solution/` code on 2026-11-20. Nothing in
DSS was changed for it.

## Current Project Setup

| Section | Tiles | What the user does today |
| --- | --- | --- |
| S1 Connection Reconfiguration | connections, SQL pipeline toggle, "Reconfigure" | One-time |
| S2 Connect OMOP CDM Standard Tables | prep project, table multiselects, 30 table selects, "Import" | One-time |
| S3 OMOP CDM Custom Table Name Mapping (optional) | upload a JSON file, type its filename, "Verify" | One-time, by hand |
| S5 Upload Cohort SQL Scripts & Cohort Metadata | upload scripts, upload a 4-column CSV, "Create cohort definition and scripts", link to mapped scripts | Per submission |
| S6 Write Cohort to Datasets | "Write Cohort", links to explore `cohort`, `cohort_definition`, `cohort_building_log` | Per submission |
| S8 Create Cohort Dashboard | pick one cohort, "Rebuild Cohort Dashboard", dashboard link | Per cohort viewed |

## R1. Cohort script table naming (ticket 1)

**Today.** The rewriting step needs to know how uploaded scripts name OMOP tables. The user uploads a JSON
file mapping 37 table keys to placeholders (the shipped `omop_cdm_atlas.json`), types its filename into
`cdm_standard_tables_map`, and runs "Verify OMOP Table Variables Mapping", which only checks that every key
is present. Without a file, scripts must use bare table names. In practice there are two styles: Atlas
placeholders (`@cdm_database_schema.<table>`, `@vocabulary_database_schema.<table>`,
`@target_database_schema.@target_cohort_table`) and bare OMOP names.

**Proposal.** A one-time choice in S2, next to the table mapping:

- `cohort_script_table_naming` (SELECT): **OHDSI Atlas placeholders** (default), **Plain OMOP table
  names**, or **Custom prefix**; with `cohort_script_table_prefix` (STRING) for the third, applied to every
  CDM table (for example `cdm.`).
- `solution/setup/table_naming.py` (new, pure, unit-tested) builds the key map from the choice. The Atlas
  style reproduces `omop_cdm_atlas.json` exactly; a test compares them.
- Script ingestion (R2) scans each script for `@<schema>.<table>` references the map does not cover and
  names them in the error, so a wrong choice fails with a readable message before any SQL runs.
- Remove S3, the "OMOP CDM table variable mapping" folder (`4ktqvA1F`), `cdm_standard_tables_map` and the
  "Check OMOP Table Variables Mapping" scenario (and its call from "Create Cohort Scripts").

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
- Nothing in Setup shows which cohorts already exist; the S6 links open the raw datasets.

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

   Inline checks: unique ids in the batch, positive integers, a name on every submitted row, and a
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

**Open question.** Keep the CSV as a hidden bulk-import path feeding the same validation, or drop it.
Recommendation: drop it; the 45-cohort demo library can be registered once by a helper script in
`tools/`.

## R3. Dashboard for all cohorts (ticket 3)

**Today.** One recipe, `compute_cohort_definition_filtered`, keeps the cohort chosen in
`${cohort_definition_id}`. 30 datasets depend on it; the dashboard "Cohort Discovery Insights" (2 pages)
shows 25 charts and 5 statistics cards from 11 of them. Switching cohorts means picking one in S8 and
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

1. **Reference group: the population.** The cohort is compared with the whole population, not with
   "everyone else". The population is characterized once per import and shared by every cohort.
   There is no per-cohort copy of the population.
2. **Format and definitions: FeatureExtraction's.** The results are written as FeatureExtraction's
   aggregated output:
   - binary covariates: cohort, covariate, sum and average;
   - continuous covariates: cohort, covariate, count, minimum, maximum, average, standard
     deviation, median and the 10th, 25th, 75th and 90th percentiles;
   - `covariate_ref` and `analysis_ref`, with covariate ids as FeatureExtraction defines them.
3. **Standardized differences are added.** Each cohort is compared with the population:
   - binary: `(p1 − p2) / sqrt((p1(1−p1) + p2(1−p2)) / 2)`;
   - continuous: `(m1 − m2) / sqrt((s1² + s2²) / 2)`.
4. **Covariates: FeatureExtraction presets only.** No hand-built covariates and no after-index views
   on the dashboard.
5. **The population** is every person with at least 365 days of observation. Their index date is one
   year after the start of their first observation period, and the end is the end of that period,
   so every long-term window is a full year.
6. **Presets and windows:**
   - DemographicsGender, DemographicsRace, DemographicsAge, DemographicsAgeGroup,
     DemographicsTimeInCohort, DemographicsPriorObservationTime and
     DemographicsPostObservationTime;
   - CharlsonIndex;
   - ConditionGroupEra and DrugGroupEra, in the long-term window (365 days before index). Any time
     prior was dropped (owner, 2026-11-25): the population has exactly one year of history, so for
     it any time prior equals long-term (identical counts on SOL), and a cohort with years of history
     looks inflated against it;
   - VisitConceptCount in the long-term window only (owner, 2026-11-25): FeatureExtraction has no
     any-time-prior visit preset.
7. **Prevalence by quarter and incidence by county stay** as cohort-level views. They are not
   covariates, and the v2.0 proposal keeps them too.
8. **Standardized differences between two cohorts are added**, as well as against the population.
9. **What is precomputed, and what is computed on request** (owner, 2026-11-24). Results that every
   comparison reuses are precomputed, incrementally. A comparison between two chosen cohorts is
   computed on request. The earlier draft precomputed every pair, which grows with the square of
   the number of cohorts.
10. **A requested comparison is computed by the webapp backend and cached** (owner, 2026-11-24;
    revised 2026-11-25), in `covariate_balance` next to the precomputed rows against the population.
    The table keeps every pair computed so far. A pair already in the cache is not computed again.
    - Revised 2026-11-25: no "Compare cohorts" scenario. The pair's arithmetic runs in the database in
      about a second, while a scenario adds about a minute of DSS job overhead. The backend runs
      `pair_balance_sql` itself.
    - Accepted in exchange: the flow shows no recipe for the cached pairs, and the backend writes
      with its own identity, so it checks the viewer's project rights first and records who asked in
      `comparison_requests`.
    - The precomputed rows against the population stay (decision 9): they cost seconds and a few MB
      per batch, and page 1 then reads a table with no wait.
11. **Project Setup has no dashboard section** (owner, 2026-11-24; R3 as first proposed). Neither
    the dashboard nor the comparison is driven from Setup.
12. **A code webapp requests comparisons** (owner, 2026-11-24). It selects the cohorts, has the pair
    computed (decision 10), and is inserted into the dashboard as a webapp tile.
13. **Cohort B defaults to the population** (owner, 2026-11-24). That pair is precomputed, so the
    default never computes anything.
14. **Characterization has its own Setup section** (owner, 2026-11-25), "Characterize Cohorts",
    after "Build Cohorts", with its own button.
    - "Build cohorts" no longer characterizes. Building stays one cohort at a time; characterizing
      is one set-based run over many cohorts.
    - Its tile reuses the "Register cohorts" pattern (owner, 2026-11-25): a table of built
      cohorts with their status, an *In batch* tick to include a cohort and a *Replace* tick to
      redo one, checked and saved as a batch, then run by the section's button.
    - Cohorts not yet characterized are ticked *In batch* by default, so one click still
      characterizes everything new, across several build batches.
15. **A characterized cohort is never recomputed without an explicit request** (owner,
    2026-11-25). As with registering an existing id, a characterized cohort ticked *In batch* is
    refused unless *Replace* is ticked too. Rebuilding a cohort or re-importing the data marks its
    characterization out of date in the tile but leaves it as it is.
16. **Minimum cell count of 5** (owner, 2026-11-25). No binary covariate held by 1 to 4 people is
    stored or shown. It is a privacy rule, as in OHDSI's tools, not a way to save space.
    - On SOL (1K) about half the group covariates were held by fewer than 5 people. At 2.3M almost
      none are: the 8,251 condition concepts in `condition_era` give about 9,800 condition groups
      and about 2,400 drug groups (FeatureExtraction's filter applied to the 1K ratios), and only 126
      concepts are held by fewer than 5 people. Expect about 12,000 rows per cohort and per table
      there, about 600,000 at 50 cohorts: a few tens of MB.
    - Readability is the dashboard's job (part 6): rank by absolute standardized difference, show
      the top covariates, filter by prevalence. The run time at 2.3M, not storage, is the open risk,
      measured in stage 5 before any trimming is considered.
    - "Characterize cohorts" computes each cohort's balance against the population from the full
      aggregates, then deletes the stored binary rows under 5. A balance row is kept only when each
      side has 0 or at least 5 people.
    - A pair requested later reads the censored rows, so a covariate under 5 on one side counts as 0
      there: the difference is approximate by at most 4 people's worth of prevalence on that side.
    - Continuous covariates (11 per cohort) are kept whole.

**Design.**

- **Engine.** FeatureExtraction's SQL templates (Apache-2.0) for the chosen presets are rendered
  offline, once per dialect, and checked into the repo like `cohort_scripts/`.
  - The table names stay as one fixed token, `@cdm_database_schema.<table>`, resolved to the project's
    datasets. The R1 naming setting does not apply: it describes only the uploaded cohort scripts
    (owner, 2026-11-25).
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
  - Everything grows linearly with the number of cohorts. As an estimate, 50 cohorts at about
    2,000 covariates each give about 100,000 rows per table. Measured on SOL (part 5): about
    15,000–19,000 covariates per cohort, so about a million rows per table at 50 cohorts.
- **On request: a comparison between two chosen cohorts.**
  - The standardized differences of a pair are arithmetic on the two cohorts' stored aggregates:
    one SQL statement that joins about 2 × 2,000 rows. It never reads person-level data.
  - One library function builds that statement, `pair_balance_sql(cohort_a, cohort_b)`. The 1.2
    webapp backend runs it, and the v2.0 Cohort Workbench can call the same function.
  - Estimated time (not measured yet; part 8 measures it): under a second on a warm Snowflake
    warehouse or Redshift, one to three seconds on a running Databricks SQL warehouse. A cold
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
    (precomputed), plus the quarterly prevalence and county incidence views.
  - A second page shows the requested comparison of two cohorts.
  - Every chart reads a small table in full, so no chart samples.
  - The 5 statistics cards become charts or dataset tables.
  - "Build Cohort Dashboard" becomes "Refresh Dashboard", for manual use.
- **Removed.**
  - The 29 recipes and 30 datasets downstream of `compute_cohort_definition_filtered`, after a
    backup;
  - Setup's dashboard section;
  - `cohort_definition_id` and its tile wrapper `section8_tile1.py`.
- **Kept.** The 5 person-level covariate tables, unchanged, as the contract with `DEMO_SF_RWE`.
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
| Cohort Prevalence by Quarter and Ave Quarterly Occurrence (`cohort_prevalence`) | per quarter, distinct cohort persons spanning it over persons observed in it | kept (decision 7), keyed by cohort | the same figures per cohort |
| Incidence by County, chart and table (`cohort_location_prepared`) | per county, cohort persons over observed person-years, × 1,000 | kept (decision 7), keyed by cohort; person-years per county computed once | the same figures per cohort. It counts cohort members, not new cases, so it is closer to a rate of membership than an incidence; the name stays |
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

**Decided (owner, 2026-11-25).**

- **Visits: long-term window only.** Decision 6 named VisitConceptCount "in the long-term window and
  any time prior", but FeatureExtraction has no any-time-prior visit preset (the visit presets are
  VisitCount and VisitConceptCount in the long, medium and short-term windows, 920–925). Only
  VisitConceptCountLongTerm (923) is used, which matches the other long-term presets. Decision 6 is
  updated.
- **Charlson: the preset's rules.** Today's "at least 2 occurrences" rule and post-index eras go,
  as decision 4 rules out hand-built covariates. Scores fall for cohorts with single-era diagnoses
  and rise for none.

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

- Map `@temp_database_schema.<name>` to `<scratch schema>.rwdtmp_<project key>_<cohort id>_<name>`. The
  scratch schema is the main connection's default schema unless the optional variable `temp_schema` names
  another. Names are then attributable and unique per project and cohort.
- Drop that cohort's tables before the run, and again in a `finally` block after it.
- At the start of every build, drop any `rwdtmp_<project key>_*` table left in the scratch schema by an
  earlier crash (`SHOW TABLES IN <schema> LIKE 'rwdtmp_<project key>_*'`).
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

- Values stay in the project's variables (owner, 2026-11-23). The library holds the reader and the
  contract of keys, not the values: Setup writes `local`, and `${...}` in recipes and scenarios
  resolves only project variables.
- One reader, `solution/utils/variables.py:get_setting(name)` (moved from `setup/choices.py:scoped_variable`):
  `local`, then `standard`. Use it in all repo code and scenario steps.
- Delete "Update project variables" and its four call sites.
- Delete the unused keys. `cohort_definition_id` and `cdm_standard_tables_map` go with R3 and R1.
- `tests/test_variables.py` fails when code or the Setup manifest uses a key that is not in the table above.

**Decided 2026-11-23 (owner).** `condition_count_for_charlson_score` is unused: the Charlson recipes do
not read it. It is dropped with the other unused keys.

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

1. **A separate function, `extract_patient_covariates`,** run on request for the cohorts a study
   needs, never as part of characterization.
2. **Option A for 1.2: it runs in SOL**, in its own zone "Patient Covariates", and its outputs are
   shared to Part 3. A study extraction application owned by the data team (option C) is reserved
   for v2.0 ([proposal](../proposal-v2-cohort-workbench.md#study-extraction-option-c)). The boundary
   between Part 2 and Part 3 is to be discussed with the team; nothing goes to the decision
   register before that.
3. **One row per cohort entry**, not per person: the study decides first entry or all entries.
4. **No minimum cell count.** Decision 16 applies to aggregates shown or stored for review only.
   The extract stays internal; the SYNPUF rules are unchanged.
5. **Geolocation is not a preset.** `person_location_joined` stays outside FeatureExtraction.
6. **Presets: today's 11, fixed.** The extraction uses the 11 presets of R3 decision 6, as
   characterization does. Choosing presets, for characterization or extraction, is reserved for
   v2.0.
7. **One output dataset per preset.** An extract holds thousands of covariates, so each preset
   gets its own dataset, which analysts find by name. Characterization keeps its single
   `covariate` and `covariate_continuous` tables, since only the dashboard reads them.
8. **Its own reference dataset.** The extract does not use `covariate_ref` or `analysis_ref`. It
   writes its own reference, so it can be shared to the analytic team with the covariates, and it
   names only covariates found in extracted cohorts.
9. **Setup: its own part,** designed like "Cohort Characterization" and "Characterize Cohorts": a
   part heading **Patient Covariates** and a section "Extract Patient Covariates".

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
- **Part 3 in 1.2.** `DEMO_SF_RWE` keeps reading the 5 hand-built tables; they stay unchanged
  (R3). Moving it to the `patient_cov_` datasets is Part 3 work after 1.2, with its models checked on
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

### Part 2/3 boundary and replacing the 5 tables (analysis, 2026-11-30)

Input to the team discussion in the open questions; nothing here is decided. Read from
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
1. 1.2: option A as built; `DEMO_SF_RWE` keeps its 5 tables (decided).
2. D1, then D2: repoint the 9 inputs unchanged and reproduce the Cox report through a flow build, which
   fixes the baseline.
3. The replacement, as Part 3 work after D2: about 20 join, window, count and pivot recipes become
   one filter and pivot per preset; the propensity and Cox models are rerun and their hazard ratios
   compared with D2's. Shifts from Charlson and the index day are expected.
4. v2.0: option C, carrying this contract into the per-study extract.

### Step 4b execution sequence (2026-11-27, done 2026-11-30)

**Step 4b status (2026-11-30): repo part done (`cb94a16`, `1b70539`, `b15b6ff`); DSS part done on
SOL and TMP, both on `b15b6ff`; R9's gate passed in stages 4 and 5. Step 4b is done.** Open: the
52 TMP tables left on Databricks, and sharing the extract to Part 3 (below).

Each stage ends at a gate. The next stage starts only after the gate passes and the owner approves
it. Every DSS change names its project and objects first; every commit and push is approved
separately. Tools as in step 4: the repo and `dku`; Setup and tile checks in the owner's browser.

**Before stage 1:** offline render trial, [record](records.md#w4b-offline-render-trial-before-w4b1).

**Stages.**

1. **Rendering (repo only).**
   - `tools/render_feature_extraction.py` also renders the 11 presets in non-aggregated mode into
     `solution/characterization/sql/<dialect>/person/`.
   - `MANIFEST.json` records both modes and, for the person mode, the analysis id each scratch table
     holds; `--check` covers both.
   - Tests: ids equal in both modes; the 20 aggregated files unchanged byte for byte; the person
     files split, render their scratch tables and read only the 7 OMOP tables.

   Gate: `--check` passes in both modes, the aggregated files are unchanged, the tests pass.
   Commit with the owner's approval.

   *Done (2026-11-27):* [record](records.md#w4b1-rendering-step-4b-stage-1).
2. **Engine (repo only).**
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
3. **Setup (repo only).**
   - A part heading **Patient Covariates** after "Cohort Characterization"; a section "Extract
     Patient Covariates" with its text, the "Extraction batch" tile, the "Extract patient
     covariates" button (scenario `Extract_Patient_Covariates`) and a link to `patient_cov_log`
     (`HEADINGS`, `OWN_SECTIONS`, `CUSTOM_TILES`).
   - "Refresh list" keeps only the user's ticks; status and times are read fresh (part 8).
   - The shared parts of the two batch tiles move to one template filled by `tools/app_manifest.py`.

   Gate: the inlined tiles run in the tests; the characterization tile behaves as before. Commit and
   push with the owner's approval.

   *Done (2026-11-27):* [record](records.md#w4b3-setup-step-4b-stage-3).
4. **SOL (Snowflake).**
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
5. **TMP: Redshift, then Databricks.** Objects as on SOL, without Setup; the E4 batch saved in
   `extraction_submission` directly. Extract cohorts 1–3 on Redshift; switch to Databricks as in
   stage 5 of step 4, rebuild E4, extract, check no `rwdtmp_` table is left; switch back and
   register and build the Redshift E4 scripts again.

   Gate: identical to Snowflake, compared only through aggregates computed in each database
   (rows, distinct ids, value sums per dataset and cohort; `patient_cov_ref` rows).

   *Done (2026-11-30): gate passed on TMP_RWD_SOL_V112_TEST.* [Record](records.md#w4b5-tmp-redshift-then-databricks-step-4b-stage-5).
6. **Write-up.** Results in this plan, the step table row, the registry pin. Commit and push with
   the owner's approval.

**For the owner, before the stage that needs it.**
- Sharing the 11 datasets and `patient_cov_ref` to Part 3: not in the gate, and `DEMO_SF_RWE` keeps
  its 5 tables in 1.2. Proposed for step 5 or D1.

## Accepted as is

By the owner's decision, these stay unchanged. The built-in project macro test run before publication
covers part of them.

- Library sources: `python/solution` from this repo (`solution-revision-v1-2` once repointed), `bs-commons`
  and the previews.
- Scenario run-as user.
- Shipped variable values. R7 changes which keys exist, not this.
- The "⚠️ Format Solution⚠️" scenario. Its two reads of `standard` switch to `get_setting()` so it keeps
  working after R7. No other change.
- Bundle and Project Setup export settings.

Also noted, no action in this revision:

- `PREP_RWD_S3_1K` and `PREP_RWD_S3_100K` still repeat visit ids; 2.3M has one row per visit since
  2026-11-20.
- Setup tiles carry an inlined copy of `solution/setup/`. `tools/app_manifest.py --check` belongs in the
  release check.

## Order, verification and gate

| Step | Work | Verified by |
| --- | --- | --- |
| 0. Spike (about 2 days) | `get_location_info()` names on SF, DB and RS; `pre_queries` session temp tables on all three; dashboard filter on statistics cards; a custom tile that reads datasets and writes a variable | Done 2026-11-20: [Spike results](records.md#w0-spike-step-0) |
| 1. Foundation | R4, R7, R8 | Offline tests; E4 counts unchanged |
| 2. Cohort build | R5, R6 | Offline tests (statement splitter on every script in `cohort_scripts/`, literal escaping); E4 rerun; a forced failure on Databricks leaves no `rwdtmp_` table |
| 3. Setup | R1, R2; regenerate tiles with `tools/app_manifest.py` | Two submissions in a row; a reused id is refused without **Replace** and accepted with it; "Built cohorts" lists both batches |
| 4. Characterization and dashboard | R3 as decided | Same results on SF, DB and RS for the E4 cohorts; independent SQL checks of a binary, a continuous and a concept covariate; standardized differences (precomputed against the population, on request between two cohorts) equal a hand calculation; a batch computes only its own cohorts; all cohorts selectable by filter; the 9 `DEMO_SF_RWE` inputs unchanged. See the [step 4 work session](#step-4-work-session-draft-2026-11-24) |
| 4b. Patient-level covariates | R9 (after step 4's gate) | Done 2026-11-30: [step 4b execution sequence](#step-4b-execution-sequence-2026-11-27-done-2026-11-30). Rendering check in both modes; one E4 extract identical on SF, DB and RS; per-preset datasets match `patient_cov_ref`; aggregate parity with `covariate` and `covariate_continuous`; *Replace* rule; characterization unchanged |
| 5. Release check | Project macro test; `tools/app_manifest.py --check`; wiki articles 03, 09, 16, 17, 18, 23, 24, 28 and Release Notes 1.2.0, pushed with the owner's approval | Gate below |

Steps 1–3 are done; what was run and found is in [records](records.md#w1w3-foundation-cohort-build-and-setup-steps-13).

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

### Step 4 work session (draft, 2026-11-24)

The repo part comes first, with offline tests. The DSS part follows, with the owner's approval.

0. **Map today's figures to the decided presets.** Decisions 5–8 settle the open items. Output: a
   mapping table in this plan, from each of today's figures to its preset and window (or to the
   quarterly and county views), noting where figures will differ and why.
   *Drafted 2026-11-25:* [part 0 mapping](#step-4-part-0-todays-figures-mapped-to-the-presets-2026-11-25),
   accepted by the owner on 2026-11-25 with its two points (visits long-term only, the preset's
   Charlson rules).
1. **Rendering toolchain.**
   - `tools/render_feature_extraction.py` pins a FeatureExtraction release (templates and
     `PrespecAnalyses.csv`) and the SqlRender jar.
   - It renders the chosen presets with fixed parameters and translates them to Snowflake, Spark
     and Redshift.
   - It writes `solution/characterization/sql/<dialect>/` with a NOTICE. A rerun reproduces the
     files byte for byte.

   *Done (2026-11-25):* [record](records.md#w41-rendering-toolchain-step-4-part-1).
2. **Offline checks of the rendered SQL.**
   - Every file splits into statements, every `@cdm_database_schema.<table>` names an OMOP table the
     project imports as a dataset, and its scratch tables render.
   - The dialect fingerprint matches its folder.

   *Done (2026-11-25):* [record](records.md#w42-offline-checks-of-the-rendered-sql-step-4-part-2).
3. **Engine.** `solution/pipelines/characterize_cohorts.py`, the body of one static recipe:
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
4. **Standardized differences.**
   - Precomputed: `covariate_balance`, each cohort of the batch against the population.
   - On request: `pair_balance_sql(cohort_a, cohort_b)`, which builds one statement over the stored
     aggregates, run by the webapp backend (decision 10 as revised).
   - `solution/compare/` also holds the webapp's services: the list of characterized cohorts, the
     cache lookup, the rights check, and computing a pair in the background and reporting its
     state. Each is unit-tested with DSS stubbed.
   - Unit tests cover the formulas, zero variance, the antisymmetry of A–B against B–A, and a
     covariate present in only one of the two cohorts.

   *Done offline (2026-11-25):* [record](records.md#w44-standardized-differences-step-4-part-4).
5. **Flow and scenarios.** Setup's dashboard section goes (part 7). A "Characterize Cohorts"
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
6. **Dashboard.** *Done (2026-11-27): stage 4 gate passed, part closed below.*
   - A new "Cohort Characterization" dashboard.
   - Page 1, filtered by cohort: the cohort against the population. It shows prevalence of binary
     covariates, distributions of continuous covariates, the covariates with the largest absolute
     standardized differences, and the quarterly prevalence and county incidence views.
   - Page 2: the "Compare cohorts" webapp tile at the top, with cohort B set to "Population" by
     default. Below it, the charts of `covariate_balance`, filtered by cohort and comparator.
   - Every chart reads a small table in full.
   - It is built first, next to the old dashboard.

   *Records of the dashboard (stage 4 gate passed 2026-11-27) and of stage 5 on TMP:* [record](records.md#w46-dashboard-and-the-tmp-round-trip-step-4-part-6-stages-4-and-5).

7. **Retirement**, after a backup:
   - the 29 recipes and 30 datasets, and the old dashboard and its 30 insights;
   - Setup's dashboard section, `cohort_definition_id` and `section8_tile1.py`;
   - `RETIRING_KEYS` empties.

   *Done on SOL (2026-11-27):* [record](records.md#w47-retirement-step-4-part-7).
8. **Verification.**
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
9. **Write-up.** Results in this plan; wiki articles listed for step 5.

Risks:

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
- **The presets differ from today's figures** (Charlson variant, windows). Step 0's mapping
  documents each difference rather than hiding it.
- **The renderer is an offline dependency.** It is pinned, and its output is checked in, so DSS
  never needs it.

**Gate to exit phase 4:**

- E4 rerun gives identical counts on SF, DB and RS and equals 611, 593 and 247;
- the multi-submission test passes;
- the dashboard shows every built cohort against the population without a rebuild, and a requested
  comparison of two cohorts;
- the project macro test passes;
- Setup has no custom-mapping, metadata-CSV or dashboard section, and has a "Characterize Cohorts"
  section whose batch tile includes new cohorts by default and redoes a characterized one only
  with *Replace*;
- Setup has a "Patient Covariates" part whose "Extract Patient Covariates" section extracts the
  batch's cohorts into the per-preset datasets and `patient_cov_ref` (R9).

**Execution sequence (draft, 2026-11-25).** Each stage ends at a gate. The next stage starts only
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

## Open questions

- [x] R3 design. Decided (owner, 2026-11-24): the population is the reference, FeatureExtraction's
  format and presets only, standardized differences added. See
  [R3 as decided](#r3-as-decided-owner-2026-11-24)
- [x] Population reference. Decided (owner, 2026-11-24): every person with at least 365 days of
  observation, indexed one year after the start of their first observation period (R3 decision 5)
- [x] Presets and windows. Decided (owner, 2026-11-24): the proposal as written (R3 decision 6)
- [x] Prevalence by quarter and incidence by county. Kept as cohort-level views (owner, 2026-11-24;
  R3 decision 7)
- [x] Standardized differences between two cohorts. Added in 1.2 (owner, 2026-11-24; R3 decision 8).
  Computed on request, not precomputed (owner, 2026-11-24; R3 decision 9)
- [x] How 1.2 runs a requested comparison of two cohorts. A scenario with a cache (owner,
  2026-11-24; R3 decision 10), with no Setup section (R3 decision 11)
- [x] Where the user asks for a comparison. A "Compare cohorts" code webapp, inserted into the
  dashboard (owner, 2026-11-24; R3 decision 12)
- [x] Keep the metadata CSV as a hidden bulk-import path, or drop it. Dropped (owner, 2026-11-23);
  `tools/register_cohorts.py` registers a library from a metadata CSV (R2)
- [x] `condition_count_for_charlson_score`: wire into the Charlson logic or drop. Dropped (owner,
  2026-11-23; R7)
- [ ] Databricks scratch schema: the connection default, or a dedicated `temp_schema`
- [ ] Boundary between Part 2 and Part 3 (R9): option A in 1.2, option C reserved for v2.0; to
  discuss with the team before the decision register. Analysis for that discussion:
  [Part 2/3 boundary](#part-23-boundary-and-replacing-the-5-tables-analysis-2026-11-30)
- [ ] Quarterly prevalence per cohort (R3 decision 7): a change of the characterization recipe; the
  dashboard has no tile for it yet (part 6 closed without it, 2026-11-27). The county views are dropped
- [ ] When `DEMO_SF_RWE` moves from the 5 hand-built tables to the `patient_cov_` datasets, and with which
  presets for its propensity models (LEGEND used thousands of characteristics; today's 11 presets
  are a review set). Proposed after D2, against its Cox baseline; the 30-day visits have no preset
  among the 11 ([analysis](#part-23-boundary-and-replacing-the-5-tables-analysis-2026-11-30))
- [x] If dashboard filters do not reach statistics cards: charts or a summary table instead. They do not
  (spike, 2026-11-20): charts for the distributions, dataset-table tiles for the frequency tables (R3)
