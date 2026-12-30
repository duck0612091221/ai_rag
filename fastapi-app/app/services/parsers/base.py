from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Section:
    heading: str
    level: int
    page: int | None
    text: str


@dataclass
class ParsedDocument:
    raw_text: str
    sections: list[Section] = field(default_factory=list)
    page_count: int | None = None
    ocr_used: bool = False


class BaseParser:
    ext: str = ""

    def parse(self, file_path: Path) -> ParsedDocument:
        raise NotImplementedError
