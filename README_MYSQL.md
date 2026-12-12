# IranHpDB: using the database on your own computer

In the simplified ZIP, this guide is inside `Collection`. All paths below are relative to that folder. For example, the import is `Collection/Database/IranHpDB.sql` from the top-level folder. The app launcher and English/Persian quick guides are one level above this file.

This guide is for people who do not write code. It explains how to import the supplied collection into your own MySQL server and browse it in MySQL Workbench.

IranHpDB is an independent collection of public *Helicobacter pylori* genomes from isolates collected in Iran. It is separate from BioGeneXplorer. The current dataset is **provisional**, meaning that source coverage is still being completed.

## 1. What you receive

| Item | What it contains |
| --- | --- |
| `Database/IranHpDB.sql` | The populated MySQL database: table definitions, records and views |
| `Genomes/` | 211 assembled DNA sequence files in FASTA format |
| `Metadata/` | Spreadsheet-friendly CSV copies of the records and a data dictionary |
| `Database/IranHpDB.sqlite` | A portable alternative database that needs no server |
| `Database/check_import.sql` | Ready-made checks for your MySQL import |
| `Database/example_queries.sql` | Ready-made examples for browsing the collection |
| `QC/` and `Sources/` | Validation results, evidence, unresolved records and coverage limitations |

There are **320 isolates, 211 assembled genomes and 267 public sequencing-run records**. Of the isolates, 109 have raw-read links but no assembled genome file in this collection. Raw reads are not included. A sample can have several sequencing runs, so the totals describe different things and should not be added together.

**Keep the whole extracted folder.** MySQL stores metadata and relative genome-file paths; it does not store the FASTA sequence contents. Importing the SQL alone will not copy the genome files into MySQL.

## 2. What your computer needs

- A running **MySQL Server**, plus **MySQL Workbench** for the graphical interface. Workbench alone is not the database server.
- A MySQL account that can create a database, tables and views and insert/read records. This account is not necessarily your Windows login.
- The complete extracted IranHpDB release folder and enough space for it and your imported database. The FASTA files alone occupy about 351 MB; allow additional space for the remaining files and MySQL.

The export was imported and fully compared against SQLite on **MySQL 8.0.34**. Other server versions have not been tested for this release. SQLite and MariaDB are different products; this guide describes MySQL.

