# Document set

> **Lifecycle:** Canonical · **Part:** all · **Audience:** asset owners, contributors and coding agents ·
> **Authority:** router for the suite's documents · **Update when:** a document is added, moved or
> changes role.

Factual questions (which project, built or not, passes v1.1 or not, what reads what) go to
`.index/` first; [`.index/SUMMARY.md`](../.index/SUMMARY.md) is the one-page view. Read the documents
below for scope, method and rationale.

## Start

| | |
|---|---|
| [`project-scoping.md`](project-scoping.md) | The three parts and the index: scope, business value, personas, owners, success criteria |
| [`migration-revision-plan.md`](migration-revision-plan.md) | Per-project decisions, the 2026-09-23 audit, Workstreams A, B, D and E (C folded into E), six phases and gates |
| [`solution_v1-2/`](solution_v1-2/README.md) | Phase 4 (E5): the v1.2 revision of `SOL_RWD_COHORT_DISCOVERY` before the demo suite is recreated. Start at its README: files, ID scheme, old-to-new map |
| ↳ [`scope.md`](solution_v1-2/scope.md) | What 1.2 delivers: Setup tickets, cohort build, characterization, patient-level covariates (R1–R9), covariate presets, Part 2/3 boundary |
| ↳ [`decisions.md`](solution_v1-2/decisions.md) | Owner decisions OD-01–OD-45 and register candidates |
| ↳ [`workplan.md`](solution_v1-2/workplan.md) | Steps W0–W5, gates, the exit gate, carry-overs, open questions Q1–Q4 |
| ↳ [`records.md`](solution_v1-2/records.md) | What each step ran and found; append-only |
| [`proposal-v2-cohort-workbench.md`](proposal-v2-cohort-workbench.md) | Proposal (not accepted): v2.0 Cohort Workbench webapp on bs-blueprint, reusing OHDSI backend components, with a study extraction application; scope, milestones, assistant-led estimate, go/no-go at M0 |
| [`decisions/DECISION_REGISTER.md`](decisions/DECISION_REGISTER.md) | Durable choices only (`DEC-RWD-###`), with the admission rule |
| [`governance-mvp-proposal.html`](governance-mvp-proposal.html) | Proposal: market need, today's process against the MVP, stakeholders, scope, sequencing after the migration, changes to the demo suite; technical specification in the appendix (not yet accepted) |
| [`governance-mvp-proposal.md`](governance-mvp-proposal.md) | Text version of the same proposal, same order; adds nothing the HTML lacks |
| [`rwe-governance-review.md`](rwe-governance-review.md) | Reference: RWE governance in US and EU regulation, the literature and the market as of 2026-11-13; evidence base for the proposal |

## Part 1 — OMOP Data Foundation

| | |
|---|---|
| [`project-scoping.md` § Part 1](project-scoping.md#part-1--omop-data-foundation) | Canonical S3 projects, connection variants, schema contract |
| [`.index/schema_compliance.tsv`](../.index/schema_compliance.tsv) | Each prep project's OMOP tables against `CDM_SCHEMA` v1-1-1 |
| `wiki/PREP_RWD_*/` | Not created yet; drafts follow [`wiki/_template/`](wiki/_template/) when the projects exist |

## Part 2 — RWD Cohort Discovery

| | |
|---|---|
| [`wiki/SOL_RWD_COHORT_DISCOVERY/`](wiki/SOL_RWD_COHORT_DISCOVERY/) | Mirror of the release project's wiki |
| [`wiki/DEMO_SF_RWD/`](wiki/DEMO_SF_RWD/) | Mirror of the demo project's wiki |

## Part 3 — Real World Evidence

| | |
|---|---|
| [`wiki/DEMO_SF_RWE/`](wiki/DEMO_SF_RWE/) | Mirror of the RWE demo's wiki |

## Generated and hand-written sources

| | |
|---|---|
| [`../registry/projects.json`](../registry/projects.json) | Hand-written: one entry per DSS project (part, role, lifecycle, owner, OMOP sets) |
| [`../registry/known_issues.json`](../registry/known_issues.json) | Hand-written baseline of accepted problems; only shrinks |
| [`../.index/index_metadata.tsv`](../.index/index_metadata.tsv) | Every generated index, its owner, freshness command and scope |

## Wiki drafts

`wiki/<PROJECT>/` holds article bodies byte-for-byte as DSS stores them, with `index.json` mapping
files to titles. `python3 tools/push_wiki.py` reports drift; `--push <PROJECT>` writes to DSS and
needs the project owner's approval. Doc headers are not added inside wiki drafts, since they would
be published.
