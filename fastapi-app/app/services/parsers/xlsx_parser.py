from pathlib import Path

from openpyxl import load_workbook

from app.services.parsers.base import BaseParser, ParsedDocument, Section


class XlsxParser(BaseParser):
    ext = "xlsx"

    def parse(self, file_path: Path) -> ParsedDocument:
        wb = load_workbook(str(file_path), read_only=True, data_only=True)
        sections: list[Section] = []
        raw_parts: list[str] = []

        for ws in wb.worksheets:
            rows: list[str] = []
            for row in ws.iter_rows(values_only=True):
                cells = ["" if c is None else str(c).strip() for c in row]
                if any(cells):
                    rows.append(" | ".join(cells).rstrip(" |"))
            text = "\n".join(rows).strip()
            if not text:
                continue
            heading = ws.title or "工作表"
            sections.append(Section(heading=heading, level=1, page=None, text=text))
            raw_parts.append(f"【{heading}】\n{text}")

        wb.close()
        return ParsedDocument(raw_text="\n\n".join(raw_parts), sections=sections)
