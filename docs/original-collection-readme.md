# IranHpDB

A provisional, populated offline collection of public *Helicobacter pylori* isolate genomes collected in Iran. Retrieval began **2026-11-25 UTC**. Exact request times are in `Sources/search_log.csv`.

The initial release contains **320 confirmed isolate records, 211 verified assembled FASTA genomes, and 267 public genomic WGS runs**. There are **109 raw-read-only isolates**. Raw reads are linked, not downloaded or assembled. The genome files total 350,545,636 bytes. This is a repository of sequences and evidence, not a biological analysis platform.

In the simplified release ZIPs, technical files are inside `Collection`; paths in this document are relative to that folder. The launcher and English/Persian quick guides are one level above it.

## Start here

- **Using your own MySQL server:** read [README_MYSQL.md](README_MYSQL.md) for the complete beginner guide, import checks, everyday browsing, genome-file use and troubleshooting.
- **Simple desktop window:** double-click `Open IranHpDB.cmd`. Search, filter, inspect evidence, copy selected FASTAs or save results for Excel. No SQL knowledge is required. In shared ZIPs, read `README_EN.txt` or `README_FA.html` beside the launcher first. The window opens the SQLite database read-only.
- **MySQL Workbench:** the local `IranHpDB` schema is imported and validated. Follow `Database/MYSQL_START_HERE.txt` to browse through the graphical result grid; new computers need one-time setup.
- Open `Metadata/Master_inventory.csv` in a spreadsheet program to browse one row per isolate.
- Use the original nucleotide FASTAs in `Genomes/` directly with BLAST or other bioinformatics software.
- Open `Database/IranHpDB.sqlite` with SQLite or a compatible desktop viewer. No server is needed.
- Read `QC/summary_report.md`, `QC/source_coverage.csv`, and the cohort reconciliation reports before interpreting coverage.
- `Database/IranHpDB.sql` is a populated MySQL 8 import. **Live MySQL 8.0.34 validation passed for this snapshot.**

Copy or extract the complete release folder onto another computer, preserving its subfolders. FASTA paths are relative to this folder and use forward slashes. CSV, FASTA and SQLite consumption requires no internet. Choose the Windows_NoPython ZIP for a bundled Windows x64 app: double-click IranHpDB.exe. Choose the Python ZIP for the source browser, which requires Python with Tkinter. Both contain identical data; see DISTRIBUTION.txt. The collection can also be read with other SQLite or spreadsheet tools without Python.

## Inclusion and identity

Only public isolate-level genome assemblies or public WGS/GENOMIC sequencing runs with collection-country evidence for Iran enter the main tables. Country is a sampling location, not an affiliation or ancestry label. Missing data remain NULL/empty. Sample-level country conflicts are withheld for review. Draft quality alone does not exclude an assembly.

Current NCBI assembly records are joined by BioSample. Authoritative GenBank/RefSeq pairs count as one logical assembly. Different samples are retained even when strain names or sequences match. IDs are persisted in `Metadata/stable_ids.json`; updates never reuse IDs. A future cross-BioSample merge requires explicit evidence and an ID redirect audit; no fuzzy merging is performed.

Excluded evidence includes amplicons, single genes, MLST-only records, transcriptomics and unsupported geography. WGS master records are cross-references, not downloadable genomes. `QC/legacy_nucleotide_reconciliation.csv` links 3,079 queried nucleotide records where possible; components are not counted separately.

## Cohorts and gaps

