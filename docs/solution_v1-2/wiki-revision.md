# v1.2 revision: wiki revision

> **Lifecycle:** Planning (draft for W5; Reference once the wiki is pushed) · **Part:** 2 ·
> **Audience:** asset owner, whoever writes and pushes the wiki in W5 · **Authority:** what each
> article of `SOL_RWD_COHORT_DISCOVERY`'s wiki must say for release 1.2.0 · **Update when:** an
> article is rewritten or pushed, a W4b item that text depends on is built, or an open question
> below is decided.

This is a review of the wiki against [`scope.md`](scope.md), [`decisions.md`](decisions.md) and
[`workplan.md`](workplan.md). It says article by article what must change. The article bodies are
written in W5, in the drafts under [`docs/wiki/SOL_RWD_COHORT_DISCOVERY/`](../wiki/SOL_RWD_COHORT_DISCOVERY/),
and pushed with the owner's approval (`tools/push_wiki.py --push`). Nothing was changed in DSS or in
the drafts for this review.

**Read on 2026-11-30.** The live wiki was read with `dku wiki list` and `dku wiki get`, and the
project's Setup, flow zones, scenarios, dashboard, webapp and log schemas with `dku`, all read-only.
`python3 tools/push_wiki.py` reports 4 of the 28 articles as differing from the drafts: Overview,
Technical Requirements, Release Notes and Data Model. In each case the draft holds text written in
W1 and the earlier `v1-2` work that was never pushed (the "Version 1.2.0" banner, R8's code
environment paragraph, a first 1.2.0 Release Notes block, the uppercase column-name contract). The
other 24 are identical to DSS. Most live articles were last edited between 2024-11 and 2025-07.

**Text marked _pending_** depends on W4b.7–W4b.12 (35 analyses, nine domain datasets, the
"Choose Patient Covariates" section), which are not built yet. Write it last, from the as-built
record of W4b.12, not from this draft.

## Summary

- **The wiki describes 1.1.** All 28 articles predate the revision. 21 must change, and 6 more
  describe flow zones that W4.7 deleted.
- **W5's list is too short.** The workplan names articles 03, 09, 16, 17, 18, 23, 24 and 28 and
  the Release Notes. Those numbers are the draft file prefixes, not DSS article ids (DSS ids 23 and
  24 do not exist). The scope also makes these articles stale, and they are not on the list:
  - Overview (01), Walkthrough (02) and Case Study (06);
  - Cohort Ingestion (08) and Cohorts (12);
  - Deliverables (19), Flow (20), OMOP CDM Tables (21) and Output Datasets (22);
  - Required Files (25);
  - Responsible AI Considerations (27).

  Cohort Ingestion and Walkthrough are the worst: both still explain the metadata CSV, the JSON
  mapping and "Write Cohort".
