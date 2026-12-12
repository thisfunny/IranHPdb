# Changelog

## GitHub publication preparation — 2026-12-12

Prepared the existing v0.1.4-provisional Windows archive for distribution through GitHub Releases without changing its bytes or scientific contents. Added a download-oriented repository README, checksum verification instructions and a manual future-release workflow. Corrected the repository citation version to match the package changelog; the original archive citation remains unchanged. Preserved existing repository commits and files. This entry describes publication preparation, not a new database release or retrieval.

## v0.1.4-provisional — 2026-11-26 (Asia/Tehran)

Simplified both ZIPs to four top-level items: launcher, English quick guide, Persian RTL guide, and Collection folder. Added a read-only sequence preview and exact-file reveal for the selected FASTA. Removed the sequencing-run total from the app's home screen and the quick CSV export; external run accessions remain as references because raw read files are not distributed. Database and genome contents are unchanged.

## v0.1.3-provisional — 2026-11-26 (Asia/Tehran)

Provided two distributions with identical data: Windows_NoPython includes a bundled Windows x64 desktop executable; Python includes the source browser without that executable. Public cohort work now uses only the 26 available PS genomes. At the owner's instruction, the four unavailable assemblies and older local aliases are no longer follow-up tasks. Historical source accounting and previous releases are preserved.

## v0.1.2-provisional — 2026-11-26 (Asia/Tehran)

Added README_MYSQL.md for recipients installing the collection on their own MySQL servers, including prerequisites, Workbench import, expected checks, browsing, FASTA paths, troubleshooting and coverage limitations. Included the successful original-laptop MySQL validation record and the local setup tool. The dataset is unchanged. Earlier release archives are preserved.

## Live MySQL validation — 2026-11-26 (Asia/Tehran)

Created a separate validation schema and the new IranHpDB schema with user permission on MySQL 8.0.34. Full value comparisons passed for all five tables and both views in both schemas. Foreign key enforcement was enabled; existing databases were preserved. Credentials were entered locally and were not saved. The validation record includes SQL and SQLite hashes so a changed dataset does not inherit this validation result.

## v0.1.1-provisional — 2026-11-25

Added a standalone, read-only desktop browser with search, genome availability and diagnosis filters, evidence details, verified FASTA copying, spreadsheet export, and a double-click Windows launcher. Added plain-language instructions for both desktop browsing and MySQL Workbench, plus a read-only SQL import check script. Dataset contents are unchanged. All 34 automated tests and hidden desktop widget checks pass. Live MySQL import remains pending permission and validation. Python with Tkinter is required for the desktop window; this is not a bundled executable.

## v0.1-provisional — 2026-11-25

Initial execution in an empty workspace; no prior release was found there. Retrieved public metadata, reconciled mandatory published cohorts, downloaded and validated 211 assembled genomes, and built five populated tables in CSV, SQLite and MySQL-compatible SQL. Added provenance, conflict/gap reports, reproducible scripts, tests and a checksummed offline ZIP.

The release is provisional because source coverage and literature screening remain incomplete. No live MySQL import or original HP-to-PS local alias verification was performed. No existing release is overwritten.
