# Metadata-only shareable export

- Metadata only: no request or response body text, no header values, no cookies, no query values, no raw application log messages and no body hashes are included. The complete originals, where they were kept, are in the protected evidence named in `evidence`.
- Not zero-risk: hosts, path words, query names and header names are kept as observed (after shape-based sanitizing of ids and tokens) and can still be sensitive in an unusual application; review them before sharing outside the owner's team.
- 'Complete' means the message as the capture proxy exposed it, not wire bytes; traffic that bypassed the proxy or was pinned is invisible. The export cannot show that every application request was captured.
- Times are seconds after the first exchange on the capture host's clock; a sequence of times does not show which user action caused a request.

Files: `exchanges-metadata.jsonl` (one row per exchange), `endpoints-metadata.json` (deduplicated), `export-summary.json` (counts, completeness, evidence references), `EXPORT_MANIFEST.json` (file hashes).
