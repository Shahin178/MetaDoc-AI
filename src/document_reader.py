from pathlib import Path
from docx import Document
from PIL import Image, ImageOps, ImageEnhance
import pytesseract

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

def read_docx(path: Path) -> str:
    doc = Document(str(path))
    chunks = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    # Include tables, which often contain names or agreement details.
    for table in doc.tables:
        for row in table.rows:
            vals = [cell.text.strip() for cell in row.cells]
            line = " | ".join(v for v in vals if v)
            if line:
                chunks.append(line)
    return "\n".join(chunks)

def read_image(path: Path) -> str:
    image = Image.open(path).convert("L")
    # Gentle preprocessing for low-resolution scans; OCR is still generic.
    image = ImageOps.autocontrast(image)
    if image.width < 1600:
        scale = min(3, 1600 / image.width)
        image = image.resize((int(image.width * scale), int(image.height * scale)))
    image = ImageEnhance.Contrast(image).enhance(1.4)
    return pytesseract.image_to_string(image, lang="eng", config="--psm 6")

def read_document(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".docx":
        return read_docx(path)
    if suffix in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}:
        return read_image(path)
    raise ValueError(f"Unsupported file type: {suffix}")
