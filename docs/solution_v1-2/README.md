# Solution revision v1.2 (E5)

> **Lifecycle:** Canonical · **Part:** 2 · **Audience:** asset owner, solution developers and coding
> agents · **Authority:** router for the v1.2 revision of `SOL_RWD_COHORT_DISCOVERY` and its ID scheme ·
> **Update when:** a file in this folder is added, split or changes role, or an ID is added.

**Status (2026-12-02).** W0–W4 are done; W4b runs 35 analyses, built on SOL and TMP with the same results on Snowflake, Redshift and Databricks and covering every feature of `DEMO_SF_RWE`'s current models (W4b.7–W4b.13, OD-46–OD-59); W4b.14 retired the Part 3 covariate zones (OD-60); W5, narrowed to the wiki revision, is planned (W5.1–W5.4). The revision ships as
1.2.0 from branch `solution-revision-v1-2` and is phase 4 (E5) of the
[migration plan](../migration-revision-plan.md).

## Files

The former `solution-revision-plan.md` was split into these files on 2026-11-30; what was left of it
is `scope.md`.

| File | Holds | Read it for |
| --- | --- | --- |
| [`scope.md`](scope.md) | Summary, the v1.1 Setup baseline, R1–R9 as built, covariate presets, the Part 2/3 boundary analysis, what is accepted as is | What 1.2 delivers and how it works |
| [`decisions.md`](decisions.md) | Owner decisions OD-01…, each with date, requirement, reason and revisions; candidates for the decision register | Why something is the way it is; ids cited by code |
| [`workplan.md`](workplan.md) | Steps W0–W5, their items, gates, risks, the exit gate G-E5, carry-overs and open questions Q1… | What is done, what is next, what blocks release |
| [`records.md`](records.md) | What each step ran, on which project, with which results, commits and leftovers; append-only | Reproducing or auditing a run |
| [`wiki-revision.md`](wiki-revision.md) | Review of the project wiki against 1.2: every article's verdict, the changes per article, new articles, a Release Notes 1.2.0 draft, open points | Writing and pushing the wiki in W5 |

Durable choices that meet the admission rule go to the
[decision register](../decisions/DECISION_REGISTER.md), not here.

## ID scheme

| Kind | ID | Rule |
| --- | --- | --- |
| Requirement | `R1`–`R9` | Unchanged. A new requirement continues at `R10`. |
| Owner decision | `OD-01`… | Flat and never renumbered. R3's decisions 1–16 keep their numbers. A revision is recorded on its entry, with its date; a replacement gets a new id and names the one it supersedes. |
| Work item | `W0`–`W5`; `W4.0`–`W4.9`; `W4b.1`–`W4b.14`; `W5.1`–`W5.4` | Revision steps and their items. "Step", "part" and "stage" are no longer used as ids. |
| Gate | `G4.1`–`G4.6`; `G4b.1`–`G4b.14`; `G5`; `G-E5` | W4's gates each close several items; each W4b item has its own gate. `G-E5` is the exit gate the migration plan cites. |
| Open question | `Q1`… | Flat. A question once decided becomes an `OD` entry. |
| v1.1 Setup sections | names | The former labels S1–S8 are replaced by the section names. |
| Defined elsewhere | E4, E5, D1–D3, B3, phase N, M0–M3, option A/C, DEC-RWD-###, Part 1–3 | Unchanged. "Part" means only the suite's three parts; the Setup's "part heading" is a "Setup heading". |

## Old to new

Commit subjects and code comments written before the split use the old labels; this map stays.

| Old | New | Old | New |
| --- | --- | --- | --- |
| R1–R9 | R1–R9 | S1–S8 (v1.1 Setup sections) | section names |
| R3 decision 1–16 | OD-01–OD-16 | R9 decision 1–9 | OD-17–OD-25 |
| step 0 (spike) | W0 | step 1 / 2 / 3 | W1 / W2 / W3 |
| step 4 | W4 | step 4 part 0–9 | W4.0–W4.9 |
| step 4 stage 1 (repo, parts 0–4) | G4.1 | step 4 stage 2 (backup) | G4.2 |
| step 4 stage 3 (flow on SOL, part 5) | G4.3 | step 4 stage 4 (dashboard, part 6) | G4.4 |
| step 4 stage 5 (TMP round trip) | G4.5 | step 4 stage 6 (retirement, part 7) | G4.6 |
| step 4b | W4b | step 4b stage 1–6 | W4b.1–W4b.6, gates G4b.1–G4b.6 |
| step 5 | W5 | "Gate to exit phase 4" | G-E5 |
| R3, owner's points 1–4 | prose, no id | "For the team 1–4", "Proposed order 1–4" | prose under Q2 |
| Open question: Databricks scratch schema | Q1 | Open question: boundary between Part 2 and Part 3 | Q2 |
| Open question: quarterly prevalence per cohort | Q3 | Open question: when `DEMO_SF_RWE` moves to `patient_cov_` | Q4 |
| Closed: metadata CSV as bulk path | OD-28 | Closed: `condition_count_for_charlson_score` | OD-26 |
| Closed: R3 design, population, presets, views, pairs, comparison, webapp | OD-01–OD-13 | Closed: dashboard filters on statistics cards | OD-45 |

Owner decisions that had no number, by the date they were made:

| ID | Decision | ID | Decision |
| --- | --- | --- | --- |
| OD-26 | `condition_count_for_charlson_score` dropped (2026-11-23, R7) | OD-36 | Dashboard page 1 runs in-database; the 10,000-row dataset table is replaced (2026-11-26) |
| OD-27 | Values stay in the project's variables; the library holds the reader and the key contract (2026-11-23, R7) | OD-37 | A page's filter takes its values from a dataset no tile on that page reads (2026-11-27) |
| OD-28 | Metadata CSV dropped; `tools/register_cohorts.py` registers a library (2026-11-23, R2) | OD-38 | Page 2 reads the display copy, rebuilt after each requested pair (2026-11-27); supersedes part of OD-32 |
| OD-29 | Cohort id 0 accepted (2026-11-23, R2) | OD-39 | County views dropped, quarterly prevalence deferred (2026-11-26/27); revises OD-07 |
| OD-30 | Setup revision: four table-naming choices in their own section, three verbs (2026-11-24, R1, R2) | OD-40 | Rounding differences between dialects accepted (2026-11-27) |
| OD-31 | FeatureExtraction SQL keeps the `@cdm_database_schema` token, independent of R1's naming (2026-11-25) | OD-41 | 2.3M timing deferred to D1 (2026-11-27) |
| OD-32 | Dashboard page 1 reads tables the flow builds from the characterization (2026-11-26) | OD-42 | Covariates under the minimum cell count are hidden everywhere, listed in `covariate_censored` (2026-11-27) |
| OD-33 | Characterization result tables get upper-case DSS schemas (2026-11-26) | OD-43 | No separate bundle export; backups left to the project macro test (2026-11-23, 2026-11-27) |
| OD-34 | Insights on one dataset are built as that dataset's charts, KPIs with custom aggregations (2026-11-26) | OD-44 | `DEMO_SF_RWE` keeps the 5 hand-built tables in 1.2 (2026-11-26, R9) |
| OD-35 | No box plots (2026-11-26) | OD-45 | Statistics cards become charts and dataset tables, since dashboard filters skip them (2026-11-20, R3) |

Recorded as revisions of their entry, not as new ids: OD-04 (the preset's Charlson rules, 2026-11-25),
OD-06 (visits long-term only, any time prior dropped, 2026-11-25), OD-07 (by OD-39), OD-10 (no
scenario, 2026-11-25).
