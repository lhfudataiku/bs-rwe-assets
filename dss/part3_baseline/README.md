# Part 3 baseline: the two covariate zones removed from the solution

Definitions of the zones "Covariates: Clinical Concepts" and "Covariates: Demography" as they were on
`SOL_RWD_COHORT_DISCOVERY` on 2026-12-02, before W4b.14 dropped them from the solution
([OD-60](../../docs/solution_v1-2/decisions.md#od-60-the-part-3-covariate-zones-leave-the-solution-a-part-3-baseline-project-rebuilt-on-23m-owns-them)).
The Part 3 baseline project recreates them from these files, reading `DEMO_SF_PREP_OMOP_2M3`.

- `recipes/<name>.json`: type, zone, inputs, outputs, params and payload of each of the 14 recipes.
- `datasets/<name>.json`: type, zone, description and schema of each of the 15 datasets. No data.
- `charlson_scoring.csv`: the uploaded Charlson category weights (17 categories), reference data.

The five tables `DEMO_SF_RWE` reads are `person_location_joined`, `condition_group_occurrence`,
`drug_class_exposure`, `charlson_score_occurrence` and `visit_occurrence_labeled`. The full DSS
settings, the scenarios that built them, and the variables are kept outside the repo, in the W4b.14
backup.
