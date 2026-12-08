import sys
from pathlib import Path
import pymupdf

pdf = Path(sys.argv[1])
doc = pymupdf.open(pdf)
print("páginas:", len(doc))
pages = [page.get_text() for page in doc]
print("caracteres nas 8 primeiras páginas:", [len(p) for p in pages[:8]])
out = Path("data/processed") / (pdf.stem + ".txt")
out.write_text(
    "".join(f"\n=== PÁGINA {i + 1} ===\n{t}" for i, t in enumerate(pages)),
    encoding="utf-8",
)
print("texto salvo em", out)
