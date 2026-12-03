This section details all the requirements needed to run this solution

The solution runs on Dataiku **DSS 15.2 or later** and requires either a **Databricks**, **Snowflake** or **Redshift** connection. Release 1.2.0 was built and verified on DSS 15.2.0: the custom Project Setup tiles, the dashboard filters on charts and dataset tables, and the webapp tile on the dashboard depend on it.

The solution needs no dedicated code environment. The project and its Python recipe use the instance's default Python environment, which must provide **pandas** and **numpy** (the DSS built-in environment does). The solution code imports nothing else outside the Python standard library and the `dataiku` packages.

### One type of SQL connection
The OMOP tables of the data preparation project must sit on the same type of SQL connection as the project's main connection: Snowflake tables for a Snowflake project, and so on. Cohorts, the characterization and the patient-level extract all run in the database.
