This flow zone characterizes the built cohorts and the population with OHDSI FeatureExtraction, and holds the results. It is run from the Project Setup part [Cohort Characterization](article:NEW-29).

> 📷 Screenshot pending: the Characterisation flow zone

## The recipe characterize_cohorts
[characterize_cohorts](recipe:characterize_cohorts) is a static Python recipe. It sends its SQL to the main connection and runs it in the database, in one session; no data passes through DSS.

- **Inputs**: [cohort](dataset:cohort), [cohort_definition](dataset:cohort_definition), [cohort_building_log](dataset:cohort_building_log) and the 12 OMOP tables the analyses read: person, observation_period, visit_occurrence, condition_era, drug_era, procedure_occurrence, device_exposure, measurement, observation, concept, concept_ancestor and concept_relationship. It also reads the batch saved in Project Setup, from a project variable.
- **Outputs**:
  - [covariate](dataset:covariate) and [covariate_continuous](dataset:covariate_continuous): the binary and continuous covariates of each cohort;
  - [covariate_ref](dataset:covariate_ref) and [analysis_ref](dataset:analysis_ref): the names of the covariates and analyses;
  - [covariate_balance](dataset:covariate_balance): each cohort's standardized differences against the population;
  - [covariate_censored](dataset:covariate_censored): the binary covariates removed by the minimum cell count;
  - [characterization_log](dataset:characterization_log): one row per cohort and run.

The outputs are in append mode: a run deletes and rewrites the rows of its own cohorts only, and keeps every other cohort's results. Columns are described in [Output Datasets](article:26).

## How a run works
1. The batch is checked again: every cohort must have a successful latest build, and a characterized cohort needs *Replace*.
2. One scratch cohort table holds every cohort of the batch, and the population (cohort id −1) when it needs characterizing.
3. FeatureExtraction's SQL computes the 35 analyses of [Covariate Presets](article:NEW-34) for all of them at once.
4. The results replace the batch's rows in the output tables. The pairs saved from the dashboard that name a cohort of the batch are deleted.
5. The balance against the population is computed for the batch's cohorts, or for every characterized cohort when the population was characterized again.
6. Binary covariates held by 1 to 4 cohort entries are recorded in covariate_censored, then deleted.
7. Each cohort gets a row in characterization_log, and the saved batch is cleared.

Steps 2 and 3 can fail; they run before anything is deleted, so a run that fails there changes no result.

## FeatureExtraction's SQL
The SQL is FeatureExtraction's own (version 3.14.0), translated once for Snowflake, Redshift and Databricks and shipped with the solution's library in `python/solution/characterization/sql/`. Nothing is generated at run time.

- A covariate id is the concept id × 1000 + the analysis id, as in FeatureExtraction.
- The SQL names each table `@cdm_database_schema.<table>`. The recipe replaces each name with the table of this project's dataset, so custom databases, catalogs and schemas work.
- The output datasets have upper-case column names, as the database stores them, so DSS's visual recipes and charts can read them in the database.

## Comparisons between two cohorts
[comparison_requests](dataset:comparison_requests) records who asked for which pair and when: `request_timestamp`, `cohort_definition_id`, `comparator_id`, `requested_by`.

The "Compare cohorts" webapp of the dashboard's page "Cohort vs Cohort" computes a requested pair itself and writes it to [covariate_balance](dataset:covariate_balance), next to the rows against the population. No recipe in the flow writes these pairs: a recipe would add about a minute of job time to a computation that takes about a second. See [Dashboard](article:9).
