# Rental Agreement Metadata Extraction (No Fine-tuning)

A lightweight local AI pipeline for extracting rental agreement metadata from DOCX
files and scanned images. Designed for an 8 GB RAM PC. It uses a pretrained
Ollama model; **no model training or fine-tuning is performed**.

## Fields

- Agreement Value (monthly rent; included because it appears in the supplied CSV)
- Agreement Start Date
- Agreement End Date
- Renewal Notice (Days)
- Party One (landlord/lessor/owner)
- Party Two (tenant/lessee)

The extractor is semantic, not regex/rule based. It instructs the model to return
empty strings for missing or uncertain values rather than hallucinating.

## Architecture

1. DOCX text and tables are read with `python-docx`.
2. Scanned PNG/JPG files are read with Tesseract OCR.
3. OCR/text is sent to the local pretrained Qwen 2.5 3B Instruct model through
   Ollama, with a JSON extraction prompt.
4. Predictions are saved to CSV.
5. Exact normalized match recall is calculated per field.
6. FastAPI exposes the same extraction pipeline as an API.

## Setup (Windows, 8 GB RAM)

### A. Install Python dependencies

Use Python 3.10 or 3.11. In PowerShell, from this project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### B. Install Tesseract OCR

Install Tesseract for Windows from its official UB Mannheim build:
https://github.com/UB-Mannheim/tesseract/wiki

If it is not on PATH, edit `src/document_reader.py` and add this line after
`import pytesseract` (use your actual installation path):

```python
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
```

### C. Install Ollama and download model

Install Ollama: https://ollama.com/download

Then run:

```powershell
ollama pull qwen2.5:3b
```

Keep Ollama running. The model is downloaded once and inference runs locally.
The 3B quantized model is a practical starting point for 8 GB RAM; CPU inference
may take time. Close other memory-heavy applications.

## Dataset placement

Copy your provided dataset into this structure (the CSVs should be inside `data/`):

```text
data/
  train.csv
  test.csv
  train/
    agreement_1.docx
    agreement_2.png
    ...
  test/
    agreement_11.docx
    ...
```

`File Name` values in CSV can be with or without extensions; matching is by
filename/stem. Keep the original documents in the corresponding folder.

## Run predictions

Predict the test files:

```powershell
python run_predictions.py
```

Output: `data/predictions.csv`

You can specify paths/model:

```powershell
python run_predictions.py --csv data/test.csv --docs data/test --output data/predictions.csv --model qwen2.5:3b
```

To generate predictions for the training set for evaluation:

```powershell
python run_predictions.py --csv data/train.csv --docs data/train --output data/train_predictions.csv
python evaluate.py --gold data/train.csv --pred data/train_predictions.csv
```

Evaluation writes `data/metrics.json` and reports field-level recall:

`recall = exact matching non-empty gold values / number of non-empty gold values`

Normalization only ignores case, whitespace, and commas. This is deliberately strict
and does not automatically treat different date formats or spelling variants as equal.
The assignment's evaluation may count blank labels differently; review that convention
before submitting your final score. Training-set scores are in-sample pipeline scores,
not a reliable estimate of generalization. With only ~10 documents, report them honestly
and manually review a validation split if possible.

## REST API (optional)

Start server:

```powershell
uvicorn src.api:app --host 127.0.0.1 --port 8000
```

Interactive API documentation:
http://127.0.0.1:8000/docs

Health:
`GET /health`

Extraction:
`POST /extract` with multipart form field `file`, supporting `.docx`, `.png`,
`.jpg`, `.jpeg`, `.tif`, `.tiff`, `.bmp`.

Example PowerShell:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/extract" -F "file=@data/test/sample.png"
```

## Important limitations / improvements

- The sample is very small (10 training files and 4 test files, as described).
  No fine-tuning is done, so this is a pretrained zero-shot extraction baseline.
- OCR quality affects scanned files. Check OCR text when image predictions are poor.
- The uploaded examples show that dates and rent can be faint or damaged. The model
  should abstain instead of making up values.
- Some supplied gold labels may contain typos or impossible dates (e.g. day 31 in
  a 30-day month). The evaluator compares to the dataset labels exactly after
  simple normalization; do not silently change gold data.
- For a stronger result, manually inspect each train prediction and adjust the prompt
  based on document language, without adding fixed positional rules or regex extraction.
