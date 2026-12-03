The flow visually represents the project. Each flow zone serves a specific purpose, which will be explained in the following articles.

Due to the solution packaging process, the Solution flow looks like below:
> 📷 Screenshot pending: the flow as packaged, before Project Setup

Once users complete the project setup, the Solution will configure the flow into the final state:
> 📷 Screenshot pending: the flow after Project Setup, with every zone

The flow is complete once the project setup is done. Running the pipeline creates no recipe: the setup's scenarios build the recipes and datasets already in the flow.

- [OMOP CDM Tables](article:11): the zones [OMOP CDM Standard Table](flow_zone:0LEgNkl) and [OMOP Standardised Vocabulary](flow_zone:NygK4eL), which import the OMOP tables and the vocabulary tables and conform them to the solution's requirements
- [Cohort SQL Scripts](article:12)
- [Cohorts](article:13)
- [Characterisation](article:NEW-31)
- [Dashboard Zone](article:NEW-32)
- [Patient Covariates Zone](article:NEW-33): the zone [Patient Covariates](flow_zone:PTAOC4z) and one zone per domain, from "Patient Covariates: Demographics" to "Patient Covariates: Visits"

