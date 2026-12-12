# Publishing an existing database snapshot

This is a manual workflow. Do not rebuild or curate data to publish a supplied archive.

1. Keep the original ZIP unchanged outside the Git checkout. Inspect every member for credentials, private paths, identifiable patient information, embargoed data and redistribution restrictions. Resolve concerns with the owner before upload. Preserve source terms; do not assign a license without permission.
2. Verify ZIP CRCs, its internal manifest, SQLite integrity, metadata counts and genome paths. Compare with the extracted source. Confirm the version from its own documentation; ask the owner if unclear.
3. Run `gh auth status` and `gh repo view thisfunny/IranHPdb`. Check write permission, the default branch and existing releases. Pull the current branch with `git pull --ff-only`.
4. Update lightweight metadata, source scripts, QC summaries, changelog, citation and README for the supplied snapshot. Keep ZIPs, FASTAs, databases, credentials and local work directories out of Git. Do not overwrite scientific records without the owner's explicit instruction.
5. Commit reviewed files and push normally. Never force-push. Record the resulting commit SHA.
6. Use the script below with a new version tag, archive path, committed target SHA and release-notes file. It creates a draft prerelease with the original ZIP and a checksum, and refuses an existing release or tag. It does not publish automatically.

```powershell
python tools/publish_existing.py --tag vNEXT-provisional --archive D:/releases/NEW.zip --target FULL_COMMIT_SHA --notes release-notes.txt
```

7. Download the draft assets with `gh release download TAG --repo thisfunny/IranHPdb --dir NEW_EMPTY_DIRECTORY`. Compare ZIP size and SHA-256 with the original. Test extraction and the internal manifest. Verify the checksum asset too.
8. After review, publish explicitly: `gh release edit TAG --repo thisfunny/IranHPdb --draft=false`. Test the direct `/releases/download/TAG/FILENAME.zip` link without authentication, download it again, compare its size and checksum, and test extraction. Check the README rendering and all intended repository files.
9. Record the publication URLs, exact sizes, hashes, checks and limitations. Preserve all prior releases. If verification fails, investigate before claiming success; do not overwrite existing assets.

The original source browser and development tools in `Scripts/` expect the complete extracted collection. They do not need to be run for this publication workflow.
