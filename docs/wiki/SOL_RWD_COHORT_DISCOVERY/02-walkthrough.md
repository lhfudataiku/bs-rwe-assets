This walkthrough is a short guided path through the solution. Each step links to the article that explains it in full. The solution has two main components: the [Project Setup](article:8), which runs the pipeline, and the dashboard **Cohort Characterization**, which shows the results.

# Project Setup
The Project Setup has four parts. Run them in this order the first time. Afterwards, repeat only the parts you need.

![Setup pipeline configuration](Zyz6hqutXDqm)

![Setup cohort ingestion](qBoRx1EqdAgD)

![Setup cohort characterization](PhGiJVHx0oKO)

![Setup patient covariates](VAtk6EDMxN8H)

## 1. Pipeline Configuration (one-time)
Configure the data pipeline once. [Pipeline Configuration](article:28)

1. **Connection Reconfiguration**: choose the project's SQL connection (Snowflake, Databricks or Redshift) and the folder connection, then run the reconfiguration.
2. **Connect OMOP Common Data Model Standard Tables**: choose the data preparation project, select the OMOP tables, give each one its source dataset, and import them. The source datasets must sit on the same type of SQL connection as the project and follow the [Data Model](article:3).

## 2. Cohort Ingestion (per batch)
Ingest cohorts from SQL scripts, in batches. [Cohort Ingestion](article:29)

1. **Cohort Script Table Naming**: set once how your scripts name the OMOP tables.
2. **Upload and Register Cohort SQL Scripts**: upload the scripts, tick the scripts of a batch in the **Register cohorts** table and click **Register batch**, then click **Write batch to cohort definition**. An id already registered is refused unless you tick *Replace*. If any check fails, nothing is written and every problem is listed.
3. **Build Cohorts**: click **Build cohorts** to fill the **cohort** table. **Built cohorts** lists every cohort with its count, status and latest build. A failed cohort is logged in **cohort_building_log**, and the run fails at the end.

## 3. Cohort Characterization (after one or more batches)
Describe each built cohort and compare it with the population. [Cohort Characterization](article:31)

1. **Characterize Cohorts**: in **Characterization batch**, new cohorts are ticked by default. Click **Save batch**, then **Characterize cohorts**. A cohort already characterized is redone only when you tick *Replace*.
2. The run also rebuilds the datasets the dashboard reads, so the new cohorts appear in its filter. **Open Dashboard** opens it.

## 4. Patient Covariates (on request, per study)
Extract the covariates of every entry of the cohorts a study needs. [Patient Covariates](article:32)

1. **Choose Patient Covariates**: pick the analyses per domain in the nine selection tiles. See [Covariate Presets](article:36).
2. **Extract Patient Covariates**: tick *In batch* for the cohorts in **Extraction batch**, click **Save batch**, then **Extract patient covariates**. The nine domains run in parallel. An analysis already extracted for a cohort is redone only with *Replace*.

# Dashboard: Cohort Characterization
The dashboard shows what **Characterize Cohorts** last wrote. Every characterized cohort is in its filter. Counts are cohort entries: a patient who enters a cohort several times counts each time. [Dashboard](article:9)

## Page "Cohort vs Population"
1. Pick a cohort in the page filter.
2. Read its entries, demographics, Charlson Comorbidity Index and observation time against the population: every person with at least 365 days of observation.
3. Read **All covariates vs population**, ranked by absolute standardized difference.

![Cohort vs population statistics](sHbnPI4OI22o)

## Page "Cohort vs Cohort"
1. In the **Compare cohorts** tile, pick cohort A and cohort B. Cohort B defaults to the population.
2. Request the pair. A pair not computed yet is computed in a few seconds.
3. Select the pair in the page filters, cohort and comparator, and read the binary and continuous covariates side by side.

![Request cohort comparison](N2bshJUUWdBT)

![Comparison binary covariates](OfcHYGakRQsO)

# Project Output Datasets
Other projects can read the cohort repository, the characterization and the patient-level covariates. [Output Datasets](article:26)

# Conclusion
The Project Setup gives a no-code interface to a complex cohort pipeline. Configure it once, then grow the cohort repository batch by batch, characterize the new cohorts, and review them in the dashboard. When a study needs them, extract the patient-level covariates of complete cohorts.
