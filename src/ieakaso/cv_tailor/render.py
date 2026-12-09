"""Render a Tailored CV draft to an A4 PDF: single column, selectable text, at most 2 pages (PyMuPDF's Story API).

The header line and the source markers are left out. The footer reads
`Curriculum Vitae | <name> | <draft date dd/mm/yyyy> | Page x of y`, with the name from the draft's # line.
"""

import html
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import pymupdf

from ieakaso.cv_tailor.template import Block, Kind, TemplateDraft

MAX_PAGES = 2
PAGE = pymupdf.paper_rect("a4")
MARGIN_X, MARGIN_TOP, MARGIN_BOTTOM = 48, 42, 52
FOOTER = pymupdf.Rect(MARGIN_X, PAGE.height - 36, PAGE.width - MARGIN_X, PAGE.height - 20)
FOOTER_CSS = "* { font-family: sans-serif; font-size: 7.5pt; text-align: center; color: #1a1a1a; }"

CSS = """
* { font-family: sans-serif; }
body { font-size: 9.5pt; line-height: 1.3; color: #1a1a1a; }
h1 { font-size: 18pt; margin: 0 0 4pt 0; }
h2 { font-size: 11pt; margin: 10pt 0 3pt 0; padding-bottom: 1pt; border-bottom: 0.6pt solid #888; }
h3 { font-size: 10pt; margin: 6pt 0 1pt 0; }
h4 { font-size: 9.5pt; font-style: italic; font-weight: normal; margin: 1pt 0 1pt 0; }
p { margin: 0 0 3pt 0; }
ul { margin: 1pt 0 3pt 0; padding-left: 12pt; }
li { margin: 0 0 1pt 0; }
a { color: #1a1a1a; text-decoration: none; }
"""

TAGS = {Kind.NAME: "h1", Kind.SECTION: "h2", Kind.ENTRY: "h3", Kind.ROLE: "h4", Kind.PARAGRAPH: "p"}


@dataclass(frozen=True)
class Overflow:
    section: str
    lines: int  # text lines past the last allowed page, so the cv-tailor mode can size its cut

    @property
    def message(self) -> str:
        plural = "line" if self.lines == 1 else "lines"
        return f"over {MAX_PAGES} pages: {self.section} runs onto page {MAX_PAGES + 1} ({self.lines} {plural})"


@dataclass(frozen=True)
class SectionStart:
    """Where a ## section's heading landed when the draft was laid out."""

    page: int
    top: float
    title: str


LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")


def inline(text: str) -> str:
    """The template's inline Markdown: **bold** and [text](url), each piece of text escaped once."""

    def bold(piece: str) -> str:
        return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(piece, quote=False))

    out, last = [], 0
    for link in LINK.finditer(text):
        out.append(bold(text[last : link.start()]))
        out.append(f'<a href="{html.escape(link[2])}">{bold(link[1])}</a>')
        last = link.end()
    out.append(bold(text[last:]))
    return "".join(out)


def to_html(blocks: list[Block]) -> str:
    parts, in_list = [], False
    for block in blocks:
        if block.kind is Kind.BULLET:
            if not in_list:
                parts.append("<ul>")
                in_list = True
            parts.append(f"<li>{inline(block.text)}</li>")
            continue
        if in_list:
            parts.append("</ul>")
            in_list = False
        tag = TAGS[block.kind]
        text = " \u00b7 ".join(block.parts) if block.kind in (Kind.ENTRY, Kind.ROLE) else block.text
        parts.append(f"<{tag}>{inline(text)}</{tag}>")
    if in_list:
        parts.append("</ul>")
    return "<body>" + "".join(parts) + "</body>"


def _layout(blocks: list[Block]) -> tuple[pymupdf.Document, list[SectionStart]]:
    """Lay the draft out on as many pages as it needs, links kept. Returns the PDF and where each ## section starts."""
    story = pymupdf.Story(html=to_html(blocks), user_css=CSS)
    where = pymupdf.Rect(MARGIN_X, MARGIN_TOP, PAGE.width - MARGIN_X, PAGE.height - MARGIN_BOTTOM)
    sections: list[SectionStart] = []

    def record(position) -> None:
        if position.heading == 2 and position.open_close & 1:
            sections.append(SectionStart(position.page_num, position.rect[1], position.text.strip()))

    document = story.write_with_links(lambda rect_num, filled: (PAGE, where, None), positionfn=record)
    return document, sections


def spilling_section(sections: list[SectionStart]) -> str:
    """The ## section that runs onto page MAX_PAGES + 1: open at the page break, or starting that page."""
    over = MAX_PAGES + 1
    starts_page = [s for s in sections if s.page == over and s.top <= MARGIN_TOP + 1]
    before = [s for s in sections if s.page < over]
    chosen = starts_page[0] if starts_page else (before[-1] if before else None)
    return chosen.title if chosen else "the first section"


def _text_lines(page: pymupdf.Page) -> int:
    """Visual lines of text on a page: a bullet and its text share one line."""
    tops = {
        round(line["bbox"][1])
        for block in page.get_text("dict")["blocks"]
        for line in block.get("lines", [])
        if any(span["text"].strip() for span in line["spans"])
    }
    return len(tops)


def render(draft: TemplateDraft, pdf_path: Path) -> int | Overflow:
    """Write the PDF and return its page count, or return the Overflow and write nothing."""
    document, sections = _layout(draft.blocks)
    with document:
        if document.page_count > MAX_PAGES:
            spilled = sum(_text_lines(document[number]) for number in range(MAX_PAGES, document.page_count))
            return Overflow(spilling_section(sections), spilled)
        date = datetime.fromisoformat(draft.header.drafted).strftime("%d/%m/%Y")
        total = document.page_count
        for number, page in enumerate(document, start=1):
            footer = html.escape(f"Curriculum Vitae | {draft.name} | {date} | Page {number} of {total}")
            page.insert_htmlbox(FOOTER, f"<p>{footer}</p>", css=FOOTER_CSS)  # Story fonts: any script the body has
        document.save(pdf_path, garbage=3, deflate=True)
        return total
