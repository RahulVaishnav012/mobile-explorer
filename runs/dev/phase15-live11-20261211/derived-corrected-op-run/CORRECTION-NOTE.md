# Correction note

Source run: `me-20261211T062013-3627a37b` (sealed; not modified: every source hash below is identical before and after).

Inaccurate fields in the original, preserved as they are:
- manifest `engine` = `appium`: it records the configured engine name; the record shows no UI session (captures: 0, action records: 0, only permission operations).
- cleanup outcome and level fields: [{"now": {"outcome": "performed_permission_dimensions_equal_to_start", "state_uncertain": false}, "spec_id": "X-OP-CAMERA-CONTRACT-001", "was": {"outcome": "performed_uncertain", "state_uncertain": true}}]

Derived replacements are in `results.corrected.jsonl`, `report.corrected.md`, `summary.corrected.json` and `provenance.corrected.json`. They contain no screenshot or UI evidence. Permission equality is not restoration of the application or the system.

Source hashes (sha256), before and after this derivation:
- manifest.json: a9202fcf5c50b061b0743856ae1453c8f66ee16aabddf64f1950f0f44179b2ed / a9202fcf5c50b061b0743856ae1453c8f66ee16aabddf64f1950f0f44179b2ed (unchanged)
- exec/results.jsonl: de3a2e20ace7140b75fe589e3258ed47a82eb1e95347aa326f776a3c2e186619 / de3a2e20ace7140b75fe589e3258ed47a82eb1e95347aa326f776a3c2e186619 (unchanged)
- exec/summary.json: 5a3856d98efe799c2ea0647f294bc0783442394b4cda01ce3fcba3642108c222 / 5a3856d98efe799c2ea0647f294bc0783442394b4cda01ce3fcba3642108c222 (unchanged)
- report.md: e51518df7369600160e226838286216d7159751d9a7ea063f47ff01bc74c6592 / e51518df7369600160e226838286216d7159751d9a7ea063f47ff01bc74c6592 (unchanged)
- integrity.json: c936ab4fb5a255c6565415f525bab446062a961ce39a33ba3e5289247a53f7ce / c936ab4fb5a255c6565415f525bab446062a961ce39a33ba3e5289247a53f7ce (unchanged)
