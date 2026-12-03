This flow zone builds the cohorts registered in the [Cohort SQL Scripts](article:12) zone. It populates the OMOP table ' **cohort** ' and the cohort building log. It is run from [Cohort Ingestion](article:29), **Build Cohorts**.

> 📷 Screenshot pending: the Cohorts flow zone: the build_cohorts recipe with cohort and cohort_building_log.

[build_cohorts](recipe:build_cohorts), a Python recipe, runs the scripts of the last written batch ([uploaded_cohort_definition](dataset:uploaded_cohort_definition), scripts from the [Written Scripts](managed_folder:lMM00YKr) folder) on the imported OMOP tables. It builds one cohort at a time, each in one SQL session, and writes in-database. A failed cohort is logged and the build goes on with the next one; the recipe fails at the end if any cohort failed.

Zone Outputs:
- [cohort](dataset:cohort) stores all ingested cohorts. A script exported from Atlas replaces its cohort's rows when the cohort is built again; other cohorts are kept.
- [cohort_building_log](dataset:cohort_building_log) gets one row per cohort and build. Useful for debugging and tracking.

The flow is fixed: no recipe is created when Project Setup runs.

<div class="alert">
⚠️ The project is meant for one user at a time. DSS refuses a second job that writes the same dataset while one is running, so wait for a build to finish before starting another.
</div>

## Databricks scratch tables
Atlas scripts for Databricks write intermediate tables. The Solution names them `rwdtmp_<project key>__c<cohort id>_<name>` and creates them in the schema of the [cohort](dataset:cohort) table, or in the schema named by the optional project variable `temp_schema`. They are dropped before and after each cohort. Any left over by a crash are dropped at the start of the next build.
