from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import shutil
import os
from pathlib import Path

from src.processing import process_document
from src.drafting import generate_title_review_memo
from src.edit_learning import learn_from_edit, merge_rules
from src.models import ProcessedDocument, Draft

app = FastAPI(title="Ambitio AI Assessment API")

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def root():
    return FileResponse("static/index.html")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

TEMP_DIR = Path("temp_uploads")
TEMP_DIR.mkdir(exist_ok=True)

class LearnRequest(BaseModel):
    original: str
    edited: str
    existing_rules: dict

@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    temp_path = TEMP_DIR / file.filename
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    doc = process_document(temp_path)
    os.remove(temp_path)
    return doc

@app.post("/draft")
async def draft_memo(documents: list[dict], rules: dict = None):
    # Reconstruct ProcessedDocument objects
    from src.models import Evidence
    docs = []
    for d in documents:
        chunks = [Evidence(**c) for c in d.get("chunks", [])]
        doc = ProcessedDocument(
            doc_id=d["doc_id"],
            source_path=d["source_path"],
            raw_text=d["raw_text"],
            clean_text=d["clean_text"],
            structured=d["structured"],
            chunks=chunks
        )
        docs.append(doc)
    
    draft = generate_title_review_memo(docs, learned_rules=rules)
    return draft

@app.post("/learn")
async def learn_edits(req: LearnRequest):
    new_rules = learn_from_edit(req.original, req.edited)
    merged = merge_rules(req.existing_rules, new_rules)
    return merged

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
