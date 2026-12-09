"""Check a Tailored CV draft: its header and name, the template, and its headings against the Parsed CV."""

import re
from pathlib import Path

from ieakaso.cv_tailor.drafts import file_stem
from ieakaso.cv_tailor.errors import CvTailorError
from ieakaso.cv_tailor.template import Block, Draft, read
from ieakaso.layout import PARSED_CV

LEFTOVERS = ("⋄", "•")  # the PDF's bullets, as the CV parser copies them
PAGE_FOOTER = re.compile(r"\bPage \d+ of \d+\b")


def problems(root: Path, path: Path) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise CvTailorError(f"{path} can't be read: {error}") from error
    if not (root / PARSED_CV).is_file():
        raise CvTailorError(f"No Parsed CV at {PARSED_CV}: run /ieakaso cv-parser first")
    draft = read(text)
    parsed_cv = normalise((root / PARSED_CV).read_text(encoding="utf-8"))
    return _header_problems(draft, path) + _template_problems(draft) + _fact_problems(draft, parsed_cv)


def normalise(text: str) -> str:
    """Case, dashes and whitespace (the Parsed CV's line wraps) do not count when a heading is matched."""
    text = re.sub(r"[\u2010-\u2015\u2212]", "-", text.lower()).replace("\u2019", "'")
    return re.sub(r"\s+", " ", text)


def _fact_problems(draft: Draft, parsed_cv: str) -> list[str]:
    """Names, employers, schools, titles and dates are facts: each part of a heading must be in the Parsed CV."""
    found = []
    for block in draft.blocks:
        if block.kind not in ("name", "entry", "role"):
            continue
        for part in (p.strip() for p in block.text.split("|")):
            if part and normalise(part) not in parsed_cv:
                found.append(f"line {block.line}: {part} is not in the Parsed CV")
    return found


def _header_problems(draft: Draft, path: Path) -> list[str]:
    if draft.header is None:
        return ["line 1: the draft must start with its header line"]
    found = []
    expected = f"{file_stem(draft.header['label'], draft.header['drafted'])}.md"
    if path.name != expected:
        found.append(f"the file name must be {expected}")
    if draft.header["application"] != path.parent.name:
        found.append(f"the header names {draft.header['application']}, but the draft is in {path.parent.name}/")
    return found


def _template_problems(draft: Draft) -> list[str]:
    found = []
    in_section = False
    for block in draft.blocks:
        found += [f"line {block.line}: {problem}" for problem in _line_problems(block)]
        if block.kind == "section":
            in_section = True
        elif block.kind in ("entry", "role") and not in_section:
            marker = "###" if block.kind == "entry" else "####"
            found.append(f"line {block.line}: {marker} before the first ## section")
    if sum(block.kind == "name" for block in draft.blocks) != 1:
        found.append("the draft needs one # line, the candidate's name")
    return found


def _line_problems(block: Block) -> list[str]:
    text = block.text
    found = [f"{leftover} is a parser leftover" for leftover in LEFTOVERS if leftover in text]
    if "<!--" in text or "-->" in text:
        found.append("a source marker must open and close on one line")
    if PAGE_FOOTER.search(text):
        found.append("a page footer")
    if block.kind == "paragraph" and text.startswith("|"):
        found.append("tables are not in the template")
    if block.kind == "paragraph" and text.startswith("#"):
        found.append(f"{text.split()[0]} is not in the template")
    return found
