"""Generate DOCX knowledge base file from Nutrition_Guide.txt."""

from pathlib import Path

from docx import Document

BASE = Path(__file__).resolve().parent.parent / "data" / "documents"


def main() -> None:
    src = BASE / "Nutrition_Guide.txt"
    dst = BASE / "Nutrition_Guide.docx"
    if not src.exists():
        print(f"Not found: {src}")
        return
    doc = Document()
    for line in src.read_text(encoding="utf-8").splitlines():
        doc.add_paragraph(line)
    doc.save(dst)
    print(f"Created: {dst}")


if __name__ == "__main__":
    main()
