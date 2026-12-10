DROP FILES INTO /ingest FOR AUTOMATIC IDEMPOTENT INDEXING
---------------------------------------------------------
Supported: .txt, .md, .csv, .json, .jsonl (and .pdf if pymupdf installed)
- Processed files move automatically to /ingest/processed/
- Failed files move to /ingest/failed/ with a .error.log file
- Duplicate files (identical SHA-256) are skipped cleanly with ZERO double entries!
