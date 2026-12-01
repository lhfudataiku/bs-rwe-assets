# Python recipe `record_patient_covariates` (SOL_RWD_COHORT_DISCOVERY; docs/solution_v1-2/scope.md R9, OD-54).
# Runs after the nine extract_patient_covariates_<domain> recipes; writes patient_cov_ref and patient_cov_log.
# The logic is in the project library (python/solution, pulled from this repo).
from solution.pipelines.extract_patient_covariates import record_patient_covariates

record_patient_covariates()
