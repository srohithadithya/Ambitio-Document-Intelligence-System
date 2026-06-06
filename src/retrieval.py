from __future__ import annotations

import math
import re
from collections import Counter, defaultdict

from .models import Evidence, ProcessedDocument


TOKEN_RE = re.compile(r"[a-zA-Z0-9']+")


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text) if len(token) > 2]


class Retriever:
    def __init__(self, documents: list[ProcessedDocument]):
        self.evidence = [chunk for doc in documents for chunk in doc.chunks]
        self.doc_freq: Counter[str] = Counter()
        self.term_freqs: list[Counter[str]] = []
        for item in self.evidence:
            tf = Counter(tokenize(item.text))
            self.term_freqs.append(tf)
            self.doc_freq.update(tf.keys())
        self.n_docs = max(len(self.evidence), 1)

    def search(self, query: str, top_k: int = 5) -> list[Evidence]:
        q_terms = Counter(tokenize(query))
        scores: dict[int, float] = defaultdict(float)
        for idx, tf in enumerate(self.term_freqs):
            length = sum(tf.values()) or 1
            for term, q_weight in q_terms.items():
                if term not in tf:
                    continue
                idf = math.log((self.n_docs + 1) / (self.doc_freq[term] + 1)) + 1
                scores[idx] += q_weight * (tf[term] / length) * idf
        ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)[:top_k]
        return [
            Evidence(
                id=self.evidence[idx].id,
                doc_id=self.evidence[idx].doc_id,
                page=self.evidence[idx].page,
                text=self.evidence[idx].text,
                score=round(score, 4),
            )
            for idx, score in ranked
        ]
