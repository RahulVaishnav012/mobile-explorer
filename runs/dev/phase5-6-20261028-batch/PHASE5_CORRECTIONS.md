# Phase 5 reporting corrections (2026-10-29). Addendum to RESULTS_SUMMARY.md (which stays as written). Phase 5 stays IN_PROGRESS; nothing here is accepted.

Found by reading the report against the original roadmap Phase 5 list ("Summary of exploration coverage", "Known limitations", "Screenshots and state references", "Selected system/application logs") and by running it on a capped run:
1. No coverage summary: added a Coverage section (graph completeness, scrolling areas scanned and not fully scanned, candidate actions left open by status, blocked frontiers, and the stated reason for each kind of skip).
2. Inaccurate wording: "skipped on purpose (safety policy ...)" was wrong for budget, unrestorable and similar skips; each skip outcome now has its true reason.
3. Defect: links in a report rebuilt with `report --out` pointed to files that exist only in the run; they now resolve to the evidence in the original run (`evidence_base` in report.json; `.` inside a sealed run).
4. Device logs: the report says whether device logs exist, names them, and adds a limitation when a device run has none; state references now also link the state record and UI tree.
Focused checks: new test P5-10 (coverage text, skip reasons, links resolve in sealed and rebuilt reports, logs present or absent); report suite 10 passed; platform suite 8 passed (unchanged); linter 0; no `__pycache__`. No live test was run for this correction.
Shared dependency: none changed in Phase 6 code. `report --platform` (added earlier) only reads a Phase 6 inventory file to show the package version; its behavior is unchanged.
Process note: workflow instructions had been written into a memory file; they were removed (the owner asked that they not be saved to project or memory files).
Still open for Phase 5: agent-led sealing and device logs not exercised live; no full-length run reported on the new code; owner review.
