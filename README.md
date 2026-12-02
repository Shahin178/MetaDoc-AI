# Rental Agreement Metadata Extraction

An AI-based document metadata extraction system that identifies key information from rental agreements in different document formats and layouts.

This project was developed for the **Metadata Extraction from Documents** assignment.

## 1. Problem Statement

Rental agreements can have different templates, wording, and layouts. The goal of this project is to extract the following metadata fields from a rental agreement, regardless of its template:

- Agreement Value
- Agreement Start Date
- Agreement End Date
- Renewal Notice (Days)
- Party One
- Party Two

The input document can be a scanned image or a DOCX file.

The assignment specifies that metadata extraction should not be based on a rule-based approach such as Regex or fixed document-position conditions. This solution uses OCR/document text extraction followed by semantic extraction with a Large Language Model (LLM).

## 2. Solution Approach — Zero-Shot Prompting

The current implementation uses **zero-shot prompting**. The LLM is given field definitions and extraction instructions, but no labeled training-document examples are included in its prompt.

The pipeline is:

1. **Input:** A rental agreement in PNG or DOCX format.
2. **Document reading:**
   - DOCX files are read using `python-docx`. Paragraphs and tables are included.
   - Scanned images are processed using Tesseract OCR through `pytesseract`.
3. **Prompt-based extraction:** The extracted text is sent to the Groq API. The model interprets the document and identifies the requested metadata fields.
4. **Structured output:** The model is instructed to return a JSON object containing the six fields.
5. **Prediction:** The results for the documents in the test folder are saved to `data/predictions.csv`.
6. **Evaluation:** Predictions are compared with the reference metadata using the evaluation script.

### Extraction instructions

The prompt includes semantic definitions, for example:

- Agreement Value means monthly rent, not the security deposit or advance.
- Party One is the landlord, lessor, or owner.
- Party Two is the tenant or lessee.
- Renewal Notice is the notice period for termination/vacating, not the lease duration.
- Missing or unclear fields should be returned as an empty string.

The model is not trained or fine-tuned locally. The Groq-hosted model is called through its API.

## 3. Technologies Used

- Python
- Groq API and Groq Python SDK
- LLM: `openai/gpt-oss-20b` (configured in `src/extractor.py`)
- Tesseract OCR
- `pytesseract`
- Pillow
- `python-docx`
- pandas
- python-dotenv

## 4. Project Structure

```text
rental_metadata_ai/
│
├── data/
│   ├── train/
│   ├── test/
│   ├── train.csv
│   ├── test.csv
│   └── predictions.csv
│
├── src/
│   ├── document_reader.py
│   ├── extractor.py
│   └── pipeline.py
│
├── run_predictions.py
├── evaluate_metadata.py
├── requirements.txt
├── .env                 # Local API key; do not commit
├── .gitignore
└── README.md
```

The training data is provided in `train/` and `train.csv`. The zero-shot baseline described here does not use labeled training examples in the extraction prompt. The test documents are located in `test/`, and their reference metadata is in `test.csv`.

## 5. Setup and Installation

### Prerequisites

- Python installed on Windows
- A Groq API key
- Tesseract OCR installed

### Install Tesseract OCR

Install Tesseract OCR for Windows. In this development environment, it is installed at:

```text
C:\Program Files\Tesseract-OCR\tesseract.exe
```

The path is configured in `src/document_reader.py`:

```python
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)
```

If Tesseract is installed in a different location on your machine, update this path accordingly.

### Create and activate a Conda environment

For example:

```bash
conda create -n metadata python=3.11
conda activate metadata
```

Alternatively, use a Python virtual environment.

### Install Python dependencies

From the project root:

```bash
pip install -r requirements.txt
```

If `requirements.txt` has not yet been created, install the dependencies used by the project:

```bash
pip install groq python-dotenv pandas python-docx Pillow pytesseract
```

## 6. Configure the Groq API Key

Create a `.env` file in the project root:

```text
GROQ_API_KEY=your_groq_api_key_here
```

The application loads this key using `python-dotenv`.

**Security:** Never commit `.env` or expose your API key in GitHub. Add `.env` to `.gitignore`. You may provide a `.env.example` file containing only:

```text
GROQ_API_KEY=your_api_key_here
```

## 7. Generate Predictions

Make sure the test documents are present in `data/test/` and the corresponding metadata file is available as `data/test.csv`.

Run the prediction script from the project root using the activated environment:

```bash
python run_predictions.py
```

The script reads each test document, extracts its text, sends the text to the Groq LLM, and writes the predicted metadata to:

```text
data/predictions.csv
```

The output CSV contains the file name and the six extracted fields.

## 8. Evaluate the Predictions

Run:

```bash
python evaluate_metadata.py
```

The evaluation script matches prediction rows with reference rows by file name and calculates per-field recall.

The assignment defines recall as:

\[
\text{Recall} = \frac{\text{True Matches}}{\text{True Matches}+\text{False Matches}}
\]

A field is counted as correct when the predicted value matches the reference value according to the evaluator's comparison/normalization logic. Missing or mismatched values count as incorrect.

### Zero-shot baseline results

Evaluation on the four provided test documents:

| Metadata Field | Correct Matches | Recall |
|---|---:|---:|
| Agreement Value | 4 / 4 | 100.00% |
| Agreement Start Date | 4 / 4 | 100.00% |
| Agreement End Date | 2 / 4 | 50.00% |
| Renewal Notice (Days) | 4 / 4 | 100.00% |
| Party One | 4 / 4 | 100.00% |
| Party Two | 4 / 4 | 100.00% |
| **Overall field match rate** | **22 / 24** | **91.67%** |

These are the current zero-shot baseline results. The test set contains only four documents, so the results should be interpreted in the context of this small evaluation sample.

The evaluation script normalizes dates and numeric values and ignores certain common name titles/relationship suffixes. Therefore, this score is a **normalized exact-match result**, not necessarily a literal character-by-character comparison. The comparison policy should be reviewed if the evaluator requires strict matching.

Some reference end dates may be inconsistent with the lease duration stated in the document. Such cases should be reviewed rather than corrected by document-specific hardcoding.

## 9. Limitations and Future Improvements

- OCR quality can affect metadata extraction from low-quality scans.
- The current baseline uses zero-shot prompting and does not include training examples in the prompt.
- Agreement end dates may be absent, expressed indirectly, or ambiguous.
- The current evaluation set contains four test documents; a larger evaluation set would provide a more reliable performance estimate.

**Planned experiment:** Few-shot prompting using selected labeled examples from `train/` and `train.csv`. This will be evaluated separately against the zero-shot baseline. Test labels will remain reserved for evaluation.

A REST API using FastAPI is an optional future enhancement and is not part of the current zero-shot baseline unless separately implemented.

## 10. Submission Contents

The submission should include:

- Python source code
- `README.md`
- `requirements.txt`
- Predictions for the test documents (`data/predictions.csv`)
- Evaluation script and per-field recall results

Do not include API keys or other secrets in the submitted repository.
