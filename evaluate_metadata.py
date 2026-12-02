import argparse
import csv
import re
from decimal import Decimal, InvalidOperation
from datetime import datetime
from pathlib import Path

# Ground-truth headers may use "Aggrement" (typo); prediction headers
# may use the correct spelling "Agreement".
FIELD_PAIRS = [
    ("Agreement Value", "Aggrement Value"),
    ("Agreement Start Date", "Aggrement Start Date"),
    ("Agreement End Date", "Aggrement End Date"),
    ("Renewal Notice (Days)", "Renewal Notice (Days)"),
    ("Party One", "Party One"),
    ("Party Two", "Party Two"),
]

DATE_FORMATS = [
    "%d.%m.%Y", "%d-%m-%Y", "%d/%m/%Y",
    "%d %B %Y", "%d %b %Y",
    "%d.%m.%y", "%d-%m-%y", "%d/%m/%y",
]

def read_csv(path):
    # utf-8-sig handles CSV files saved by Excel with a BOM.
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        sample = f.read(4096)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",\\t;")
        except csv.Error:
            dialect = csv.excel
        return list(csv.DictReader(f, dialect=dialect))

def clean_file_id(value):
    value = (value or "").strip()
    # Remove common document extensions; preserve the rest of the filename.
    value = re.sub(r"\.(pdf|docx?|png|jpe?g|tiff?)$", "", value, flags=re.I)
    return value.casefold()

def normalize_value(value):
    value = (value or "").strip()
    if not value:
        return ""

    # Remove currency separators/symbols and normalize 15000.00 to 15000.
    cleaned = re.sub(r"(?i)rs\.?|inr|₹", "", value)
    cleaned = cleaned.replace(",", "").strip()
    try:
        number = Decimal(cleaned)
        return format(number.normalize(), "f")
    except InvalidOperation:
        return re.sub(r"\s+", "", cleaned).casefold()

def normalize_notice(value):
    value = (value or "").strip()
    if not value:
        return ""
    digits = re.findall(r"\d+", value)
    return str(int(digits[0])) if digits else value.casefold()

def normalize_date(value):
    value = (value or "").strip()
    if not value:
        return ""

    # Remove ordinal suffixes: 7th July -> 7 July.
    value = re.sub(r"(?<=\d)(st|nd|rd|th)\b", "", value, flags=re.I)
    value = re.sub(r"\s+", " ", value).strip()

    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass

    # Handle ISO format if already supplied.
    try:
        return datetime.fromisoformat(value).strftime("%Y-%m-%d")
    except ValueError:
        return value.casefold()

def normalize_name(value):
    value = (value or "").strip().casefold()
    if not value:
        return ""

    # Ground truth sometimes omits a person's relationship details.
    value = re.split(r"\b(?:s/o|d/o|w/o|son of|daughter of|wife of)\b", value)[0]

    # Remove common honorifics / titles, not actual name words.
    value = re.sub(r"\b(mr|mrs|ms|miss|sri|shri|smt|dr)\b", " ", value)

    # Ignore punctuation and repeated whitespace for name comparison.
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return " ".join(value.split())

def normalize(field, value):
    if field == "Agreement Value":
        return normalize_value(value)
    if field in ("Agreement Start Date", "Agreement End Date"):
        return normalize_date(value)
    if field == "Renewal Notice (Days)":
        return normalize_notice(value)
    return normalize_name(value)

def main():
    parser = argparse.ArgumentParser(
        description="Compare metadata predictions against labeled ground truth."
    )
    parser.add_argument("--truth", default="data/test.csv",
                        help="Ground-truth CSV path (default: data/test.csv)")
    parser.add_argument("--pred", default="data/predictions.csv",
                        help="Prediction CSV path (default: data/predictions.csv)")
    args = parser.parse_args()

    truth_rows = read_csv(args.truth)
    pred_rows = read_csv(args.pred)

    truth_by_id = {
        clean_file_id(row.get("File Name")): row
        for row in truth_rows
    }
    pred_by_id = {
        clean_file_id(row.get("File Name")): row
        for row in pred_rows
    }

    matched_ids = sorted(set(truth_by_id) & set(pred_by_id))
    missing_predictions = sorted(set(truth_by_id) - set(pred_by_id))
    extra_predictions = sorted(set(pred_by_id) - set(truth_by_id))

    if not matched_ids:
        raise SystemExit(
            "No matching File Name values. Check the CSV paths and filenames."
        )

    print(f"Matched documents: {len(matched_ids)}")
    print(f"Ground-truth documents without predictions: {len(missing_predictions)}")
    print(f"Predictions without ground truth: {len(extra_predictions)}")
    print()

    total_correct = 0
    total_fields = 0

    print("Field-wise evaluation (normalized exact match)")
    print("-" * 58)

    for prediction_field, truth_field in FIELD_PAIRS:
        correct = 0
        for file_id in matched_ids:
            predicted = pred_by_id[file_id].get(prediction_field, "")
            expected = truth_by_id[file_id].get(truth_field, "")
            if normalize(prediction_field, predicted) == normalize(prediction_field, expected):
                correct += 1

        count = len(matched_ids)
        accuracy = 100 * correct / count
        total_correct += correct
        total_fields += count
        print(f"{prediction_field:28} {correct:>2}/{count}  ({accuracy:6.2f}%)")

    print("-" * 58)
    overall = 100 * total_correct / total_fields
    print(f"Overall normalized exact match: {total_correct}/{total_fields} ({overall:.2f}%)")
    print()
    print("Note: name comparison ignores common titles and relationship suffixes;")
    print("dates and numeric values are normalized before comparison.")

if __name__ == "__main__":
    main()
