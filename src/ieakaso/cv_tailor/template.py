"""The Tailored CV draft's Markdown template: read a draft into blocks.

The cv-tailor mode file (`ai/skills/ieakaso/modes/cv-tailor.md`) shows the agent the same template: change both together.

The template is a small Markdown subset, so the draft is read by this code, not a Markdown library:

    > **Application:** <id> | **CV version:** <version id> (<label>) | **Drafted:** <yyyy-mm-ddThh:mm:ss>
    # <candidate name>
    <paragraphs: contact line, **headline**, summary>
    ## <section>
    ### <employer, school or other entry> | <dates>
    #### <title> | <dates>
    - <bullet>

Inline: **bold** and [text](url). HTML comments (`<!-- ... -->`, on one line) are source markers: kept in the
Markdown, never rendered.
"""

import re
from dataclasses import dataclass, field

HEADER = re.compile(
    r"^> \*\*Application:\*\* (?P<application>\S+) \| \*\*CV version:\*\* (?P<version>\S+) \((?P<label>[^)]+)\) "
    r"\| \*\*Drafted:\*\* (?P<drafted>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})$"
)
COMMENT = re.compile(r"<!--.*?-->")
HEADINGS = {"#": "name", "##": "section", "###": "entry", "####": "role"}


@dataclass(frozen=True)
class Block:
    kind: str  # name, section, entry, role, bullet or paragraph
    text: str  # without its Markdown marker and without source markers
    line: int


@dataclass
class Draft:
    header: dict[str, str] | None
    blocks: list[Block] = field(default_factory=list)


def read(text: str) -> Draft:
    lines = text.splitlines()
    first = next((i for i, line in enumerate(lines) if line.strip()), None)
    match = HEADER.match(lines[first].strip()) if first is not None else None
    draft = Draft(match.groupdict() if match else None)
    start = first + 1 if match else 0
    for number, raw in enumerate(lines[start:], start=start + 1):
        line = COMMENT.sub("", raw).strip()
        if not line:
            continue
        marker, _, rest = line.partition(" ")
        if marker in HEADINGS:
            draft.blocks.append(Block(HEADINGS[marker], rest.strip(), number))
        elif marker == "-":
            draft.blocks.append(Block("bullet", rest.strip(), number))
        else:
            draft.blocks.append(Block("paragraph", line, number))
    return draft
