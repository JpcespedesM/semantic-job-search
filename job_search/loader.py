from pathlib import Path
import re

def obtain_number(file):
    coincidence = re.search(r"oferta_(\d+)\.txt$", file.name)
    return int(coincidence.group(1)) if coincidence else 0

def load_offers(folder: Path) -> list[tuple[str, str]]:
    """Return (source, content) pairs, where source is the file name."""
    ordered_files = sorted(folder.glob("oferta_*.txt"), key=obtain_number)
    offers = []
    for file in ordered_files:
        content = file.read_text(encoding="utf-8")
        offers.append((file.name, content))
    return offers