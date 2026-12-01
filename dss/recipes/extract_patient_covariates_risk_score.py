# Python recipe `extract_patient_covariates_risk_score` (SOL_RWD_COHORT_DISCOVERY; docs/solution_v1-2/scope.md R9, OD-48).
# Writes patient_cov_risk_score and patient_cov_ref_risk_score. The logic is in the project library (python/solution, pulled from this repo).
from solution.pipelines.extract_patient_covariates import extract_domain

extract_domain("risk_score")
