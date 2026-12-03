# Pipeline configuration
Connects the project to your OMOP data. The data and informatics team does it once, before ingesting any cohort: choose the connections in **Connection Reconfiguration**, then import the OMOP tables from the data preparation project in **Connect OMOP Common Data Model Standard Tables**. Import again when the source data changes.

How cohort scripts name OMOP tables is set in [Cohort Ingestion](article:29), **Cohort Script Table Naming**.


## Connection Reconfiguration
<div class="alert">
⚠️  This version of the Solution supports only Snowflake, Databricks, and Redshift SQL connections.
</div> 

### Step 1: Select connections
The Solution requires an SQL connection for the datasets and another for the project folders. 
<div class="alert">
We recommend that users use the built-in connection "dataiku-managed-storage" for the folders on **Dataiku Cloud**. The filesystem options are not compatible with this Solution on the cloud. 
</div>

The type of the main connection also sets the SQL dialect of the cohort scripts the project accepts: a script exported from Atlas for another dialect is refused at registration. See [Cohort Ingestion](article:29).

### Step 2: Activate/Deactivate data pipeline
<div class="alert">
Experimental feature: The SQL pipeline feature is considered experimental and not officially supported. In case of issues, you always have the option to turn off SQL pipelines on a per-project basis.
</div>

The Solution supports DSS SQL pipelines, which allow projects to execute long data pipelines with multiple steps without always having to write the intermediate data and re-read it at the next steps. The SQL pipeline function boosts performance and reduces storage and computation costs. Please read [DSS documentation on data pipeline](https://doc.dataiku.com/dss/latest/sql/pipelines/index.html).   

### Step 3: Run the scenario
Click the **Reconfigure Connections** button. It moves the project's datasets and folders to the selected connections and applies the SQL pipeline setting.

<div class="alert">
⚠️ Reconfiguring also empties the Original Scripts and Written Scripts folders. Upload and register your cohort scripts again afterwards.
</div>

> 📷 Screenshot pending: the Connection Reconfiguration section with Set Project Connections, Enable SQL Pipeline and the Reconfigure Connections button.

### Troubleshoot 🔧 
1. Unsupported connection type
 - **Error message** : 
 <div class="alert">
⚠️AssertionError: {connection_type} is not supported in this version! Supported SQL connections: Snowflake, Databricks, Redshift
 </div> 
 -  **Solution**: select a Snowflake, Databricks, or Redshift connection.

<br>
## Connect OMOP Common Data Model Standard Tables
The Solution requires a connection to OMOP CDM source datasets.
<div class="alert">
We recommend that users conduct data preparation and feature engineering steps in a separate project to match the expected format of the input datasets. 
</div> 

### Step 1: Select the source project
Select the data preparation project where users have all the required OMOP CDM datasets.

### Step 2: Multi-select OMOP tables
Users must select all the OMOP tables required for the cohort SQL scripts for the Solution to run correctly. The mandatory tables are selected by default.

### Step 3: Map OMOP tables to source
<div class="alert">
⚠️   The source input datasets must use the same SQL connection type as the main connection selected in Connection Reconfiguration. 
</div> 

Select the corresponding source dataset for each OMOP table. The select boxes list only the datasets of the data preparation project stored on the main connection's type. Until a data preparation project is chosen, they show "Select a data preparation project first". The source datasets must respect the OMOP CDM v 5.3 schema. Please review [Data Model](article:3) for complete information. 

The following OMOP tables are mandatory for the Solution:  **person** ,  **observation_period** ,  **visit_occurrence** ,  **condition_occurrence** ,  **drug_exposure** ,  **procedure_occurrence** ,  **device_exposure** ,  **measurement** ,  **observation** ,  **death** ,  **location** ,  **condition_era** ,  **drug_era** , and the vocabulary tables **concept** ,  **concept_ancestor** ,  **concept_relationship** . These tables are imported regardless of the previous step's selection. 

### Step 4: Import the tables
Click **Import Datasets**. It checks every selected source dataset against the OMOP CDM schema, then imports the tables into this project and builds them in one job. Column names are turned to uppercase; see [OMOP CDM Tables](article:11). The step fails at once if the data preparation project does not exist, and fails if any table could not be imported or built.

> 📷 Screenshot pending: the Connect OMOP Common Data Model Standard Tables section with the project select box, the table multiselects, the table mapping and the Import Datasets button.

### Troubleshoot 🔧 
1. Missing OMOP table
 - **Error message**:
 <div class="alert">
⚠️  ValueError: Expecting OMOP table '{dataset}' for import! All OMOP tables displayed in the Connect OMOP Common Data Model Standard Tables section require a source dataset.
</div> 
 -  **Solution**: Check if all OMOP tables have selected source datasets
2. OMOP CDM schema violation for the source datasets
 - **Error message** :  
  <div class="alert">
⚠️Required column(s) missing or mismatched in import dataset '{imported_table_name}' from Project '{project_key}'!! Expect column(s) '{required_columns}' for CDM Table '{dataset}'. 
  </div> 
 - **Solution**:  fix required columns in datasets at the source project. Column names may use any case. Check the types: dates must be `dateonly` and datetimes `datetimenotz`; the legacy `date` type fails the check.
 - **Error message** : 
<div class="alert">
⚠️Optional column datatype error in import dataset '{imported_table_name}' from Project '{project_key}'!! Expect column(s) '{optional_columns}' for CDM Table '{dataset}'.
 </div> 
 - **Solution**:  fix the data type of the optional columns in datasets at the source project.
