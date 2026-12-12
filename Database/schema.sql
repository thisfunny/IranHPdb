CREATE TABLE `Strains` (
  `Strain_ID` VARCHAR(255) PRIMARY KEY,
  `Original_Strain_Name` TEXT,
  `BioSample_ID` VARCHAR(255),
  `Country` VARCHAR(255),
  `Province` VARCHAR(255),
  `City` VARCHAR(255),
  `Collection_Year` INTEGER,
  `Isolation_Source` TEXT,
  `Disease` TEXT,
  `Genome_Availability` VARCHAR(255),
  `Origin_Evidence` TEXT,
  UNIQUE (`BioSample_ID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `Genomes` (
  `Genome_ID` VARCHAR(255) PRIMARY KEY,
  `Strain_ID` VARCHAR(255),
  `BioProject_ID` VARCHAR(255),
  `GenBank_Accession` VARCHAR(255),
  `RefSeq_Accession` VARCHAR(255),
  `WGS_Accession` VARCHAR(255),
  `Assembly_Level` VARCHAR(255),
  `Genome_Length_bp` INTEGER,
  `GC_Content` DECIMAL(8,4),
  `Contig_Count` INTEGER,
  `N50` INTEGER,
  `Genome_File` VARCHAR(255),
  `Download_URL` TEXT,
  `Release_Date` VARCHAR(255),
  `Is_Preferred` INTEGER,
  `Download_Status` VARCHAR(255),
  `SHA256` VARCHAR(255),
  `Source_Repository` VARCHAR(255),
  FOREIGN KEY (`Strain_ID`) REFERENCES `Strains` (`Strain_ID`),
  UNIQUE (`GenBank_Accession`),
  UNIQUE (`RefSeq_Accession`),
  CHECK (`Is_Preferred` IN (0,1)),
  CHECK (`GenBank_Accession` IS NOT NULL OR `RefSeq_Accession` IS NOT NULL OR `WGS_Accession` IS NOT NULL)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `Sequencing` (
  `Sequencing_ID` VARCHAR(255) PRIMARY KEY,
  `Strain_ID` VARCHAR(255),
  `BioProject_ID` VARCHAR(255),
  `SRA_Accession` VARCHAR(255),
  `Experiment_Accession` VARCHAR(255),
  `Sequencing_Platform` VARCHAR(255),
  `Library_Layout` VARCHAR(255),
  `Library_Strategy` VARCHAR(255),
  `Download_URL` TEXT,
  FOREIGN KEY (`Strain_ID`) REFERENCES `Strains` (`Strain_ID`),
  UNIQUE (`SRA_Accession`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `References` (
  `Reference_ID` VARCHAR(255) PRIMARY KEY,
  `Title` TEXT,
  `Authors` TEXT,
  `Publication_Year` INTEGER,
  `Journal` VARCHAR(255),
  `DOI` VARCHAR(255),
  `PMID` VARCHAR(255),
  `BioProject_ID` VARCHAR(255),
  `URL` TEXT,
  `Source_Type` VARCHAR(255)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE `Strain_References` (
  `Strain_ID` VARCHAR(255),
  `Reference_ID` VARCHAR(255),
  `Evidence_Locator` TEXT,
  `Evidence_Note` TEXT,
  PRIMARY KEY (`Strain_ID`,`Reference_ID`),
  FOREIGN KEY (`Reference_ID`) REFERENCES `References` (`Reference_ID`),
  FOREIGN KEY (`Strain_ID`) REFERENCES `Strains` (`Strain_ID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX `idx_Strains_Country` ON `Strains` (`Country`);

CREATE INDEX `idx_Strains_Province` ON `Strains` (`Province`);

CREATE INDEX `idx_Strains_City` ON `Strains` (`City`);

CREATE INDEX `idx_Strains_Collection_Year` ON `Strains` (`Collection_Year`);

CREATE INDEX `idx_Genomes_Strain_ID` ON `Genomes` (`Strain_ID`);

CREATE INDEX `idx_Genomes_BioProject_ID` ON `Genomes` (`BioProject_ID`);

CREATE INDEX `idx_Sequencing_Strain_ID` ON `Sequencing` (`Strain_ID`);

CREATE INDEX `idx_Sequencing_BioProject_ID` ON `Sequencing` (`BioProject_ID`);

CREATE INDEX `idx_References_DOI` ON `References` (`DOI`);

CREATE INDEX `idx_Strains_Original_Strain_Name` ON Strains (`Original_Strain_Name`(191));

CREATE INDEX `idx_Strains_Disease` ON Strains (`Disease`(191));

CREATE VIEW All_Assemblies AS SELECT * FROM Genomes;

CREATE VIEW Master_Inventory AS SELECT s.*, g.GenBank_Accession, g.RefSeq_Accession, g.Assembly_Level, g.Genome_Length_bp, g.GC_Content, g.Contig_Count, g.N50, g.Genome_File, g.Download_Status, g.BioProject_ID, COALESCE(q.Run_Count,0) AS Run_Count, COALESCE(r.Reference_Count,0) AS Reference_Count FROM Strains s LEFT JOIN Genomes g ON s.Strain_ID=g.Strain_ID AND g.Is_Preferred=1 LEFT JOIN (SELECT Strain_ID,COUNT(*) AS Run_Count FROM Sequencing GROUP BY Strain_ID) q ON s.Strain_ID=q.Strain_ID LEFT JOIN (SELECT Strain_ID,COUNT(*) AS Reference_Count FROM Strain_References GROUP BY Strain_ID) r ON s.Strain_ID=r.Strain_ID;