If you do not already have MySQL, use the [official MySQL Community downloads](https://dev.mysql.com/downloads/) or ask your computer administrator to install a supported server and Workbench. Use the credentials and port configured during that installation. Python is **not required** for the Workbench route. Internet access is not needed to browse the collection once the software and files are on your computer.

If you only want to search and copy genome files, the optional desktop browser is simpler: on Windows, double-click `Open IranHpDB.cmd`. The Windows_NoPython ZIP includes IranHpDB.exe and does not require Python. The Python ZIP requires Python with Tkinter for its browser. Both contain the same SQL and genomes. See the English or Persian quick guide beside the launcher.

## 3. Extract and connect

1. Extract the ZIP fully. Do not work inside the compressed ZIP window. For example, keep the collection in `C:\Research\IranHpDB`.
2. Open MySQL Workbench. Open your local connection, or use the **+** beside MySQL Connections to create one.
3. For a server on the same computer, the host is normally `127.0.0.1` and the port is normally `3306`. Use your own server settings if different. Enter your MySQL username and use **Test Connection**.
4. Enter the password in Workbench's password prompt. Do not put it in an SQL script, shared file or chat. Open the connection when the test succeeds.

## 4. Create a new database and import

This is a one-time operation on your computer. **If IranHpDB is already imported, skip to section 6.**

1. Look at the **SCHEMAS** panel on the left. A schema is MySQL's name for a database.
2. Right-click in that panel and choose **Create Schema**. Enter `IranHpDB`, choose character set `utf8mb4`, and use **Apply** to create it.
3. If a database named `IranHpDB` already exists, stop. Do not delete it or import over it. Use a new unused name such as `IranHpDB_copy` if you intentionally need another copy.
4. Double-click the new database name in SCHEMAS. It should appear in bold, indicating that it is the default database for this session. The import file does not choose a database for you.
5. Choose **File → Open SQL Script**, then open `Database/IranHpDB.sql` from the extracted folder.
6. Enable **Query → Stop Script Execution On Errors**. Clear any text selection, then use the toolbar command **Execute the selected portion of the script or everything, if there is no selection**. Execute the whole file, not only the statement at the cursor.
7. Wait until execution finishes. Review **Action Output** at the bottom for errors. If an error occurs, stop and use the troubleshooting section. Do not repeatedly run the import into the partially populated database.

The [Workbench navigator documentation](https://dev.mysql.com/doc/workbench/en/wb-sql-editor-navigator.html) explains schema selection. The [SQL toolbar documentation](https://dev.mysql.com/doc/workbench/en/wb-sql-editor-toolbar.html) and [Query menu documentation](https://dev.mysql.com/doc/workbench/en/wb-sql-editor-main-menu.html) explain execution and stopping on errors. Labels may differ slightly between Workbench versions.

## 5. Check your import

With your new schema still selected as the default, open `Database/check_import.sql` and execute the whole file. Inspect each result tab.

| Table | Expected rows in this release |
| --- | ---: |
| Strains | 320 |
| Genomes | 211 |
| Sequencing | 267 |
| References | 801 |
| Strain_References | 1,099 |

All **Orphans** results must be **0**. `Inventory_Rows` must be **320**. Availability counts should be 4 complete assemblies, 207 draft assemblies and 109 raw-read-only isolates.

If a result differs or any import error occurred, the installation is not ready. Keep the error message and ask the collection maintainer or your administrator to investigate.

These are basic import checks. The included `QC/live_mysql_validation.json` records a stronger test on the original laptop: every value in all five tables and both views matched SQLite, and foreign key enforcement was enabled. That report does **not** mean your own server was tested. The original laptop also has a separate validation schema; everyday users should open `IranHpDB`.

## 6. Browse without writing SQL

1. Refresh the SCHEMAS panel, then expand your `IranHpDB` database.
2. Expand **Views**. Right-click **Master_Inventory** and choose **Select Rows – Limit 1000** (the displayed limit may differ).
3. The results show one row per isolate. With a limit of 1000, all 320 current isolates fit in the result.
4. Read `Original_Strain_Name`, `Genome_Availability`, `Assembly_Level`, `Disease` and `Genome_File`. Empty/NULL cells mean information was not recorded; they do not mean zero or a negative result.
5. Open **All_Assemblies** the same way to browse the 211 assembly records.
6. Use the result grid's export control to save a CSV that can be opened in a spreadsheet. Export the intended result set, and check the number of rows; a display limit can restrict what was retrieved.

This browsing method is also described in the [Workbench FAQ](https://dev.mysql.com/doc/workbench/en/workbench-faq.html). Treat the collection as read-only while browsing. Workbench can edit tables when your account has permission; the separate IranHpDB desktop browser always opens SQLite read-only.

For ready-made searches, open `Database/example_queries.sql`, select one complete query and execute the selection. You do not need to change the source tables.

## 7. Find and use a genome file

`Genome_File` is a path relative to the extracted collection folder. If it begins with `Genomes/`, open the `Genomes` subfolder and find the exact filename shown. For an extraction under `C:\Research\IranHpDB`, that file is under `C:\Research\IranHpDB\Genomes`.

Use the FASTA file as input to your chosen sequence-analysis software. Copy it to a working folder if your analysis will modify it. The **Copy FASTAs** button in the optional desktop browser handles this for you and checks the copied bytes.

Moving the entire collection folder preserves its relative paths. Moving only the SQL file does not. A raw-read-only isolate has no assembled FASTA to open here; its public sequencing accessions are in the Sequencing table.

## 8. Common problems

| Problem | What to do |
| --- | --- |
| Cannot connect to MySQL | Confirm that MySQL Server is installed and running, and check your host and port. Workbench by itself cannot host the database. |
| Access denied / error 1045 | Check your MySQL username and password. Ask the server administrator if your account is permitted to connect. |
| No database selected / error 1046 | Double-click your new schema so its name is bold, then run the intended script. |
| Database/table already exists | Stop. Do not overwrite or delete it. Use a new unused schema for a fresh import or inspect the previous attempt. |
| Permission denied while creating objects | Ask the server administrator to import the collection or provide the necessary permissions. |
| Tables or views do not appear | Refresh SCHEMAS, confirm the selected database, and check Action Output for errors. |
| Genome file is missing | Confirm that the entire ZIP was extracted and its `Genomes` folder is still present. SQL alone contains no FASTA files. |
| Only some records are displayed | Check filters and Workbench's row limit. Expected table counts are in section 5. |

## 9. What is complete and what remains

Ready now: populated MySQL and SQLite databases, CSV exports, 211 verified FASTAs, source/evidence links, the desktop browser, checksummed release packages, and live MySQL validation on the original laptop. The 211 genomes include 4 complete, 183 contig-level and 24 scaffold-level assemblies.

Still pending: broader literature screening; unresolved EnteroBase exports and independent DDBJ results; newer restricted PubMLST records; unavailable Dryad material; country-conflict review; and more historical/suppressed-assembly discovery. City and province fields remain unresolved where no authoritative mapping is available. See `QC/source_coverage.csv`, `QC/candidate_review.csv` and `QC/summary_report.md` for details.

For the project's own 30-isolate cohort, all 30 published PS identities were reconciled and 26 public genome assemblies are included. The owner has confirmed that the four unavailable assemblies will not become public; they are not follow-up tasks. Use the 26 publicly available PS identities in QC/own_public_PS_genomes.csv. Older local names are out of scope. There is no need for a user to resolve these gaps to browse the available collection, but it must not be described as comprehensive.

When sharing, distribute the complete release ZIP with its checksum. Cite the source articles and accessions in `Metadata/References.csv` and this dated provisional compilation; see `CITATION.cff` and `README.md`. Source data retain their original reuse terms.
