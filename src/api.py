from pathlib import Path
import tempfile
from fastapi import FastAPI, UploadFile, File, HTTPException
from document_reader import read_document
from extractor import extract_metadata

app = FastAPI(title="Rental Agreement Metadata Extraction API",
              version="1.0.0")

@app.get("/health")
def health():
    return {"status": "ok", "model": "qwen2.5:3b"}

@app.post("/extract")
async def extract(file: UploadFile = File(...)):
    suffix = Path(file.filename or "document").suffix.lower()
    if suffix not in {".docx", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}:
        raise HTTPException(400, "Upload a DOCX or supported image file")
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(await file.read())
            temp_path = Path(tmp.name)
        text = read_document(temp_path)
        result = extract_metadata(text)
        return {"filename": file.filename, "metadata": result}
    except Exception as exc:
        raise HTTPException(500, str(exc))
    finally:
        if "temp_path" in locals():
            temp_path.unlink(missing_ok=True)
