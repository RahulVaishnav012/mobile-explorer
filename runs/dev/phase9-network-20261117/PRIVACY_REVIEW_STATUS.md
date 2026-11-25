# Phase 9 shareable-output privacy status (2026-11-23)

Nothing here is a claim of universal or zero-risk redaction. Redaction in ME is key-name and token-shape based; it cannot recognise the same text under an innocent field name, and a free-text field can carry anything. Existing runs were NOT modified to add these labels (their seals stay valid); this file is the label.

## The safe-to-share form
`network export-metadata` writes a separate metadata-only export: no body text, no header or cookie values, no query values, no raw application log messages, no per-body hashes. It is built from a whitelist and then self-checked for token, secret-pair and e-mail shapes (a shape check, not proof). Hosts, sanitized path words, query and header NAMES remain and must still be reviewed by a person before sharing beyond the owner's team.
- `gate-k/shareable-metadata-only-final/` - the export of the one-time real-application capture (28 exchanges). Checked offline against the protected originals (24,365 distinct values: bodies, header values, query values): 0 credential, token, signature or personal-data values found; the only overlaps are flag words, content types and host names.
- `gate-k/shareable-metadata-only/` - SUPERSEDED, do not share (first development export with a wrong completeness rule; kept, not deleted).

## Earlier output that still requires privacy review before it is shared outside the owner's team
| Location | What it contains | Status |
|---|---|---|
| `gate-k/runs/me-20261123T045653-c7043287/network/flows.jsonl`, `network/api-inventory.json`, `network.json` | redacted body text and header values of a real application's session | REQUIRES REVIEW: 151 residual substring matches of personal-data values (same text under non-personal field names); secrets 0 hits. Prefer the metadata-only export. |
| `gate-k/runs/.../logs/` | device log with the target app's own messages withheld | REQUIRES REVIEW: other processes' lines kept (redacted by shape only) |
| `gate-k/analysis/` (`WTCREW_REPORT.md`, `API_DETAILS.md`, `timeline.md`, `endpoint-inventory.md`, `summary.json`) | field names, sizes, hosts, paths, counts; no values | Lower risk (no values), still names a real application's endpoints, a host and a Firebase project id: owner review before sharing |
| `gate-k/analysis/protected-aggregates.json` | flags and field names derived from protected data; mode 600 | Keep private |
| `gate-e/`, `gate-f/nia*`, `gate-g/`, `gate-i/`, `gate-j/` run folders and `flows.jsonl` (Now in Android demo build, fixture) | redacted bodies of a demo app and a synthetic fixture; strict check found 0 of 4 real credentials each time, but those runs used the earlier, narrower personal-data rules | REQUIRES REVIEW for personal data before external sharing (low expected exposure: demo app, placeholder Firebase configuration, synthetic fixture values) |
| `gate-c2/`, `gate-c3/`, `gate-h/`, `gate-f/fixture-*` | synthetic fixture traffic (made-up values) and a browser check | No personal data expected; the browser run (gate-c3) is device-wide traffic: review before sharing |
| Protected stores on the execution host (`/home/kali/me-protected-evidence/...`) | complete originals, including credentials and personal data | NEVER shareable; owner-only 0700/0600; not part of any export |

## Rules going forward (already implemented or documented)
- The manual-capture service moves raw device logs to the protected store and keeps only a redacted copy (the target app's own log messages withheld).
- Shareable flows stay redacted-text; share the metadata-only export unless a person has reviewed the redacted text.
- The strict leak check (protected values against every shareable file) is the acceptance test for any new real-application run.

## Standing notes recorded at Phase 9 closure (2026-11-23)
- **Original and earlier redacted captures may contain sensitive data.** The protected stores hold complete originals (credentials, tokens, personal data). Earlier redacted `flows.jsonl`, device logs and run folders were produced under narrower, name- and shape-based rules; the Gate K shareable `flows.jsonl` still has 151 residual personal-data matches. They need privacy review before any external sharing (`PRIVACY_REVIEW_STATUS.md`).
- **Metadata-only exports still require review before external sharing.** Hosts, path words, query and header names remain; the shape self-check is not proof.
- **New capture outputs are not automatically sanitized by the offline export command.** `network export-metadata` is a separate, manual step run on a finished run; a new capture's shareable folder (`network/flows.jsonl`, logs, reports) stays in its redacted-text form, with the limits above, until someone exports and reviews it. The export never changes the run.
- **Partial and unavailable responses and proxy coverage limits stay explicit.** Partial, unavailable and cancelled exchanges are labelled in every record and in the export (Gate K: F0005 cancelled, F0010 partial 64,939 B). A proxy cannot show that every request was captured (device-wide proxy, sampled bypass check, UDP/QUIC and non-HTTP invisible, pinned traffic invisible).
- **Lifecycle Magisk compatibility is still open outside Phase 9** (`su 0` vs Magisk `su -c`; backup, restore, reset and clean reinstall refuse safely). Not changed by closure.
- **WTCrew (`com.crewhubapp`) stays excluded from all future testing** (no launch, backend contact, replay, state change or uninstall); its evidence is preserved.