- **Own 30:** Supplementary Table S1 for DOI `10.1186/s12866-026-05688-z` identifies all 30 published PS strains and BioSamples. Twenty-six assembly accessions match current records and verified FASTAs. PSD1, PSE1, PSG2 and PSM3 have no public assembly resolved; the supplement explains that these assemblies were not accepted into GenBank. The owner has confirmed that these four assemblies will not become public; they are excluded from follow-up and kept only in the historical reconciliation record. The active cohort uses the 26 publicly available PS identities only, listed in QC/own_public_PS_genomes.csv. Older local names are out of scope.
- **Nature 2024:** Tables 1 and 2 join to 274 Iranian rows, 271 of which map to confirmed public WGS records. Three records have conflicting country evidence: the supplement says Iran, whereas BioSample says Australia: Perth. They remain under review. The tables label 260 Iranian rows newly reported, while the narrative reports 244; these are source counts, not additive unique-isolate totals. Paper quality/redundancy filtering is preserved as evidence, not reused as a repository exclusion rule.
- **HpGP:** All four Iranian chromosome accessions were checked against actual FASTA headers and PRJNA529500 records.
- **PRJNA1034282:** 267 public runs and associated samples were recovered, with 158 assemblies.
- NCBI global assembly metadata pagination returned 13,330/13,330 records. ENA metadata totals were independently checked: 14,202 samples, 5,258 runs, 9,710 assemblies and 7,951 WGS sets. These are worldwide source records, not Iranian isolate counts.
- PubMLST limits unauthenticated data to submissions through 2024-12-31. EnteroBase worksheet HTML was retrieved but the dynamic genome export remains unresolved. DDBJ independent search results remain unresolved. Dryad's attempted public API returned an unavailable-identifier message. Crossref coverage is a ranked 100-result subset. Europe PMC metadata retrieval does not mean all literature has been manually screened. Newer multinational publications still require accession-level follow-up.

**Do not describe this release as comprehensive.** Full historical/suppressed assembly discovery, automatic legacy-only FASTA recovery, full literature screening and newer restricted repository records remain incomplete. Source status is documented rather than inferred from a successful HTTP response.

## Data model and conventions

Five tables share one canonical dataset (`Metadata/canonical.json`). `Strains` contains isolates; `Genomes` contains logical assemblies; `Sequencing` contains unique public SRR/ERR/DRR runs; `References` contains public repositories/articles; `Strain_References` contains their evidence relationships. The SQL identifier `References` is consistently quoted. Views: `Master_Inventory` (one row per isolate) and `All_Assemblies`. Run and reference counts are aggregated before joins to prevent row multiplication.

`Metadata/data_dictionary.csv` describes the fields. All identifiers are strings, years are integers, unknown values are empty CSV fields/SQL NULL. No exact collection dates, patient labels, ages, sex, coordinates, contact details or clinical identifiers are included in the core tables. Collection-date precision and original geographic strings remain in public provenance. City/province fields are currently NULL because free-text locality values have not been mapped through an authoritative geographic gazetteer.

Genome length, contig count, contig N50 and GC percentage in `Genomes` are repository metrics. `QC/genome_file_metrics.csv` separately reports sum of FASTA sequence lengths (including N), number of sequence records, sequence-record N50 and GC/(A+C+G+T)*100. FASTA records can be scaffolds or replicons, not necessarily biological contigs. Original headers and sequence bytes are preserved. SHA-256 is over exact FASTA bytes. The canonical sequence digest uppercases sequences, ignores wrapping, sorts complete sequences, preserves multiplicity and does not reverse-complement them. Identical sequence alone never merges isolates.

Preferred assembly ranking: verified local download, assembly level (complete, chromosome, scaffold, contig), lower repository contig count, higher contig N50, stable accession tie-break. Only current records are eligible; version history discovery is incomplete. No assumption that RefSeq is superior is made. All 211 eligible logical assemblies in this snapshot are downloaded.

## MySQL and SQLite

With permission, a new validation schema and a new `IranHpDB` schema were created on the local MySQL 8.0.34 server. All values in five tables and two views matched the tested SQLite database; foreign key enforcement was enabled. Existing schemas were preserved. See `QC/live_mysql_validation.json` for the timestamp and hashes identifying the validated snapshot. This records a completed test, not continuous server monitoring. The export contains CREATE TABLE/view statements and populated INSERTs, no DROP DATABASE and no embedded passwords. UTF-8 text is serialized as hex conversion expressions to avoid quote/backslash ambiguity.

