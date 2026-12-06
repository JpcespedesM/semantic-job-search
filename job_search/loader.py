from pathlib import Path
import re
from pypdf import PdfReader
from job_search.config import CV_DIR
# The CV's LaTeX font has no Unicode mapping for ligatures and the en dash,
# so pypdf extracts them as control characters.
PDF_GLYPH_FIXES = str.maketrans({
    "\x1c": "fi",
    "\x1d": "fl",
    "\x1e": "ffi",
    "\x15": "–",
})


def obtain_number(file):
    coincidence = re.search(r"oferta_(\d+)\.txt$", file.name)
    return int(coincidence.group(1)) if coincidence else 0

def load_offers(folder: Path) -> list[tuple[str, str]]:
    ordered_files = sorted(folder.glob("oferta_*.txt"), key=obtain_number)
    offers = []
    for file in ordered_files:
        content = file.read_text(encoding="utf-8")
        offers.append((file.name, content))
    return offers




def load_cv(folder: Path = CV_DIR) -> str:
    pdfs = list(folder.glob("*.pdf"))
    if len(pdfs) != 1:
        raise FileNotFoundError(f"Expected exactly one PDF in {folder}, found {len(pdfs)}.")

    reader = PdfReader(pdfs[0])
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages).translate(PDF_GLYPH_FIXES).strip()
