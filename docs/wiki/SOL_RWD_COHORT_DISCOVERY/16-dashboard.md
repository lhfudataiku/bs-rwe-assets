# Cohort Characterization
The dashboard [Cohort Characterization](dashboard:yBMGZvP) describes every characterized cohort and compares it with the population or with another cohort. It helps biomedical informaticists and clinical experts check that a cohort query selects the patients they expect.

The dashboard shows what [Cohort Characterization](article:NEW-29) last wrote. There is nothing to rebuild per cohort: every characterized cohort can be picked in the page filter.

It has two pages:
- **Cohort vs Population**: one cohort against the population.
- **Cohort vs Cohort**: any two cohorts side by side, computed on request.

## Definitions
The figures follow OHDSI FeatureExtraction. They differ from version 1.1 of the solution, which used its own definitions.

- **Population**: every person with at least 365 days of observation. Their index date is one year after the start of their first observation period, so each of them has exactly one year of history before index.
- **Cohort entries**: in OMOP, a cohort can represent a clinical phenotype, and a patient can meet its criteria several times. FeatureExtraction counts **cohort entries**, not distinct patients. A patient who entered the cohort twice counts twice.
- **Index date**: the cohort start date of the entry.
- **Covariates**: the 35 FeatureExtraction analyses of [Covariate Presets](article:NEW-34): demographics, condition and drug groups, procedures, devices, measurements, observations, risk scores and visits.
- **Share (prevalence)**: for a binary covariate, the share of cohort entries that have it in the analysis's window. The long-term window is the 365 days before index, index day included. The short-term window is the 30 days before index.
- **Standardized difference** between a cohort (1) and its comparator (2):
  - binary covariate, with shares p1 and p2: `(p1 − p2) / sqrt((p1(1 − p1) + p2(1 − p2)) / 2)`;
  - continuous covariate, with means m1, m2 and standard deviations s1, s2: `(m1 − m2) / sqrt((s1² + s2²) / 2)`.

  An absolute value below 0.1 is usually read as a negligible difference. These are **unadjusted** differences: they describe the cohorts and do not account for confounding.
- **Minimum cell count**: a binary covariate held by 1 to 4 cohort entries is not stored or shown anywhere. It is listed in [covariate_censored](dataset:covariate_censored). A comparison of two cohorts leaves out a covariate censored on either side.

## Page "Cohort vs Population"
Select a cohort in the **cohort** filter at the top of the page. It lists the characterized cohorts as "id · name", and shows one cohort at a time.

> 📷 Screenshot pending: page "Cohort vs Population" with its cohort filter and the Cohort Statistics row

### Cohort Statistics
- **Cohort ID**, **Cohort Name** and **Cohort Created Date**.
- **Cohort Entries**: the number of entries in the cohort.
- **Population**: the number of entries in the population.
- **Incidence**: cohort entries divided by population entries. Despite its title, this is a ratio of entries, not an incidence rate over person-years.

### Cohort Demographics
Age groups, sex, race and index year, each as a chart of the cohort's share next to the population's, beside a table with the cohort share, the population share and the standardized difference. Age is the age at index. Index year is the calendar year of the cohort start date; for the population it is the year of its index date, one year after the start of observation.

> 📷 Screenshot pending: the Cohort Demographics row (age groups, sex, race and index year charts with their tables)

### Cohort Disease Burden
**Charlson index statistics** gives the Charlson Comorbidity Index of the cohort and of the population in one table: N, mean, standard deviation, minimum, 10th and 25th percentiles, median, 75th and 90th percentiles, and maximum.

- The index predicts mortality from concurrent conditions such as heart disease, AIDS or cancer. The higher the score, the higher the predicted mortality.
- It uses FeatureExtraction's Romano adaptation: 17 condition categories weighted 1 to 6. One condition era is enough for a category, and only eras up to the index date count.
- **N** is the number of entries with a score above 0. The mean and the median include entries scoring 0.

> 📷 Screenshot pending: the Charlson index statistics table, cohort and population rows

### Cohort Observation Duration
**Observation time statistics** gives, in days, for the cohort only:
- **Prior observation time**: from the start of the observation period that contains the index date to the index date.
- **Post observation time**: from the index date to the end of that observation period.
- **Time in cohort**: from the cohort start date to the cohort end date.

The population is not shown here. Its index is fixed one year after the start of observation, so its prior observation is always 365 days.

> 📷 Screenshot pending: the Observation time statistics table

### All covariates
**All covariates vs population** lists every covariate of the 35 analyses, grouped by domain and ranked by absolute standardized difference, largest first. For each it gives the cohort value, the population value (the share of entries for a binary covariate, the mean for a continuous one), the standardized difference and its absolute value. The charts above cover demographics only; this table holds everything else.

> 📷 Screenshot pending: the All covariates vs population table

Every chart and table on this page runs in the database over a small precomputed table, in full: nothing is sampled.

## Page "Cohort vs Cohort"
This page compares two cohorts.

1. In the **Request a comparison** tile, pick **Cohort A** and **Cohort B**, then click **Compare**. Cohort A lists the characterized cohorts. Cohort B lists the population first, then the characterized cohorts, and defaults to the population. The two lists follow the page filters.
2. A pair that is already computed shows at once. Cohort B left at "Population" is always ready.
3. A new pair is computed in the database, in about a second, and saved, so it is never computed twice. The dashboard's datasets are then updated, which takes a few seconds more. The tile then reports "Done" and reloads the page with the pair selected. If the page does not reload, click **Show this pair on the dashboard**.
4. The **Binary covariates** and **Continuous covariates** tables show the pair, filtered by the page filters **cohort** (cohort A) and **comparator** (cohort B). The comparator filter lists only pairs already computed.

Binary covariates are ranked by absolute standardized difference within each domain. The tables give the cohort's and the comparator's share (binary) or mean and standard deviation (continuous), and the standardized difference.

Only users who can change the project can compute a new pair. Other viewers can see the pairs already computed; for a new one, the tile asks them to contact a project contributor.

> 📷 Screenshot pending: page "Cohort vs Cohort" with the Request a comparison tile and a computed pair

## Keeping the dashboard up to date
- The dashboard shows what **Characterize cohorts** last wrote. A rebuilt cohort keeps its figures until it is characterized again with *Replace*. See [Cohort Characterization](article:NEW-29).
- Characterizing a cohort again deletes its saved pairs. They are computed again on the next request.
- The scenario **Refresh Dashboard** only refreshes the charts' caches. It does not compute anything.
- Results computed on Snowflake, Redshift and Databricks can differ in the last digits, because each database rounds differently.

## Differences from version 1.1
- The reference is the population, not "everyone not in the cohort".
- Counts are cohort entries, not distinct patients, and age is the age at index.
- Observation times use the observation period that contains the index date.
- The Charlson index follows the Romano adaptation: one era is enough, and eras after index do not count.
- Visits are counted before index only, per visit concept.
- The county incidence map and the incidence rate per 1,000 person-years are removed. Quarterly prevalence is not part of this release.
