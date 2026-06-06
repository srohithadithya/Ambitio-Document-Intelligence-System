from pathlib import Path

from src.drafting import generate_title_review_memo
from src.edit_learning import learn_from_edit
from src.processing import normalize_text, process_document
from src.retrieval import Retriever


ROOT = Path(__file__).resolve().parents[1]


def test_normalize_text_repairs_common_ocr_noise():
    assert "Acres" in normalize_text("0.42 Acre5")


def test_retrieval_surfaces_mortgage_context():
    docs = [process_document(ROOT / "sample_inputs" / "mortgage_and_tax_notice.txt")]
    results = Retriever(docs).search("mortgage release bank payoff", top_k=2)
    assert results
    assert "Mortgage" in results[0].text


def test_draft_contains_evidence_index():
    docs = [process_document(path) for path in sorted((ROOT / "sample_inputs").glob("*.txt"))]
    draft = generate_title_review_memo(docs)
    markdown = draft.to_markdown()
    assert "Evidence Index" in markdown
    assert "NOI" in markdown or "MOR" in markdown


def test_edit_learning_extracts_replacement():
    rules = learn_from_edit("Confirm unclear recordings.", "Verify unclear recordings against source images.")
    assert rules["replacements"]
