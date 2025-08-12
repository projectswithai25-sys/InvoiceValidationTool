from pathlib import Path
import pdfplumber
from PIL import Image
import pytesseract

def extract_text_structured(path: Path, config: dict):
    ext = path.suffix.lower()
    text, tables = "", []
    if ext == ".pdf":
        text, tables = _extract_pdf(path, config)
    elif ext in (".png",".jpg",".jpeg"):
        text = _extract_image_ocr(path, config)
    else:
        raise ValueError(f"Unsupported file: {path}")
    return text, tables

def _extract_pdf(path: Path, config: dict):
    text = []
    tables = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            t = page.extract_text() or ""
            text.append(t)
            tbls = page.extract_tables() or []
            for tbl in tbls:
                tables.append(tbl)
    full = "\n".join(text)
    if not full.strip() and config.get("ocr",{}).get("enabled", True):
        with pdfplumber.open(path) as pdf:
            ocr_text = []
            for page in pdf.pages:
                im = page.to_image(resolution=200).original
                ocr_text.append(_ocr_pil_image(im, config))
            full = "\n".join(ocr_text)
    return full, tables

def _extract_image_ocr(path: Path, config: dict):
    img = Image.open(path)
    return _ocr_pil_image(img, config)

def _ocr_pil_image(img, config: dict):
    tess = config.get("ocr", {})
    if tess.get("tesseract_cmd"):
        pytesseract.pytesseract.tesseract_cmd = tess["tesseract_cmd"]
    lang = tess.get("lang","eng")
    return pytesseract.image_to_string(img, lang=lang) or ""
