"""Opt-in basic text input policy (Phase 4).

Typing is OFF unless the operator supplies a policy file. The policy is an allow-list: a field is typed into only when an explicit rule
identifies it (resource id and/or label pattern), its label and flags are not sensitive, and the value is a clearly synthetic ASCII marker.
Nothing is ever submitted: no Enter key, no newline, no tap on a submit-like control (the exploration safety policy still skips those).
Authentication, credentials, accounts, messages and purchases are never entered: password fields and sensitive labels are refused even
when a rule matches.

Policy file (JSON):
  {"enabled": true, "target": "<package>", "fields": [
      {"id": "rule-name", "resource_id": "pkg:id/field" (optional), "label": "regex on the field's label/description/hint" (optional),
       "value": "ME-test-1", "note": "why this field is a local demonstration field"}]}
At least one of resource_id and label is required per rule. Values must match VALUE_RE.
"""
import json, re

VALUE_RE = re.compile(r"ME[-_ ][A-Za-z0-9 ._-]{0,36}")
SENSITIVE_RE = re.compile(r"(pass(word|code|phrase)?|\bpin\b|otp|one[- ]time|cvv|cvc|card|ssn|iban|account|secret|token|credential|user ?name|e-?mail|phone|address|"
                          r"login|log in|sign ?in|sign ?up|register|search|message|comment|amount|price|coupon|promo)", re.I)


class InputPolicyError(ValueError):
    pass


class InputPolicy:
    def __init__(self, data):
        if not isinstance(data, dict):
            raise InputPolicyError("policy must be a JSON object")
        self.enabled = bool(data.get("enabled", False))
        self.target = data.get("target")
        self.rules = []
        for i, r in enumerate(data.get("fields") or []):
            if not isinstance(r, dict) or not (r.get("resource_id") or r.get("label")):
                raise InputPolicyError(f"fields[{i}]: needs resource_id and/or label")
            value = r.get("value", "")
            if not isinstance(value, str) or not VALUE_RE.fullmatch(value):
                raise InputPolicyError(f"fields[{i}]: value must be a clearly synthetic ASCII marker matching ^{VALUE_RE.pattern}$")
            try:
                lab = re.compile(r["label"], re.I) if r.get("label") else None
            except re.error as e:
                raise InputPolicyError(f"fields[{i}]: invalid label pattern: {e}")
            self.rules.append({"id": r.get("id") or f"rule-{i + 1}", "resource_id": r.get("resource_id"), "label": lab,
                               "label_src": r.get("label"), "value": value, "note": r.get("note")})

    @classmethod
    def load(cls, path):
        try:
            with open(path, encoding="utf-8") as fh:
                return cls(json.load(fh))
        except (OSError, ValueError) as e:
            raise InputPolicyError(f"{path}: {type(e).__name__}: {e}"[:300])

    def public(self):
        return {"enabled": self.enabled, "target": self.target,
                "rules": [{"id": r["id"], "resource_id": r["resource_id"], "label": r["label_src"], "value": r["value"], "note": r["note"]} for r in self.rules]}

    def decide(self, el, flags=()):
        """-> (decision, detail). decision: "type" (detail has value and rule), or "skip" with a reason. Never types without an explicit rule."""
        if not self.enabled:
            return "skip", {"reason": "text input is off (no input policy)"}
        parts = []
        for k in ("text", "desc", "label"):
            v = str(el.get(k) or "").strip()
            if v and v not in parts:
                parts.append(v)
        label = " ".join(parts)
        if "password" in flags:
            return "skip", {"reason": "password field: credentials are never entered"}
        if SENSITIVE_RE.search(label) or SENSITIVE_RE.search(el.get("resource_id", "")):
            return "skip", {"reason": "label or id suggests credentials, personal data or a consequential field"}
        hits = [r for r in self.rules if (not r["resource_id"] or r["resource_id"] == el.get("resource_id"))
                and (r["label"] is None or r["label"].search(label))]
        if not hits:
            return "skip", {"reason": "no input rule identifies this field (impact unclear)"}
        if len(hits) > 1:
            return "skip", {"reason": "several input rules match this field (ambiguous)"}
        r = hits[0]
        return "type", {"value": r["value"], "rule": r["id"], "note": r["note"]}
