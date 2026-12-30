from pathlib import Path

from bs4 import BeautifulSoup

from app.services.parsers.base import BaseParser, ParsedDocument, Section


class MarkdownParser(BaseParser):
    ext = "md"

    def parse(self, file_path: Path) -> ParsedDocument:
        text = file_path.read_text(encoding="utf-8-sig", errors="ignore")
        sections: list[Section] = []
        current: Section | None = None
        preamble: list[str] = []
        for line in text.splitlines():
            if line.startswith("#"):
                level = len(line) - len(line.lstrip("#"))
                heading = line.lstrip("#").strip()
                current = Section(heading=heading, level=level, page=None, text="")
                sections.append(current)
            elif current is not None:
                current.text = (current.text + "\n" + line).strip()
            else:
                preamble.append(line)
        if preamble and sections:
            sections[0].text = "\n".join(preamble + [sections[0].text]).strip()
        elif preamble:
            sections.append(Section(heading="正文", level=1, page=None, text="\n".join(preamble)))
        return ParsedDocument(raw_text=text, sections=sections)


class HtmlParser(BaseParser):
    ext = "html"

    def parse(self, file_path: Path) -> ParsedDocument:
        html = file_path.read_text(encoding="utf-8-sig", errors="ignore")
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        title = soup.title.string.strip() if soup.title and soup.title.string else ""
        text = soup.get_text("\n").strip()
        sections = [Section(heading=title or "网页正文", level=1, page=None, text=text)]
        return ParsedDocument(raw_text=text, sections=sections)


class PlainTextParser(BaseParser):
    ext = "txt"

    def parse(self, file_path: Path) -> ParsedDocument:
        text = file_path.read_text(encoding="utf-8-sig", errors="ignore")
        return ParsedDocument(raw_text=text, sections=[Section(heading="正文", level=1, page=None, text=text)])
