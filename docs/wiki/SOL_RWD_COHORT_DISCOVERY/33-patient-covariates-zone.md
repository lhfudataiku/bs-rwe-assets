# Patient Covariates Zone
These flow zones hold the patient-level extract: on request, the FeatureExtraction covariates of every entry of the cohorts chosen in [Patient Covariates](article:NEW-30). There is one zone per domain, plus the zone [Patient Covariates](flow_zone:PTAOC4z) that gathers the nine domains' references and logs.

> 📷 Screenshot pending: the flow around the ten Patient Covariates zones, the nine domain zones feeding the Patient Covariates zone

## Domain zones
Each domain zone holds one Python recipe, **extract_patient_covariates_**&lt;domain&gt;, and its three output datasets.

| Zone | Recipe | OMOP tables read | Analyses |
| --- | --- | --- | --- |
| [Patient Covariates: Demographics](flow_zone:xUPDexn) | [extract_patient_covariates_demographics](recipe:extract_patient_covariates_demographics) | person, observation_period, concept | 1–10 |
| [Patient Covariates: Conditions](flow_zone:x5NOtZG) | [extract_patient_covariates_condition](recipe:extract_patient_covariates_condition) | condition_era, concept, concept_ancestor | 210, 212 |
| [Patient Covariates: Drugs](flow_zone:EyP5nOi) | [extract_patient_covariates_drug](recipe:extract_patient_covariates_drug) | drug_era, concept, concept_ancestor | 410, 412, 413 |
| [Patient Covariates: Procedures](flow_zone:T6Qmzgp) | [extract_patient_covariates_procedure](recipe:extract_patient_covariates_procedure) | procedure_occurrence, concept | 502, 504 |
| [Patient Covariates: Devices](flow_zone:116Ju87) | [extract_patient_covariates_device](recipe:extract_patient_covariates_device) | device_exposure, concept | 602, 604 |
| [Patient Covariates: Measurements](flow_zone:Lsafz5B) | [extract_patient_covariates_measurement](recipe:extract_patient_covariates_measurement) | measurement, concept | 702, 704, 710, 712, 714, 716 |
| [Patient Covariates: Observations](flow_zone:8nwZuVh) | [extract_patient_covariates_observation](recipe:extract_patient_covariates_observation) | observation, concept | 802, 804, 806, 808 |
| [Patient Covariates: Risk scores](flow_zone:zsDVexE) | [extract_patient_covariates_risk_score](recipe:extract_patient_covariates_risk_score) | condition_era, person, concept, concept_ancestor, concept_relationship | 901–904 |
| [Patient Covariates: Visits](flow_zone:3Axyaak) | [extract_patient_covariates_visit](recipe:extract_patient_covariates_visit) | visit_occurrence, concept | 923, 925 |

Every recipe also reads [cohort](dataset:cohort), [cohort_definition](dataset:cohort_definition) and [cohort_building_log](dataset:cohort_building_log). [Covariate Presets](article:NEW-34) describes each analysis.

Each recipe writes, in append mode, on the main connection:
- **patient_cov_**&lt;domain&gt;: one row per cohort entry, analysis and covariate (`COHORT_DEFINITION_ID`, `SUBJECT_ID`, `COHORT_START_DATE`, `ANALYSIS_ID`, `COVARIATE_ID`, `COVARIATE_VALUE`);
- **patient_cov_ref_**&lt;domain&gt;: the names of the covariates it extracted;
- **patient_cov_log_**&lt;domain&gt;: one row per cohort it ran.

### What a domain recipe does
1. It reads its own log and takes from the saved batch the domain's analyses still pending: those not logged as a success since the batch was saved. With nothing pending, it stops there.
2. It checks the batch again: every cohort must have a successful latest build, and an analysis already extracted for a cohort is redone only with *Replace*.
3. In one SQL session, run in-database, it builds a scratch table of the cohorts' entries and runs the FeatureExtraction SQL of each pending analysis. Then, per cohort and analysis, it deletes any earlier rows and inserts the new ones, and adds the new covariate names to its reference.
4. It appends one row per cohort to its log: SUCCESS with the entries and rows written, or FAILED with the error. The recipe then fails if the SQL failed.

The SQL is FeatureExtraction's person-level SQL, one file per analysis, rendered for each SQL dialect and shipped in the project library. Covariate ids are the same as in the characterization: concept id × 1000 + analysis id.

On Databricks each domain's scratch tables are named `rwdtmp_<project key>__pc_<domain>_…`. A run first drops any left by an earlier crash of the same domain, and never touches another domain's.

## Patient Covariates zone
The zone [Patient Covariates](flow_zone:PTAOC4z) holds two Stack recipes, run in-database:
- [stack_patient_cov_ref](recipe:stack_patient_cov_ref) stacks the nine domain references into [patient_cov_ref](dataset:patient_cov_ref): every covariate extracted, with `COVARIATE_NAME`, `CONCEPT_ID`, `ANALYSIS_ID`, `ANALYSIS_NAME`, `DOMAIN_ID`, `START_DAY`, `END_DAY`, `IS_BINARY`, and `DATASET`, the domain dataset that holds it;
- [stack_patient_cov_log](recipe:stack_patient_cov_log) stacks the nine domain logs into [patient_cov_log](dataset:patient_cov_log): `RUN_TIMESTAMP`, `COHORT_DEFINITION_ID`, `BUILD_TIMESTAMP`, `DOMAIN`, `ANALYSIS_IDS`, `ENTRY_COUNT`, `ROW_COUNT`, `STATUS`, `ERROR`, `SECONDS`.

The **Extraction batch** tile in the Project Setup reads [patient_cov_log](dataset:patient_cov_log) to show what each cohort holds.

## How the zones are built
The scenario [Extract Patient Covariates](scenario:Extract_Patient_Covariates), started from the Project Setup, builds the zones in two steps:
1. It builds the nine domain datasets in one job, so DSS runs the nine recipes in parallel, at most five at a time.
2. It always builds [patient_cov_ref](dataset:patient_cov_ref) and [patient_cov_log](dataset:patient_cov_log), even when a domain failed, so the log shows the failure.

## Required tables
The extract and the characterization read four OMOP tables that are mandatory in this release: **procedure_occurrence**, **device_exposure**, **measurement** and **observation**, and the vocabulary table **concept_relationship** (for the DCSI risk score, 902). Import them in [Pipeline Configuration](article:28).
