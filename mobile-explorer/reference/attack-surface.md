# Attack surface layer (Phase 13)

An offline, read-only layer over a Phase 12 relationship model. It never invokes a component, opens a link, reads a stored value, extracts a backup, opens protected evidence or touches a device. It lists the surface, labels what is known, and states what is not. Application-independent: no application, host or package name is built in.

## Commands (`me.py surface ...`)
- `build --model MODELDIR --root ROOT --out NEWDIR [--rules FILE] [--reproduction FILE] [--permission-event OPJSON ...] [--label L]`. `--permission-event`: an EXISTING operation.json of `permission-set`, `permission-prompt` or `permission-prompt-inspect`, read directly (the Phase 12 model does not import these records, so these results carry no model link and say so); dry-run plans are not reported as changes. `--rules`: a generic external file (`setup/policies/surface-rules.generic.json`: sensitive-name patterns and sensitive permission categories; indicators only). `--reproduction`: an EXISTING authorized record (`me.reproduction/1`); this layer never creates one.
- `check --surface DIR [--root ROOT] [--model MODELDIR] [--no-evidence]`: consistency and evidence re-resolution; exit 70 on a problem.
- `trace --surface DIR --root ROOT --id ID`: a result or coverage gap back to its evidence, preconditions, qualifications and limitations.
- `query --surface DIR [--rule S1..S6] [--classification C] [--category T] [--qualified yes|no] [--seal-basis B] [--limit N]`.

## Four classes (no single "confirmed")
- `observed_fact`: a declaration or measurement in a source record. A declaration is NOT a verified behaviour. No preconditions, no impact.
- `inferred_indicator`: an inference or a name-shape indicator; names the inference it rests on; inherited inference stays inference.
- `concern_hypothesis`: a potential concern. Preconditions each marked `supported`, `unsupported` or `unknown` with the basis; impact only conditional ("If ..."); never a finding.
- `reproduced_behaviour`: only from a supplied, explicitly authorized reproduction record whose evidence resolves; an incomplete, unauthorized, unresolvable or unsupported record is a coverage gap and nothing is promoted. `surface.json` and the report state "no reproduction evidence supplied" when none is given.
Nothing is classified as a vulnerability. The primary safeguards are the structured classes and evidence requirements. A secondary, CONTEXTUAL wording check rejects an unsupported claim of vulnerability, exploitability, confirmation, proof, safety or non-use in any text field, and allows accurate limitations that mention those terms negated or quoted ("not confirmed", "not proven safe", "does not mean it is secure").

## Rules
S1 exported components (explicit or implied, guarding permission, filters; a guarded or launcher-only component is a fact, not a hypothesis). S2 deep links (declared is not exercised; hypothesis only for an exported browsable link; host verification unknown unless recorded). S3 authentication boundaries (Phase 8 inferred gates; "none recorded" is not observed, not absent). S4 permission behavior: each permission INVENTORY record is its own observation (state, decision, flags at its time, device and package; none is called current; a missing declaration is `unknown`); each existing operation record is labelled as a CONFIGURATION CHANGE by the authorized operation (not application behaviour), an ANSWERED platform dialog (answered by the operation, not a user in normal use) or an INSPECTED dialog; each event is cross-checked against the next inventory (consistent, differs, or unknown when none follows). S5 API and workflow (observed endpoints, cleartext, attribution, decryption, timing-only associations, name indicators). S6 storage (external areas, modes, `allowBackup` and `debuggable` flags, sensitive-looking NAMES; values never read). S7 coverage gaps (unexplored UI, components without runtime evidence, build identity, unsealed inputs, contradictions, capture limits, missing inventories).

## What every result carries
Rule and class; evidence references with seal status; model references; identity scope (build, runs, build links as R4 inference strength); attribution; seal basis (`sealed_only` or `includes_unsealed_or_unverified_seal`, never hidden); qualifications; limitations; and what additional evidence would resolve the uncertainty. Absence of evidence is never read as safe, unused or not vulnerable.

## Files written (new directory; deterministic except build-info.json)
`surface-items.jsonl` (facts and indicators: an inventory), `concern-hypotheses.jsonl` (hypotheses and, only if supplied, reproduced behaviour; entries are NOT proven findings), `coverage.json`, `evidence.jsonl`, `report.md`, `report.json`, `surface.json`, `build-info.json`.

## Reading permission labels
A decision label such as `denied_by_user` or `granted_by_user` is the platform's own label as recorded. In the existing evidence the dialogs were answered by authorized operations, not by a person: the label must not be read as a manual answer. Permission timelines are historical and scoped to a device, Android version, package and record time; they never describe the current state.

## Limits
`check` passing means internal consistency only: it does not mean the surface is complete, a hypothesis is true, identity is verified, or anything is safe. Name patterns say nothing about values. Reports hold names, counts and references; metadata can be sensitive and is not claimed safe to share.
