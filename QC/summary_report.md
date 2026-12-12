# IranHpDB provisional release

Search date: 2026-11-25 UTC.

- Confirmed isolates: 320.
- Verified genome FASTAs: 211/211 eligible logical assemblies (350,545,636 bytes).
- Public genomic WGS runs: 267; raw-read-only isolates: 109.
- Own cohort: 30 published identities mapped, 26 verified public assemblies, four without public assemblies, confirmed permanently unavailable by the owner and excluded from follow-up. Only publicly available PS identities are used; older local names are out of scope.
- All four HpGP Iranian chromosome accessions verified in FASTA headers.
- Nature: 274 Iranian supplement rows, 271 mapped to public WGS; three country conflicts withheld (BioSample says Australia: Perth). 260 rows are labelled newly reported, versus 244 in the article narrative; no forced reconciliation.
- PRJNA1034282: 267 public runs/sample identities, 158 assemblies.
- SQLite integrity and foreign keys pass; CSV values match SQLite. Live MySQL 8.0.34 import passed full table and view value comparisons for this snapshot; see live_mysql_validation.json.
- Unit tests: {'tests': 34, 'failures': 0, 'errors': 0}.

## Remaining limitations

This is not a comprehensive release. PubMLST restricts newer records without authentication. EnteroBase worksheet HTML was reached, but its genome export was not retrieved. DDBJ independent search results were not retrieved from its JavaScript page. Dryad returned an unavailable-identifier message. Crossref retrieval is limited to the first 100 ranked matches. Literature screening, including newer multinational studies, is incomplete. Full historical/suppressed assembly discovery and automated legacy-only genome downloads are not implemented. City/province fields remain NULL: original geographic strings are preserved in Sources/evidence.csv without interpreting ambiguous locality labels.

These gaps are explicitly retained in source_coverage.csv, candidate_review.csv and cohort reports. Raw read-only isolates are catalogue entries, not downloaded genomes. No raw reads were downloaded or assembled. No biological analyses or species-confirmation tests were performed.
