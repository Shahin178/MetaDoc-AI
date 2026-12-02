from pathlib import Path
import pandas as pd
from src.document_reader import read_document
from src.extractor import extract_metadata, FIELDS

def find_file(folder: Path, filename: str) -> Path | None:
    candidate = folder / str(filename)
    if candidate.exists():
        return candidate
    stem = Path(str(filename)).stem.lower()
    matches = [p for p in folder.iterdir() if p.is_file() and p.stem.lower() == stem]
    return matches[0] if matches else None

def predict_csv(csv_path: str, docs_dir: str, output_path: str,
                model: str = "qwen2.5:3b"):
    labels = pd.read_csv(csv_path).fillna("")
    name_col = next((c for c in labels.columns if c.strip().lower() in
                     {"file name", "filename", "file", "document", "document name"}), None)
    if not name_col:
        raise ValueError("CSV needs a File Name / filename column")
    folder = Path(docs_dir)
    rows = []
    for filename in labels[name_col]:
        path = find_file(folder, filename)
        row = {"File Name": filename}
        if path is None:
            print(f"[WARN] File not found: {filename}")
            row.update({f: "" for f in FIELDS})
        else:
            print(f"[INFO] Processing {path.name}")
            text = read_document(path)
            row.update(extract_metadata(text))
        rows.append(row)
    out = pd.DataFrame(rows)
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(output_path, index=False)
    print(f"Saved predictions: {output_path}")
    return out
