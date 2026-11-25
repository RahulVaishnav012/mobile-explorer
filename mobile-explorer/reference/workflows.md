# Workflows, authentication gates and account policy

Record multi-step behavior (login, logout, registration and reset forms, authentication failures, session expiry, business flows) as evidence-backed sequences. Everything on this page is offline except the agent-led session that produces the run. Claude chooses every action; nothing replays by itself.

## Commands (offline; the run is never modified)
| Need | Command | Result |
|---|---|---|
| Authentication screens and gated navigations in a run | `workflow gates --run RUN [--out NEWDIR]` | per state the signals `login_form`, `registration_form`, `password_reset`, `logout_control`, `authenticated_marker`, `auth_error`, `session_expired`, `gate_message`; `gates`: an action whose result is a gate or login screen although the control is not a login control. Inferred from visible text and fields |
| Record a workflow | `workflow build --run RUN --name N --kind K --actions A0001,A0002,... [--annotations FILE] --out NEWDIR` | `workflow.json` (`me.workflow/1`): preconditions, steps, transitions, postconditions, auth state, gates, evidence paths, redaction report, limitations |
| Check a record | `workflow validate --workflow FILE` | structural and consistency problems |
| Replay checklist | `workflow plan --workflow FILE` | controls and expected effects for Claude; never values |
| Judge a repeated run | `workflow compare --workflow FILE --run NEWRUN [--from-action A] [--out NEWDIR]` | `reproduced`, `partial` or `diverged`, per-step differences, the first divergence, postconditions on the new final screen |
| Share the evidence | `workflow export --workflow FILE --run RUN --out NEWDIR [--secret-env NAME,NAME]` | redacted copies of states, hierarchy, the captures before and after every step (with their images), actions, transitions and screenshots, plus `redaction-report.json` |
Kinds: `login`, `logout`, `registration`, `password_reset`, `session_expiry`, `auth_failure`, `business_flow`, `navigation_gate`. Exit codes: 0 ok; 64 invalid input or evidence that does not support the request; 70 a failed comparison or check.

## What `build` checks
- The actions exist, are in performed order, are consecutive performed actions of the run (an action performed between two chosen ones must be part of the workflow), are verified steps (tap, input, scroll, back) and connect state to state; a step that left the app can only be last.
- `annotations` is written by Claude after inspecting the screens: `expect_texts` and `expect_absent` (at least one) must hold on the final screen's recorded hierarchy; `auth_state_before` and `auth_state_after` (`anonymous`, `authenticated`, `expired`, `failed`, `unknown`) with `evidence_texts`: visible evidence makes the claim "observed", otherwise it is stored as "declared by Claude, not established"; `account` `{ref, approved}` is required when account values were typed; `secret_env` names values to redact.
- A typed value is stored as its source reference or a synthetic marker, never as a credential.

## Independence and coverage
Nothing here knows an application: package names, labels, accounts and secrets come from policy files, annotations and environment references. The built-in gate wording is generic English; for another language or an app's own labels pass `--signals FILE` to `workflow gates` or `workflow build` (JSON: signal name to up to twenty patterns; signals: login_form via `login_label`, `registration_form`, `password_reset`, `logout_control`, `authenticated_marker`, `auth_error`, `session_expired`, `gate_message`). Every record and gate report carries `source_coverage`: the source run's candidate actions counted as explored (performed), excluded (refused by safety or target policy), blocked, unsupported, failed or unknown delivery, and pending (untested). A record is evidence about the screens the run reached; it is not application coverage, and an exhausted recorded graph would not make it one. Verified (checked against recorded evidence) and declared (Claude's statement) stay separate in the record.

## Scoped account policy (agent-led only; policy key `auth_flow`)
Ordinary exploration never types credentials and refuses password fields. For an approved test account the policy file may carry ONE `auth_flow` object with `target` equal to the package: `id`, `account` (a reference to the approved account, never credentials), `serial`, a screen marker (`screen_desc` and/or `screen_texts`), `fields` (one to three, each `id`, exact `resource_id` and/or `desc`, and `secret` as an environment reference such as `env:ME_ACCT_PASSWORD`), `controls` (one to three named controls, exact `label`, `max_taps` 1 or 2, optional own screen marker: `submit` needs every credential field typed first, `logout` has no precondition, `action` names one business action such as a confirmation and must carry its own screen marker) and `max_inputs` (1 or 2).
- The service types the value read from the environment at that moment, with the `type` action on a field the policy names; the value, the observed text and the secret are never recorded (`"<redacted>"`; a masked password field is reported as masked, not confirmed). Counters are in `agent/auth-flow.json`; the manifest gets `sensitive_evidence`.
- A `submit` control is refused until every credential field was typed; a named control lifts only the risky, destructive or logout wording refusal for that exact control on its screen; a deny pattern still wins; budgets are counted when the action is sent.
- Refused for another device, package or screen, an unset environment variable, a spent budget, and in a resumed session. `explore` and `observe` ignore the key.
- Raw run evidence is sensitive: the screen showed any typed non-password value, so states, hierarchy, captures, screenshots and memory of that run can contain it. Share only a `workflow export`.

## Engines and typing
Ordinary typing takes plain synthetic ASCII (`ME-...` markers). Account values (scoped account policy only) take printable ASCII with no control characters and are typed by the appium engine; the maestro and mobilemcp engines report that they do not support typing account values. A password field shows masked text, so a typed password is reported `input_unverified`; Android keeps the last typed character visible in that text, so raw evidence carries one character of it.

## Redaction
Replaced in copies: the exact secret values given (`--secret-env`, never stored), password-field text, JWTs, bearer and authorization headers, `token=`/`password=`/`api_key=` pairs, long hex and base64url strings, and e-mail addresses; XML stays well formed. Screenshots are copied with black rectangles for password fields (empty ones too) and for nodes that show a secret, an e-mail or a token; adjacent hidden fields can merge into one block; any other visible text stays. Masked-field text (bullets plus the visible last character) is replaced. Hash and identifier fields (`sha256`, `fingerprint`, `integrity`...) are not treated as secrets. Original sealed evidence is never edited. The report lists replacements and limits; zero replacements is not proof that nothing sensitive was present.

## Replay
Claude repeats the steps in a new agent-led run (`workflow plan` lists them), then `workflow compare` checks, in order, the step type, control identity, the screen before and after, the outcome class and the final postconditions. `reproduced` shows the sequence was repeated once.

## Boundaries
No login, account creation, password reset, business submission or external contact without the owner's authorization for that account and action. An account policy is the owner's authorization for that one form: use it only for the test it was written for. A record shows one performed sequence, not a model of the app.
