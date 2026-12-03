# Patient Covariates
Prepares data for analyses outside this project. Where [Cohort Characterization](article:NEW-29) summarizes a cohort, this part writes the covariates of each patient entry in it, for example as the input of a propensity model or an outcome analysis. The data and informatics team runs it for the cohorts a study needs; the datasets are what an analytic team receives once it is granted access. The analytic team does not use this project.

- **Complete cohorts.** Every entry of a cohort is extracted: there is no sampling, matching or trimming, and no minimum cell count.
- **Separate from the characterization.** The extract reads the **cohort** table and the OMOP tables. It never changes **cohort** or the results of [Cohort Characterization](article:NEW-29).
- **Covariates only.** The extract gives each entry's covariates in OHDSI FeatureExtraction's format. Choosing features, pivoting them, and estimating effects (propensity scores, outcome models) remain the work of the analysis project.

The analyses on offer are the 35 that the characterization runs. [Covariate Presets](article:NEW-34) lists them by domain with their time windows.

Run this part after **Build Cohorts** in [Cohort Ingestion](article:29). Choose the analyses in **Choose Patient Covariates**, then run **Extract Patient Covariates**.

## Choose Patient Covariates
This section has nine tiles, one per domain. Each tile is a multi-select list of the domain's analyses, labelled with the analysis id, for example "Drug groups, 30 days before index (412)". A tile saves as you choose: there is no save button.

| Tile | Analyses offered | Selected by default | Written to |
| --- | --- | --- | --- |
| Demographics | 1–10 | 1 gender, 2 age at index, 9 observation time after index | [patient_cov_demographics](dataset:patient_cov_demographics) |
| Conditions | 210, 212 | 210 condition groups, 365 days | [patient_cov_condition](dataset:patient_cov_condition) |
| Drugs | 410, 412, 413 | 410 drug groups, 365 days | [patient_cov_drug](dataset:patient_cov_drug) |
| Procedures | 502, 504 | none | [patient_cov_procedure](dataset:patient_cov_procedure) |
| Devices | 602, 604 | none | [patient_cov_device](dataset:patient_cov_device) |
| Measurements | 702, 704, 710, 712, 714, 716 | none | [patient_cov_measurement](dataset:patient_cov_measurement) |
| Observations | 802, 804, 806, 808 | none | [patient_cov_observation](dataset:patient_cov_observation) |
| Risk scores | 901–904 | 901 Charlson index | [patient_cov_risk_score](dataset:patient_cov_risk_score) |
| Visits | 923, 925 | 923 and 925 visit counts, 365 and 30 days | [patient_cov_visit](dataset:patient_cov_visit) |

Each tile starts with a default selection. A domain with nothing selected writes nothing.

The choice applies to extracts only. The characterization always runs all 35 analyses.

<div class="alert">
⚠️ On SYNPUF some analyses return nothing: measurement and observation values as concepts (714, 716, 806, 808), and measurement range groups (710, 712) on the larger data sets. On the 1K sample, 710 and 712 give one "within normal range" row per measurement, because its normal ranges are 0 to 0 with no value. Read them with that in mind.
</div>

> 📷 Screenshot pending: the "Choose Patient Covariates" section with its nine domain tiles at their defaults

## Extract Patient Covariates

### Step 1: Save a batch
The **Extraction batch** tile lists every cohort whose latest build succeeded. Its first line names the analyses chosen above. It has one row per cohort, with these columns:
- **Cohort id**, **Name**, **Subjects** and **Built**, from the cohort's latest build;
- **Status**, with the analyses already extracted for the cohort on a second line;
- **Extracted**: when the cohort was last extracted;
- **In batch** and **Replace**.

| Status | Meaning |
| --- | --- |
| Not extracted | Nothing has been extracted for this cohort yet |
| In batch, not run yet | Saved in the batch and still waiting for a run |
| Extracted | The latest extract of the cohort succeeded |
| Rebuilt since extracted | The cohort was built again after its extract |
| Data re-imported since extracted | **Import Datasets** ran after the extract |
| Extraction failed | The latest run of at least one domain failed for this cohort |

Nothing is ticked by default. Tick *In batch* for the cohorts a study needs, then click **Save batch**.

