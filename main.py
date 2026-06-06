from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.drafting import generate_title_review_memo
from src.edit_learning import learn_from_edit, load_rules, merge_rules, save_rules
from src.evaluation import evaluate
from src.processing import process_document


def process_inputs(input_dir: Path):
    paths = sorted([p for p in input_dir.iterdir() if p.suffix.lower() in {".txt", ".pdf"}])
    if not paths:
        raise SystemExit(f"No .txt or .pdf files found in {input_dir}")
    return [process_document(path) for path in paths]


def run(args: argparse.Namespace) -> None:
    out_dir = args.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    documents = process_inputs(args.input_dir)
    (out_dir / "processed_documents.json").write_text(
        json.dumps([doc.__dict__ | {"chunks": [chunk.__dict__ for chunk in doc.chunks]} for doc in documents], indent=2),
        encoding="utf-8",
    )
    rules = load_rules(args.rules)
    draft = generate_title_review_memo(documents, learned_rules=rules)
    draft_path = out_dir / "draft_title_review_memo.md"
    draft_path.write_text(draft.to_markdown(), encoding="utf-8")
    metrics = evaluate(documents, draft)
    (out_dir / "evaluation_results.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"Wrote {draft_path}")
    print(json.dumps(metrics, indent=2))


def learn(args: argparse.Namespace) -> None:
    original = args.original.read_text(encoding="utf-8")
    edited = args.edited.read_text(encoding="utf-8")
    existing = load_rules(args.rules)
    rules = merge_rules(existing, learn_from_edit(original, edited))
    save_rules(args.rules, rules)
    print(f"Updated rules at {args.rules}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Grounded legal-style document drafting pipeline")
    sub = parser.add_subparsers(required=True)
    run_cmd = sub.add_parser("run", help="process documents, retrieve evidence, draft, and evaluate")
    run_cmd.add_argument("--input-dir", type=Path, default=Path("sample_inputs"))
    run_cmd.add_argument("--output-dir", type=Path, default=Path("sample_outputs"))
    run_cmd.add_argument("--rules", type=Path, default=Path("sample_outputs/learned_rules.json"))
    run_cmd.set_defaults(func=run)
    learn_cmd = sub.add_parser("learn-edits", help="learn reusable drafting rules from operator edits")
    learn_cmd.add_argument("--original", type=Path, required=True)
    learn_cmd.add_argument("--edited", type=Path, required=True)
    learn_cmd.add_argument("--rules", type=Path, default=Path("sample_outputs/learned_rules.json"))
    learn_cmd.set_defaults(func=learn)
    return parser


if __name__ == "__main__":
    parsed = build_parser().parse_args()
    parsed.func(parsed)
