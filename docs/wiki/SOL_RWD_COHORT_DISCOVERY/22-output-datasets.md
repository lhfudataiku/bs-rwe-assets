This Solution creates output datasets that other projects can read for further analysis. Any of them can be shared to an analysis project with DSS's standard sharing. No sharing is set up in this release.

## OMOP Results Schema
The OMOP results schema tables [cohort](dataset:cohort) and [cohort_definition](dataset:cohort_definition) are in the zone [Cohorts](flow_zone:UhRhvSG). They store and index the cohorts built through the project setup, and can be used in later RWD/RWE analyses. [cohort_building_log](dataset:cohort_building_log) is their log: one row per cohort build, with its count, status and error. These datasets are the products of [Cohort Ingestion](article:29).

- **cohort**: `COHORT_DEFINITION_ID`, `SUBJECT_ID`, `COHORT_START_DATE`, `COHORT_END_DATE`.
- **cohort_definition**: `COHORT_DEFINITION_ID`, `COHORT_DEFINITION_NAME`, `COHORT_DEFINITION_DESCRIPTION`, `DEFINITION_TYPE_CONCEPT_ID`, `COHORT_DEFINITION_SYNTAX`, `SUBJECT_CONCEPT_ID`, `COHORT_INITIATION_DATE`.

> 📷 Screenshot pending: the Cohorts flow zone

## Characterization
The zone [Characterisation](flow_zone:EdfvVLQ) holds the results of [Cohort Characterization](article:NEW-29): every characterized cohort and the population (cohort id −1), described with the 35 analyses of [Covariate Presets](article:NEW-34). They are written in OHDSI FeatureExtraction's aggregated format, so tools that read FeatureExtraction's output can read them. The solution's next major version is meant to fill the same tables.

| Dataset | Content | Columns |
| --- | --- | --- |
| [covariate](dataset:covariate) | Binary covariates per cohort | `COHORT_DEFINITION_ID`, `COVARIATE_ID`, `SUM_VALUE` (entries with the covariate), `AVERAGE_VALUE` (their share) |
| [covariate_continuous](dataset:covariate_continuous) | Continuous covariates per cohort | `COHORT_DEFINITION_ID`, `COVARIATE_ID`, `COUNT_VALUE`, `MIN_VALUE`, `MAX_VALUE`, `AVERAGE_VALUE`, `STANDARD_DEVIATION`, `MEDIAN_VALUE`, `P10_VALUE`, `P25_VALUE`, `P75_VALUE`, `P90_VALUE` |
| [covariate_ref](dataset:covariate_ref) | Name of each covariate | `COVARIATE_ID`, `COVARIATE_NAME`, `ANALYSIS_ID`, `CONCEPT_ID`, `VALUE_AS_CONCEPT_ID`, `COLLISIONS` |
| [analysis_ref](dataset:analysis_ref) | Each analysis, with its window | `ANALYSIS_ID`, `ANALYSIS_NAME`, `DOMAIN_ID`, `START_DAY`, `END_DAY`, `IS_BINARY`, `MISSING_MEANS_ZERO` |
| [covariate_balance](dataset:covariate_balance) | Standardized differences | `COHORT_DEFINITION_ID`, `COMPARATOR_ID`, `COVARIATE_ID`, `COVARIATE_NAME`, `ANALYSIS_ID`, `IS_BINARY`, `COHORT_MEAN`, `COHORT_SD`, `COMPARATOR_MEAN`, `COMPARATOR_SD`, `STD_DIFF`, `ABS_STD_DIFF` |
| [covariate_censored](dataset:covariate_censored) | Binary covariates removed by the minimum cell count | `cohort_definition_id`, `covariate_id` |
| [characterization_log](dataset:characterization_log) | One row per cohort and run | `RUN_TIMESTAMP`, `COHORT_DEFINITION_ID`, `BUILD_TIMESTAMP`, `COHORT_COUNT`, `STATUS`, `ERROR`, `ANALYSIS_SET` |

- A covariate id is the concept id × 1000 + the analysis id.
- In **covariate_balance**, `COMPARATOR_ID` is −1 for the population. Any other value is a cohort id: a pair requested from the dashboard's page "Cohort vs Cohort" and saved there. See [Dashboard](article:9).
- Binary covariates held by 1 to 4 cohort entries are not stored. Their ids are listed in **covariate_censored**.
- The datasets of the zone [Dashboard](flow_zone:7tf9HjJ) are display copies for the dashboard; other projects should read the tables above. See [Dashboard Zone](article:NEW-32).

## Patient-level covariates
The zones [Patient Covariates](flow_zone:PTAOC4z) and "Patient Covariates: <domain>" hold the patient-level extract of [Patient Covariates](article:NEW-30): the covariates of every entry of the cohorts chosen for a study, for the analyses chosen in Project Setup. It is extracted on request only. See [Patient Covariates Zone](article:NEW-33).

One dataset per domain:
[patient_cov_demographics](dataset:patient_cov_demographics), [patient_cov_condition](dataset:patient_cov_condition), [patient_cov_drug](dataset:patient_cov_drug), [patient_cov_procedure](dataset:patient_cov_procedure), [patient_cov_device](dataset:patient_cov_device), [patient_cov_measurement](dataset:patient_cov_measurement), [patient_cov_observation](dataset:patient_cov_observation), [patient_cov_risk_score](dataset:patient_cov_risk_score) and [patient_cov_visit](dataset:patient_cov_visit).

- Columns: `COHORT_DEFINITION_ID`, `SUBJECT_ID`, `COHORT_START_DATE`, `ANALYSIS_ID`, `COVARIATE_ID`, `COVARIATE_VALUE`.
- One row per cohort entry, analysis and covariate. A cohort entry is identified by its cohort, subject and start date.
- A binary covariate has a row only where it is true, with value 1. A continuous covariate has its value.

[patient_cov_ref](dataset:patient_cov_ref) names every covariate extracted, and the dataset that holds it: `COVARIATE_ID`, `COVARIATE_NAME`, `CONCEPT_ID`, `ANALYSIS_ID`, `ANALYSIS_NAME`, `DOMAIN_ID`, `START_DAY`, `END_DAY`, `IS_BINARY`, `DATASET`.

[patient_cov_log](dataset:patient_cov_log) has one row per cohort and domain run: `RUN_TIMESTAMP`, `COHORT_DEFINITION_ID`, `BUILD_TIMESTAMP`, `DOMAIN`, `ANALYSIS_IDS`, `ENTRY_COUNT`, `ROW_COUNT`, `STATUS`, `ERROR`, `SECONDS`. It is the run log and stays in this project.

<div class="alert">
⚠️ The patient-level extract has <b>no minimum cell count</b>. Every entry of a cohort is extracted, rare covariates included, so the datasets are patient-level data. Share them only with projects whose users may see patient-level data, and do not export them outside the instance.
</div>

> 📷 Screenshot pending: the Patient Covariates zones in the flow

## Removed in version 1.2
- **Clinical covariates.** The zones "Covariates: Demography" and "Covariates: Clinical Concepts" and their five tables (person_location_joined, charlson_score_occurrence, condition_group_occurrence, drug_class_exposure, visit_occurrence_labeled) were removed from the solution. They now belong to the Real World Evidence demo's baseline project. Use the patient-level covariates instead.
- **Cohort feature tables.** The four datasets cohort_demographics, cohort_visit_events, cohort_condition_group_events and cohort_drug_group_events, built for one selected cohort, no longer exist. Use the patient-level covariates instead.
