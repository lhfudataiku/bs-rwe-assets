# v1.2 revision: owner decisions

> **Lifecycle:** Planning · **Part:** 2 · **Audience:** asset owner, solution developers and coding
> agents citing a decision from code · **Authority:** owner decisions of the v1.2 revision that do not
> meet the decision register's admission rule · **Update when:** the owner decides, revises or
> supersedes something in the revision.

Ids are flat and never renumbered ([ID scheme](README.md#id-scheme)). A revision is added to its
entry with its date; a replacement gets a new id and names the one it supersedes. Entries OD-01 to
OD-28 were moved verbatim from `solution-revision-plan.md` (now [`scope.md`](scope.md)) on
2026-11-30, where each is now a one-line link; entries for decisions made during a run summarize
the [record](records.md) they link to.

| Ids | Requirement |
| --- | --- |
| OD-01–OD-16, OD-32–OD-42, OD-45 | R3 characterization and dashboard |
| OD-17–OD-25, OD-44, OD-59, OD-60 | R9 patient-level covariates |
| OD-46–OD-49 | R3, R9 presets widened to FeatureExtraction's defaults |
| OD-26, OD-27 | R7 project variables |
| OD-28–OD-30 | R1, R2 registration and Setup |
| OD-31 | R1, R3 FeatureExtraction SQL |
| OD-43 | DSS changes |

## R3 characterization and dashboard (2026-11-24/25)

### OD-01 Reference group: the population

*2026-11-24 · R3 · from [plan](scope.md#r3-as-decided-owner-2026-11-24), decision 1*

**Reference group: the population.** The cohort is compared with the whole population, not with
"everyone else". The population is characterized once per import and shared by every cohort.
There is no per-cohort copy of the population.

Closed in the plan's open questions:

- [x] R3 design. Decided (owner, 2026-11-24): the population is the reference, FeatureExtraction's
  format and presets only, standardized differences added. See
  [R3 as decided](scope.md#r3-as-decided-owner-2026-11-24)

### OD-02 Format and definitions: FeatureExtraction's

*2026-11-24 · R3 · from [plan](scope.md#r3-as-decided-owner-2026-11-24), decision 2*

**Format and definitions: FeatureExtraction's.** The results are written as FeatureExtraction's
aggregated output:
- binary covariates: cohort, covariate, sum and average;
- continuous covariates: cohort, covariate, count, minimum, maximum, average, standard
  deviation, median and the 10th, 25th, 75th and 90th percentiles;
- `covariate_ref` and `analysis_ref`, with covariate ids as FeatureExtraction defines them.

### OD-03 Standardized differences against the population

*2026-11-24 · R3 · from [plan](scope.md#r3-as-decided-owner-2026-11-24), decision 3*

**Standardized differences are added.** Each cohort is compared with the population:
- binary: `(p1 − p2) / sqrt((p1(1−p1) + p2(1−p2)) / 2)`;
- continuous: `(m1 − m2) / sqrt((s1² + s2²) / 2)`.

### OD-04 Covariates: FeatureExtraction presets only

*2026-11-24 · R3 · from [plan](scope.md#r3-as-decided-owner-2026-11-24), decision 4*

**Covariates: FeatureExtraction presets only.** No hand-built covariates and no after-index views
on the dashboard.

Revised (owner, 2026-11-25), from the plan's R3 figure mapping:

- **Charlson: the preset's rules.** Today's "at least 2 occurrences" rule and post-index eras go,
  as decision 4 rules out hand-built covariates. Scores fall for cohorts with single-era diagnoses
  and rise for none.

### OD-05 The population

*2026-11-24 · R3 · from [plan](scope.md#r3-as-decided-owner-2026-11-24), decision 5*

**The population** is every person with at least 365 days of observation. Their index date is one
year after the start of their first observation period, and the end is the end of that period,
so every long-term window is a full year.

Closed in the plan's open questions:

- [x] Population reference. Decided (owner, 2026-11-24): every person with at least 365 days of
  observation, indexed one year after the start of their first observation period (R3 decision 5)

### OD-06 Presets and windows

*2026-11-24 · R3 · from [plan](scope.md#r3-as-decided-owner-2026-11-24), decision 6* · revised by [OD-46](decisions.md#od-46-characterization-runs-featureextractions-defaults-plus-6)

**Presets and windows:**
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

Revised (owner, 2026-11-25), from the plan's R3 figure mapping:

- **Visits: long-term window only.** Decision 6 named VisitConceptCount "in the long-term window and
  any time prior", but FeatureExtraction has no any-time-prior visit preset (the visit presets are
  VisitCount and VisitConceptCount in the long, medium and short-term windows, 920–925). Only
  VisitConceptCountLongTerm (923) is used, which matches the other long-term presets. Decision 6 is
  updated.

Closed in the plan's open questions:

- [x] Presets and windows. Decided (owner, 2026-11-24): the proposal as written (R3 decision 6)

Revised 2026-11-30 by [OD-46](decisions.md#od-46-characterization-runs-featureextractions-defaults-plus-6): the list above becomes FeatureExtraction's 29 defaults plus 2, 8, 9, 10, 923 and 925. Any time prior stays dropped.

### OD-07 Prevalence by quarter and incidence by county stay

*2026-11-24 · R3 · from [plan](scope.md#r3-as-decided-owner-2026-11-24), decision 7* · revised by [OD-39](decisions.md#od-39-county-views-dropped-quarterly-deferred)

**Prevalence by quarter and incidence by county stay** as cohort-level views. They are not
covariates, and the v2.0 proposal keeps them too.

Revised 2026-11-26/27 by [OD-39](decisions.md#od-39-county-views-dropped-quarterly-deferred): the county views are dropped and quarterly prevalence is deferred.

Closed in the plan's open questions:

- [x] Prevalence by quarter and incidence by county. Kept as cohort-level views (owner, 2026-11-24;
  R3 decision 7)

### OD-08 Standardized differences between two cohorts

*2026-11-24 · R3 · from [plan](scope.md#r3-as-decided-owner-2026-11-24), decision 8*

**Standardized differences between two cohorts are added**, as well as against the population.

Closed in the plan's open questions:

- [x] Standardized differences between two cohorts. Added in 1.2 (owner, 2026-11-24; R3 decision 8).
  Computed on request, not precomputed (owner, 2026-11-24; R3 decision 9)

### OD-09 What is precomputed and what is computed on request

*2026-11-24 · R3 · from [plan](scope.md#r3-as-decided-owner-2026-11-24), decision 9*

**What is precomputed, and what is computed on request** (owner, 2026-11-24). Results that every
comparison reuses are precomputed, incrementally. A comparison between two chosen cohorts is
computed on request. The earlier draft precomputed every pair, which grows with the square of
the number of cohorts.

### OD-10 A requested comparison is computed by the webapp backend and cached

*2026-11-24 · R3 · from [plan](scope.md#r3-as-decided-owner-2026-11-24), decision 10*

**A requested comparison is computed by the webapp backend and cached** (owner, 2026-11-24;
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

Closed in the plan's open questions:

- [x] How 1.2 runs a requested comparison of two cohorts. A scenario with a cache (owner,
  2026-11-24; R3 decision 10), with no Setup section (R3 decision 11)

The scenario was dropped in the 2026-11-25 revision above: the webapp backend computes the pair.

### OD-11 Project Setup has no dashboard section

*2026-11-24 · R3 · from [plan](scope.md#r3-as-decided-owner-2026-11-24), decision 11*

**Project Setup has no dashboard section** (owner, 2026-11-24; R3 as first proposed). Neither
the dashboard nor the comparison is driven from Setup.

### OD-12 A code webapp requests comparisons

*2026-11-24 · R3 · from [plan](scope.md#r3-as-decided-owner-2026-11-24), decision 12*

**A code webapp requests comparisons** (owner, 2026-11-24). It selects the cohorts, has the pair
computed (decision 10), and is inserted into the dashboard as a webapp tile.

Closed in the plan's open questions:

- [x] Where the user asks for a comparison. A "Compare cohorts" code webapp, inserted into the
  dashboard (owner, 2026-11-24; R3 decision 12)

### OD-13 Cohort B defaults to the population

*2026-11-24 · R3 · from [plan](scope.md#r3-as-decided-owner-2026-11-24), decision 13*

**Cohort B defaults to the population** (owner, 2026-11-24). That pair is precomputed, so the
default never computes anything.

### OD-14 Characterization has its own Setup section

*2026-11-25 · R3 · from [plan](scope.md#r3-as-decided-owner-2026-11-24), decision 14*

**Characterization has its own Setup section** (owner, 2026-11-25), "Characterize Cohorts",
after "Build Cohorts", with its own button.
- "Build cohorts" no longer characterizes. Building stays one cohort at a time; characterizing
  is one set-based run over many cohorts.
- Its tile reuses the "Register cohorts" pattern (owner, 2026-11-25): a table of built
  cohorts with their status, an *In batch* tick to include a cohort and a *Replace* tick to
  redo one, checked and saved as a batch, then run by the section's button.
- Cohorts not yet characterized are ticked *In batch* by default, so one click still
  characterizes everything new, across several build batches.

### OD-15 A characterized cohort is never recomputed without an explicit request

*2026-11-25 · R3 · from [plan](scope.md#r3-as-decided-owner-2026-11-24), decision 15*

**A characterized cohort is never recomputed without an explicit request** (owner,
2026-11-25). As with registering an existing id, a characterized cohort ticked *In batch* is
refused unless *Replace* is ticked too. Rebuilding a cohort or re-importing the data marks its
characterization out of date in the tile but leaves it as it is.

### OD-16 Minimum cell count of 5

*2026-11-25 · R3 · from [plan](scope.md#r3-as-decided-owner-2026-11-24), decision 16*

**Minimum cell count of 5** (owner, 2026-11-25). No binary covariate held by 1 to 4 people is
stored or shown. It is a privacy rule, as in OHDSI's tools, not a way to save space.
- On SOL (1K) about half the group covariates were held by fewer than 5 people. At 2.3M almost
  none are: the 8,251 condition concepts in `condition_era` give about 9,800 condition groups
  and about 2,400 drug groups (FeatureExtraction's filter applied to the 1K ratios), and only 126
  concepts are held by fewer than 5 people. Expect about 12,000 rows per cohort and per table
  there, about 600,000 at 50 cohorts: a few tens of MB.
- Readability is the dashboard's job (part 6): rank by absolute standardized difference, show
  the top covariates, filter by prevalence. The run time at 2.3M, not storage, is the open risk,
  measured in stage 5 before any trimming is considered.

Revised 2026-11-27: the 2.3M run time is measured in D1, not stage 5 ([OD-41](decisions.md#od-41-23m-timing-deferred-to-d1)). Pairs no longer read
censored rows as 0: they leave out a row whose side is censored ([OD-42](decisions.md#od-42-censored-covariates-hidden-everywhere)).
- "Characterize cohorts" computes each cohort's balance against the population from the full
  aggregates, then deletes the stored binary rows under 5. A balance row is kept only when each
  side has 0 or at least 5 people.
- A pair requested later reads the censored rows, so a covariate under 5 on one side counts as 0
  there: the difference is approximate by at most 4 people's worth of prevalence on that side.
- Continuous covariates (11 per cohort) are kept whole.

## R9 patient-level covariates (2026-11-26)

### OD-17 A separate function, `extract_patient_covariates`

*2026-11-26 · R9 · from [plan](scope.md#r9-patient-level-covariates), decision 1*

**A separate function, `extract_patient_covariates`,** run on request for the cohorts a study
needs, never as part of characterization.

### OD-18 Option A for 1.2: it runs in SOL

*2026-11-26 · R9 · from [plan](scope.md#r9-patient-level-covariates), decision 2*

**Option A for 1.2: it runs in SOL**, in its own zone "Patient Covariates", and its outputs are
shared to Part 3. A study extraction application owned by the data team (option C) is reserved
for v2.0 ([proposal](../proposal-v2-cohort-workbench.md#study-extraction-option-c)). The boundary
between Part 2 and Part 3 is to be discussed with the team; nothing goes to the decision
register before that.

### OD-19 One row per cohort entry

*2026-11-26 · R9 · from [plan](scope.md#r9-patient-level-covariates), decision 3*

**One row per cohort entry**, not per person: the study decides first entry or all entries.

### OD-20 No minimum cell count for the extract

*2026-11-26 · R9 · from [plan](scope.md#r9-patient-level-covariates), decision 4*

**No minimum cell count.** Decision 16 applies to aggregates shown or stored for review only.
The extract stays internal; the SYNPUF rules are unchanged.

### OD-21 Geolocation is not a preset

*2026-11-26 · R9 · from [plan](scope.md#r9-patient-level-covariates), decision 5*

**Geolocation is not a preset.** `person_location_joined` stays outside FeatureExtraction.

### OD-22 Presets: today's 11, fixed

*2026-11-26 · R9 · from [plan](scope.md#r9-patient-level-covariates), decision 6*

*Superseded 2026-11-30 by [OD-46](decisions.md#od-46-characterization-runs-featureextractions-defaults-plus-6) and [OD-47](decisions.md#od-47-the-extract-runs-the-analyses-chosen-for-its-batch).*

**Presets: today's 11, fixed.** The extraction uses the 11 presets of R3 decision 6, as
characterization does. Choosing presets, for characterization or extraction, is reserved for
v2.0.

### OD-23 One output dataset per preset

*2026-11-26 · R9 · from [plan](scope.md#r9-patient-level-covariates), decision 7*

*Superseded 2026-11-30 by [OD-48](decisions.md#od-48-one-output-dataset-per-domain-each-built-by-its-own-recipe).*

**One output dataset per preset.** An extract holds thousands of covariates, so each preset
gets its own dataset, which analysts find by name. Characterization keeps its single
`covariate` and `covariate_continuous` tables, since only the dashboard reads them.

### OD-24 Its own reference dataset

*2026-11-26 · R9 · from [plan](scope.md#r9-patient-level-covariates), decision 8*

**Its own reference dataset.** The extract does not use `covariate_ref` or `analysis_ref`. It
writes its own reference, so it can be shared to the analytic team with the covariates, and it
names only covariates found in extracted cohorts.

### OD-25 Setup: its own part

*2026-11-26 · R9 · from [plan](scope.md#r9-patient-level-covariates), decision 9*

**Setup: its own part,** designed like "Cohort Characterization" and "Characterize Cohorts": a
part heading **Patient Covariates** and a section "Extract Patient Covariates".

## Decided during the run (2026-11-20 to 2026-11-27)

### OD-26 `condition_count_for_charlson_score` dropped

*2026-11-23 · R7 · from [plan](scope.md#r7-project-variables)*

**Decided 2026-11-23 (owner).** `condition_count_for_charlson_score` is unused: the Charlson recipes do
not read it. It is dropped with the other unused keys.

Closed in the plan's open questions:

- [x] `condition_count_for_charlson_score`: wire into the Charlson logic or drop. Dropped (owner,
  2026-11-23; R7)

### OD-27 Values stay in project variables

*2026-11-23 · R7 · from [plan](scope.md#r7-project-variables)*

Values stay in the project's variables (owner, 2026-11-23). The library holds the reader and the
contract of keys, not the values: Setup writes `local`, and `${...}` in recipes and scenarios
resolves only project variables.

### OD-28 Metadata CSV dropped

*2026-11-23 · R2 · from [plan](scope.md#r2-cohort-registration-ticket-2)*

Dropped: no hidden bulk-import path. `tools/register_cohorts.py` registers a library from a
metadata CSV.

Asked in R2:

**Open question.** Keep the CSV as a hidden bulk-import path feeding the same validation, or drop it.
Recommendation: drop it; the 45-cohort demo library can be registered once by a helper script in
`tools/`.

Closed in the plan's open questions:

- [x] Keep the metadata CSV as a hidden bulk-import path, or drop it. Dropped (owner, 2026-11-23);
  `tools/register_cohorts.py` registers a library from a metadata CSV (R2)

### OD-29 Cohort id 0 accepted

*2026-11-23 · R2 · [record](records.md#w1w3-foundation-cohort-build-and-setup-steps-13)*

Cohort ids are whole numbers, 0 or more, because the 45-cohort demo library uses id 0. Recorded
as a deviation from R2's text during step 2.

### OD-30 Setup revision of 2026-11-24

*2026-11-24 · R1, R2 · [record](records.md#w1w3-foundation-cohort-build-and-setup-steps-13)*

After the owner's review of the step 3 Setup: table naming offers four choices (Atlas
placeholders, plain names, one prefix, a custom mapping table stored as
`cohort_script_table_map`) in its own section "Cohort Script Table Naming" after Cohort
Ingestion; and the wording uses three verbs: scripts are *uploaded*, a batch is *registered*, then
*written* to cohort definition, and cohorts are *built*.

### OD-31 FeatureExtraction keeps the `@cdm_database_schema` token

*2026-11-25 · R1, R3 · [record](records.md#w41-rendering-toolchain-step-4-part-1)*

FeatureExtraction's rendered SQL keeps `@cdm_database_schema.<table>` as one fixed token,
resolved to the project's OMOP datasets. R1's table-naming setting describes only the uploaded
cohort scripts and does not apply to it. Customised schemas never reach the SQL: each token
becomes the dataset's resolved name. Also stated in the plan's
[R3 design](scope.md#r3-dashboard-for-all-cohorts-ticket-3).

### OD-32 Page 1 reads flow-built tables

*2026-11-26 · R3 · [record](records.md#w46-dashboard-and-the-tmp-round-trip-step-4-part-6-stages-4-and-5)*

Dashboard page 1 reads tables the flow builds from the precomputed characterization; nothing
creates datasets from the webapp backend. Partly superseded by [OD-38](decisions.md#od-38-page-2-reads-the-display-copy-rebuilt-after-each-pair) for page 2.

### OD-33 Result tables get upper-case DSS schemas

*2026-11-26 · R3 · [record](records.md#w46-dashboard-and-the-tmp-round-trip-step-4-part-6-stages-4-and-5)*

The characterization's result tables (`covariate`, `covariate_continuous`, `covariate_ref`,
`analysis_ref`, `characterization_log`, `covariate_balance`) get upper-case DSS schemas, as
Snowflake stores their unquoted columns, so SQL that DSS generates on them finds the columns.

### OD-34 Insights built as dataset charts

*2026-11-26 · R3 · [record](records.md#w46-dashboard-and-the-tmp-round-trip-step-4-part-6-stages-4-and-5)*

An insight on one dataset is built as a chart in that dataset's Charts tab, then published. KPI
figures use chart custom aggregations, not new flow columns; the flow changes only for data no
single dataset holds.

### OD-35 No box plots

*2026-11-26 · R3 · [record](records.md#w46-dashboard-and-the-tmp-round-trip-step-4-part-6-stages-4-and-5)*

DSS's box-plot chart needs rows, which the display datasets do not hold, and a static figure
cannot follow the cohort filter. The statistics tables carry the distributions.

### OD-36 Page 1 runs in-database

*2026-11-26 · R3 · [record](records.md#w46-dashboard-and-the-tmp-round-trip-step-4-part-6-stages-4-and-5)*

Every chart and KPI on page 1 runs on the SQL engine over the whole table. The dataset table
`Tuy4BOP`, which read only the first 10,000 rows, is replaced by the pivot table `1BC5xDO`.

### OD-37 A page's filter source is a dataset no tile on it reads

*2026-11-27 · R3 · [record](records.md#w46-dashboard-and-the-tmp-round-trip-step-4-part-6-stages-4-and-5)*

A dashboard tile fails when it reads its filter panel's own source dataset. Each page's filter
takes its values from a dataset no tile on that page reads; page 1's is `cohort_filter`.

### OD-38 Page 2 reads the display copy, rebuilt after each pair

*2026-11-27 · R3 · [record](records.md#w46-dashboard-and-the-tmp-round-trip-step-4-part-6-stages-4-and-5)*

Page 2's tables read `covariate_balance_display`, not raw `covariate_balance`, so the webapp
rebuilds the display copy after writing a requested pair and before it reports done.
Supersedes the page 2 part of [OD-32](decisions.md#od-32-page-1-reads-flow-built-tables).

### OD-39 County views dropped, quarterly deferred

*2026-11-26/27 · R3 · [record](records.md#w46-dashboard-and-the-tmp-round-trip-step-4-part-6-stages-4-and-5)*

The county incidence views are dropped. Quarterly prevalence is deferred to a change of the
characterization recipe, with no tile in 1.2 (open as Q3). Revises [OD-07](decisions.md#od-07-prevalence-by-quarter-and-incidence-by-county-stay).

### OD-40 Rounding differences between dialects accepted

*2026-11-27 · R3 · [record](records.md#w46-dashboard-and-the-tmp-round-trip-step-4-part-6-stages-4-and-5)*

The rendered SQL stays exactly SqlRender's output. The resulting differences are accepted:
about 10⁻⁵ on a binary standardized difference and up to about 0.1% on a count covariate on
Redshift; Databricks stores 32-bit `FLOAT`.

### OD-41 2.3M timing deferred to D1

*2026-11-27 · R3 · [record](records.md#w46-dashboard-and-the-tmp-round-trip-step-4-part-6-stages-4-and-5)*

No project reads `DEMO_SF_PREP_OMOP_2M3` with this flow yet; the 2.3M run time is measured
when D1 makes the demo copy from this branch.

### OD-42 Censored covariates hidden everywhere

*2026-11-27 · R3 · [record](records.md#w48-verification-step-4-part-8)*

A binary covariate held by 1 to 4 people on a side is left out of every balance, requested
pairs included. Each run records the ids it trims in `covariate_censored`. This removes the
approximation [OD-16](decisions.md#od-16-minimum-cell-count-of-5) accepted for pairs.

### OD-43 No separate bundle export

*2026-11-23, 2026-11-27 · [record](records.md#w1w3-foundation-cohort-build-and-setup-steps-13)*

No bundle export is made before a DSS change; the owner leaves backups to the project macro
test. Definitions are saved outside the repo before a retirement ([W4.7 record](records.md#w47-retirement-step-4-part-7)).

### OD-44 `DEMO_SF_RWE` keeps the 5 tables in 1.2

*2026-11-26 · R9* · replaced by [OD-60](decisions.md#od-60-the-part-3-covariate-zones-leave-the-solution-a-part-3-baseline-project-rebuilt-on-23m-owns-them) (2026-12-02)

`DEMO_SF_RWE` keeps reading the 5 hand-built tables in 1.2, unchanged. Moving it to the
`patient_cov_` datasets is Part 3 work after 1.2 (open as Q4). Stated in the plan's
[R9 design](scope.md#r9-patient-level-covariates) and its
[Part 2/3 boundary analysis](scope.md#part-23-boundary-and-replacing-the-5-tables-analysis-2026-11-30).

### OD-45 Statistics cards become charts and dataset tables

*2026-11-20 · R3 · [record](records.md#w0-spike-step-0)*

Dashboard filters do not reach statistics cards, which keep their own sample. Distributions
are shown as charts and frequency tables as dataset-table tiles.

Closed in the plan's open questions:

- [x] If dashboard filters do not reach statistics cards: charts or a summary table instead. They do not
  (spike, 2026-11-20): charts for the distributions, dataset-table tiles for the frequency tables (R3)

## Presets widened (2026-11-30)

### OD-46 Characterization runs FeatureExtraction's defaults plus 6

*2026-11-30 · R3, R9 · owner* · revises [OD-06](decisions.md#od-06-presets-and-windows), supersedes [OD-22](decisions.md#od-22-presets-todays-11-fixed)

**The analysis set is 35:** FeatureExtraction 3.14.0's 29 default analyses, the 5 non-default ones
v1.2 already ran (2 age, 8 prior and 9 post observation time, 10 time in cohort, 923 visit concept
count long term) and 925 (visit concept count, 30 days before index), which `DEMO_SF_RWE`'s
propensity model needs. Characterization runs all 35 for every cohort and the population. Any time
prior stays dropped (OD-06). Six of the 35 (710, 712, 714, 716, 806, 808) are empty on SYNPUF and
stay in the set, so a site with those data gets them. Consequence: `procedure_occurrence`,
`device_exposure`, `measurement` and `observation` become mandatory tables.
[Scope](scope.md#covariate-presets).

### OD-47 The extract runs the analyses chosen for its batch

*2026-11-30 · R9 · owner* · supersedes [OD-22](decisions.md#od-22-presets-todays-11-fixed)

**An extract runs the analyses chosen for its batch,** out of the 35 of OD-46; characterization
always runs all of them. *Replace* applies per cohort and analysis.

Revised (owner, 2026-11-30): **the analyses are chosen in Setup with one native tile per domain**,
like "Select OMOP CDM standard tables to import": a multi-select of the domain's analyses that saves
the local variable `extraction_analyses_<domain>` on change. Since those tiles save at once, "Save
batch" copies the nine selections into `extraction_submission`; the recipes run from that copy, and
the log records it per cohort. Defaults: [OD-49](decisions.md#od-49-default-selection-the-part-3-set).

### OD-49 Default selection: the Part 3 set

*2026-11-30 · R9 · owner* · closes Q5

Each domain tile's default ticks give the Part 3 set: 1, 2, 9 (demographics), 210 (condition),
410 (drug), 901 (risk score), 923 and 925 (visit). The procedure, device, measurement and observation
tiles start empty.

### OD-48 One output dataset per domain, each built by its own recipe

*2026-11-30 · R9 · owner* · supersedes [OD-23](decisions.md#od-23-one-output-dataset-per-preset)

**One output dataset per domain**, nine in all (demographics, condition, drug, procedure, device,
measurement, observation, risk score, visit), each written by its own recipe. With 35 analyses, one
dataset per analysis would fill the flow with mostly empty datasets; one per domain reads well in the
flow, and DSS builds the nine recipes in parallel. Each row carries its `analysis_id`.

### OD-50 `concept_relationship` becomes a mandatory vocabulary table

*2026-11-30 · R9 · owner* · closes Q7

Analysis 902 (DCSI) reads `concept_relationship` (found in W4b.7). It joins `concept` and
`concept_ancestor` in `MANDATORY_VOCABULARY`, and every prep project imports it. 902 stays in the
set of OD-46. The prep projects' change is a Part 1 change, named project by project for the owner's
approval before it runs; the solution side is W4b.9.

### OD-51 One person-mode file per analysis

*2026-11-30 · R9 · owner* · from [W4b.7](records.md#w4b7-render-and-measure-the-35-analyses)

**The extract's SQL is one FeatureExtraction person-mode file per analysis** (`person/<analysis_id>/`,
35 per dialect), not one per domain. Each domain recipe runs the files of its chosen analyses one
after another in its session and writes them to its domain dataset (OD-48 unchanged). A domain file
shares nothing between its analyses beyond 4 setup statements, so the split loses nothing; unchosen
analyses then cost nothing (Part 3 default set on 1K: 53 s summed, 24 s the longest recipe, against
123 s and 64 s with domain files). Each file has one scratch table, `cov_1`.

## W4b.8 owner decisions (2026-12-01)

### OD-52 Part 3 keeps its vocabulary reads and pivots per domain

*2026-12-01 · R9 · owner* · closes Q6

When `DEMO_SF_RWE` reads the domain datasets (when stays Q4):

- **It keeps reading `concept` and `concept_ancestor`** for its hierarchy-level and ATC-class
  filters. `patient_cov_ref` keeps its columns: no hierarchy level or concept class.
- **One pivot recipe per domain dataset**, not one per analysis.
- **The new analyses are evaluated for the propensity model** (212, 412, 413, 502/504, 902–904 and
  the others now available) against its current features; which enter is decided by that
  evaluation, with Q4.

### OD-53 710 and 712 kept, their 1K rows documented

*2026-12-01 · R9 · owner* · from [W4b.7](records.md#w4b7-render-and-measure-the-35-analyses)

**710 and 712 stay in the 35 and in the measurement tile's defaults**, unchanged. On 1K every
measurement has `range_low = range_high = 0` and no value, so each gets a spurious "within normal
range" row; on 100K they are empty. This is documented where the analyses are chosen (the section
text of "Choose Patient Covariates") and in the wiki, not filtered in the SQL.

### OD-54 A tenth recipe writes `patient_cov_ref` and `patient_cov_log`

*2026-12-01 · R9 · owner* · replaced by [OD-58](decisions.md#od-58-each-domain-recipe-logs-its-own-runs-stack-recipes-make-the-reference-and-the-log)

The nine domain recipes write only their own domain dataset. **A tenth recipe, after the nine,
writes `patient_cov_ref` and `patient_cov_log`**, so each dataset has one writer, as DSS expects. It
reads the nine datasets and the saved batch; the scenario clears the batch after it succeeds.

### OD-55 The dashboard's covariate tables show all 35 analyses

*2026-12-01 · R9 · owner*

**The 24 new analyses appear in the dashboard's covariate tables**, alongside the 11 of today.
The charts are not extended for them.

### OD-56 Each domain recipe writes its own covariate reference

*2026-12-01 · R9 · owner* · from W4b.9, completes [OD-54](decisions.md#od-54-a-tenth-recipe-writes-patient_cov_ref-and-patient_cov_log)

FeatureExtraction names the covariates in the domain recipe's own session (its `cov_ref` scratch
table), which is gone when the tenth recipe runs. **Each domain recipe has a second output,
`patient_cov_ref_<domain>`**, which gains the names of the covariates it writes. The tenth recipe,
`record_patient_covariates`, rebuilds `patient_cov_ref` from the nine, each row naming its domain
dataset. Every dataset keeps one writer and the lineage is visible; the zone holds nine small
datasets more.

### OD-57 A cohort characterized with other analyses is ticked with Replace

*2026-12-01 · R3, R9 · owner* · from W4b.9

`characterization_log` records the analysis set each run used (`analysis_set`: FeatureExtraction's
version and the analysis ids). A cohort characterized with another set, as every cohort before the
35, shows **Analyses changed since characterized** and is ticked *In batch* and *Replace* by default,
so one run brings every cohort onto the 35. The population is redone in the same case.

### OD-58 Each domain recipe logs its own runs; Stack recipes make the reference and the log

*2026-12-02 · R9 · owner* · from W4b.10, replaces [OD-54](decisions.md#od-54-a-tenth-recipe-writes-patient_cov_ref-and-patient_cov_log)
and the record part of [OD-56](decisions.md#od-56-each-domain-recipe-writes-its-own-covariate-reference)

The tenth recipe, `record_patient_covariates`, read each domain's outcome back from DSS's last
build: more code than the job needs. **Each domain recipe writes three outputs**:
`patient_cov_<domain>`, `patient_cov_ref_<domain>` (each row naming its domain dataset) and
`patient_cov_log_<domain>`, one row per cohort and run, SUCCESS with its entries and rows written or
FAILED with the error, written as `characterize_cohorts` writes `characterization_log`. **Two Stack
recipes**, `stack_patient_cov_ref` and `stack_patient_cov_log`, make `patient_cov_ref` and
`patient_cov_log` from the nine; the scenario builds them in a step that runs always.

**Nothing clears the saved batch.** An analysis of a saved entry is pending until its domain logs
SUCCESS for it at or after the entry was saved; an entry with nothing pending has expired. A run
after a failure redoes only the domains that failed. An analysis counts as extracted once a SUCCESS
row of its domain lists it; the tile shows *Extraction failed* while any domain's latest run for the
cohort failed. A domain recipe that dies before it can write (its Python environment, say) leaves
no row: its analyses stay pending and the job log has the reason.

### OD-59 `DEMO_SF_RWE` stays the baseline; W4b checks coverage only; Part 3 is revised as a new project

*2026-12-02 · R9 · owner* · settles [OD-44](decisions.md#od-44-demo_sf_rwe-keeps-the-5-tables-in-12)'s
follow-up and replaces Q4

`DEMO_SF_RWE` is kept unchanged as the baseline. W4b only checks that the domain datasets cover
every feature its current models use (W4b.13). Moving Part 3 to the domain datasets is a Part 3
revision, scoped separately and built as a new project, so the baseline project is never rewired.
That revision decides which analyses enter its models, as [OD-52](decisions.md#od-52-part-3-keeps-its-vocabulary-reads-and-pivots-per-domain)
requires.

### OD-60 The Part 3 covariate zones leave the solution; a Part 3 baseline project rebuilt on 2.3M owns them

*2026-12-02 · R9 · owner* · replaces [OD-44](decisions.md#od-44-demo_sf_rwe-keeps-the-5-tables-in-12);
refines [OD-59](decisions.md#od-59-demo_sf_rwe-stays-the-baseline-w4b-checks-coverage-only-part-3-is-revised-as-a-new-project)

Nothing in the solution reads the zones "Covariates: Clinical Concepts" and "Covariates: Demography".
Their five tables are hand-built inputs of `DEMO_SF_RWE` alone, and W4b.13 showed that the domain
datasets cover every feature its models use. Decisions:

- **1.2 drops both zones** (W4b.14), with their scenario "Build Covariate Datasets" and the steps
  that name them. The release notes say that the five tables are removed.
- **The baseline is rebuilt, not the production snapshot.** A new Part 3 baseline project, a copy
  of `DEMO_SF_RWE` with a key named by the owner, recreates the two zones from W4b.14's backup. It
  reads `DEMO_SF_PREP_OMOP_2M3` and takes `cohort` and `cohort_definition` from `DEMO_SF_RWD`. It
  retrains both models with the same specifications and builds the Cox report in the flow. On the
  same data and cohorts as the Part 3 revision, the only difference left is the method. It replaces
  D2's repoint of `DEMO_SF_RWE`.
- **The production snapshot is a historical reference.** Production's `DEMO_SF_RWE` cannot be
  rebuilt: production `DEMO_SF_RWD`'s five source tables are gone, and its `visit_occurrence_db` is
  fanned out. Its figures are recorded in W4b.14 before anything is dropped.

## Register candidates

For the owner: these are contracts between projects and costly to reverse, so they may meet the
[decision register](../decisions/DECISION_REGISTER.md)'s admission rule. Nothing is added there
before the team discussion of the Part 2/3 boundary (Q2).

- **FeatureExtraction's aggregated result format** ([OD-02](decisions.md#od-02-format-and-definitions-featureextractions)) as the contract between 1.2,
  the demo copy and v2.0: v2.0 changes only what fills those tables.
- **The 5 person-level tables** ([OD-44](decisions.md#od-44-demo_sf_rwe-keeps-the-5-tables-in-12)) as the contract with `DEMO_SF_RWE`, until it
  moves to the `patient_cov_` datasets.
