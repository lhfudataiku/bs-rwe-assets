# Covariate Presets
The Solution describes cohort entries with analyses from OHDSI FeatureExtraction 3.14.0. Each analysis computes one family of covariates in one time window, for example "condition groups in the 365 days before index". This article lists the 35 analyses of this release.

- [Cohort Characterization](article:NEW-29) always runs all 35.
- [Patient Covariates](article:NEW-30) runs the analyses chosen per domain in **Choose Patient Covariates**.

The 35 are FeatureExtraction's 29 default analyses, plus six others: age at index, observation time before and after index, time in cohort, and visit counts in the 365 and 30 days before index. FeatureExtraction's full list of prespecified analyses is in [PrespecAnalyses.csv](https://github.com/OHDSI/FeatureExtraction/blob/v3.14.0/inst/csv/PrespecAnalyses.csv).

## Time windows
Windows are counted in days relative to the index date, the cohort start date of the entry:
- **365 days before index** (long term): day −365 to day 0. The index day is included.
- **30 days before index** (short term): day −30 to day 0.
- **Overlapping the index date**: a drug era that starts on or before the index date and ends on or after it.
- **Risk scores** use every condition era that starts on or before the index date.
- **Observation times** use the observation period that contains the index date.

A covariate id is the concept id × 1000 + the analysis id, so its last three digits name the analysis.

## Analyses by domain
*Type*: binary covariates are present or absent for an entry; continuous ones have a value (a count, a number of days, a score). *FeatureExtraction default*: switched on by default in FeatureExtraction. *Extract default*: selected when the Setup tiles are first shown; this is the set the Real World Evidence demo uses.

### Demographics (patient_cov_demographics)
| Id | Analysis | Window | Type | FeatureExtraction default | Extract default |
| --- | --- | --- | --- | --- | --- |
| 1 | Gender | — | binary | yes | yes |
| 2 | Age at index | index date | continuous | no | yes |
| 3 | Age group, 5 years | index date | binary | yes | no |
| 4 | Race | — | binary | yes | no |
| 5 | Ethnicity | — | binary | yes | no |
| 6 | Index year | index date | binary | yes | no |
| 7 | Index month | index date | binary | yes | no |
| 8 | Observation time before index | days from the start of the observation period to index | continuous | no | no |
| 9 | Observation time after index | days from index to the end of the observation period | continuous | no | yes |
| 10 | Time in cohort | days from cohort start to cohort end | continuous | no | no |

### Conditions (patient_cov_condition)
Condition groups: each condition era counts for its concept and every ancestor group of it in the vocabulary.

| Id | Analysis | Window | Type | FeatureExtraction default | Extract default |
| --- | --- | --- | --- | --- | --- |
| 210 | Condition groups | 365 days before index | binary | yes | yes |
| 212 | Condition groups | 30 days before index | binary | yes | no |

### Drugs (patient_cov_drug)
Drug groups: each drug era counts for its ingredient and its ancestor classes, such as ATC classes.

| Id | Analysis | Window | Type | FeatureExtraction default | Extract default |
| --- | --- | --- | --- | --- | --- |
| 410 | Drug groups | 365 days before index | binary | yes | yes |
| 412 | Drug groups | 30 days before index | binary | yes | no |
| 413 | Drug groups | overlapping the index date | binary | yes | no |

### Procedures (patient_cov_procedure)
| Id | Analysis | Window | Type | FeatureExtraction default | Extract default |
| --- | --- | --- | --- | --- | --- |
| 502 | Procedures | 365 days before index | binary | yes | no |
| 504 | Procedures | 30 days before index | binary | yes | no |

### Devices (patient_cov_device)
| Id | Analysis | Window | Type | FeatureExtraction default | Extract default |
| --- | --- | --- | --- | --- | --- |
| 602 | Devices | 365 days before index | binary | yes | no |
| 604 | Devices | 30 days before index | binary | yes | no |

### Measurements (patient_cov_measurement)
| Id | Analysis | Window | Type | FeatureExtraction default | Extract default |
| --- | --- | --- | --- | --- | --- |
| 702 | Measurements | 365 days before index | binary | yes | no |
| 704 | Measurements | 30 days before index | binary | yes | no |
| 710 | Measurement range groups (below, within, above normal) | 365 days before index | binary | yes | no |
| 712 | Measurement range groups (below, within, above normal) | 30 days before index | binary | yes | no |
| 714 | Measurement values as concepts | 365 days before index | binary | yes | no |
| 716 | Measurement values as concepts | 30 days before index | binary | yes | no |

### Observations (patient_cov_observation)
| Id | Analysis | Window | Type | FeatureExtraction default | Extract default |
| --- | --- | --- | --- | --- | --- |
| 802 | Observations | 365 days before index | binary | yes | no |
| 804 | Observations | 30 days before index | binary | yes | no |
| 806 | Observation values as concepts | 365 days before index | binary | yes | no |
| 808 | Observation values as concepts | 30 days before index | binary | yes | no |

### Risk scores (patient_cov_risk_score)
| Id | Analysis | Window | Type | FeatureExtraction default | Extract default |
| --- | --- | --- | --- | --- | --- |
| 901 | Charlson comorbidity index, Romano adaptation | conditions up to index | continuous | yes | yes |
| 902 | Diabetes Complications Severity Index (DCSI) | conditions up to index | continuous | yes | no |
| 903 | CHADS2 | conditions up to index | continuous | yes | no |
| 904 | CHA2DS2-VASc | conditions up to index | continuous | yes | no |

DCSI (902) reads the vocabulary table **concept_relationship**, which is mandatory in this release.

### Visits (patient_cov_visit)
| Id | Analysis | Window | Type | FeatureExtraction default | Extract default |
| --- | --- | --- | --- | --- | --- |
| 923 | Visit counts by visit type | 365 days before index | continuous | no | yes |
| 925 | Visit counts by visit type | 30 days before index | continuous | no | yes |

## Analyses with no rows on SYNPUF
The analyses run on any OMOP data, but the SYNPUF samples lack some of the fields they read:
- **714, 716, 806 and 808** return nothing: every `value_as_concept_id` in SYNPUF's measurement and observation tables is 0.
- **710 and 712** return nothing on the larger samples, such as 100K: no measurement has a normal range. On the 1K sample every measurement has normal ranges of 0 to 0 and no value, so FeatureExtraction files each one as "within normal range". These rows are kept; read them with that in mind.

On other OMOP data these analyses can return rows.

## Analyses not in this release
- **Any time prior.** On SYNPUF the population has one year of history, so for it "any time prior" equals the 365-day window, and a cohort with a longer history would look inflated against it.
- **The 180-day window** (medium term), and the occurrence-level and exposure-level analyses (as opposed to the condition and drug groups).
- **Other analyses** that FeatureExtraction does not switch on by default, such as distinct counts, overall visit counts, index year-month, care site and the Hospital Frailty Risk Score.