After separately approving database creation, create a new empty validation schema in Workbench, set it as the default, open `Database/IranHpDB.sql`, and execute it. Compare table counts with `QC/validation_report.json` and run `Database/example_queries.sql`. Import into a newly created `IranHpDB` only after validation and ensuring it does not replace an existing schema. Workbench's SQL editor is suitable for this plain SQL file.

CLI example (enter the password at the prompt):

```text
mysql -u USER -p
CREATE DATABASE IranHpDB_validation CHARACTER SET utf8mb4;
USE IranHpDB_validation;
SOURCE D:/path/to/IranHpDB/Database/IranHpDB.sql;
```

SQLite example:

```text
sqlite3 Database/IranHpDB.sqlite
SELECT COUNT(*) FROM Strains;
SELECT Genome_File FROM Genomes WHERE Is_Preferred=1 AND Download_Status='downloaded';
```

The returned paths can be supplied to external tools. IranHpDB is an independent collection with its own database and desktop browser.

## Reproduce and resume

Python 3.12.2 was used on Windows. Install pinned dependencies in an isolated environment. The workflow uses the documented NCBI Datasets REST API; the Datasets CLI was not installed. Requests are sequential, bounded, cached and retried with timeouts, backoff and jitter. E-utilities calls are limited to at most 2.5 requests/second. Genome packages contain batches of 25 and completed batches/files are checkpointed. A failed partial HTTP response is retried as a complete request; byte-range download continuation is not implemented.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe Scripts\iranhpdb.py all --resume
.\.venv\Scripts\python.exe Scripts\iranhpdb.py download --resume --retry-unresolved
.\.venv\Scripts\python.exe Scripts\iranhpdb.py build --offline
.\.venv\Scripts\python.exe Scripts\iranhpdb.py validate --offline
.\.venv\Scripts\python.exe -m pytest -q --basetemp work\pytest-temp
```

`discover`, `curate`, `download`, `build`, `validate`, `package`, `all` and `update` are available. `--dry-run` reports the requested action without downloading or changing files. `--workspace PATH` selects a project workspace. `--offline` prevents network actions. A release can be rebuilt offline from `Metadata/canonical.json`; complete re-curation requires retained `work/` evidence or fresh discovery.

`update` saves the previous canonical snapshot, performs fresh metadata retrieval in a new cache namespace, preserves IDs and verified existing FASTAs, and creates a new timestamped provisional ZIP without overwriting prior ZIPs. This update code has unit coverage for ID persistence/cache behavior but a second live release update has not been exercised. Newly published sources that the automated queries do not resolve require a documented accession mapping and explicit review, not manual invention of table rows.

Raw API responses, original supplements, HTTP caches, logs and environment files are retained only in the original workspace's `work/` and `.venv/`. They are excluded from the shareable ZIP. No private local research folders were read. No data was uploaded or published.

## Validation and source terms

See `QC/validation_report.json` for actual validation results. Checks cover nucleotide IUPAC content, nonempty records, checksums, package accession mapping, repository MD5 checksums, SQLite integrity/foreign keys, CSV/SQLite parity, stable IDs, accession uniqueness and one-row-per-isolate inventory. `manifest.sha256` covers every distributed file except itself. The ZIP is reopened, CRC-tested and checked against the manifest; its SQLite database and genome paths are tested from the archive. The ZIP checksum is saved alongside it.

Source genomes remain third-party public sequence data. See [NCBI policies](https://www.ncbi.nlm.nih.gov/home/about/policies/) and [ENA policies](https://www.ebi.ac.uk/ena/browser/about/data-policy). No blanket ownership or license over third-party content is asserted. Original copyrighted supplements, article PDFs and global archives are not redistributed. Public accession facts and source locators are retained. PubMLST and EnteroBase data are subject to their own access and reuse terms. Cite source articles listed in `Metadata/References.csv` and relevant repository accessions, as well as this dated provisional compilation.
