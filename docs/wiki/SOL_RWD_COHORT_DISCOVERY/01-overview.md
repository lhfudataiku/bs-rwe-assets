<span id="version" style="color: grey; float: right"> Version 1.2.0</span>
# Real-World Data (RWD) Cohort Discovery

This solution provides a centralized repository to store and manage cohorts (clinical electronic phenotyping) from real-world data (e.g., electronic health records, medical claims data), adopting the [Observational Medical Outcomes Partnership (OMOP) Common Data Model (CDM)](https://www.ohdsi.org/data-standardization/) [Case Study & Walkthrough](article:2). It turns complex cohort SQL scripts into generalizable and reusable clinical electronic phenotyping for future advanced analytics.

Every built cohort can be characterized with OHDSI FeatureExtraction covariates and compared with the population through standardized differences. Any two cohorts can be compared on request in the dashboard. On request, the solution also extracts each cohort entry's covariates for a study downstream.

Who uses it:
 - **The data and informatics team** (for example biomedical informaticists) is the only user of this project. It configures the pipeline, ingests and builds cohorts, characterizes them, and extracts patient-level covariates.
 - **Clinical researchers and analytic teams** do not use the project. They review and discuss cohorts from the characterization figures, which the data team shares with them.
 - **Analytic teams running studies** (for example epidemiologists and health outcomes researchers) receive only the curated cohorts and covariates of their study, through access granted outside this solution. Version 1.2 prepares for a governance framework that manages these grants.



# Key Outcomes
## Shareable and Reusable Datasets
The RWD pipeline creates the centralized **cohort repository**, the **cohort characterization** and, on request, **patient-level covariates**. These datasets can support independent analytic projects, including business analysis, statistical estimation, and clinical modeling. Wiki [Output Datasets](article:26) for more details.

### Centralized Cohort Repository
The OMOP standardized results schema table " **cohort** " and " **cohort_definition** " store patient cohorts that are shareable and reusable for future analysis. For example, users can select and join cohorts to create a population of interest (eligible patients, clinical features, and outcomes) for statistical analysis and clinical prediction modeling.

### Cohort Characterization
Each built cohort is described with 35 OHDSI FeatureExtraction analyses: demographics, condition and drug groups, procedures, devices, measurements, observations, risk scores and visits. Each cohort is compared with the population, every person with at least 365 days of observation, through standardized differences. The results are stored in FeatureExtraction's aggregated format. Binary covariates held by fewer than 5 cohort entries are not stored or shown. See [Cohort Characterization](article:NEW-29).

### Patient-level Covariates
On request, the solution extracts the covariates of every entry of the chosen cohorts, from the same FeatureExtraction analyses, for a study downstream (for example, propensity models and outcome analyses). Cohorts are extracted whole, with no sampling. You choose the analyses per domain. Each domain has its own dataset, **patient_cov_**&lt;domain&gt;, and **patient_cov_ref** names every covariate. These datasets hold person-level data with no minimum cell count. See [Patient Covariates](article:NEW-30).

## Cohort Characterization Dashboard
The dashboard **Cohort Characterization** shows every characterized cohort, with no rebuild, to facilitate communication and validation of a cohort query. See [Dashboard](article:9).

### Cohort vs Population
The first page compares one cohort with the population. Pick the cohort in the page filter. The page shows the cohort's entries, demographics (age groups, sex, race and index year), the Charlson Comorbidity Index, observation time, and every covariate ranked by its standardized difference against the population.

> 📷 Screenshot pending: page "Cohort vs Population", a cohort selected in the filter, cohort statistics and demographics

> 📷 Screenshot pending: page "Cohort vs Population", Charlson index, observation time and "All covariates vs population"

### Cohort vs Cohort
The second page compares two cohorts. In the **Compare cohorts** tile, pick cohort A and cohort B. Cohort B defaults to the population. A pair not computed yet is computed in the database in a few seconds and kept for later views. Then select the pair in the page filters, cohort and comparator, to see the binary and continuous covariates side by side.

> 📷 Screenshot pending: page "Cohort vs Cohort", the Compare cohorts tile and the binary covariates table
