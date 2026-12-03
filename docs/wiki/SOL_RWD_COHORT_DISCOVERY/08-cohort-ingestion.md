# Cohort Ingestion
Builds the cohort repository: for each cohort, the patients who meet its definition, written to the OMOP results tables. Cohorts come from SQL scripts, for example exported from ATLAS. It needs the OMOP tables imported in [Pipeline Configuration](article:28). This part of the Project Setup has three sections:

1. **Cohort Script Table Naming**: set once, before the first batch.
2. **Upload and Register Cohort SQL Scripts**: for each batch of scripts.
3. **Build Cohorts**: for each batch, after it is registered.

It fills the two OMOP results tables [cohort](dataset:cohort) and [cohort_definition](dataset:cohort_definition). Ingestion is repeatable: run sections 2 and 3, in that order, for every new batch. The built cohorts are then reviewed in [Cohort Characterization](article:NEW-29) and extracted for a study in [Patient Covariates](article:NEW-30).

For what a cohort script must contain, read [Required Files](article:5).

## Cohort Script Table Naming
Each cohort script names the OMOP tables it reads. The Solution replaces those names with this project's tables, so it needs to know how your scripts write them. Choose one option in **How do your cohort scripts name OMOP tables?**. The choice is saved as you make it.

| Option | Use it when your scripts write | Example |
|--------|--------------------------------|---------|
| **OHDSI Atlas placeholders** (default) | the placeholders of a script exported from OHDSI Atlas | `@cdm_database_schema.person`, `@vocabulary_database_schema.concept`, `@target_database_schema.@target_cohort_table` |
| **Plain OMOP table names** | bare table names | `person`, `concept`, `cohort` |
| **One prefix for every table** | the same prefix before every table; type the prefix | with `cdm.`: `cdm.person`, `cdm.concept`, `cdm.cohort` |
| **Custom mapping table** | each table named its own way | type each table's name exactly as your scripts write it; leave a row blank if your scripts do not use that table |

The custom mapping table starts from the Atlas names. Its tables are grouped as Results, Clinical data and Vocabulary.

<div class="alert">
⚠️ Set this once, before registering scripts. It applies to every batch registered afterwards. If you change it later, register the affected scripts again with <b>Replace</b>.
</div>

> 📷 Screenshot pending: the Cohort Script Table Naming section with the four options, "OHDSI Atlas placeholders" selected.

## Upload and Register Cohort SQL Scripts
### Step 1: Upload cohort SQL scripts
Upload one or more scripts, one cohort per script. The [Original Scripts](managed_folder:PqOBn6B3) folder keeps every uploaded script.

### Step 2: Register a batch
The **Register cohorts** table has one row per uploaded script. Scripts appear as you upload them; **Refresh list** picks up any the automatic refresh missed. Each row shows a status:

- **New**: the script has not been written yet.
- **In batch, not written**: the script is in the saved batch, but the batch has not been written.
- **Written as cohort N**: the script is registered as cohort N.
- **Changed since written as cohort N**: the script was registered, then uploaded again with different content.

For a new script, the cohort id is the next free id. You can change it; 0 is accepted. The name and description are prefilled from the script's `-- name:` and `-- description:` comments, or the name from the file name. You can edit them.

Tick **In batch** for the scripts to register, then click **Register batch**. To write a cohort id that is already registered again, tick **Replace** as well.

A new script exported for another SQL dialect than the project's connection is marked in the table and is not ticked *In batch*.

### Step 3: Write the batch
Click **Write batch to cohort definition**. The batch is checked again, this time against the data:

- every ticked row has a name of at most 255 characters and a whole-number id, 0 or more, used once in the batch;
- an id already in [cohort_definition](dataset:cohort_definition) needs **Replace**;
- the script is in the Original Scripts folder and was exported for the project's SQL dialect;
- the table naming covers every table the script names;
- every OMOP table the script reads was imported in **Connect OMOP Common Data Model Standard Tables**.

If any check fails, nothing is written and every problem is listed. Otherwise the batch is written to [cohort_definition](dataset:cohort_definition), and each script, with its table names replaced by this project's tables, to the [Written Scripts](managed_folder:lMM00YKr) folder.

> 📷 Screenshot pending: the Upload and Register Cohort SQL Scripts section with the Register cohorts table (statuses, In batch and Replace ticks) and the Write batch to cohort definition button.

### Section outputs
1. [cohort_definition](dataset:cohort_definition): an OMOP results table. One row per registered cohort: id, name, description, and the script it was written from.
2. [Written Scripts](managed_folder:lMM00YKr): the scripts as the project runs them, one per cohort. Useful for debugging in a SQL notebook.
3. [uploaded_cohort_definition](dataset:uploaded_cohort_definition): the last written batch, which **Build Cohorts** runs.

### Troubleshoot 🔧
1. The batch is refused
 - Error message:
 <div class="alert">
