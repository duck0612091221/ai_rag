from pathlib import Path

from app.services.parsers.base import BaseParser, ParsedDocument
from app.services.parsers.docx_parser import DocxParser
from app.services.parsers.pdf_parser import PdfParser
from app.services.parsers.pptx_parser import PptxParser
from app.services.parsers.text_parser import HtmlParser, MarkdownParser, PlainTextParser
from app.services.parsers.xlsx_parser import XlsxParser

_PARSERS: dict[str, BaseParser] = {
    "docx": DocxParser(),
    "pdf": PdfParser(),
    "pptx": PptxParser(),
    "xlsx": XlsxParser(),
    "md": MarkdownParser(),
    "html": HtmlParser(),
    "txt": PlainTextParser(),
}


def parse_file(file_path: Path) -> ParsedDocument:
    ext = file_path.suffix.lower().lstrip(".")
    parser = _PARSERS.get(ext)
    if parser is None:
        raise ValueError(f"不支持的文件类型: {ext}")
    return parser.parse(file_path)