- **Six articles describe objects that are gone:** Cohort Features (07), Cohort Selection (10),
  Cohort Visualization (11), Covariate Visualisation (13) and Dashboard Creation (17). Their zones,
  datasets and Setup section were deleted in W4.7. The Dashboard article (16) describes the deleted
  dashboard `4OpJPy0`. Covariates: Clinical Concepts (14) and Covariates: Demography (15) follow:
  W4b.14 removed their zones ([OD-60](decisions.md#od-60-the-part-3-covariate-zones-leave-the-solution-a-part-3-baseline-project-rebuilt-on-23m-owns-them)).
- **Six new articles are needed:**
  - two Setup parts: Cohort Characterization, and Patient Covariates (_pending_ in part);
  - three flow zones: Characterisation, Dashboard, and Patient Covariates (_pending_);
  - one reference article: Covariate Presets (_pending_).

  Retired article ids can be reused for them (open point 9).
- **Every screenshot is stale** except those in Case Study's business context and in Data Model.
  New ones need the owner's browser.
- **The 1.2.0 Release Notes draft in the repo covers only the earlier `v1-2` fixes.** It is merged
  into the [draft below](#release-notes-120-draft).

## Inventory

`#` is the draft file prefix in `docs/wiki/SOL_RWD_COHORT_DISCOVERY/`. *W5* says whether the
workplan lists the article. Verdicts: **unchanged**, **revise**, **rewrite** (most of the text goes),
**retire** (the subject no longer exists), **new**.

| # | DSS id | Title | Covers today | W5 | Verdict |
| --- | --- | --- | --- | --- | --- |
| 01 | 1 | Overview (home) | Purpose, beneficiaries, outputs, the 2-slide dashboard | no | revise |
| 02 | 4 | Walkthrough | The whole 1.1 Setup and dashboard, step by step; repeats 08, 16, 17, 22, 23 | no | rewrite |
| 03 | 19 | Technical Requirements | DSS 13.5+, SQL connections; draft adds the code environment (R8) | yes | revise |
| 04 | 20 | Release Notes | 1.0.0, 1.1.0; draft adds a partial 1.2.0 | yes | revise |
| 05 | 21 | Legal | SynPUF and Athena disclaimer | no | unchanged |
| 06 | 2 | Case Study and Walkthrough | Business context, OMOP, the case study | no | revise |
| 07 | 27 | Cohort Features | Zone of 4 datasets for one selected cohort | no | retire |
| 08 | 29 | Cohort Ingestion | Setup part: upload scripts and metadata CSV, Write Cohort | no | rewrite |
| 09 | 12 | Cohort SQL Scripts | Zone: mapping folder, scripts, `cohort_metadata`, mapped scripts | yes | revise |
| 10 | 16 | Cohort Selection | Zone filtering one cohort for the dashboard | no | retire |
| 11 | 17 | Cohort Visualization | Zone feeding slide 1 | no | retire |
| 12 | 13 | Cohorts | Zone: `cohort`, `cohort_definition`, log; runtime SQL recipes | no | revise |
| 13 | 18 | Covariate Visualisation | Zone feeding slide 2 | no | retire |
| 14 | 14 | Covariates: Clinical Concepts | Zone of 4 of the 5 person-level tables | no | retire |
| 15 | 15 | Covariates: Demography | Zone of `person_location_joined` | no | retire |
| 16 | 9 | Dashboard | "Cohort Discovery Insights", 2 slides | yes | rewrite |
| 17 | 30 | Dashboard Creation | Setup part: pick a cohort, rebuild the dashboard | yes | retire (or reuse id for N1) |
| 18 | 3 | Data Model | Input tables, types, mandatory subset, every OMOP table's columns | yes | revise |
| 19 | 6 | Deliverables | Links to Flow, Project Setup, Dashboard, Scenarios | no | revise (small) |
| 20 | 7 | Flow | Flow images and the list of zone articles | no | revise |
| 21 | 11 | OMOP CDM Tables | Input zone, import, uppercase columns | no | revise (small) |
| 22 | 26 | Output Datasets | Results schema, the 5 covariate tables, the cohort feature tables | no | rewrite |
| 23 | 28 | Pipeline Configuration | Setup part: connections, OMOP tables, custom table mapping | yes | revise |
| 24 | 8 | Project Setup | Setup index: three parts | yes | revise |
| 25 | 5 | Required Files | Mapping JSON, cohort SQL scripts, metadata CSV | no | rewrite |
| 26 | 22 | Resources | SynPUF, OHDSI software licences | no | revise (small) |
| 27 | 25 | Responsible AI Considerations | Biases, caution on synthetic data | no | revise (small) |
| 28 | 10 | Scenarios | 14 scenarios in three groups | yes | rewrite |
| N1 | — | Cohort Characterization | Setup part "Cohort Characterization" | — | new |
| N2 | — | Patient Covariates | Setup part "Patient Covariates" | — | new, _pending_ in part |
| N3 | — | Characterisation | Flow zone `EdfvVLQ` | — | new |
| N4 | — | Dashboard (zone) | Flow zone `7tf9HjJ`, the display and filter datasets | — | new |
| N5 | — | Patient Covariates (zone) | Flow zone `PTAOC4z` | — | new, _pending_ |
| N6 | — | Covariate Presets | The 35 analyses by domain, windows, empty ones | — | new, _pending_ |

## Articles to revise

Quotes are short extracts of the live text; "→" gives what replaces them.

### 01 Overview (id 1)

- "Verson 1.1.0" → "Version 1.2.0". The draft already has this.
- "a quick dashboard to review the descriptive statistics … of a given cohort" → every built
  cohort is characterized with OHDSI FeatureExtraction covariates against the population, and any
  two cohorts can be compared on request with standardized differences
  (R3, [OD-01](decisions.md#od-01-reference-group-the-population)–[OD-03](decisions.md#od-03-standardized-differences-against-the-population),
  [OD-08](decisions.md#od-08-standardized-differences-between-two-cohorts)).
- Key Outcomes, "Cohort Features: These datasets are filtered down to a selected cohort" → remove;
  the zone is gone (W4.7). Add **Patient-level covariates**: on request, each cohort entry's
  covariates from the same FeatureExtraction analyses, for studies downstream (R9,
  [OD-17](decisions.md#od-17-a-separate-function-extract_patient_covariates)). The dataset names
  and analysis count are _pending_ (nine domain datasets, 35 analyses).
- "Clinical Covariates … on a population level" → remove. The 5 tables left the solution in 1.2
  and belong to the RWE demo's baseline project ([OD-60](decisions.md#od-60-the-part-3-covariate-zones-leave-the-solution-a-part-3-baseline-project-rebuilt-on-23m-owns-them), W4b.14).
- "Cohort Dashboard", "first part … incidence and prevalence, demographics, and disease burden",
  "The second slide describes … three predefined clinical covariates": rewrite for the "Cohort
  Characterization" dashboard.
  - Page "Cohort vs Population" has a cohort filter.
  - Page "Cohort vs Cohort" has the "Compare cohorts" webapp and filters on cohort and comparator.
  - No county incidence ([OD-39](decisions.md#od-39-county-views-dropped-quarterly-deferred)).
  - All 5 screenshots are replaced.
- Beneficiaries: add the analytic team (Part 3) as the consumer of the patient-level extract.

### 02 Walkthrough (id 4)

The article repeats 08, 16, 17, 22 and 23 almost word for word, so all five are stale here as
well. Proposed: rewrite it as a short guided path through the four Setup parts and the two dashboard
pages, each step linking to its part article, instead of repeating them (owner's choice, open
point 10). Whatever the form, these must go or change:

- "three components: pipeline configuration, cohort ingestion, and dashboard creation" → four
  parts: Pipeline Configuration, Cohort Ingestion, Cohort Characterization, Patient Covariates
  ([OD-11](decisions.md#od-11-project-setup-has-no-dashboard-section),
  [OD-14](decisions.md#od-14-characterization-has-its-own-setup-section),
  [OD-25](decisions.md#od-25-setup-its-own-part)).
- "provide an OMOP custom table name mapping file if needed" and the "OMOP CDM Custom Table Name
  Mapping (Optional)" section, including "Fill in **omop_cdm_atlas**" → the "Cohort Script Table
  Naming" choice, under Cohort Ingestion (R1, [OD-30](decisions.md#od-30-setup-revision-of-2026-11-24)).
- "Upload Cohort SQL Scripts & Cohort Metadata", "Step 2: Upload cohort metadata", and the
  troubleshooting entries 2–5 → "Upload and Register Cohort SQL Scripts". The steps are now upload,
  register in the "Register cohorts" table, then **Write batch to cohort definition** (R2,
  [OD-28](decisions.md#od-28-metadata-csv-dropped)).
- "Write Cohort", "The pipeline writes the cohort(s) in sequence", "This process will overwrite only
  the cohort_definition_id(s) already present" → "Build Cohorts". An id already registered is
  refused unless *Replace* is ticked (R2). Failures are logged per cohort and the run fails at the
  end (R5).
- "Dashboard Creation / Create Cohort Dashboard: Select a cohort" → removed (OD-11). Characterize
  and pick the cohort in the dashboard filter instead.
- "Slide 1 … Incidence Rate … new cases per 1,000 person-years" and "cohort and control
  (patients … in the rest of the population)" → see [16 Dashboard](#16-dashboard-id-9).
- "Project Output Datasets": add the characterization tables and the patient-level extract
  (_pending_ names); remove the 5 clinical covariate tables ([OD-60](decisions.md#od-60-the-part-3-covariate-zones-leave-the-solution-a-part-3-baseline-project-rebuilt-on-23m-owns-them)).
- The list of mandatory tables (see 23) and every screenshot.

### 03 Technical Requirements (id 19)

The draft's R8 paragraph stays. Add:

- **DSS version.** "Dataiku **13.5+**" was not tested for 1.2. Everything was built and verified
  on DSS 15.2.0. The custom Setup tiles, dashboard filters on charts and dataset tables, and the
  webapp tile all depend on it. State the tested version, and a minimum only once one is checked
  (open point 8).
- **One SQL connection type.** The prep project's tables must sit on the same type of SQL
  connection as the project's main connection (Snowflake, Databricks or Redshift). Cohorts,
  characterization and the extract all run in-database. This is already implied by Pipeline
  Configuration but not stated as a requirement.
- **Webapp backend.** The "Compare cohorts" webapp runs a Python backend in the instance's default
  environment. Its backend must be allowed to start. It writes to `covariate_balance` and
  `comparison_requests` with its own identity, after checking the viewer's project rights
  ([OD-10](decisions.md#od-10-a-requested-comparison-is-computed-by-the-webapp-backend-and-cached)).
- **Dashboard-only users** need READ on `cohort_filter`, `comparison_filter` and the webapp
  ([W4.6 record](records.md#w46-dashboard-and-the-tmp-round-trip-step-4-part-6-stages-4-and-5)).
- **Databricks:** scratch tables `rwdtmp_<project key>__…` are created in the main connection's
  default schema, or in the schema named by the optional variable `temp_schema` (R6; Q1 still
  open).
- **No Java or R in DSS:** FeatureExtraction's SQL is rendered offline and shipped with the library
  (R3 design).

### 04 Release Notes (id 20)

Replace the draft's 1.2.0 block with the [draft below](#release-notes-120-draft), which keeps its
items. 1.1.0 and 1.0.0 stay; "Aligne" in 1.1.0 can be fixed to "Align".

### 06 Case Study and Walkthrough (id 2)

The business context and OMOP sections stay. In the case study:

- Data: "OMOP CDM Table Name Mapping (Optional): a json file" and "Cohort Metadata: a list of
  cohorts and metadata" → remove both. The table naming is a choice in Setup (R1), and cohorts are
  registered in a Setup table (R2).
- Goals and Insights: "Select a cohort for review: create a cohort dashboard" → characterize the
  built cohorts in one run, review each against the population, compare two on request. Add a goal:
  hand complete cohorts and their patient-level covariates to the evidence team (R9). The
  LEGEND-HTN split, where Part 2 supplies cohorts and covariates and Part 3 estimates, gives the
  business reason ([scope](scope.md#r9-patient-level-covariates)).
- Business Impact: add standardized differences as the unadjusted balance an RWE study starts from.
- 6 dashboard screenshots → new ones from `yBMGZvP`.

### 08 Cohort Ingestion (id 29)

Rewrite around the three live sections of the Setup part. Section names and texts come from
`tools/app_manifest.py` (`OWN_SECTIONS`, `LAYOUT`):

1. **Cohort Script Table Naming.** One choice, made once: Atlas placeholders (default), plain OMOP
   names, one prefix, or a custom mapping table (`cohort_script_table_map`). Changing it later
   means registering the affected scripts again with *Replace* (R1,
   [OD-30](decisions.md#od-30-setup-revision-of-2026-11-24),
   [OD-31](decisions.md#od-31-featureextraction-keeps-the-cdm_database_schema-token): it applies
   to cohort scripts only).
2. **Upload and Register Cohort SQL Scripts.**
   - Upload scripts, one cohort per script.
   - The "Register cohorts" table has one row per script, marked *new*, *registered as cohort N*
     or *changed since registration*. Ids are suggested and editable, 0 included
     ([OD-29](decisions.md#od-29-cohort-id-0-accepted)). Names and descriptions are prefilled
     from `-- name:` and `-- description:` comments. Rows have *In batch* and *Replace* ticks.
   - **Register batch**, then **Write batch to cohort definition**. The batch is checked again
     against the data. If any check fails, nothing is written and every problem is listed.
   - Scripts exported for another SQL dialect are marked and refused, and the message names the
     dialect (R2, dialect check).
   - Outputs: `cohort_definition`, the "Written Scripts" folder (`lMM00YKr`).
3. **Build Cohorts.**
   - Runs the last written batch: one cohort at a time, each in one SQL session.
   - Continues past a failed cohort, logs it, and fails the run at the end (R5).
   - The "Built cohorts" tile lists id, name, description, script, subject count, status and last
     build.
   - Review links to `cohort`, `cohort_definition` and `cohort_building_log`.

To remove:

- "the two steps **Upload Cohort SQL Scripts & Cohort Metadata** and **Write Cohort**", and the
  whole "Step 2: Upload cohort metadata" section with its alert.
- The warning "This process will only overwrite the cohort_definition_id(s) already listed". An
  existing id is now refused without *Replace*.
- Troubleshooting entries 2–5 (metadata CSV columns, nulls, missing files, mapping). Replace them
  with the messages the code raises now:
  - "Cohort registration refused; nothing was written: …"
  - "No cohorts submitted. Register cohorts in Project Setup first."
  - "Cohort building failed for N of M cohorts (see cohort_building_log)"
  - the dialect refusal.

  Take the exact text from `solution/pipelines/register_cohorts.py`, `build_cohorts.py` and
  `solution/setup/`.

The `cohort_building_log` table can stay: its live schema is unchanged. Its example "SUCCESS or
Failure" should be checked against what `build_cohorts` writes. All 3 screenshots are replaced.

### 09 Cohort SQL Scripts (id 12)

- "stores the uploaded OMOP CDM table name variation mapping file … and cohort metadata" and the
  bullets "OMOP CDM table variables mapping folder (`4ktqvA1F`)" and "`cohort_metadata` saves the
  uploaded cohort metadata" → remove. The folder and the dataset are deleted (R1; R2, W3).
- Add the recipe `register_cohorts`.
  - Inputs: the "Original Scripts" folder and the registered batch (`cohort_submission`,
    materialised by a Python recipe).
  - Outputs: the "Written Scripts" folder (`lMM00YKr`; the current article calls it "Mapped
    Scripts"), `cohort_definition` and `uploaded_cohort_definition`, written in-database with
    escaped literals (R2, R5).
- The live zone description in DSS still carries the old text. It is not a wiki article, but it is
  shown on the flow (open point 13).
- Screenshot → new.

### 12 Cohorts (id 13)

- "⚠️ The three SQL recipes only appear after completing the Project Setup for the first time …
  creates recipe compute_cohort_definition … create_cohort and compute_cohort_building_log" →
  remove. The flow is fixed at design time. `build_cohorts`, a static Python recipe, writes
  `cohort` in-database and appends `cohort_building_log` (R5). The runtime recipes and the
  "Drop SQL Temporary Tables", "Build Cohort Dataset", "Build Cohort Metadata Dataset" and "Build
  Cohort Log Dataset" scenarios are gone.
- Add: a second job writing the same dataset is refused while one runs. The project is
  single-user by design (R5).
- Add, for Databricks: scratch tables `rwdtmp_<key>__c<cohort id>_…` are dropped after each cohort,
  and left-overs from a crash are swept at the next build (R6).
- Screenshot → new.

### 16 Dashboard (id 9)

Rewrite for the dashboard "Cohort Characterization" (`yBMGZvP`). Sources: R3 design;
[OD-32](decisions.md#od-32-page-1-reads-flow-built-tables)–[OD-45](decisions.md#od-45-statistics-cards-become-charts-and-dataset-tables);
the [W4.6 record](records.md#w46-dashboard-and-the-tmp-round-trip-step-4-part-6-stages-4-and-5).

To remove:

- "Cohort Discovery Insights" and "Slide 1 / Slide 2".
- "between the cohort and control (patients who did not meet the criteria …)" → the reference is
  the **population**: every person with at least 365 days of observation, indexed one year after
  the start of their first observation period
  ([OD-05](decisions.md#od-05-the-population)).
- "Only the **first events** are counted … All counts are **unique patient counts**" →
  FeatureExtraction counts **cohort entries**, not persons
  ([OD-02](decisions.md#od-02-format-and-definitions-featureextractions);
  [figure mapping](scope.md#step-4-part-0-todays-figures-mapped-to-the-presets-2026-11-25)).
- "Incidence Rate: … new cases per 1,000 person-years" and the county map → dropped
  ([OD-39](decisions.md#od-39-county-views-dropped-quarterly-deferred)).
  - The live tile titled "Incidence" is entries over population entries. Name it what it is, or
    retitle the tile (W4.6 record).
  - Quarterly prevalence is deferred (Q3). Do not mention it as a feature.
- "Charlson Comorbidity Index predicts the mortality …" → keep the meaning, and state the Romano
  adaptation: one era is enough, and only eras up to index count
  ([OD-04](decisions.md#od-04-covariates-featureextraction-presets-only) as revised).
- "Prior Observation Time: … observation start date" → the observation period that contains the
  index date (figure mapping).
- "Prevalence: The percentage of patients … within one year before the cohort start date" → share
  of cohort entries with the covariate in the window. Long term is the 365 days before index, index
  day included. The short-term analyses (30 days) are _pending_.
- "The pivot table describes the temporal relationships between clinical utilization and the
  cohort" → visits per visit concept in the 365 days before index, as a count
  ([OD-06](decisions.md#od-06-presets-and-windows)). No "during" or "after".

New text:

- **Page "Cohort vs Population".**
  - The cohort filter: one cohort at a time, values "id · name" of characterized cohorts.
  - Cohort id, name, created date, entries and population.
  - Age groups, sex and race against the population, with their statistics.
  - Charlson index and observation time statistics.
  - "All covariates vs population", ranked by absolute standardized difference.
  - Each chart reads a small table in full; nothing is sampled
    ([OD-36](decisions.md#od-36-page-1-runs-in-database)).
- **Page "Cohort vs Cohort".**
  - The "Compare cohorts" webapp: pick cohort A and cohort B; B defaults to "Population"
    ([OD-12](decisions.md#od-12-a-code-webapp-requests-comparisons),
    [OD-13](decisions.md#od-13-cohort-b-defaults-to-the-population)).
  - A pair already computed shows at once. A new pair is computed in the database in about a
    second and cached. The tile says "done: select the pair in the page filter"
    ([OD-10](decisions.md#od-10-a-requested-comparison-is-computed-by-the-webapp-backend-and-cached)).
  - Then the binary and continuous covariate tables, filtered by cohort and comparator.
- **Standardized difference.** Give the two formulas of
  [OD-03](decisions.md#od-03-standardized-differences-against-the-population) and the usual reading
  (|d| < 0.1 negligible). Say that these are unadjusted differences.
- **Minimum cell count.** Binary covariates held by 1 to 4 entries are not stored or shown
  anywhere, and are listed in `covariate_censored`. A pair leaves out a covariate censored on
  either side ([OD-16](decisions.md#od-16-minimum-cell-count-of-5),
  [OD-42](decisions.md#od-42-censored-covariates-hidden-everywhere)).
- **Freshness.** The dashboard shows what "Characterize Cohorts" last wrote. A rebuilt cohort keeps
  its figures until it is re-characterized
  ([OD-15](decisions.md#od-15-a-characterized-cohort-is-never-recomputed-without-an-explicit-request)).
  "Refresh Dashboard" only refreshes the chart caches.
- **Cross-dialect rounding** may differ in the last digits
  ([OD-40](decisions.md#od-40-rounding-differences-between-dialects-accepted)).
- **Charlson's N:** what the count beside the Charlson statistics means is not yet confirmed (open
  point 6).
- _Pending_ (W4b.8): whether page 1 shows any of the 24 new analyses. "All covariates vs
  population" will list them in any case once characterization runs the 35.
- All 6 screenshots are replaced, taken with test cohorts 4 and 8 removed (open point 15).

### 18 Data Model (id 3)

The draft's "Column names" section stays. Change:

- "This Solution requires a minimum subset of OMOP CDM tables: person … concept_ancestor": add
  **drug_era**. It is mandatory since W4.2; `MANDATORY_TABLES` in `solution/variables.py` already
  holds it ([W4.2 record](records.md#w42-offline-checks-of-the-rendered-sql-step-4-part-2), the
  carry-over in [W5](workplan.md#w5-wiki-revision-step-5)).
- _Pending_ (W4b.9, [OD-46](decisions.md#od-46-characterization-runs-featureextractions-defaults-plus-6)):
  add **procedure_occurrence**, **device_exposure**, **measurement** and **observation**.
- Set the *Mandatory* cell of each table accordingly. Today `drug_era`, `procedure_occurrence`,
  `device_exposure`, `measurement` and `observation` say "no".
- The type table: the legacy DSS `date` type fails the check; `bigint` is read as `int` and `double`
  as `float` (as `check_schema.py` does). Add one line saying so.
- Add, after the input tables, a short **Output data model** section that links to Output Datasets,
  rather than repeating the output schemas here.
- The article is about 214 KB and its link text elsewhere is "Data Model & Files". Fix the link
  text, and leave the per-table schemas as they are.

### 19 Deliverables (id 6)

Add the dashboard "Cohort Characterization" and the "Compare cohorts" webapp to the list. Link
Project Setup, Flow, Dashboard, Scenarios and Output Datasets.

### 20 Flow (id 7)

- Both flow screenshots (packaged and configured) → new.
- The zone list loses Cohort Selection, Cohort Visualization, Covariate Visualisation and Cohort
  Features. It gains Characterisation (N3), Dashboard (N4) and Patient Covariates (N5).
- Add the vocabulary zone "OMOP Standardised Vocabulary" (`NygK4eL`), which has no article. Either
  give it a line in OMOP CDM Tables or its own short article.
- Say that the flow is complete after setup: no recipe is created at run time (R5).

### 21 OMOP CDM Tables (id 11)

- "turns column names to upper case via prepare recipes": check against the current import
  (W1 changed it to rename every non-uppercase column in one job; the draft Data Model states the
  contract). Reword to match, and link the Data Model's column-name section.

### 22 Output Datasets (id 26)

Rewrite as the list of what other projects may read:

- **OMOP results schema:** `cohort`, `cohort_definition`, and `cohort_building_log` as their log.
- **Characterization** (FeatureExtraction's aggregated format,
  [OD-02](decisions.md#od-02-format-and-definitions-featureextractions)):
  - `covariate`, `covariate_continuous`, `covariate_ref` and `analysis_ref`;
  - `covariate_balance`, with comparator −1 for the population, or a cohort id for a requested
    pair;
  - `covariate_censored` and `characterization_log`.

  The columns are from the live schemas, for example `covariate_balance`: `cohort_definition_id`,
  `comparator_id`, `covariate_id`, `covariate_name`, `analysis_id`, `is_binary`, `cohort_mean`,
  `cohort_sd`, `comparator_mean`, `comparator_sd`, `std_diff`, `abs_std_diff`. Say that v2.0 is
  meant to fill the same tables (register candidate in
  [decisions](decisions.md#register-candidates)).
- **Clinical Covariates** → remove. The 5 person-level tables left the solution in 1.2
  ([OD-60](decisions.md#od-60-the-part-3-covariate-zones-leave-the-solution-a-part-3-baseline-project-rebuilt-on-23m-owns-them)); the RWE demo's baseline project builds them.
- **Patient-level covariates** _pending_:
  - the nine `patient_cov_<domain>` datasets, with columns `cohort_definition_id`, `subject_id`,
    `cohort_start_date`, `analysis_id`, `covariate_id`, `covariate_value`;
  - `patient_cov_ref`, with `covariate_id`, `covariate_name`, `concept_id`, `analysis_id`,
    `analysis_name`, `domain_id`, `start_day`, `end_day`, `is_binary` and `dataset`;
  - `patient_cov_log`, which stays in SOL.
  - One row per cohort entry ([OD-19](decisions.md#od-19-one-row-per-cohort-entry)); binary
    covariates only where true.
  - No minimum cell count ([OD-20](decisions.md#od-20-no-minimum-cell-count-for-the-extract)):
    say so plainly, with what it means for sharing.
  - Whether they are already shared to Part 3 depends on the sharing decision (open point 14).
- "Cohort Feature Tables … **one selected cohort** … results of the Dashboard Creation" → remove.
  The 4 datasets are deleted. Readers who used them go to the patient-level extract.
- Screenshots → new.

### 23 Pipeline Configuration (id 28)

- "provide an OMOP custom table name mapping file if needed" (intro) and the whole "OMOP CDM Custom
  Table Name Mapping (Optional)" section, with its troubleshooting → remove (R1). The table naming
  choice now lives in Cohort Ingestion
  ([OD-30](decisions.md#od-30-setup-revision-of-2026-11-24)).
- "The following OMOP tables are mandatory …" → add `drug_era`. The four tables of OD-46 are
  _pending_. Keep it in step with Data Model.
- "Step 2: Activate/Deactivate data pipeline": keep. The DSS documentation link points to DSS 13.
  Point it to the current version.
- Connection troubleshooting: keep. Add: the main connection's type decides the dialect of the
  cohort scripts that will be accepted (R2, dialect check).
- Name the section the way Setup does: "Connection Reconfiguration", "Connect OMOP Common Data
  Model Standard Tables".
- Screenshots → new (the mapping one goes).

### 24 Project Setup (id 8)

- "three components: pipeline configuration, cohort ingestion, and dashboard creation" → four
  parts, in Setup's order:
  1. **Pipeline Configuration** (one-time): Connection Reconfiguration, Connect OMOP Common Data
     Model Standard Tables.
  2. **Cohort Ingestion** (per batch): Cohort Script Table Naming, Upload and Register Cohort SQL
     Scripts, Build Cohorts.
  3. **Cohort Characterization** (after one or more batches): Characterize Cohorts.
  4. **Patient Covariates** (on request, per study): Choose Patient Covariates (_pending_),
     Extract Patient Covariates.
- Say what writes where: Setup writes the project's `local` variables, and shipped defaults are in
  `standard` (R7).
  - The tunables a user may change are `days_prior_to_cohort_startdate` (365), `enable_pipeline`,
    `cohort_script_table_naming` and `temp_schema`.
  - The variables holding saved batches are `cohort_submission`, `characterization_submission`,
    `extraction_submission`, and `extraction_analyses_<domain>` (_pending_).
- Screenshot of the Setup index → new.

### 25 Required Files (id 5)

- "OMOP CDM Table Name Mapping Json (optional)", including the table and the JSON example → remove
  (R1). If a site has unusual table names, the custom mapping choice in Cohort Script Table Naming
  replaces it. Describe that choice there, not here.
- "Cohort Metadata … The **uploaded CSV file** will populate the cohort metadata", with both tables
  → remove ([OD-28](decisions.md#od-28-metadata-csv-dropped)). Optionally, say that a library of
  scripts can be registered in bulk with `tools/register_cohorts.py`, if that tool is meant for
  customers. Otherwise leave it out (owner).
- "Cohort SQL Scripts": keep. Add:
  - the optional `-- name:` and `-- description:` comments that prefill registration;
  - the four naming styles;
  - that a script must be exported for the project's SQL dialect. Atlas exports for Snowflake,
    Databricks and Redshift are recognized; PostgreSQL and the untranslated template are refused.
- The article then holds only cohort scripts. Consider merging it into Cohort Ingestion (open
  point 9).

### 26 Resources (id 22)

Add the pinned versions the SQL was rendered from: FeatureExtraction 3.14.0 and SqlRender 1.19.7,
both Apache-2.0 ([W4.1 record](records.md#w41-rendering-toolchain-step-4-part-1)). Add a reference
for standardized differences and the LEGEND-HTN paper R9 cites (Suchard et al., *Lancet*
2019;394:1816–26).

### 27 Responsible AI Considerations (id 25)

Add a short **Privacy** subsection:

- Aggregates shown or stored for review apply a minimum cell count of 5
  ([OD-16](decisions.md#od-16-minimum-cell-count-of-5)).
- The patient-level extract does not
  ([OD-20](decisions.md#od-20-no-minimum-cell-count-for-the-extract)). It is person-level data
  and must be shared only with analysts entitled to it. Project-wide sharing gives every reader all
  extracted cohorts (option A, [scope](scope.md#part-23-boundary-and-replacing-the-5-tables-analysis-2026-11-30)).

Under "Bias in Input Data", note that standardized differences against the population make a
cohort's demographic skew visible.

### 28 Scenarios (id 10)

Rewrite from the live list of 10 scenarios (2026-11-30):

| Group | Scenario (id) | Run by | Does |
| --- | --- | --- | --- |
| Pipeline Configuration | Reconfigure Connections (`RECONFIGURECONNECTIONS`) | Setup | Sets connections, checks the SQL type, clears the script folders, sets the SQL pipeline |
| | Import Datasets from DataPrep Project (`IMPORTDATASETSFROMDATAPREPPROJECT`) | Setup | Runs the schema check, imports the tables |
| | Check OMOP CDM Schema (`CHECKOMOPCDMSCHEMA`) | the import | v1.1 schema check of the imported tables |
| Cohort Ingestion | Create Cohort Scripts (`CREATECOHORTSCRIPTS`); Setup button "Write batch to cohort definition" | Setup | Builds `register_cohorts` from the saved batch |
| | Write Cohort to Datasets (`WRITECOHORTTODATASETS`); button "Build cohorts" | Setup | Builds `cohort` through `build_cohorts` |
| Cohort Characterization | Characterize Cohorts (`Characterize_Cohorts`) | Setup | Characterizes the saved batch and the population if needed, then rebuilds the dashboard's display and filter datasets |
| Patient Covariates | Extract Patient Covariates (`Extract_Patient_Covariates`) | Setup | Builds the extract datasets for the saved batch. _Pending_: the nine domain datasets in one step, run in parallel; the batch is cleared only when all nine succeed |
| Dashboard | Refresh Dashboard (`BUILDCOHORTDASHBOARD`) | by hand | Checks the chart engine and refreshes the dashboard's chart caches. Never characterizes |
| Packaging | ⚠️ Format Solution⚠️ (`REBOOTSOLUTION`) | solution packaging only | Resets the project for packaging. Not for users |

- Removed since 1.1, to list once:
  - Check OMOP Table Variables Mapping;
  - Check Uploaded Cohort Metadata Schema;
  - Build Cohort Log Dataset;
  - Drop SQL Temporary Tables;
  - Build Cohort Dataset;
  - Build Cohort Metadata Dataset;
  - Update project variables;
  - Update Dashboard Metrics;
  - Build Covariate Datasets (W4b.14, [OD-60](decisions.md#od-60-the-part-3-covariate-zones-leave-the-solution-a-part-3-baseline-project-rebuilt-on-23m-owns-them)).
- None has a trigger. Setup runs them, and no scenario starts another except the import's
  schema check (R5).
- The live link "[Project Setup](article 8)" is malformed; it should be `(article:8)`.
- The 3 screenshots → new.

## Articles to retire

Their subjects were deleted in W4.7 ([record](records.md#w47-retirement-step-4-part-7)). Nothing in
the live flow or Setup refers to them, but other articles link to them (`article:16`, `17`, `18`,
`27`, `30`), so the links are fixed in the same push.

| # | DSS id | Title | Why |
| --- | --- | --- | --- |
| 07 | 27 | Cohort Features | Zone and its 4 datasets deleted |
| 10 | 16 | Cohort Selection | Zone and `cohort_definition_filtered`, `cohort_filtered` deleted |
| 11 | 17 | Cohort Visualization | Zone and its 9 datasets deleted |
| 13 | 18 | Covariate Visualisation | Zone and its 3 datasets deleted |
| 17 | 30 | Dashboard Creation | Setup section removed ([OD-11](decisions.md#od-11-project-setup-has-no-dashboard-section)) |
| 14 | 14 | Covariates: Clinical Concepts | Zone and its 10 datasets removed in W4b.14 ([OD-60](decisions.md#od-60-the-part-3-covariate-zones-leave-the-solution-a-part-3-baseline-project-rebuilt-on-23m-owns-them)); its text moves to the Part 3 baseline project |
| 15 | 15 | Covariates: Demography | Zone and its 5 datasets removed in W4b.14; as 14 |

Deleting an article in DSS cannot be undone and loses its history. Rewriting one in place keeps its
id, history and taxonomy position. Proposed: reuse id 30 for N1 (Cohort Characterization, the Setup
part that took the dashboard section's place), and ids 16, 17 and 18 for N3, N4 and N5. Delete only
27, or reuse it for N6. The owner decides (open point 9). Either way, the drafts' `index.json` and
file names follow.

## New articles

### N1 Cohort Characterization (Setup part)

Sources: R3, [OD-14](decisions.md#od-14-characterization-has-its-own-setup-section),
[OD-15](decisions.md#od-15-a-characterized-cohort-is-never-recomputed-without-an-explicit-request),
[W4.5](workplan.md#w45-flow-and-scenarios-step-4-part-5), the
[W4.8 record](records.md#w48-verification-step-4-part-8).

1. What it does: describes each built cohort with FeatureExtraction covariates and compares it with
   the population. It never changes `cohort`, and keeps results until a redo is asked for.
2. **The population:** who is in it ([OD-05](decisions.md#od-05-the-population)). It is
   recomputed after each import, and every cohort's balance against it is then recomputed from the
   stored figures.
3. **Characterization batch tile:**
   - Columns: id, name, subjects, built on, status, *In batch*, *Replace*.
   - The statuses: not characterized, rebuilt since characterized, data re-imported, failed.
     _Pending_: "Analyses changed since characterized".
   - New cohorts are ticked by default. A characterized one needs *Replace*, and a cohort whose
     build failed is not offered.
   - "Save batch" checks the batch and lists every problem.
   - The population row is fixed.
4. **Characterize cohorts** button; **Review Characterization Log**.
5. What a run writes (link Output Datasets and N3), and that it rebuilds the dashboard's datasets.
6. Re-characterizing a cohort deletes its cached pairs; they are recomputed on the next request.
7. Timing: about 190 s on 1K for 3 cohorts and the population with 11 analyses. _Pending_: the
   35-analysis figure from W4b.7/W4b.10.
8. Troubleshooting:
   - "The characterization batch cannot run: …"
   - "Characterization failed for … (see characterization_log)"
   - Databricks scratch tables use the prefix `rwdtmp_<key>__ch_`.
9. Screenshots: the tile, the log.

### N2 Patient Covariates (Setup part)

Sources: R9, [OD-17](decisions.md#od-17-a-separate-function-extract_patient_covariates)–[OD-21](decisions.md#od-21-geolocation-is-not-a-preset),
[OD-24](decisions.md#od-24-its-own-reference-dataset), [OD-25](decisions.md#od-25-setup-its-own-part),
[OD-46](decisions.md#od-46-characterization-runs-featureextractions-defaults-plus-6)–[OD-49](decisions.md#od-49-default-selection-the-part-3-set).

1. What it is for: on request, per study, the covariates of every entry of the chosen cohorts.
   - Complete cohorts: no sampling, matching or trimming.
   - It never changes the characterization.
   - Effect estimation is the analysis's work (Part 3); the LEGEND-HTN split.
2. _Pending_ **Choose Patient Covariates:** nine domain tiles, each a multi-select saved as you
   choose (`extraction_analyses_<domain>`).
   - Defaults are the Part 3 set: 1, 2, 9; 210; 410; 901; 923, 925. Procedure, device,
     measurement and observation start empty.
   - 710, 712, 714, 716, 806 and 808 return nothing on SynPUF.
   - Characterization always runs all 35. Link N6.
3. **Extraction batch tile:**
   - The statuses (not extracted, extracted, rebuilt since extracted, data re-imported since
     extracted, failed).
   - Nothing is ticked by default.
   - *Replace* is per cohort today. _Pending_: per cohort and analysis. Adding an analysis to an
     extracted cohort needs no *Replace*.
   - "Save batch" copies the selections. _Pending_: a tile changed after saving does not change
     the run.
4. **Extract patient covariates** button; **Review Extraction Log** (`patient_cov_log`).
5. Outputs: link Output Datasets and N5. One row per entry; no minimum cell count; who can read
   them.
6. Timing: about 100 s on 1K for 3 cohorts with 11 analyses. _Pending_: the per-domain figures.
7. Troubleshooting:
   - "The extraction batch cannot run: …"
   - "Extraction failed for … (see patient_cov_log)"
   - Databricks scratch prefix `rwdtmp_<key>__pc_…`. _Pending_: with the domain.

Until W4b.10 is on SOL, only items 1, 3, 4 and 7 can be written as built, and for 11 presets in
11 datasets. Do not push an 11-preset version for 1.2.0: the exit gate
([G-E5](workplan.md#exit-gate-e5)) requires the nine domain datasets.

### N3 Characterisation (flow zone `EdfvVLQ`)

- The recipe `characterize_cohorts` (static, Python, run in-database).
  - It reads `cohort`, `cohort_building_log`, the OMOP tables and the saved batch.
  - It writes `covariate`, `covariate_continuous`, `covariate_ref`, `analysis_ref`,
    `covariate_balance` (population rows), `covariate_censored` and `characterization_log`.
- The SQL is FeatureExtraction's, rendered offline per dialect and shipped in
  `python/solution/characterization/sql/`.
  - Covariate id = concept id × 1000 + analysis id.
  - Table names stay `@cdm_database_schema.<table>` and are resolved to the project's datasets
    ([OD-31](decisions.md#od-31-featureextraction-keeps-the-cdm_database_schema-token)).
- Result schemas are upper case ([OD-33](decisions.md#od-33-result-tables-get-upper-case-dss-schemas)).
- `comparison_requests`: who asked for which pair, written by the webapp. The webapp writes pairs to
  `covariate_balance` without a recipe
  ([OD-10](decisions.md#od-10-a-requested-comparison-is-computed-by-the-webapp-backend-and-cached)).

### N4 Dashboard (flow zone `7tf9HjJ`)

- The display recipes, all SQL engine:
  - `compute_covariate_ref_display` (readable labels);
  - `compute_cohort_label` ("id · name");
  - `compute_characterization_latest` (the latest successful run per cohort);
  - `compute_covariate_balance_display`, `compute_covariate_continuous_display` and
    `compute_cohort_summary`;
  - the filter sources `compute_cohort_filter` and `compute_comparison_filter`.
- Why each page's filter reads a dataset no tile on that page reads: otherwise the cards fail
  ([OD-37](decisions.md#od-37-a-pages-filter-source-is-a-dataset-no-tile-on-it-reads)).
- Why page 2 reads a display copy rebuilt after each pair
  ([OD-38](decisions.md#od-38-page-2-reads-the-display-copy-rebuilt-after-each-pair)).
- Charts are built on the datasets and published as insights
  ([OD-34](decisions.md#od-34-insights-built-as-dataset-charts)). There are no box plots
  ([OD-35](decisions.md#od-35-no-box-plots)).
- Who builds what: "Characterize Cohorts" rebuilds the zone; the webapp rebuilds the page 2 copy;
  "Refresh Dashboard" refreshes caches only.

### N5 Patient Covariates (flow zone `PTAOC4z`) — _pending_

Write from the W4b.10 flow:

- the nine recipes `extract_patient_covariates_<domain>` with their datasets;
- `patient_cov_ref`, and whether a tenth recipe writes it (W4b.8);
- `patient_cov_log`, with its `domain` and `analysis_ids` columns;
- the parallel build;
- the four tables that became mandatory.

The live zone description ("one dataset per preset") changes at the same time (open point 13).

### N6 Covariate Presets (reference) — _pending_

- The table of [Covariate presets](scope.md#covariate-presets): the 35 analyses by domain, with id,
  name, window, binary or continuous, and default or not. Drop the *built* marks and the cost
  section.
- Windows: long term is 365 days, short term 30, and "overlapping" means the index day.
- Which are empty on SynPUF, and why.
- Which analyses are not in 1.2 and why: any time prior, OD-06; and v2.0's preset selection.
- The default extraction set ([OD-49](decisions.md#od-49-default-selection-the-part-3-set)).
- Link FeatureExtraction's `PrespecAnalyses.csv` at 3.14.0.

Shared by N1, N2, 16 and 22, so the analysis list lives in one place.

## Release Notes 1.2.0 draft

To be pasted above "Version 1.1.0" in article 20. It merges the unpushed draft block. Items marked
_pending_ are confirmed or reworded after W4b.12. The date and the label are open (open point 7).

```markdown
# Version 1.2.0 - Upgrade Release - [2026-12]

## Cohort characterization (new)
- New Project Setup part **Cohort Characterization**: characterize built cohorts in batches with OHDSI FeatureExtraction covariates; new cohorts are included by default, a characterized cohort is redone only on request (Replace)
- Every cohort is compared with the population (every person with at least 365 days of observation) through standardized differences
- Characterization runs 35 FeatureExtraction analyses: its 29 defaults plus age, prior and post observation time, time in cohort and visit counts in the 365 and 30 days before index  _(pending)_
- Binary covariates held by fewer than 5 cohort entries are not stored or shown
- Results are stored in FeatureExtraction's format: covariate, covariate_continuous, covariate_ref, analysis_ref, covariate_balance, covariate_censored, characterization_log

## Dashboard
- New dashboard **Cohort Characterization** replaces "Cohort Discovery Insights": every characterized cohort is selectable in the page filter, with no rebuild
- Page "Cohort vs Cohort": the **Compare cohorts** webapp computes the standardized differences of any two cohorts on request (about a second) and caches them; cohort B defaults to the population
- Definitions follow FeatureExtraction: counts are cohort entries, age is the age at index, observation times use the period containing the index date, Charlson follows the Romano adaptation up to index; figures differ from 1.1
- County incidence views removed; quarterly prevalence is not part of this release
- Statistics cards replaced by charts and tables, which the dashboard filter applies to

## Patient-level covariates (new)
- New Project Setup part **Patient Covariates**: on request, extract the covariates of every entry of the chosen cohorts for a downstream study, with no sampling
- Choose the analyses per domain in nine selection tiles; defaults give the RWE demo's set  _(pending)_
- One dataset per domain (demographics, condition, drug, procedure, device, measurement, observation, risk score, visit), built in parallel, with the reference patient_cov_ref and the log patient_cov_log  _(pending)_

## Cohort ingestion
- New section **Cohort Script Table Naming**: choose once how cohort scripts name OMOP tables (Atlas placeholders, plain names, one prefix, or a custom mapping table); replaces the uploaded JSON mapping file
- **Register cohorts** table replaces the cohort metadata CSV: one row per uploaded script, ids suggested, names and descriptions prefilled from script comments, cohort id 0 accepted
- An already registered cohort id is refused unless Replace is ticked; every problem in a batch is listed and nothing is written
- Scripts exported for another SQL dialect are detected and refused with the dialect named
- Cohort names and descriptions containing quotes no longer break the SQL
- **Built cohorts** table lists every built cohort with its count, status and last build
- Cohorts are built by one static recipe in one SQL session per cohort; no recipe is created at run time and no scenario starts another
- Databricks: scratch tables get attributable names and are dropped after each cohort and after a crash

## Pipeline configuration
- drug_era is a mandatory OMOP table  _(procedure_occurrence, device_exposure, measurement and observation pending)_
- Table names are resolved by DSS, so non-default databases, catalogs and schemas work on Snowflake, Databricks and Redshift
- The OMOP table select boxes no longer show errors: they read the data preparation project and main connection from the setup variables, show "Select a data preparation project first" until one is chosen, and list only datasets on the main connection's type
- Import Datasets from DataPrep Project: fails immediately when the data preparation project does not exist; renames every column that is not uppercase, mixed-case names included; builds all imported tables in one job and fails the step if the build fails

## Project and library
- Solution library moved to the bs-rwe-assets repository, with offline tests
- Project variables: Setup writes the local scope, shipped defaults stay in standard, one reader for both; unused keys removed
- No dedicated code environment: the instance default Python environment with pandas and numpy
- Removed: the custom table mapping section and folder, the cohort metadata upload, the Create Cohort Dashboard section, the Cohort Selection, Cohort Visualization, Covariate Visualisation, Cohort Features, Covariates: Clinical Concepts and Covariates: Demography zones and their datasets, and 9 scenarios
- Document the uppercase column-name contract in the Data Model article
- Update Wiki

## Upgrading from 1.1
- The cohort metadata CSV and the table name mapping JSON are no longer read: register scripts in the Register cohorts table and choose the table naming once
- The datasets cohort_demographics, cohort_visit_events, cohort_condition_group_events and cohort_drug_group_events no longer exist; use the patient-level covariates
- Removed in 1.2: the five clinical covariate tables (person_location_joined, charlson_score_occurrence, condition_group_occurrence, drug_class_exposure, visit_occurrence_labeled) and the scenario Build Covariate Datasets; they move to the RWE demo's baseline project. Use the patient-level covariates instead
- Characterize every cohort once after upgrading
```

## Open points

1. **W4b.7–W4b.12 not built.** The following are _pending_:
   - N2 items 2, 3 (per-analysis *Replace*), 6 and 7;
   - N5 and N6;
   - the dataset lists in 01, 02 and 22;
   - the mandatory tables in 18 and 23;
   - the extract row of 28;
   - three Release Notes lines.

   Write them from the W4b.12 record. Push no part of the wiki that names the 11 per-preset datasets
   as the 1.2.0 design.
2. **Q6 and Q4: the Part 3 mapping and when `DEMO_SF_RWE` moves.**
   - 22 and N2 must not promise which `patient_cov_` analyses replace the 5 tables, nor that
     `patient_cov_ref` carries hierarchy level or concept class.
   - State only what 1.2 does: the 5 tables are unchanged, and the extract is available.
3. **W4b.8: whether the dashboard shows any of the new analyses.** This decides a paragraph in 16
   and the screenshots.
4. **Q2: the Part 2/3 boundary.** Use "option A" wording only in internal docs. The wiki says "run
   in this project, shared to the analysis project" without naming options.
5. **Q1: the Databricks scratch schema.** 03 and 12 describe `temp_schema` as optional. If Q1
   decides on a dedicated schema, that becomes a requirement.
6. **Charlson's N** (W5 carry-over). *Checked on SOL 2026-12-03:* `count_value` of covariate 1901
   counts only entries with a non-zero score (cohort 1: 556 of 611 entries, the extract's 556
   non-zero 901 rows), while `average_value` is over every entry, zeros included (4.63 = 5.09 ×
   556/611; minimum 0). 16 and the dashboard tile say: N = entries with a score above 0; the mean
   and median include entries scoring 0.
7. **The Release Notes header.** *Decided 2026-12-03: "Upgrade Release".*
   - The unpushed 1.2.0 block was written as "Minor Release - [2026-11]".
   - The revision removes inputs, sections, datasets and scenarios, and changes figures. 1.1.0
     used "Upgrade Release" for less. Proposed: "Upgrade Release".
   - The month is set at release.
   - The version stays 1.2.0 per [scope](scope.md#summary).
8. **Minimum DSS version.** *Decided 2026-12-03: DSS 15.2 or later is stated; no test on older versions.* 1.2 was built and verified on DSS 15.2.0 only. Either test the Setup
   tiles, dashboard filters and webapp tile on an older version, or state 15.2 as the requirement.
9. **Retired article ids, and merging Required Files into Cohort Ingestion.** *Decided 2026-12-03:
   the 7 retired articles (07, 10, 11, 13, 14, 15, 17) are deleted at the push, each named first; the
   6 new articles get new ids.* Reuse in place or
   delete (see [Articles to retire](#articles-to-retire)). Deletion is permanent and needs the
   owner's approval like any DSS deletion.
10. **Walkthrough form.** *Decided 2026-12-03: a short guided path linking to the part articles.* A full repeat of the part articles, as today, or a short guided path
    linking to them. The second halves the text to keep in step.
11. **W5's article list.** *Decided 2026-12-03:* W5 covers this review's full list (21 to change,
    7 to retire with 14 and 15, 6 to add).
12. **The "Part 2 of 3" banner.** Step 4 of the migration plan standardizes demo wikis on a banner.
    Whether the release project's Overview carries one is for D1, not 1.2.0.
13. **Flow zone descriptions in DSS.** These are not wiki articles but carry the same 1.1 text:
    - "Cohort SQL Scripts" (`IJ480y7`): mapping folder, `cohort_metadata`;
    - "Cohorts" (`UhRhvSG`): runtime recipes;
    - "Covariates: Demography" (`FEj187R`);
    - "Patient Covariates" (`PTAOC4z`): "one dataset per preset", stale after W4b.10.

    Revising them is a DSS change, to name in W5 with the wiki push.
14. *Decided 2026-12-03, then refined the same day: the data and informatics team is the only
    user; the extract is made accessible only to the analytic team granted access, never by the
    solution itself (preparation for the v2 governance framework); no access is granted in 1.2.* **Sharing the extract to Part 3** ([W4b for the owner](workplan.md#w4b-for-the-owner)). 22
    says "shared" only if the sharing is done in W5 or D1.
15. **Screenshots.** About 30 images are stale (Setup, flow, scenarios, dashboard). Take them in the
    owner's browser after W4b.10. Remove test cohorts 4 and 8 (`step3_quote_test.sql`,
    `part8_failing_build.sql`) first, or keep them out of frame. Screenshots of SynPUF figures are
    already in the wiki today; they show aggregates only, like the dashboard.
