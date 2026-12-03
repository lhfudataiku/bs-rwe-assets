This flow zone stores the uploaded cohort SQL scripts and registers them: it writes the scripts the project runs and populates the OMOP table 'cohort_definition'. It is run from [Cohort Ingestion](article:29), **Upload and Register Cohort SQL Scripts**.

> 📷 Screenshot pending: the Cohort SQL Scripts flow zone: the Original Scripts folder, the register_cohorts recipe and its three outputs.

- [Original Scripts](managed_folder:PqOBn6B3) folder stores every uploaded cohort SQL script.
- [register_cohorts](recipe:register_cohorts), a Python recipe, registers the batch saved in Project Setup's **Register cohorts** table. It checks the whole batch against the data first; if any check fails, it writes nothing and lists every problem. Names and descriptions are written in-database as escaped SQL literals, so quotes in them do no harm. Its outputs:
  - [Written Scripts](managed_folder:lMM00YKr) folder stores each registered script with its table names replaced by this project's tables, one per cohort, in the form the project runs.
  - [cohort_definition](dataset:cohort_definition), the OMOP results table of registered cohorts: id, name, description, and the script each cohort was written from.
  - [uploaded_cohort_definition](dataset:uploaded_cohort_definition) holds the last written batch, which the [Cohorts](article:13) zone builds.
