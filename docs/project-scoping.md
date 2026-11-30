# RWD Cohort Discovery — Project Scoping

Sep 23, 2026 · @Li-Heng Fu

> **Lifecycle:** Canonical · **Part:** all · **Audience:** asset owners, account team, solution and RWE leads ·
> **Authority:** what the revision covers, why, and for whom · **Update when:** scope, personas,
> owners or success criteria change.

## Context and problem

The RWD/RWE assets on the design instance have drifted apart: the released solution is on v1.1, the Snowflake demo suite is on v1.0, and three of the seven SYNPUF OMOP data prep projects fail the v1.1 schema check.

- **Released solution.** `SOL_RWD_COHORT_DISCOVERY` runs v1.1 (library branch `v1-1-1`). It is wired to `SYNPUFOMOP1KDATAPREPRWDV11` and every mapped table passes the schema check. Its datasets are currently reset to local filesystem storage.
- **Snowflake demo suite (v1.0).** `DEMO_SF_OMOP2M_DATAPREP` → `DEMO_SF_RWD` → `DEMO_SF_RWE`. The prep project's exported tables store dates as the legacy DSS `date` type, so 13 of 15 mapped tables fail the v1.1 check. `DEMO_SF_RWE` has no solution variables set and lists 9 datasets that no longer exist.
- **Data prep sprawl.** Seven SYNPUF OMOP prep projects cover 1K, 100K and 2.3% samples across S3, Snowflake, Redshift and Databricks. They follow at least two different workflows, and several are copies of each other.
- **Duplicate solution.** `DEMO_DB_RWD2` is a copy of the solution with a 45-script cohort library. It points at a prep project that no longer exists, and its Snowflake tables have been dropped.
- **No index.** Nothing on the instance says which project is canonical, who owns it, or which persona it serves.

## Scope overview

The revision keeps the three-part structure the Snowflake demo suite wiki already uses ("RWD/RWE Solution Demo Assets"), rebuilds each part on v1.1, and adds one index across all of them.

| Part | What it delivers | DSS projects (target) | Primary personas |
| --- | --- | --- | --- |
| 1. OMOP Data Foundation | Harmonised SYNPUF OMOP CDM input tables that pass the v1.1 schema check, in three sample sizes and four storage variants | 3 S3 canonical projects (1K, 100K, 2.3M) + 3 connection variants (1K Snowflake / Databricks / Redshift) + 1 variant for the demo suite (2.3M Snowflake, `DEMO_SF_PREP_OMOP_2M3`) | Solution developer, QA / test engineer, demo installer |
| 2. RWD Cohort Discovery | The released solution: cohort repository, clinical covariates, cohort features, cohort dashboard | `SOL_RWD_COHORT_DISCOVERY` (release) + `DEMO_SF_RWD` (demo, upgraded to v1.1) | Biomedical informaticist, clinical researcher |
| 3. Real World Evidence | A worked RWE study (LEGEND-HTN replication: ACEi first-line survival analysis) built on Part 2 outputs | `DEMO_SF_RWE` | Epidemiologist / HEOR researcher, account team |
| Cross-cutting: Index & docs | One registry of every RWD/RWE project, generated lineage and schema indexes, standard wiki and doc headers | `bs-rwe-assets` repo + DSS wiki | All of the above, plus the asset owner |

```mermaid
flowchart LR
  RAW[SYNPUF raw files<br/>+ Athena vocabularies] --> S3[Part 1: S3 canonical<br/>1K / 100K / 2.3M]
  S3 --> VAR[Part 1: connection variants<br/>SF / DB / RS]
  VAR --> SOL[Part 2: SOL_RWD_COHORT_DISCOVERY<br/>release, dev and test]
  VAR --> DRWD[Part 2: DEMO_SF_RWD<br/>demo, 2.3M on Snowflake]
  DRWD --> RWE[Part 3: DEMO_SF_RWE]
  IDX[Index & docs] -.-> S3
  IDX -.-> SOL
  IDX -.-> RWE
```

Data flows left to right. Each part consumes the part before it only through shared datasets; nothing downstream reads the raw files.

**In scope:** the 7 SYNPUF OMOP prep projects, the solution, the Snowflake demo suite, `DEMO_DB_RWD2` (retirement), and the column-case behaviour of `sync_omop_datasets`.

