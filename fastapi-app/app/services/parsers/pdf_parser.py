from pathlib import Path

import fitz

from app.core.config import settings
from app.services.parsers.base import BaseParser, ParsedDocument, Section


class PdfParser(BaseParser):
    ext = "pdf"

    def parse(self, file_path: Path) -> ParsedDocument:
        doc = fitz.open(str(file_path))
        raw_parts: list[str] = []
        sections: list[Section] = []
        ocr_used = False

        for page_index, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            if not text and settings.ocr_enabled:
                text = self._ocr_page(page)
                ocr_used = bool(text)
            if text:
                raw_parts.append(f"[第 {page_index} 页]\n{text}")
                sections.append(
                    Section(heading=f"第 {page_index} 页", level=1, page=page_index, text=text)
                )

        doc.close()
        return ParsedDocument(
            raw_text="\n".join(raw_parts),
            sections=sections,
            page_count=len(raw_parts),
            ocr_used=ocr_used,
        )

    def _ocr_page(self, page) -> str:
        try:
            import numpy as np
            from rapidocr_onnxruntime import RapidOCR

            engine = getattr(self, "_engine", None)
            if engine is None:
                engine = RapidOCR()
                self._engine = engine
            pix = page.get_pixmap(dpi=200)
            img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
            result, _ = engine(img)
            if not result:
                return ""
            return "\n".join(item[1] for item in result)
        except Exception:
            return ""
