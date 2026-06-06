from __future__ import annotations

import difflib
import json
from pathlib import Path

from .models import Draft, DraftSection


def learn_from_edit(original: str, edited: str) -> dict:
    rules: dict[str, list[dict[str, str]]] = {"replacements": [], "style_notes": []}
    matcher = difflib.SequenceMatcher(None, original.split(), edited.split())
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        before_tokens = original.split()[i1:i2]
        after_tokens = edited.split()[j1:j2]
        before = " ".join(before_tokens)
        after = " ".join(after_tokens)
        small_reusable_change = (
            tag == "replace"
            and 1 <= len(before_tokens) <= 5
            and 1 <= len(after_tokens) <= 7
            and "[" not in before
            and "[" not in after
            and ":" not in before
        )
        if small_reusable_change:
            rules["replacements"].append({"from": before, "to": after})
        elif tag == "insert" and after and len(after_tokens) <= 10:
            rules["style_notes"].append({"prefer_added_phrase": after[:160]})
    return rules


def merge_rules(existing: dict, new_rules: dict) -> dict:
    merged = {
        "replacements": list(existing.get("replacements", [])),
        "style_notes": list(existing.get("style_notes", [])),
    }
    seen = {(r.get("from"), r.get("to")) for r in merged["replacements"]}
    for rule in new_rules.get("replacements", []):
        key = (rule.get("from"), rule.get("to"))
        if key not in seen:
            merged["replacements"].append(rule)
            seen.add(key)
    merged["style_notes"].extend(new_rules.get("style_notes", []))
    return merged


def load_rules(path: Path) -> dict:
    if not path.exists():
        return {"replacements": [], "style_notes": []}
    return json.loads(path.read_text(encoding="utf-8"))


def save_rules(path: Path, rules: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rules, indent=2), encoding="utf-8")


def apply_learned_rules(draft: Draft, rules: dict) -> Draft:
    sections: list[DraftSection] = []
    for section in draft.sections:
        body = section.body
        for rule in rules.get("replacements", []):
            before = rule.get("from", "")
            after = rule.get("to", "")
            if before and after:
                body = body.replace(before, after)
        sections.append(DraftSection(section.heading, body, section.evidence_ids))
    return Draft(draft.title, sections, draft.evidence)
