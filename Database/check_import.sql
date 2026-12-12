-- Read-only checks. Run after importing into the new validation schema.
SELECT 'Strains' AS Table_Name, COUNT(*) AS Actual, 320 AS Expected FROM Strains
UNION ALL SELECT 'Genomes', COUNT(*), 211 FROM Genomes
UNION ALL SELECT 'Sequencing', COUNT(*), 267 FROM Sequencing
UNION ALL SELECT 'References', COUNT(*), 801 FROM `References`
UNION ALL SELECT 'Strain_References', COUNT(*), 1099 FROM Strain_References;

SELECT 'Genomes without isolate' AS Check_Name, COUNT(*) AS Orphans
FROM Genomes g LEFT JOIN Strains s ON s.Strain_ID=g.Strain_ID WHERE s.Strain_ID IS NULL
UNION ALL SELECT 'Runs without isolate', COUNT(*)
FROM Sequencing q LEFT JOIN Strains s ON s.Strain_ID=q.Strain_ID WHERE s.Strain_ID IS NULL
UNION ALL SELECT 'Evidence without isolate', COUNT(*)
FROM Strain_References r LEFT JOIN Strains s ON s.Strain_ID=r.Strain_ID WHERE s.Strain_ID IS NULL
UNION ALL SELECT 'Evidence without reference', COUNT(*)
FROM Strain_References s LEFT JOIN `References` r ON r.Reference_ID=s.Reference_ID WHERE r.Reference_ID IS NULL;

SELECT Genome_Availability, COUNT(*) AS Isolates FROM Strains GROUP BY Genome_Availability;
SELECT COUNT(*) AS Inventory_Rows FROM Master_Inventory;
