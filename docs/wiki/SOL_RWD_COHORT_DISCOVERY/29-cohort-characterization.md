# Cohort Characterization
An overview of each cohort: descriptive statistics such as demographics, conditions, drugs and visits, computed with OHDSI FeatureExtraction and compared with the population. The data and informatics team uses it to validate a cohort, and to give the clinical and analytic teams the same figures to discuss it. The results are summaries, never individual patients, shown in the dashboard [Cohort Characterization](dashboard:yBMGZvP) (see [Dashboard](article:9)).

It is a stand-alone part: run it after one or several batches of Cohort Ingestion.
- It reads the [cohort](dataset:cohort) table and never changes it.
- Existing results are kept. A characterized cohort is redone only when you ask for it.

## The population
Every cohort is compared with the **population**: every person with at least 365 days of observation. Their index date is one year after the start of their first observation period, so each person in it has exactly one year of history before index. The population has the cohort id −1.

The population is characterized in the same run as the cohorts when:
- it has never been characterized;
- the data was imported again since ("Import Datasets from DataPrep Project");
- the analyses changed since it was characterized.

When it is, the balance of every characterized cohort against it is computed again from the stored figures. The cohorts themselves are not characterized again.

## Characterize Cohorts
Characterization runs the 35 FeatureExtraction analyses of [Covariate Presets](article:NEW-34) for every cohort of the batch: demographics, condition and drug groups, procedures, devices, measurements, observations, risk scores and visits.

### Step 1: Choose the batch
The **Characterization batch** table has one row per cohort whose latest build succeeded, with the columns **Cohort id**, **Name**, **Subjects**, **Built**, **Status**, **Characterized**, **In batch** and **Replace**.

- The population is the first row, greyed out. It is ticked automatically when it needs characterizing.
- New cohorts are ticked *In batch* by default, so one run characterizes everything new, across several build batches.
- A characterized cohort is redone only when you tick both *In batch* and *Replace*.
- A cohort whose latest build failed is not listed.
- **Refresh list** picks up cohorts built since the page was opened. It keeps your ticks.

The **Status** column says where each cohort stands:

| Status | Meaning |
| --- | --- |
| Not characterized | Built, never characterized |
| In batch, not run yet | Saved in the batch, waiting for **Characterize cohorts** |
| Characterized | Up to date |
| Rebuilt since characterized | The cohort was built again after its characterization. The dashboard still shows the old figures. Tick *In batch* and *Replace* to update them |
| Data re-imported since characterized | The OMOP data was imported again after its characterization. Tick *In batch* and *Replace* to update it |
| Analyses changed since characterized | The cohort was characterized with another set of analyses, for example by an earlier version. It is ticked with *Replace* by default |
| Characterization failed | The latest run failed for this cohort. See [characterization_log](dataset:characterization_log) |

Click **Save batch**. The batch is checked first. Every problem is listed, and nothing is saved until all are fixed.

> 📷 Screenshot pending: the Characterization batch tile with new cohorts ticked

### Step 2: Run
Click **Characterize cohorts**. One run covers the whole batch, and the population when it needs it. The scenario then rebuilds the datasets the dashboard reads, so the new cohorts can be picked in the dashboard's filter.

**Review Characterization Log** opens [characterization_log](dataset:characterization_log): one row per cohort and run, with its status, its entry count and, on failure, the error.

**Open Dashboard** opens the [Cohort Characterization dashboard](article:9) in a new tab, where every characterized cohort is in the page filter.

> 📷 Screenshot pending: the characterization_log dataset after a successful run

### Section outputs
1. The characterization results in the zone [Characterisation](flow_zone:EdfvVLQ): [covariate](dataset:covariate), [covariate_continuous](dataset:covariate_continuous), [covariate_ref](dataset:covariate_ref), [analysis_ref](dataset:analysis_ref), [covariate_balance](dataset:covariate_balance) (against the population), [covariate_censored](dataset:covariate_censored) and [characterization_log](dataset:characterization_log). See [Output Datasets](article:26) and [Characterisation](article:NEW-31).
2. The dashboard's datasets in the zone [Dashboard](flow_zone:7tf9HjJ). See [Dashboard Zone](article:NEW-32).

A run replaces the results of its cohorts only. Characterizing a cohort again also deletes its pairs saved from the dashboard's page "Cohort vs Cohort". They are computed again on the next request.

Binary covariates held by 1 to 4 cohort entries are not stored (minimum cell count). Their ids are listed in [covariate_censored](dataset:covariate_censored).

### Timing
On the 1K SynPUF sample on Snowflake, three cohorts and the population take about 6.5 minutes. The time depends mostly on the number of analyses, not on the size of the data or the number of cohorts in the batch.

### Troubleshoot 🔧
1. The batch is refused
 - Error message:
 <div class="alert">
ValueError: The characterization batch cannot run: <br>
- {cohort name}: cohort {id} is already characterized. Tick Replace to characterize it again. <br>
- {cohort name}: cohort {id} has no successful build. Build it in Build Cohorts first.
 </div>
 - **Solution**: tick *Replace* for a cohort you want to redo, or build the cohort first in **Build Cohorts**. "Tick In batch on at least one cohort." means the batch is empty.
2. The run fails
 - Error message:
 <div class="alert">
ValueError: Characterization failed for {cohort ids} (see characterization_log): {error}
 </div>
 - **Solution**: read the error in [characterization_log](dataset:characterization_log). A run that fails while computing the covariates changes no result, and the saved batch is kept: fix the cause and click **Characterize cohorts** again.
3. Databricks: scratch tables
 - On Databricks, a run creates scratch tables named `rwdtmp_<project key>__ch_<name>` in the schema of the project variable `temp_schema`, or, if it is not set, in the schema of the `cohort` table. They are dropped at the end of the run, and any left by a crashed run are dropped at the start of the next one.
