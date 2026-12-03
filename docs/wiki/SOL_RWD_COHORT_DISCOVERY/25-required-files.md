The Solution requires cohort SQL scripts for the project setup. They are uploaded and registered in [Cohort Ingestion](article:29).

# Cohort SQL Scripts
<div class="alert">
This version supports only SQL language Snowflake, Databricks, or Redshift.
</div>

The Solution requires one or more SQL scripts to construct "cohorts."  **Each text file (e.g., .txt, .sql, ...) should contain one and only one cohort**. Each text file should have a unique file name while uploading. The Solution can execute a valid cohort SQL script that names the OMOP tables in one of the ways below.

<div class="alert">
In OMOP CDM, "cohort" is sometimes interchangeable with "clinical phenotype." Therefore, a cohort SQL script can produce a simple "cohort" representing all anti-hypertensive prescriptions. A more complicated cohort SQL script can represent eligibility criteria for a clinical research question like a "cohort" with hypertension on first-time monotherapy of angiotensin-converting enzyme inhibitors (ACEIs).
</div>

The Solution supports cohort SQL scripts exported from the Atlas tool. 
![required_files_Atlas.png](wS57Be4bGfxl)

## SQL dialect
A script must be written for the SQL dialect of the project's main connection. Atlas exports for Snowflake, Databricks ("spark") and Redshift are recognized. A script exported for another dialect than the project's, a PostgreSQL export, or the untranslated OHDSI SQL template (Atlas's "SQL Server" export) is refused at registration, and the message names the dialect found. A hand-written script with none of Atlas's markers is not judged.

## How the script names OMOP tables
Scripts name the OMOP tables in one of four ways. Choose the matching option once, in **Cohort Script Table Naming** ([Cohort Ingestion](article:29)):

- **OHDSI Atlas placeholders** (default): `@cdm_database_schema.person`, `@vocabulary_database_schema.concept`, `@target_database_schema.@target_cohort_table`. Atlas exports use these.
- **Plain OMOP table names**: `person`, `concept`, `cohort`.
- **One prefix for every table**: for example `cdm.person`, `cdm.concept`, `cdm.cohort`.
- **Custom mapping table**: each table named its own way, typed in a table in Project Setup.

All scripts registered with one choice must name the tables the same way.

## Name and description comments (optional)
A script may start with comment lines giving the cohort's name and description. They prefill the **Register cohorts** table, where you can still edit them:

```
-- name: Acute myocardial infarction
-- description: Hospitalization for myocardial infarction
```

Without them, the name is made from the file name and the description is empty.
