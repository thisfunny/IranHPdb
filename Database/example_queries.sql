-- Works with SQLite and MySQL 8 after selecting/importing the database.
SELECT COUNT(*) AS Isolates FROM Strains;
SELECT COUNT(*) AS Logical_Assemblies FROM Genomes;
SELECT COUNT(*) AS Public_WGS_Runs FROM Sequencing;
SELECT * FROM Master_Inventory WHERE Original_Strain_Name = 'PSA2';
SELECT * FROM Master_Inventory WHERE BioSample_ID = 'SAMN39330798';
SELECT * FROM All_Assemblies WHERE GenBank_Accession = 'GCA_041645725.1';
SELECT * FROM Master_Inventory WHERE Province = 'Tehran';
SELECT * FROM Master_Inventory WHERE City = 'Tehran';
SELECT * FROM Master_Inventory WHERE LOWER(Disease) = 'gastritis';
SELECT * FROM Genomes WHERE Is_Preferred = 1;
SELECT * FROM Genomes WHERE Assembly_Level = 'Complete Genome';
SELECT * FROM Genomes WHERE Assembly_Level IN ('Contig','Scaffold');
SELECT * FROM Strains WHERE Genome_Availability = 'raw_reads_only';
SELECT * FROM Genomes WHERE Download_Status <> 'downloaded' OR Genome_File IS NULL;
-- Export this single column for external sequence-analysis programs.
SELECT Genome_File FROM Genomes WHERE Is_Preferred = 1 AND Download_Status = 'downloaded';
