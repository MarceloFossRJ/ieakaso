"""Render a Tailored CV draft to an A4 PDF: single column, selectable text, at most 2 pages (PyMuPDF's Story API).

The header line and the source markers are left out. The footer reads
`Curriculum Vitae | <name> | <draft date dd/mm/yyyy> | Page x of y`, with the name from the draft's # line.
"""

import html
import io
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import pymupdf

from ieakaso.cv_tailor.template import Block, Kind, TemplateDraft

MAX_PAGES = 2
PAGE = pymupdf.paper_rect("a4")
MARGIN_X, MARGIN_TOP, MARGIN_BOTTOM = 48, 42, 52
FOOTER_Y = PAGE.height - 28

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


@dataclass(frozen=True)
class SectionStart:
    """Where a ## section's heading landed when the draft was laid out."""

    page: int
    top: float
    title: str


def inline(text: str) -> str:
    """The template's inline Markdown: **bold** and [text](url)."""
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{html.escape(m[2])}">{m[1]}</a>', text)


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
        text = " · ".join(part.strip() for part in block.text.split("|")) if tag in ("h3", "h4") else block.text
        parts.append(f"<{tag}>{inline(text)}</{tag}>")
    if in_list:
        parts.append("</ul>")
    return "<body>" + "".join(parts) + "</body>"


def _layout(blocks: list[Block]) -> tuple[bytes, list[SectionStart]]:
    """Lay the draft out on as many pages as it needs. Returns the PDF and each ## section's (page, top, title)."""
    story = pymupdf.Story(html=to_html(blocks), user_css=CSS)
    where = pymupdf.Rect(MARGIN_X, MARGIN_TOP, PAGE.width - MARGIN_X, PAGE.height - MARGIN_BOTTOM)
    buffer = io.BytesIO()
    writer = pymupdf.DocumentWriter(buffer)
    sections: list[SectionStart] = []

    def record(position) -> None:  # PyMuPDF wants exactly one argument; `page` comes in through its args
        if position.heading == 2 and position.open_close & 1:
            sections.append(SectionStart(position.page, position.rect[1], position.text.strip()))

    page, more = 0, True
    while more:
        page += 1
        device = writer.begin_page(PAGE)
        more, _ = story.place(where)

        story.element_positions(record, {"page": page})
        story.draw(device)
        writer.end_page()
    writer.close()
    return buffer.getvalue(), sections


def spilling_section(sections: list[SectionStart]) -> str:
    """The ## section that runs onto page MAX_PAGES + 1: open at the page break, or starting that page."""
    over = MAX_PAGES + 1
    starts_page = [s for s in sections if s.page == over and s.top <= MARGIN_TOP + 1]
    before = [s for s in sections if s.page < over]
    chosen = starts_page[0] if starts_page else (before[-1] if before else None)
    return chosen.title if chosen else "the first section"


def render(draft: TemplateDraft, pdf_path: Path) -> int | Overflow:
    """Write the PDF and return its page count, or return the Overflow and write nothing."""
    data, sections = _layout(draft.blocks)
    with pymupdf.open("pdf", data) as document:
        if document.page_count > MAX_PAGES:
            return Overflow(spilling_section(sections))
        date = datetime.fromisoformat(draft.header.drafted).strftime("%d/%m/%Y")
        total = document.page_count
        for number, page in enumerate(document, start=1):
            footer = f"Curriculum Vitae | {draft.name} | {date} | Page {number} of {total}"
            width = pymupdf.get_text_length(footer, fontname="helv", fontsize=7.5)
            page.insert_text(((PAGE.width - width) / 2, FOOTER_Y), footer, fontname="helv", fontsize=7.5)
        document.save(pdf_path, garbage=3, deflate=True)
        return total