- **The batch keeps the analyses chosen when you save it.** If you change a tile after saving, the run does not change. Save the batch again to use the new choice.
- **Adding analyses needs no *Replace*.** Without *Replace*, a cohort is saved with only the chosen analyses it does not hold yet. For example, you can add 806 to a cohort that already holds the default set, and the run extracts 806 alone.
- **Redoing analyses needs *Replace*.** The *Replace* box appears when a ticked cohort already holds some of the chosen analyses. With *Replace*, every chosen analysis is extracted again for that cohort, and its earlier rows for those analyses are replaced. Use it after a cohort was rebuilt or the data was imported again.
- **Save batch** checks the whole batch and lists every problem. Nothing is saved until the batch passes.

> 📷 Screenshot pending: the "Extraction batch" tile with cohorts ticked In batch, one with Replace

### Step 2: Run the extract
Click **Extract patient covariates**. It runs the scenario [Extract Patient Covariates](scenario:Extract_Patient_Covariates):
1. The nine domain datasets are built in one job, so DSS runs their recipes in parallel, at most five at a time. Each domain extracts only its own analyses from the batch.
2. Whatever the outcome of step 1, [patient_cov_ref](dataset:patient_cov_ref) and [patient_cov_log](dataset:patient_cov_log) are rebuilt from the nine domains' references and logs.

One run covers the whole batch. Nothing clears the batch: an analysis stays pending for a cohort until its domain logs a success for it after the batch was saved. So:
- if a domain fails, fix the cause and click **Extract patient covariates** again: only the analyses not extracted yet run;
- a run with nothing pending writes nothing.

### Step 3: Review the log
**Review Extraction Log** opens [patient_cov_log](dataset:patient_cov_log). It has one row per cohort and domain run: the cohort, its build, the domain, the analyses run, the entry count, the rows written, the status, the error if any, and the seconds taken.

### Section outputs
1. Nine domain datasets **patient_cov_**&lt;domain&gt;, one row per cohort entry, analysis and covariate: `COHORT_DEFINITION_ID`, `SUBJECT_ID`, `COHORT_START_DATE`, `ANALYSIS_ID`, `COVARIATE_ID`, `COVARIATE_VALUE`. A binary covariate has a row only for the entries that hold it.
2. [patient_cov_ref](dataset:patient_cov_ref): every covariate extracted, with its name, concept, analysis, time window, whether it is binary, and the dataset that holds it.
3. [patient_cov_log](dataset:patient_cov_log): the run log.

Extracts are kept until you redo them. The datasets are described in [Output Datasets](article:26), and the recipes in [Patient Covariates Zone](article:NEW-33).

<div class="alert">
⚠️ The extract holds patient-level rows with no minimum cell count. Anyone who can read this project can read them. Keep the datasets internal: make them accessible only to the analytic team granted access to the study. No access is granted in this release.
</div>

### Run time
Measured on the 1K sample, cohorts 1 to 3 (1,451 entries), with 29 analyses:
- Snowflake: about 3 minutes. Demographics and risk scores take longest.
- Redshift: under a minute.
- Databricks: about 6 minutes.

Adding one analysis to an extracted cohort runs only its domain: about a minute on Snowflake. The condition and drug group analyses (210, 212, 410, 412, 413) give about 90% of the rows.

### Troubleshoot 🔧
1. The batch cannot be saved
 - **Error messages** (in the tile):
 <div class="alert">
Tick In batch on at least one cohort.<br>
{cohort}: cohort {id} already holds every chosen analysis. Tick Replace to extract them again.<br>
{cohort}: no analysis is chosen. Choose analyses in Choose Patient Covariates, then save the batch again.<br>
{cohort}: cohort {id} has no successful build. Build it in Build Cohorts first.
 </div>
 - **Solution**: follow the sentence for each cohort, then click **Save batch** again.
2. The saved batch is refused at run time
 - **Error message**:
 <div class="alert">
ValueError: The extraction batch cannot run:<br>
- {the problems, one per line}
 </div>
 - **Solution**: the recipes check the batch again before running. This happens when cohorts changed after the batch was saved, for example a cohort whose latest build has since failed. Fix the cohorts, then save the batch again.
3. A domain failed
 - **Error message**:
 <div class="alert">
ValueError: Extraction of {domain} failed for cohorts {ids} (see patient_cov_log_{domain}): {error}
 </div>
 - **Solution**: read the error in [patient_cov_log](dataset:patient_cov_log), fix its cause, and click **Extract patient covariates** again. The domains that succeeded are not run again.
4. Scratch tables on Databricks
 - On Databricks each domain writes scratch tables named `rwdtmp_<project key>__pc_<domain>_…`. They are dropped after the run. Any left by a crash are dropped by the next run of the same domain.