**Out of scope:** `SYNTHEA1KOMOP`, `SYNPUF` (workshop), `COHORTICULTURE`, new solution features, publishing to the Business Solutions Store, and deploying the demo suite to the automation node (it needs someone with authority to deploy there).

## Part 1 — OMOP Data Foundation

Part 1 replaces seven overlapping prep projects with three canonical S3 projects, three thin connection variants and one for the demo suite, all passing the v1.1 schema check.

**Scope**

- **Canonical layer (S3, `dataiku-managed-storage`).** One project per sample size: 1K, 100K and 2.3M persons. Each one ingests raw SYNPUF OMOP files plus Athena vocabularies, then normalises and harmonises them into the 15 OMOP tables the solution reads (13 standard + `concept`, `concept_ancestor`).
- **Workflow reuse.** The 1K and 100K projects follow the `SYNPUFOMOP1KDATAPREPRWDV11` pattern: uploaded or S3 files → prepare → S3. The 2.3M project follows `SYNPUFOMOP23DATAPREPARATION`: download lzo archives → Python decompress per part → stack → prepare → S3.
- **Harmonisation contract.** Column names lowercase and types matching `CDM_SCHEMA` in `solution/schema/cdm_schema.py` (moved from `dataiku/bs-rwd-cohort-discovery` in Workstream E1). In particular: `dateonly` for OMOP DATE, `datetimenotz` for DATETIME, `int` for ids and concept ids. No legacy `date` type anywhere.
- **Database projects.** The 1K connection variants are sync-only projects that share in the canonical S3 tables and write them to one database (DEC-RWD-002). The demo suite's 2.3M Snowflake set is built the same way from the 2.3M canonical project, so the demo suite needs that project at build time ([DEC-RWD-006](decisions/DECISION_REGISTER.md#dec-rwd-006--the-demo-suites-23m-prep-project-is-a-sync-only-variant-of-prep_rwd_s3_2m3), superseding DEC-RWD-004's full copy):

| Project | Source | Target connection | Purpose |
| --- | --- | --- | --- |
| 1K Snowflake variant | 1K S3 (shared, synced) | Snowflake | Solution development and CI-style regression |
| 1K Databricks variant | 1K S3 (shared, synced) | Databricks | Dialect test for the Databricks SQL templates |
| 1K Redshift variant | 1K S3 (shared, synced) | `redshift-solutions` | Dialect test for the Redshift SQL templates |
| `DEMO_SF_PREP_OMOP_2M3` | 2.3M S3 (sync-only variant) | Snowflake | Demo suite input and performance testing |

**Business value**

