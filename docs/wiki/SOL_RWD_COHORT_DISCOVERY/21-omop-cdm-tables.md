This flow zone is where the input datasets are added to the project, and their schema is checked and conformed to the solution requirement. Data preparation and feature engineering steps should be done in a separate project to match the expected input datasets format illustrated in the following article: [Data Model](article:3)

> 📷 Screenshot pending: the OMOP CDM Standard Table flow zone with the imported tables and their format_ recipes.

Input datasets are selected and imported via [Project Setup](article:8), **Connect OMOP Common Data Model Standard Tables**. Each selected table is shared from the data preparation project and written to this project's main connection by a prepare recipe, `format_<table>`. The recipe renames every column whose name is not already uppercase to **UPPERCASE**, mixed-case names included, and converts `bigint` to `int` and `double` to `float`. All imported tables are built in one job; if that build fails, the import step fails. Read [Data Model](article:3), section *Column names*, for why column names must be uppercase, and for all possible input datasets.

The vocabulary tables (concept, concept_ancestor, concept_relationship and any others selected) are imported the same way, into the zone **OMOP Standardised Vocabulary**.

⚠️ The import datasets and the prepare recipes only appear after completing the Project Setup, [Import Datasets from DataPrep Project](scenario:IMPORTDATASETSFROMDATAPREPPROJECT). A table removed from the selection is removed from the project at the next import.