ValueError: Cohort registration refused; nothing was written: <br>
- {script}: cohort {id} already exists. Tick Replace to rebuild it from this script, or choose another id. <br>
- ...
  </div>
 - **Solution**: every problem in the batch is listed, one per line. Fix each one in the Register cohorts table, click **Register batch**, then **Write batch to cohort definition** again. The most common lines are:
   - "Tick In batch on at least one script."
   - "{script}: the cohort id must be a whole number, 0 or more, not ..."
   - "{script}: cohort id {id} is also given to {other script}."
   - "{script}: the cohort needs a name."
   - "{script}: the script is not in Original Scripts."
2. Script exported for another SQL dialect
 - Error message:
 <div class="alert">
{script}: the script was exported for {dialect}, but this project runs on {connection type}. Export it from Atlas for {connection type}.
  </div>
 or
 <div class="alert">
{script}: the script is the untranslated OHDSI SQL template, which the solution does not run. Export it from Atlas for {connection type}.
  </div>
 - **Solution**: export the cohort from Atlas again for the SQL dialect of the project's main connection, upload it and register it. A PostgreSQL export is refused the same way.
3. The table naming does not match the script
 - Error message:
 <div class="alert">
Cohort {id} ({name}, {script}): the script uses {references}, which the '{table naming}' table naming does not cover. Check 'Cohort Script Table Naming' in Project Setup.
  </div>
 or
 <div class="alert">
Cohort {id} ({name}): No OMOP table was found in the script. Check that 'Cohort Script Table Naming' in Project Setup matches how the script names OMOP tables.
  </div>
 - **Solution**: choose the option in **Cohort Script Table Naming** that matches how your scripts name OMOP tables. Atlas exports need **OHDSI Atlas placeholders**.
4. Missing OMOP tables for the cohort script
 - Error message:
 <div class="alert">
Cohort {id} ({name}): Expecting input OMOP table(s) '{cdm tables}' for cohort script! Please add all required OMOP CDM tables to the Connect OMOP Common Data Model Standard Tables section
  </div>
 - **Solution**: add the tables in **Connect OMOP Common Data Model Standard Tables** and run **Import Datasets** again.
5. No batch saved
 - Error message:
 <div class="alert">
ValueError: No cohorts submitted. Register cohorts in Project Setup first.
  </div>
 - **Solution**: tick **In batch** for at least one script and click **Register batch** before **Write batch to cohort definition**.

<br>
## Build Cohorts
<div class="alert">
⚠️ Write a batch in <b>Upload and Register Cohort SQL Scripts</b> before running this section.
</div>

Click **Build cohorts**. It runs the scripts of the last written batch on the OMOP tables and fills the [cohort](dataset:cohort) table:

- Cohorts are built one at a time, each in one SQL session.
- If a cohort fails, the build logs the error and goes on with the next cohort. When all cohorts are done, the run fails if any cohort failed.
- Other cohorts in [cohort](dataset:cohort) are kept. A script exported from Atlas deletes its cohort's previous rows before writing new ones, so building a cohort again replaces it.

The **Built cohorts** table lists every written cohort with its latest build: id, name, description, script, number of subjects, status, and when it was last built. A cohort that was written but never built shows *not built*. Click **Refresh** to read it again.

The links **Review Cohort**, **Review Cohort Definition** and **Review Cohort Log** open [cohort](dataset:cohort), [cohort_definition](dataset:cohort_definition) and [cohort_building_log](dataset:cohort_building_log).

[cohort_building_log](dataset:cohort_building_log) gets one row per cohort and build:

| name                     | Description                                         | Datatype | Example                        |
|--------------------------|-----------------------------------------------------|----------|--------------------------------|
| run_timestamp            | start of the build, in UTC                          | string   | 2026-11-24T09:15:02Z           |
| cohort_definition_id     | cohort id                                           | int      | 1                              |
| cohort_definition_name   | cohort name                                         | string   | acute kidney injury            |
| cohort_count             | number of rows the cohort holds after the build     | int      | 3029                           |
| status                   | result of the build                                 | string   | SUCCESS or FAILED              |
| error                    | the error of a failed build, on one line            | string   |                                |
| original_script_filename | file name of the uploaded script                    | string   | cohort_script_chronic_t2dm.sql |

> 📷 Screenshot pending: the Build Cohorts section with the Build cohorts button, the three Review links and the Built cohorts table.

### Section outputs
1. [cohort](dataset:cohort): an OMOP results table, one row per cohort entry.
2. [cohort_building_log](dataset:cohort_building_log): every build of every cohort. Useful for debugging and tracking.

### Troubleshoot 🔧
1. A cohort failed to build
 - Error message:
<div class="alert">
⚠️ ValueError: Cohort building failed for {N} of {M} cohorts (see cohort_building_log): <br>
Cohort {id} ({name}): {error}
  </div>
 - **Solution**: read the error in [cohort_building_log](dataset:cohort_building_log) or the Built cohorts table. Fix the script, upload it again (it shows as *Changed since written*), tick **In batch** and **Replace**, write the batch, and build again. The other cohorts of the batch were built.
