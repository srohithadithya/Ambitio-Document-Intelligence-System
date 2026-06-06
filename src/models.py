from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Evidence:
    id: str
    doc_id: str
    page: int
    text: str
    score: float = 0.0


@dataclass
class ProcessedDocument:
    doc_id: str
    source_path: str
    raw_text: str
    clean_text: str
    structured: dict[str, str | list[str]]
    chunks: list[Evidence] = field(default_factory=list)


@dataclass
class DraftSection:
    heading: str
    body: str
    evidence_ids: list[str]


@dataclass
class Draft:
    title: str
    sections: list[DraftSection]
    evidence: list[Evidence]

    def to_markdown(self) -> str:
        lines = [f"# {self.title}", ""]
        for section in self.sections:
            refs = ", ".join(f"[{e}]" for e in section.evidence_ids)
            suffix = f" {refs}" if refs else ""
            lines.extend([f"## {section.heading}", f"{section.body}{suffix}", ""])
        lines.append("## Evidence Index")
        for item in self.evidence:
            snippet = item.text.strip().replace("\n", " ")
            lines.append(f"- [{item.id}] {item.doc_id}, page {item.page}: {snippet}")
        return "\n".join(lines).strip() + "\n"
