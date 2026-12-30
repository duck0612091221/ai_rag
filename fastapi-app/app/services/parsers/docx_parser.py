from pathlib import Path

from docx import Document as DocxDocument

from app.services.parsers.base import BaseParser, ParsedDocument, Section


class DocxParser(BaseParser):
    ext = "docx"

    def parse(self, file_path: Path) -> ParsedDocument:
        doc = DocxDocument(str(file_path))
        sections: list[Section] = []
        raw_parts: list[str] = []
        current_heading = ""
        current_level = 1

        for para in doc.paragraphs:
            text = para.text.strip()
            if not text:
                continue
            style = (para.style.name or "").lower()
            if style.startswith("heading"):
                current_heading = text
                try:
                    current_level = int(style.replace("heading", "").strip())
                except ValueError:
                    current_level = 1
                sections.append(Section(heading=text, level=current_level, page=None, text=""))
            else:
                raw_parts.append(text)
                if sections:
                    sections[-1].text = (sections[-1].text + "\n" + text).strip()

        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells)
                if row_text.strip(" |"):
                    raw_parts.append(row_text)
                    if sections:
                        sections[-1].text = (sections[-1].text + "\n" + row_text).strip()

        raw_text = "\n".join(raw_parts)
        return ParsedDocument(raw_text=raw_text, sections=sections, page_count=None)
