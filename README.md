# Ambitio Document Intelligence System

A grounded drafting and document understanding pipeline designed to process noisy legal-style documents, extract structured information, and generate highly reliable, evidence-backed drafts. This system demonstrates a full lifecycle workflow: from raw OCR-like ingestion to retrieval-augmented generation and continuous improvement via operator feedback loops.

## System Capabilities

1. **Document Processing & Structuring**: Ingests messy, noisy source files (TXT/PDF), normalizes OCR artifacts, and extracts structured entities (e.g., properties, parties, recording dates).
2. **Grounded Retrieval Mechanism**: Implements a robust retrieval layer that anchors all generation to specific passages within the source material, ensuring verifiable provenance.
3. **Evidence-Backed Generation**: Produces a "First-Pass Title Review Memo." The output prioritizes factual accuracy over confident hallucination, generating explicit inline citations mapped to source document spans.
4. **Continuous Learning Loop**: Captures and analyzes operator edits against the generated draft to extract reusable drafting rules, text replacements, and stylistic preferences.
5. **Interactive Interface Layer**: A premium web interface and fully-featured REST API (FastAPI) enabling seamless interaction with the processing pipeline.

---

## Technical Architecture

The system is designed with a modular architecture that separates ingestion, retrieval, generation, and learning layers to facilitate future integration with production LLMs and cloud OCR services.

```mermaid
graph TD
    A[Raw Legal Documents] --> B(processing.py)
    B -->|Text Extraction & Structuring| C(retrieval.py)
    C -->|Evidence & Citations| D(drafting.py)
    D -->|Grounded Draft| E((Operator Review))
    E -->|Edited Draft| F(edit_learning.py)
    F -->|Extracted Rules| D
    B -.-> G(API / Web UI)
    C -.-> G
    D -.-> G
    F -.-> G
```

### Core Modules

*   `processing.py`: Handles source text ingestion, OCR noise normalization, entity extraction, and uncertainty flagging. Designed as a boundary layer for future vision-language models.
*   `retrieval.py`: Implements a dependency-light TF-IDF engine over document chunks, providing evidence IDs and strict span tracking for generation. 
*   `drafting.py`: Template-guided generation module that strictly constructs outputs based *only* on retrieved context.
*   `edit_learning.py`: Analyzes sequence differences between machine outputs and human edits to surface deterministic stylistic updates and reusable phrasings.
*   `evaluation.py`: Computes key metrics including citation coverage, grounded term overlap, and retrieval accuracy to continuously assess system health.

---

## Setup & Execution

### Option A: Containerized Deployment (Recommended)

The entire application stack (FastAPI backend + Custom Web Frontend) is containerized for immediate execution.

```bash
docker-compose up --build -d
```
*   **Application UI:** `http://localhost:8080`
*   **Swagger API Documentation:** `http://localhost:8080/docs`

### Option B: Local Python Environment

Requires Python 3.10 or higher.

1.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```
2.  **Run the REST API & Web UI:**
    ```bash
    python -m uvicorn api:app --host 0.0.0.0 --port 8080
    ```
3.  **Run the CLI Pipeline:**
    ```bash
    python main.py run --input-dir sample_inputs --output-dir sample_outputs
    ```

---

## Evaluation & Metrics

To ensure the system adheres strictly to the source material, the evaluation framework measures:
1.  **Citation Coverage:** The percentage of generated claims backed by a distinct evidence ID.
2.  **Grounded Term Overlap:** The semantic correlation between the generated draft vocabulary and the retrieved evidence spans.
3.  **Retrieval Smoke Score:** Baseline validation for critical legal/title term retrieval.

Run the unit testing suite to validate pipeline integrity:
```bash
python -m pytest tests/
```

---

## Production Tradeoffs & Future State

While this implementation fulfills all core requirements, it is architected for a local assessment context. In a production environment, the following modules would be swapped:
*   **OCR:** Current heuristic normalization would be replaced with Azure Document Intelligence or AWS Textract.
*   **Retrieval:** TF-IDF would be upgraded to a hybrid search combining BM25 and dense vector embeddings with metadata filtering.
*   **Generation:** A specialized LLM endpoint (e.g., Gemini 1.5 Pro) with strict JSON schema forcing would replace template-based draft assembly.
*   **Learning:** Basic diff-based sequence matching would evolve into a classifier that updates an organizational knowledge graph or few-shot prompt libraries.
