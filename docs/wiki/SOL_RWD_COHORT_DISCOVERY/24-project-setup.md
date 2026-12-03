![Setup pipeline configuration](1ysFaMqU68xl)

![Setup cohort ingestion](fjPMyE7irkBU)

![Setup cohort characterization](1LUu2zKMk5I0)

![Setup patient covariates](yzghj44Irgqq)

This Solution requires a complete project setup to function properly. The project setup has four parts, run in this order:

1. [Pipeline Configuration](article:28) (one-time): **Connection Reconfiguration**, then **Connect OMOP Common Data Model Standard Tables**.
2. [Cohort Ingestion](article:29) (per batch of scripts): **Cohort Script Table Naming** (set once), then **Upload and Register Cohort SQL Scripts** and **Build Cohorts** for each batch.
3. [Cohort Characterization](article:31) (after one or more batches): **Characterize Cohorts**. Its results feed the [Dashboard](article:9).
4. [Patient Covariates](article:32) (on request, for the cohorts a study needs): **Choose Patient Covariates**, then **Extract Patient Covariates**.

Parts 3 and 4 read the built cohorts and never change them, and neither depends on the other. Run them whenever cohorts have been built; review a cohort in part 3 before extracting it in part 4.

## Who uses this project
| Part | Run by | Purpose |
| --- | --- | --- |
| Pipeline Configuration | data and informatics team, once | Connect the project to the OMOP data |
| Cohort Ingestion | data and informatics team, per batch | Build the cohort repository |
| Cohort Characterization | data and informatics team, after batches | Validate cohorts, and give the clinical and analytic teams the same figures to discuss them |
| Patient Covariates | data and informatics team, per study | Prepare the patient-level data a study needs |

The data and informatics team is the only user of this project. Clinical and analytic teams do not use it: they see the characterization figures the data team shares, and an analytic team receives only the curated cohorts and covariates of its study, through access granted outside this solution. Version 1.2 prepares for a governance framework that manages these grants.

## Where the setup is stored
Project Setup saves your choices in the project's **local** variables. The shipped defaults are in the **standard** variables; a local value, when set, overrides the standard one.

Defaults you may change:

| Variable | Default | Use |
|----------|---------|-----|
| `enable_pipeline` | false | SQL pipelines; set in **Connection Reconfiguration** |
| `cohort_script_table_naming` | atlas | how cohort scripts name OMOP tables; set in **Cohort Script Table Naming** |
| `temp_schema` | empty | Databricks only: the schema for the cohort scripts' scratch tables. Empty means the schema of the `cohort` table |

The saved batches are in the variables `cohort_submission` (cohort registration), `characterization_submission` (characterization) and `extraction_submission` (patient covariates). The analyses chosen for the patient covariates are in `extraction_analyses_<domain>`, one variable per domain. Use the Setup tiles to change them rather than editing the variables.
