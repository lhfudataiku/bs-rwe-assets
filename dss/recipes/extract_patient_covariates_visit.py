# Python recipe `extract_patient_covariates_visit` (SOL_RWD_COHORT_DISCOVERY; docs/solution_v1-2/scope.md R9, OD-48).
# Writes patient_cov_visit and patient_cov_ref_visit. The logic is in the project library (python/solution, pulled from this repo).
from solution.pipelines.extract_patient_covariates import extract_domain

extract_domain("visit")