- Cuts demo and test setup from a manual, multi-day data-prep exercise (see the installation manual's step 2) to repointing one project variable.
- One schema contract means a failed solution run is a solution bug, not a data bug. Today 3 of 7 prep projects fail the v1.1 check.
- Three sizes let the team test behaviour (1K, seconds), scale (100K) and realistic demo volumes (2.3M) on the same code path.

**Personas served**

- *Solution developer:* needs a fast, trustworthy 1K input on every supported connection.
- *QA / test engineer:* needs the same data on SF, DB and RS to compare outputs across dialects.
- *Demo installer (account team):* needs a ready 2.3M Snowflake input and must not redistribute it (SYNPUF licence restriction in the manual).

**Owner:** Data foundation owner (to be named). They are accountable for the schema contract and for rebuilding the variants when the canonical layer changes, and for applying 2.3M canonical changes to `DEMO_SF_PREP_OMOP_2M3`.

One naming fix belongs here: the `_2_3_pc` / "2.3%" projects actually hold 2,326,856 persons, i.e. the full \~2.3M DE-SynPUF, and `DEMO_SF_OMOP2M_DATAPREP` calls the same data "2M".

## Part 2 — RWD Cohort Discovery

Part 2 is the released v1.1 solution plus one v1.1 demo instance on Snowflake; the revision changes its inputs, its import function, its Project Setup and the repository its code lives in, not its features.

**Scope**

- `SOL_RWD_COHORT_DISCOVERY` stays the release reference. Its code moves into this repo and its Project Setup errors are fixed. It is tested against every SQL `PREP_RWD_*` variant (1K Snowflake, Databricks and Redshift) before each release, and stays on the 1K Snowflake variant for development.
- `DEMO_SF_RWD` (v1.0 today, library branch `revise-get-sql-table-path`) is recreated as a copy of the latest released solution, configured through Project Setup to read `DEMO_SF_PREP_OMOP_2M3`. Its work starts only after the solution revision.
- The 45-script cohort library now in `DEMO_DB_RWD2` (hypertension treatments, CV outcomes, 36 condition and drug features) moves into `DEMO_SF_RWD`, because Part 3 needs those cohorts.
- `sync_omop_datasets` keeps its uppercase column normalisation (the test shows it is still required) but gets its silent-failure bugs fixed. Details are in the migration plan.

**Business value**

- Turns Atlas cohort SQL into a governed, reusable cohort repository (`cohort`, `cohort_definition`), so phenotypes are validated once and reused across studies.
- Gives clinical stakeholders a no-code dashboard (incidence, prevalence, demographics, Charlson score, condition, drug and visit covariates) to validate a cohort before any study starts.
- A v1.1 demo on 2.3M persons shows realistic cohort sizes, e.g. 188,113 patients with an inpatient heart-failure event in the last `DEMO_DB_RWD2` build.

**Personas served** (from the solution wiki's "key beneficiaries")

- *Biomedical informaticist:* ingests Atlas scripts and cohort metadata, runs the cohort pipeline, owns phenotype quality.
- *Clinical researcher:* reviews and validates cohorts in the dashboard.
- *Epidemiologist / HEOR researcher:* consumes the cohort repository and covariates downstream (Part 3).

**Owner:** Solution owner (to be named). They are accountable for the solution code in the solution repo (`dataiku/bs-rwd-cohort-discovery`), the library branch pinned in each project, and release testing on all three dialects.

**Covariate presets: what v1.2 runs, and what FeatureExtraction's defaults would cost** (2026-11-30)

v1.2 characterizes cohorts and extracts patient-level covariates with 11 of FeatureExtraction
3.14.0's 118 prespecified analyses, a fixed set ([R3 decision 6, R9 decision 6](solution_v1-2/solution-revision-plan.md#r9-patient-level-covariates)).
Choosing presets is reserved for v2.0. Windows: long term is the 365 days before index, medium 180,
short 30. Analyses FeatureExtraction switches on by default are marked **(default)**.

| Domain | In v1.2 | Not in v1.2 |
| --- | --- | --- |
| Demographics | 1 gender **(default)**, 2 age, 3 age group **(default)**, 4 race **(default)**, 8 prior observation, 9 post observation, 10 time in cohort | 5 ethnicity, 6 index year, 7 index month **(default)**; 11 index year-month, 12 care site |
| Condition occurrence | — | 101–104 by window; 105–108 primary inpatient diagnosis by window |
| Condition era | — | 201–204 by window, 205 overlapping, 206–208 era start by window |
| Condition group era | 210 long term **(default)** | 212 short term **(default)**; 209 any time prior, 211 medium, 213 overlapping, 214–216 era start by window |
| Drug exposure | — | 301–304 by window |
| Drug era | — | 401–404 by window, 405 overlapping, 406–408 era start by window |
| Drug group era | 410 long term **(default)** | 412 short term, 413 overlapping the index day **(default)**; 409 any time prior, 411 medium, 414–416 era start by window |
| Procedure | — | 502 long, 504 short **(default)**; 501, 503 |
| Device | — | 602 long, 604 short **(default)**; 601, 603 |
| Measurement | — | 702, 704; 710, 712 range groups; 714, 716 value as concept **(default)**; 701, 703, 705–709, 711, 713, 715 |
| Observation | — | 802, 804; 806, 808 value as concept **(default)**; 801, 803, 805, 807, 809–812 |
| Risk scores | 901 Charlson **(default)** | 902 DCSI, 903 CHADS2, 904 CHA2DS2-VASc **(default)**; 926 HFRS |
| Distinct counts | — | 905–919 conditions, ingredients, procedures, measurements, observations by window |
| Visits | 923 visit concept count, long term | 920–922 visit counts; 924 medium, 925 short term visit concept counts |

Six of the 11 are defaults; the other five (2, 8, 9, 10, 923) cover what the v1.1 dashboard showed.
The "any time prior" analyses were dropped on purpose (owner, 2026-11-25): the population has one
year of history. Analysis 925 (visits in the 30 days before index) is the one `DEMO_SF_RWE`'s
propensity model would need ([Part 2/3 boundary analysis](solution_v1-2/solution-revision-plan.md#part-23-boundary-and-replacing-the-5-tables-analysis-2026-11-30)).

*Cost of adding the 23 remaining defaults.* Measured on `SOL_RWD_COHORT_DISCOVERY` (1K Snowflake,
cohorts 1–3, 1,451 entries) by read-only queries; group-era rows are scaled from the ancestors per
era in 210 and 410; times are estimates, not runs.

| Added default | Extract rows |
| --- | --- |
| 212 condition groups, 30 days | ~56,000 |
| 412 drug groups, 30 days | ~49,000 |
| 413 drug groups overlapping the index day | ~28,000 |
| 502 / 504 procedures | 18,337 / 5,100 |
| 802 / 804 observations | 4,943 / 1,337 |
| 702 / 704 measurements | 1,200 / 347 |
| 602 / 604 devices | 388 / 95 |
| 5, 6, 7 ethnicity, index year and month | ~4,300 |
| 902–904 risk scores | at most 4,350 |
| 710/712, 714/716, 806/808 | 0 on SYNPUF (no ranges, no value concepts) |
| **Total** | **~173,000** |

- **Patient-level extract:** 362,873 rows today (about 250 per entry) to about 536,000 (+48%, about
  370 per entry). Three quarters of the increase is the three group-era analyses. On 2.3M, a cohort
  of 188,113 entries would go from about 47M to about 70M rows.
- **Characterization:** `covariate_ref` from 10,935 to about 21,700 covariates; `covariate` and
  `covariate_balance` roughly double before the minimum cell count, and on 1K most new covariates fall
  under it.
- **Time:** on 1K it follows the statement count (184 aggregated, 88 non-aggregated for 11 analyses),
  which roughly triples with 34. Estimate: characterization from about 190 s to 7–9 min, an extract
  from about 100 s to 4–5 min. On 2.3M the group-era joins on `concept_ancestor` dominate; about
  +40–60% is expected, not measured (the 2.3M timing for the 11 analyses is itself still open).
- **Beyond size:** `procedure_occurrence`, `device_exposure`, `measurement` and `observation` would
  become mandatory tables (schema check, every prep project); six analyses would be empty datasets on
  SYNPUF; every cohort would need characterizing again. Existing covariate ids would not change.
- **A narrower set** that fits SYNPUF and the RWE study: 212, 412, 502, 504, 902–904 and 925, about
  +40% rows. A candidate for v2.0's preset selection, to be measured by rendering it before any choice.

## Part 3 — Real World Evidence

Part 3 keeps the existing RWE study unchanged in method but rewires its inputs from `DEMO_DB_RWD2` to the upgraded `DEMO_SF_RWD`.

**Scope**

- `DEMO_SF_RWE` replicates part of the LEGEND-HTN study: the treatment effect of first-line ACE-inhibitor monotherapy versus untreated hypertension on cardiovascular outcomes. It uses propensity-score-adjusted Cox survival analysis with visual ML and Python recipes.
- It imports 9 datasets from Part 2: `cohort`, `cohort_definition`, `concept`, `concept_ancestor`, `visit_occurrence_labeled`, `person_location_joined`, `drug_class_exposure`, `condition_group_occurrence`, `charlson_score_occurrence`.
- All 9 are currently shared from `DEMO_DB_RWD2`, whose Snowflake tables no longer exist. Repointing them to `DEMO_SF_RWD` is the only structural change.
- The code environment (`lifelines==0.27.8`, `scikit-survival==0.22.1`) and the 12 flow zones stay as they are.

**Business value**

- Shows the end-to-end story the RWD solution is sold on: reusable cohorts and covariates cut the time from question to evidence, instead of every study rebuilding phenotypes in notebooks.
- Gives the account team a credible, published-methodology study to demo with, not a toy example.

**Personas served**

- *Epidemiologist / HEOR researcher:* defines treatment, control, outcome and feature cohorts, runs the survival model.
- *Biostatistician:* reviews the propensity model and Cox results.
- *Account team / solutions engineer:* demos the full RWD → RWE path to customers (internal instances only).

**Owner:** RWE demo owner (to be named). They are accountable for the study logic, the code environment, and keeping the 9 input datasets aligned with Part 2 dataset names.

## Cross-cutting — Project index and documentation system

The index follows the `demo-target-identification` model: small hand-written registries for facts DSS cannot supply, generated TSV indexes for everything it can, and a `--check` mode run in CI.

**What we adopt, adapted to a multi-project suite**

| Element | In `demo-target-identification` | For the RWD/RWE suite |
| --- | --- | --- |
| Hand-written registry | `tools/index_manifest.json`, `model_registry.json` | `registry/projects.json`: one entry per DSS project with part, role (canonical / variant / release / demo), sample size, connection, owner, personas, library branch, lifecycle (active / retiring / archived) |
| Generated indexes | `.index/*.tsv` built from `dku` | `.index/projects.tsv`, `datasets.tsv` (name, connection, row count, built?), `schema_compliance.tsv` (per OMOP table vs `CDM_SCHEMA`), `lineage.tsv` (cross-project shares) |
| Offline snapshot | `.index/dss_snapshot.json` | Same, so CI runs without DSS access |
| Index of indexes | `.index/index_metadata.tsv` (path, owner, freshness, scope) | Same |
| Doc header | Lifecycle · Audience · Authority · Update when | Same, plus **Part** and **Persona** |
| Decision register | `DECISION_REGISTER.md`, stable ids | `DEC-RWD-###` for choices such as "keep uppercase normalisation" |
| Wiki drafts | Numbered articles, published by hand | Same numbered set per project (Overview, Walkthrough, Technical Requirements, Release Notes, Legal), plus a push script (the reference repo has none) |

**Business value:** anyone can answer "which project is canonical, is it built, does it pass v1.1, who owns it" from one file. The failures found in this review would have shown up as red rows: unbuilt Snowflake tables, a missing prep project, and dropped tables still shared into `DEMO_SF_RWE`.

**Personas served:** the asset owners of each part, new team members onboarding, and coding agents working in `bs-rwe-assets` (`CLAUDE.md` / `AGENTS.md` generated from one source).

**Owner:** Suite owner (to be named). They are accountable for the registry being complete and the CI check staying green.

## Ownership, success criteria and open questions

Every part has one accountable owner role; names are still to be assigned.

| Activity | Data foundation owner | Solution owner | RWE demo owner | Suite owner |
| --- | --- | --- | --- | --- |
| Canonical S3 projects and schema contract | A / R | C | I | I |
| Connection variants (SF, DB, RS) and the demo variant | A / R | C | I | I |
| `sync_omop_datasets` fix and release testing | C | A / R | I | I |
| `DEMO_SF_RWD` recreation and cohort library | C | A / R | C | I |
| `DEMO_SF_RWE` repointing | I | C | A / R | I |
| Registry, indexes, CI check, wiki standard | C | C | C | A / R |
| Retiring old projects (incl. `DEMO_DB_RWD2`) | R | R | C | A |

A = accountable, R = responsible, C = consulted, I = informed.

**Success criteria**

- All 7 target prep projects pass the v1.1 schema check on all 15 mapped tables, and every export table is built (non-zero row count).
- `SOL_RWD_COHORT_DISCOVERY` builds the 3 sample cohorts end to end on the 1K SF, DB and RS variants with identical cohort counts.
- `DEMO_SF_RWD` (v1.1) rebuilds the 45-cohort library on 2.3M persons, and `DEMO_SF_RWE` runs its survival analysis on those outputs.
- `registry/projects.json` lists every in-scope project, and the index `--check` passes in CI.
- Retired projects are gone from the instance with no broken shares left behind.

**Risks**

- `DEMO_SF_RWE` depends on `DEMO_DB_RWD2` today. Dropping it before the repoint leaves Part 3 with no inputs.
- The 2.3M source is OMOP CDM v5.2 lzo files (e.g. `death.5.2.csv.lzo`), while the solution checks v5.3 columns. Some columns need mapping.
- ~~Id columns are normalised to `int` on import. 2.3M-row fact tables may hold ids above 2,147,483,647, which would need `bigint`.~~ Ruled out 2026-10-15: the largest 2.3M id is 289,182,385.
- Snowflake connections: `bs-snowflake` hosts the Snowflake variant and the demo suite (DEC-RWD-005). It uses per-user OAuth, so builds depend on the run-as user's grant.

**Open questions**

- Who owns each part?
- Rename the "2.3%" projects to "2.3M"?
- ~~Connection variants as separate projects or as zones in one project?~~ Decided: separate sync-only projects (DEC-RWD-002); the demo suite's 2.3M Snowflake set was a full copy (DEC-RWD-004, 2026-10-16) and is a sync-only variant since 2026-11-19 (DEC-RWD-006).
- Is 100K needed on any database, or is S3-only enough?
