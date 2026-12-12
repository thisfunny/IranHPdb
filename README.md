# IranHpDB

A provisional offline database of *Helicobacter pylori* isolates collected in Iran, with public-source metadata, assembled genome sequences, references, and a portable desktop browser.

**[Download the complete database — v0.1.4-provisional (117.3 MB)](https://github.com/thisfunny/IranHPdb/releases/download/v0.1.4-provisional/IranHpDB_v0.1.4-provisional_Windows_NoPython_20261125T214210Z.zip)**

[Release and checksum](https://github.com/thisfunny/IranHPdb/releases/tag/v0.1.4-provisional) · [MySQL guide](README_MYSQL.md) · [Data dictionary](Metadata/data_dictionary.csv) · [Limitations](QC/summary_report.md)

Download the named database asset. GitHub's automatically generated **Source code (zip)** contains repository files and does **not** contain the complete database or genomes. The executable already present in this repository also needs the complete archive's Collection folder.

## Snapshot and verified contents

Version **0.1.4-provisional**; source retrieval began **2026-11-25 UTC**. The original changelog dates this package 2026-11-26 in Asia/Tehran. Publication does not refresh or alter scientific records.

| Component | Count |
| --- | ---: |
| Strain records | 320 |
| Assembled genomes / FASTA files | 211 |
| Sequencing-run records | 267 |
| Reference records (repositories and literature) | 801 |
| Strain–reference relationships | 1,099 |
| Raw-read-only isolates | 109 |

Counts were checked against the packaged CSV and SQLite tables. The 211 genome files occupy 350,545,636 uncompressed bytes. Sequencing runs are accession records: raw reads are not included. The original ZIP contains 285 files; all 284 entries in its internal manifest pass SHA-256 verification. SQLite integrity and foreign-key checks pass. These are packaging and database checks, not new biological analyses.

## Download, verify and open

Download the ZIP and its matching `.sha256` asset. On PowerShell:

```powershell
Get-FileHash .\IranHpDB_v0.1.4-provisional_Windows_NoPython_20261125T214210Z.zip -Algorithm SHA256
Expand-Archive .\IranHpDB_v0.1.4-provisional_Windows_NoPython_20261125T214210Z.zip -DestinationPath .\IranHpDB-extracted
```

Expected SHA-256:

```text
8b0315a17962f5a657f13f4f94bfe219f68037c9dd7a935b9398a26ab6ca48dd
```

Extract the entire archive. On Windows x64, open `IranHpDB/IranHpDB.exe`; keep `Collection` beside it. The portable read-only browser includes its Python runtime and needs no MySQL server. Other platforms can use CSV, SQLite and FASTA files directly; the executable is Windows-only.

## Database structure and use

Inside the archive:

```text
IranHpDB/
  IranHpDB.exe
  README_EN.txt
  README_FA.html
  Collection/
    Database/   MySQL SQL export, SQLite database, schema and queries
    Genomes/    211 original nucleotide FASTAs
    Metadata/   CSV tables, canonical JSON, identifiers and dictionary
    Sources/    source register, evidence and search records
    QC/         validation, coverage and reconciliation reports
    Scripts/    original Python tools and browser
    THIRD_PARTY/ bundled software notices
```

The main repository provides lightweight tables, schema, queries, scripts, guides and QC reports for inspection. The complete SQL export, SQLite database and genome collection are distributed in the Release ZIP. Genome files are not duplicated in Git.

The five core tables are `Strains`, `Genomes`, `Sequencing`, `References`, and `Strain_References`; views are `Master_Inventory` and `All_Assemblies`. Unknown values remain empty CSV fields or SQL NULL. See [field definitions](Metadata/data_dictionary.csv).

**SQLite:** from the extracted `IranHpDB/Collection` directory:

```text
sqlite3 -readonly Database/IranHpDB.sqlite
SELECT COUNT(*) FROM Strains;
SELECT Genome_File FROM Genomes WHERE Is_Preferred=1 AND Download_Status='downloaded';
```

**MySQL 8:** follow the [installation and import guide](README_MYSQL.md). Create a new empty schema to avoid affecting existing databases. From the MySQL client, enter your password at the prompt:

```text
mysql -u USER -p
CREATE DATABASE IranHpDB_validation CHARACTER SET utf8mb4;
USE IranHpDB_validation;
SOURCE D:/path/to/IranHpDB/Collection/Database/IranHpDB.sql;
SOURCE D:/path/to/IranHpDB/Collection/Database/check_import.sql;
```

Use the supplied [example queries](Database/example_queries.sql). The packaged [MySQL validation record](QC/live_mysql_validation.json) documents the original MySQL 8.0.34 test; publication has not rerun that server test.

**Genomes and metadata:** open `Collection/Metadata/Master_inventory.csv` for one row per isolate. `Genome_File` paths resolve relative to `Collection`, where `Genomes/` contains the FASTAs. Preserve their filenames and directory relationships. CSV and SQLite browsing is available offline.

## Sources and limitations

Accession and country evidence comes from public repositories including NCBI and ENA, with literature and cohort reconciliation recorded in [Sources](Sources) and [QC](QC). Read the [source coverage table](QC/source_coverage.csv) before interpreting completeness. Country denotes sampling location, not ancestry or author affiliation.

This snapshot is **not comprehensive**. Literature screening and historical assembly discovery remain incomplete; some repository exports were unresolved or restricted. Country conflicts are withheld for review. City and province fields are currently NULL. Four assemblies in the historical 30-strain cohort are unavailable and are not included; the active public PS cohort contains 26 genomes. Missing raw reads have not been assembled. No new scientific analysis or independent verification of every source claim was performed for GitHub publication.

## Citation, authorship and reuse

The supplied citation identifies **Mohammadreza Najafi Disfani** as author. Cite IranHpDB, version 0.1.4-provisional, the dated source snapshot and this repository, together with the original articles and accessions listed in [References.csv](Metadata/References.csv). [CITATION.cff](CITATION.cff) provides machine-readable citation information. No DOI is assigned here.

No new license is assigned. Third-party sequences and metadata retain their applicable source terms; public access alone does not establish unrestricted reuse. See [NCBI policies](https://www.ncbi.nlm.nih.gov/home/about/policies/), [ENA policy](https://www.ebi.ac.uk/ena/browser/about/data-policy), source references and [bundled software notices](THIRD_PARTY/NOTICE.txt). Copyrighted article PDFs and original supplements are not included.

The archive is preserved byte for byte, including its original citation file, which still labels the initial version 0.1-provisional. The repository citation is updated to the package version documented by the archive name and changelog. Scientific data are unchanged.

## Future releases

Follow [the manual publication workflow](docs/PUBLISHING.md). It accepts a new existing archive, preserves prior releases and refuses to overwrite a release tag. No automatic publication is configured. Original development scripts are retained for transparency; publishing an existing snapshot does not require running them.
