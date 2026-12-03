Scenarios run the computations of the flow. They are started from the [Project Setup](article:8): run them there rather than from the scenario list, because the Setup tiles save the choices each scenario reads. No scenario has a trigger, and no scenario starts another, except the import, which runs the schema check first.

> 📷 Screenshot pending: the project's scenario list

### Scenarios supporting **Pipeline Configuration**
See [Pipeline Configuration](article:28).
- [Reconfigure Connections](scenario:RECONFIGURECONNECTIONS), button in **Connection Reconfiguration**: sets the connections of the datasets and folders, checks that the main connection is Snowflake, Databricks or Redshift, empties the cohort script folders, and turns the SQL pipeline on or off.
- [Import Datasets from DataPrep Project](scenario:IMPORTDATASETSFROMDATAPREPPROJECT), button **Import Datasets**: runs the schema check below, then imports the selected OMOP tables from the data preparation project and builds them.
- [Check OMOP CDM Schema](scenario:CHECKOMOPCDMSCHEMA), run by the import: checks the schema of the selected tables in the data preparation project against the [Data Model](article:3), mandatory tables included, before anything is imported.

<div class="alert">
⚠️ Reconfigure Connections empties the folders of uploaded and written cohort scripts. Upload and register the scripts again afterwards.
</div>

### Scenarios supporting **Cohort Ingestion**
See [Cohort Ingestion](article:29).
- [Create Cohort Scripts](scenario:CREATECOHORTSCRIPTS), button **Write batch to cohort definition**: writes the cohorts saved in the **Register cohorts** table to [cohort_definition](dataset:cohort_definition) and their scripts, with this project's table names, to the [Written Scripts](managed_folder:lMM00YKr) folder.
- [Write Cohort to Datasets](scenario:WRITECOHORTTODATASETS), button **Build cohorts**: builds [cohort](dataset:cohort) and [cohort_building_log](dataset:cohort_building_log) with the recipe [build_cohorts](recipe:build_cohorts), one SQL session per cohort.

### Scenario supporting **Cohort Characterization**
See [Cohort Characterization](article:NEW-29).
- [Characterize Cohorts](scenario:Characterize_Cohorts), button **Characterize cohorts**: characterizes the cohorts of the saved batch, and the population when it needs it, then rebuilds the datasets the [Cohort Characterization dashboard](dashboard:yBMGZvP) and its filters read.

### Scenario supporting **Patient Covariates**
See [Patient Covariates](article:NEW-30).
- [Extract Patient Covariates](scenario:Extract_Patient_Covariates), button **Extract patient covariates**: builds the nine domain datasets **patient_cov_**&lt;domain&gt; for the saved batch in one job, so DSS runs them in parallel; then, whatever the outcome, it rebuilds [patient_cov_ref](dataset:patient_cov_ref) and [patient_cov_log](dataset:patient_cov_log). The batch is not cleared: a second run redoes only the analyses whose domain failed.

### Scenario supporting the **Dashboard**
See [Dashboard](article:9).
- [Refresh Dashboard](scenario:BUILDCOHORTDASHBOARD), run by hand: sets the dashboard charts to the SQL engine and refreshes their caches. It never characterizes cohorts; use **Characterize cohorts** for that.

### Packaging
- [⚠️ Format Solution⚠️](scenario:REBOOTSOLUTION): resets the project when the Solution is packaged. It is not for users: do not run it.

### Removed in 1.2
These scenarios of version 1.1 no longer exist: Check OMOP Table Variables Mapping, Check Uploaded Cohort Metadata Schema, Build Cohort Log Dataset, Drop SQL Temporary Tables, Build Cohort Dataset, Build Cohort Metadata Dataset, Update project variables, Update Dashboard Metrics and Build Covariate Datasets.
