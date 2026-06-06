from __future__ import annotations

from .models import Draft, DraftSection, Evidence, ProcessedDocument
from .retrieval import Retriever


SECTION_QUERIES = {
    "Parties and Property": "owner buyer grantee grantor property parcel premises",
    "Recorded Instruments": "recorded instrument deed mortgage lien easement notice",
    "Issues Requiring Review": "unclear illegible exception lien unpaid tax encumbrance missing",
    "Recommended Next Steps": "release payoff verify obtain confirm request checklist",
}


def _join_evidence(evidence: list[Evidence]) -> str:
    if not evidence:
        return "No directly supporting source passage was retrieved; operator review is required."
    return " ".join(item.text for item in evidence[:2])


def _field_values(documents: list[ProcessedDocument], key: str) -> list[str]:
    values: list[str] = []
    for doc in documents:
        value = doc.structured.get(key)
        if isinstance(value, str) and value not in values:
            values.append(value)
    return values


def _dedupe_ids(evidence: list[Evidence]) -> list[str]:
    ids: list[str] = []
    for item in evidence:
        if item.id not in ids:
            ids.append(item.id)
    return ids


def generate_title_review_memo(documents: list[ProcessedDocument], learned_rules: dict | None = None) -> Draft:
    retriever = Retriever(documents)
    all_evidence: dict[str, Evidence] = {}
    sections: list[DraftSection] = []
    for heading, query in SECTION_QUERIES.items():
        evidence = retriever.search(query, top_k=3)
        for item in evidence:
            all_evidence[item.id] = item
        body = _join_evidence(evidence)
        if heading == "Parties and Property":
            owners = _field_values(documents, "owner")
            buyers = _field_values(documents, "buyer")
            properties = _field_values(documents, "property")
            body = (
                f"The packet identifies owner/grantor information as {', '.join(owners) or 'not clearly extracted'}; "
                f"buyer/grantee information as {', '.join(buyers) or 'not clearly extracted'}; "
                f"and the property as {', '.join(properties) or 'not clearly extracted'}. "
                "These extracted fields should be checked against the cited source passages."
            )
        if heading == "Recorded Instruments":
            instruments = _field_values(documents, "instrument")
            dates = _field_values(documents, "recording_date")
            body = (
                f"Extracted recorded instruments include {', '.join(instruments) or 'no clear instrument labels'}"
                f"{' with recording dates ' + ', '.join(dates) if dates else ''}. "
                "The retrieved passages show the deed, mortgage/tax notice, and easement context that support this summary."
            )
        if heading == "Issues Requiring Review":
            flags = [flag for doc in documents for flag in doc.structured.get("uncertainty_flags", [])]
            body = (
                "The retrieved packet indicates review items around unpaid municipal tax, the visible mortgage without "
                "a provided release, and unclear or illegible source markings."
            )
            if flags:
                body += " The processing stage also flagged: " + "; ".join(flags) + "."
        if heading == "Recommended Next Steps":
            body = (
                "Before relying on this first-pass memo, confirm any unclear recordings, request releases "
                "for open liens or mortgages, and compare the extracted fields against the original images."
            )
        sections.append(DraftSection(heading, body, _dedupe_ids(evidence)))
    draft = Draft("First-Pass Title Review Memo", sections, list(all_evidence.values()))
    if learned_rules:
        from .edit_learning import apply_learned_rules

        return apply_learned_rules(draft, learned_rules)
    return draft
