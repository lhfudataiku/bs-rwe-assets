# Version 1.2.0 - Upgrade Release - [2026-12]

## Cohort characterization (new)
- New Project Setup part **Cohort Characterization**: characterize built cohorts in batches with OHDSI FeatureExtraction covariates; new cohorts are included by default, a characterized cohort is redone only on request (Replace)
- Every cohort is compared with the population (every person with at least 365 days of observation) through standardized differences
- Characterization runs 35 FeatureExtraction analyses: its 29 defaults plus age, prior and post observation time, time in cohort and visit counts in the 365 and 30 days before index
- A cohort characterized with an earlier set of analyses shows as "Analyses changed since characterized" and is offered with Replace
- Binary covariates held by fewer than 5 cohort entries are not stored or shown
- Results are stored in FeatureExtraction's format: covariate, covariate_continuous, covariate_ref, analysis_ref, covariate_balance, covariate_censored, characterization_log

## Dashboard
- New dashboard **Cohort Characterization** replaces "Cohort Discovery Insights": every characterized cohort is selectable in the page filter, with no rebuild
- Page "Cohort vs Cohort": the **Compare cohorts** webapp computes the standardized differences of any two cohorts on request (a few seconds) and caches them; cohort B defaults to the population
- Definitions follow FeatureExtraction: counts are cohort entries, age is the age at index, observation times use the period containing the index date, Charlson follows the Romano adaptation up to index; figures differ from 1.1
- County incidence views removed; quarterly prevalence is not part of this release
- Statistics cards replaced by charts and tables, which the dashboard filter applies to

## Patient-level covariates (new)
- New Project Setup part **Patient Covariates**: on request, extract the covariates of every entry of the chosen cohorts for a downstream study, with no sampling
- New section **Choose Patient Covariates**: choose the analyses per domain in nine selection tiles; the defaults give the set the Real World Evidence demo uses (gender, age and observation time after index; condition and drug groups over 365 days; the Charlson index; visit counts over 365 and 30 days)
- One dataset per domain (demographics, condition, drug, procedure, device, measurement, observation, risk score, visit), built in parallel, with the reference patient_cov_ref and the log patient_cov_log
- Replace per cohort and analysis: an analysis already extracted for a cohort is redone only with Replace; adding an analysis needs no Replace, and only the domains concerned run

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
- drug_era, procedure_occurrence, device_exposure, measurement and observation are mandatory OMOP tables, and concept_relationship is a mandatory vocabulary table; their source pickers are always shown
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
- Connect and import the newly mandatory tables (procedure_occurrence, device_exposure, measurement, observation, concept_relationship) before characterizing
- The datasets cohort_demographics, cohort_visit_events, cohort_condition_group_events and cohort_drug_group_events no longer exist; use the patient-level covariates
- Removed in 1.2: the five clinical covariate tables (person_location_joined, charlson_score_occurrence, condition_group_occurrence, drug_class_exposure, visit_occurrence_labeled) and the scenario Build Covariate Datasets; they move to the Real World Evidence demo's baseline project. Use the patient-level covariates instead
- Characterize every cohort once after upgrading


# Version 1.1.0 - Upgrade Release - [2025-07]
- Expand SQL connection support to Redshift
- Revise data type mapping between OMOP CDM and DSS schema. OMOP "date" : DSS "dateonly"; OMOP "datetime": DSS "datetimenotz"
- Align input data schema's columns requirement  to OMOP CDM v5.3
- Attach the pre-packaged OMOP table name variation mapping json file to solution library
- Revise deliverable datasets - clinical covariate tables.
- Relax SQL connection restriction in project setup to allow the input OMOP dataset sharing the same type of SQL connection
- Change default zone name to "OMOP Input"
- Fix cohort log script
- Revise and migrate the python functions from the project scenarios to the project library. 
- Improve Project Setup UI
- Update Wiki


# Version 1.0.0 - Initial Release - [2024-11]
 - Establish an OMOP data pipeline to ingest cohorts
 - Dashboard for cohort validation