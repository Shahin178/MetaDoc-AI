import json
import re
from pathlib import Path
import pandas as pd
from extractor import FIELDS

ALIASES = {
    "Agreement Value": ["agreement value", "aggrement value", "rent", "monthly rent"],
    "Agreement Start Date": ["agreement start date", "aggrement start date", "start date"],
    "Agreement End Date": ["agreement end date", "aggrement end date", "end date"],
    "Renewal Notice (Days)": ["renewal notice (days)", "renewal notice days", "notice period"],
    "Party One": ["party one", "landlord", "lessor", "owner"],
    "Party Two": ["party two", "tenant", "lessee"],
}
def norm(value):
    value = str(value or "").lower().strip()
    value = re.sub(r"\s+", " ", value)
    value = re.sub(r"[,\u00a0]", "", value)
    return value

def find_column(df, field):
    wanted = {x.lower() for x in ALIASES[field]}
    return next((c for c in df.columns if c.strip().lower() in wanted), None)

def evaluate(gold_csv: str, pred_csv: str, output_json: str):
    gold, pred = pd.read_csv(gold_csv).fillna(""), pd.read_csv(pred_csv).fillna("")
    file_col = next(c for c in gold.columns if c.strip().lower() in
                    {"file name", "filename", "file", "document", "document name"})
    pred_file = next(c for c in pred.columns if c.strip().lower() in
                     {"file name", "filename", "file", "document", "document name"})
    pmap = {str(row[pred_file]).strip().lower(): row for _, row in pred.iterrows()}
    metrics = {}
    for field in FIELDS:
        gc = find_column(gold, field)
        if gc is None:
            metrics[field] = {"correct": 0, "total": 0, "recall": None,
                              "note": "Gold column not found"}
            continue
        correct = total = 0
        for _, row in gold.iterrows():
            key = str(row[file_col]).strip().lower()
            if key not in pmap:
                total += 1
                continue
            expected, actual = norm(row[gc]), norm(pmap[key].get(field, ""))
            # Empty gold values are excluded: no ground-truth value to match.
            if not expected:
                continue
            total += 1
            correct += int(expected == actual)
        metrics[field] = {"correct": correct, "total": total,
                          "recall": round(correct / total, 4) if total else None}
    Path(output_json).parent.mkdir(parents=True, exist_ok=True)
    Path(output_json).write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))
    return metrics
