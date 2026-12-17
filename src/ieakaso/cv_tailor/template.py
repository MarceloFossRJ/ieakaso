"""The Tailored CV draft's Markdown template: read a draft into its header and blocks.

The cv-tailor mode file (`ai/skills/ieakaso/modes/cv-tailor.md`) shows the agent the same template: change both
together. It is a small Markdown subset, so the draft is read by this code, not a Markdown library:

    > **Application:** <id> | **CV version:** <version id> (<label>) | **Drafted:** <ISO timestamp with offset>
    # <candidate name>
    <paragraphs: contact line, **headline**, summary>
    ## <section>
    ### <employer, school or other entry> | <dates>
    #### <title> | <dates, when the title has its own>
    - <bullet>

Inline: **bold** and [text](url). HTML comments (`<!-- ... -->`, on one line) are source markers: kept in the
Markdown, never rendered.
"""

import re
from dataclasses import dataclass, field
from enum import StrEnum

HEADER = re.compile(
    r"^> \*\*Application:\*\* (?P<application>\S+) \| \*\*CV version:\*\* (?P<version>\S+) \((?P<label>.+)\) "
    r"\| \*\*Drafted:\*\* (?P<drafted>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:[+-]\d{2}:\d{2}|Z)?)$"
)
COMMENT = re.compile(r"<!--.*?-->")


class Kind(StrEnum):
    NAME = "#"
    SECTION = "##"
    ENTRY = "###"
    ROLE = "####"
    BULLET = "-"
    PARAGRAPH = ""

    @property
    def has_parts(self) -> bool:
        """A ### or #### heading: ` | `-separated parts, the dates last."""
        return self in (Kind.ENTRY, Kind.ROLE)

    @property
    def is_heading_fact(self) -> bool:
        """Its text is copied from the Parsed CV: a name, employer, school, title or dates."""
        return self in (Kind.NAME, Kind.ENTRY, Kind.ROLE)


MARKERS = {kind.value: kind for kind in Kind if kind is not Kind.PARAGRAPH}


@dataclass(frozen=True)
class Header:
    """The draft's first line: its Application, the CV version it was drafted from, and when. `HEADER` reads it."""

    application: str
    version: str
    label: str
    drafted: str

    @property
    def line(self) -> str:
        return (
            f"> **Application:** {self.application} | **CV version:** {self.version} ({self.label}) "
            f"| **Drafted:** {self.drafted}"
        )


@dataclass(frozen=True)
class Block:
    kind: Kind
    text: str  # without its Markdown marker and without source markers
    line: int

    @property
    def parts(self) -> list[str]:
        """A heading's ` | `-separated parts."""
        return [part.strip() for part in self.text.split("|")]


@dataclass
class TemplateDraft:
    header: Header | None
    blocks: list[Block] = field(default_factory=list)

    @property
    def name(self) -> str | None:
        return next((block.text for block in self.blocks if block.kind is Kind.NAME), None)


def read(text: str) -> TemplateDraft:
    lines = text.splitlines()
    first = next((i for i, line in enumerate(lines) if line.strip()), None)
    match = HEADER.match(lines[first].strip()) if first is not None else None
    draft = TemplateDraft(Header(**match.groupdict()) if match else None)
    start = first + 1 if match else 0
    for number, raw in enumerate(lines[start:], start=start + 1):
        line = COMMENT.sub("", raw).strip()
        if not line:
            continue
        marker, _, rest = line.partition(" ")
        kind = MARKERS.get(marker, Kind.PARAGRAPH)
        draft.blocks.append(Block(kind, line if kind is Kind.PARAGRAPH else rest.strip(), number))
    return draft
