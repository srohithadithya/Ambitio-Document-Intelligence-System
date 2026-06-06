from __future__ import annotations

from .models import Draft, ProcessedDocument
from .retrieval import Retriever


def evaluate(documents: list[ProcessedDocument], draft: Draft) -> dict[str, float]:
    retriever = Retriever(documents)
    supported_sections = sum(1 for section in draft.sections if section.evidence_ids)
    evidence_text = " ".join(item.text.lower() for item in draft.evidence)
    citation_precision = supported_sections / max(len(draft.sections), 1)
    answer_terms = set(" ".join(section.body.lower() for section in draft.sections).split())
    evidence_terms = set(evidence_text.split())
    grounded_overlap = len(answer_terms & evidence_terms) / max(len(answer_terms), 1)
    retrieval_smoke = len(retriever.search("recorded mortgage lien owner property", top_k=3)) / 3
    return {
        "citation_coverage": round(citation_precision, 3),
        "grounded_term_overlap": round(grounded_overlap, 3),
        "retrieval_smoke_score": round(retrieval_smoke, 3),
    }
