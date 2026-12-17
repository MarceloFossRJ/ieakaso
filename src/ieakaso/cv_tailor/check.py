"""Check a Tailored CV draft: its header and name, the template, and its headings against the Parsed CV."""

import re
from pathlib import Path

from ieakaso.cv_tailor.drafts import accepted_file_stems, parsed_cv_of
from ieakaso.cv_tailor.errors import CvTailorError
from ieakaso.cv_tailor.template import Block, Kind, TemplateDraft, read
from ieakaso.layout import PARSED_CV

LEFTOVERS = ("⋄", "•")  # the PDF's bullets, as the CV parser copies them
PAGE_FOOTER = re.compile(r"\bPage \d+ of \d+\b")
YEAR = re.compile(r"\b(?:19|20)\d{2}\b")
NUMBERED = re.compile(r"^\d+[.)] ")


def checked(root: Path, path: Path) -> tuple[TemplateDraft, list[str]]:
    """Read the draft and list its problems, one line each; none means it is ready to render."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise CvTailorError(f"{path} can't be read: {error}") from error
    draft = read(text)
    found = _header_problems(draft, path) + _template_problems(draft)
    base = parsed_cv_of(root, draft.header.version) if draft.header else PARSED_CV
    if base is None:
        found.append(f"the header names CV version {draft.header.version}, which the tracker does not have")
        return draft, found
    try:
        parsed_cv = normalise((root / base).read_text(encoding="utf-8"))
    except OSError as error:
        raise CvTailorError(f"no Parsed CV at {base}: run /ieakaso cv-parser first") from error
    return draft, found + _fact_problems(draft, parsed_cv)


def normalise(text: str) -> str:
    """Case, dashes and whitespace (the Parsed CV's line wraps) do not count when a heading is matched."""
    text = re.sub(r"[‐-―−]", "-", text.lower()).replace("’", "'")
    return re.sub(r"\s+", " ", text)


def _header_problems(draft: TemplateDraft, path: Path) -> list[str]:
    header = draft.header
    if header is None:
        return ["line 1: the draft must start with its header line"]
    found = []
    names = [f"{stem}.md" for stem in accepted_file_stems(header.label, header.drafted)]
    if path.name not in names:
        found.append(f"the file name must be {names[0]}")
    if header.application != path.parent.name:
        found.append(f"the header names {header.application}, but the draft is in {path.parent.name}/")
    return found


def _template_problems(draft: TemplateDraft) -> list[str]:
    found = []
    in_section = False
    for block in draft.blocks:
        found += [f"line {block.line}: {problem}" for problem in _line_problems(block, in_section)]
        if block.kind is Kind.SECTION:
            in_section = True
        elif block.kind.has_parts and not in_section:
            found.append(f"line {block.line}: {block.kind} before the first ## section")
        elif block.kind is Kind.BULLET and not in_section:
            found.append(f"line {block.line}: - bullets go inside a ## section")
    if sum(block.kind is Kind.NAME for block in draft.blocks) != 1:
        found.append("the draft needs one # line, the candidate's name")
    return found


def _line_problems(block: Block, in_section: bool) -> list[str]:
    text = block.text
    found = [f"{leftover} is a parser leftover" for leftover in LEFTOVERS if leftover in text]
    if "<!--" in text or "-->" in text:
        found.append("a source marker must open and close on one line")
    if PAGE_FOOTER.search(text):
        found.append("a page footer")
    dated = YEAR.search(block.parts[-1]) is not None
    if block.kind is Kind.ENTRY and (len(block.parts) < 2 or not dated):
        found.append("### needs its dates last: <entry> | <dates>")
    if block.kind is Kind.ROLE and len(block.parts) > 1 and not dated:
        found.append("#### with a | needs its dates last: <title> | <dates>")
    if block.kind is Kind.PARAGRAPH:
        found += _paragraph_problems(text, in_section)
    return found


def _paragraph_problems(text: str, in_section: bool) -> list[str]:
    if text.startswith("|"):
        return ["tables are not in the template"]
    if text.startswith("#"):
        return [f"{text.split()[0]} is not in the template"]
    if NUMBERED.match(text):
        return ["numbered lists are not in the template"]
    if text[:2] in ("* ", "+ "):
        return ["only - bullets are in the template"]
    if in_section:
        return ["only ###, #### and - bullets go inside a ## section"]
    return []


def _fact_problems(draft: TemplateDraft, parsed_cv: str) -> list[str]:
    """Names, employers, schools, titles and dates are facts: each heading part must be in the Parsed CV, as words."""
    found = []
    for block in draft.blocks:
        if not block.kind.is_heading_fact:
            continue
        for part in filter(None, block.parts):
            if not re.search(rf"(?<!\w){re.escape(normalise(part))}(?!\w)", parsed_cv):
                found.append(f"line {block.line}: {part} is not in the Parsed CV")
    return found
