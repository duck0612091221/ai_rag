from pathlib import Path

from pptx import Presentation

from app.services.parsers.base import BaseParser, ParsedDocument, Section


class PptxParser(BaseParser):
    ext = "pptx"

    def parse(self, file_path: Path) -> ParsedDocument:
        prs = Presentation(str(file_path))
        sections: list[Section] = []
        raw_parts: list[str] = []

        for slide_index, slide in enumerate(prs.slides, start=1):
            texts: list[str] = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for para in shape.text_frame.paragraphs:
                        line = "".join(run.text for run in para.runs).strip()
                        if line:
                            texts.append(line)
                if shape.has_table:
                    for row in shape.table.rows:
                        texts.append(" | ".join(cell.text.strip() for cell in row.cells))
            slide_text = "\n".join(texts)
            if slide_text:
                raw_parts.append(f"[幻灯片 {slide_index}]\n{slide_text}")
                sections.append(
                    Section(heading=f"幻灯片 {slide_index}", level=1, page=slide_index, text=slide_text)
                )

        return ParsedDocument(raw_text="\n".join(raw_parts), sections=sections, page_count=len(sections))
