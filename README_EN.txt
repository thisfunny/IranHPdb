IRANHPDB — START HERE

1. Extract the whole ZIP before opening the app.
2. Windows_NoPython package: double-click IranHpDB.exe.
   Python package: double-click Open IranHpDB.cmd (Python with Tkinter required).
3. Search by strain name or accession and select a row.
4. Click View sequence to see the DNA, Show FASTA file to locate the exact
   file in File Explorer, or Copy FASTAs to save a copy in your chosen folder.

WHAT IS INCLUDED?
320 bacterial isolates and 211 verified assembled genome files.
109 isolates do not have an assembled genome file in this collection.
Raw sequencing files are NOT included. Public run accessions are retained
as external references, not counted as available sequence files on the home screen.

VIEWING A GENOME
Double-click an isolate with a genome, or select it and click View sequence.
The read-only preview shows up to 100,000 characters; it is not the full genome
when the file is larger. Use Copy FASTAs to obtain the complete original file.
Show FASTA file selects that exact file in File Explorer on Windows.
Ctrl-click several isolates to copy their FASTA files together.
Save results as CSV exports the displayed table for a spreadsheet.

KEEP IT SIMPLE
You normally need only the app and this guide. Collection is the supporting
folder: keep it beside the app and do not move its contents separately.
The app works offline and cannot edit database records.

OPTIONAL: MYSQL OR TECHNICAL FILES
MySQL instructions: Collection/README_MYSQL.md
MySQL import: Collection/Database/IranHpDB.sql
Genome files: Collection/Genomes
Spreadsheet copies: Collection/Metadata
Source evidence and validation: Collection/Sources and Collection/QC
Browser source and build tools: Collection/Scripts
MySQL is optional and is not installed by this application.
Paths stored in the database are relative to Collection, not the ZIP's top folder.

ABOUT THIS COLLECTION
IranHpDB is independent of BioGeneXplorer. It is a provisional public collection;
remaining source searches and country-conflict reviews are documented in
Collection/QC/summary_report.md. The owner cohort uses only the 26 public PS
genomes. The four unavailable assemblies and older local names are out of scope.

For Persian instructions, open README_FA.html beside this file.
Windows app: built and tested on Windows 11 x64; no Python installation needed.
Python edition: needs Python 3.10+ with Tkinter for the browser; CSV and MySQL
files do not require Python. Keep the whole folder when sharing or moving it.
