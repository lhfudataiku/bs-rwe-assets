This flow zone prepares the characterization results for the dashboard [Cohort Characterization](dashboard:yBMGZvP): readable labels, the latest run per cohort, and the values of the page filters. Every recipe is a visual recipe on the SQL engine, so it runs in the database of the main connection.

> 📷 Screenshot pending: the Dashboard flow zone

## Recipes and datasets
| Recipe | Type | Input → output | What it does |
| --- | --- | --- | --- |
| [compute_covariate_ref_display](recipe:compute_covariate_ref_display) | Prepare | covariate_ref → [covariate_ref_display](dataset:covariate_ref_display) | Short covariate labels (without FeatureExtraction's long prefix) and a domain per analysis: Demographics, Condition group, Drug group, Procedure, Device, Measurement, Observation, Charlson index, Risk score, Visits |
| [compute_cohort_label](recipe:compute_cohort_label) | Prepare | cohort_definition → [cohort_label](dataset:cohort_label) | The label "id · name" of each cohort |
| [compute_characterization_latest](recipe:compute_characterization_latest) | Top N | characterization_log → [characterization_latest](dataset:characterization_latest) | The latest successful run per cohort, population included |
| [compute_covariate_balance_display](recipe:compute_covariate_balance_display) | Join | covariate_balance, covariate_ref_display, cohort_label → [covariate_balance_display](dataset:covariate_balance_display) | Standardized differences with labels for the covariate, the cohort and the comparator ("Population" for −1) |
| [compute_covariate_continuous_display](recipe:compute_covariate_continuous_display) | Join | characterization_latest, covariate_continuous, covariate_ref_display, cohort_label → [covariate_continuous_display](dataset:covariate_continuous_display) | Continuous covariates in long form: for each cohort, its own rows ("Cohort") and the population's ("Population") |
| [compute_cohort_summary](recipe:compute_cohort_summary) | Join | cohort_label, characterization_latest → [cohort_summary](dataset:cohort_summary) | One row per characterized cohort: id, label, name, description, created date, entries, population entries, last characterization |
| [compute_cohort_filter](recipe:compute_cohort_filter) | Prepare | cohort_summary → [cohort_filter](dataset:cohort_filter) | The values of the page filter of "Cohort vs Population" |
| [compute_comparison_filter](recipe:compute_comparison_filter) | Group | covariate_balance_display → [comparison_filter](dataset:comparison_filter) | The pairs already computed: the values of the page filters of "Cohort vs Cohort" |

## Why the filters have their own datasets
A dashboard tile fails to load when it reads the dataset that its page's filter takes its values from. So each page's filter reads a dataset that no tile on that page reads: [cohort_filter](dataset:cohort_filter) for "Cohort vs Population", [comparison_filter](dataset:comparison_filter) for "Cohort vs Cohort". This also keeps the cohort filter to characterized cohorts only.

## How the charts are built
- Each chart is built in its dataset's Charts tab, then published to the dashboard as an insight. Figures such as the "Incidence" card use the chart's custom aggregations, not extra columns in the flow.
- Every chart and table runs on the SQL engine over the whole dataset; nothing is sampled.
- There are no box plots: DSS's box plot computes quartiles from rows, and these datasets hold precomputed statistics. The statistics tables show the distributions instead.

## Who builds what
- **Characterize Cohorts** (scenario) rebuilds the whole zone after each characterization, in three steps: labels and latest runs, then the dashboard datasets, then the filter datasets.
- **The "Compare cohorts" webapp** rebuilds [covariate_balance_display](dataset:covariate_balance_display) and [comparison_filter](dataset:comparison_filter) after it computes a new pair, so that page "Cohort vs Cohort" shows the pair. The page's tables read the display copy, which carries the labels and domains, so the pair must reach it before the webapp reports it done.
- **Refresh Dashboard** (scenario) only refreshes the charts' caches. It builds nothing.

See [Dashboard](article:9) for what each page shows, and [Characterisation](article:NEW-31) for the tables this zone reads.
