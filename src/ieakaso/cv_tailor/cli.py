"""`uv run python -m ieakaso.cv_tailor new <id> | latest | check <draft.md> | render <draft.md>`: Tailored CV drafts.

The cv-tailor mode writes the draft (terms in `CONTEXT.md`, decision in `docs/adr/0016-tailored-cv-draft-is-not-a-cv-version.md`);
this command does the deterministic parts.

new: print the path of a new draft for the Application (`output/applications/<id>/<label>_<yyyymmdd>_<hash5>.md`,
named after the current CV version's label; `hash5` is the first 5 hex characters of the SHA-256 of the Drafted
timestamp) and, on the next line, the header line the draft starts with.
latest: print the ID of the Application with the most recent Job analysis (a same-day tie: the most recently changed
folder), the default when the cv-tailor mode is given no Application.
check: check the draft against its template (the header line, its file name and folder, one # line, ## sections, ###
and #### headings, bullets, no parser leftovers, page footers or tables, source markers on one line) and each part of
its #, ### and #### headings against the Parsed CV (case, dashes and line wraps aside). Prints `draft ok: <name>`, or
one line per problem.
render: check, then write the PDF next to the draft (A4, single column, at most 2 pages, footer
`Curriculum Vitae | <name> | <dd/mm/yyyy> | Page x of y`). Prints `rendered <name>.pdf: <n> page(s)`, or
`over 2 pages: <section> runs onto page 3` and writes nothing.

Exit codes: 0 done, 1 the draft has problems (check, render), 2 the Application, the tracker db, a Job analysis, the
current CV version, the draft or the Parsed CV can't be found or used (message on stderr), 3 the PDF would run over
2 pages (render). The command never sends data anywhere.
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path
from typing import TextIO

from ieakaso.cv_tailor.check import problems
from ieakaso.cv_tailor.drafts import latest_application, new_draft
from ieakaso.cv_tailor.errors import CvTailorError
from ieakaso.cv_tailor.render import MAX_PAGES, Overflow, render
from ieakaso.cv_tailor.template import read
from ieakaso.repo import find_root


def main(
    argv: list[str] | None = None,
    out: TextIO | None = None,
    err: TextIO | None = None,
    now: datetime | None = None,
) -> int:
    out, err = out or sys.stdout, err or sys.stderr
    parser = argparse.ArgumentParser(prog="python -m ieakaso.cv_tailor", description="Tailored CV drafts.")
    parser.add_argument("--root", type=Path, help="repo root (default: found from the current folder)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("new", help="name a new draft and print its header").add_argument("id", help="Application ID")
    commands.add_parser("latest", help="print the Application with the most recent Job analysis")
    for name, text in (("check", "check a draft"), ("render", "check a draft, then render its PDF")):
        commands.add_parser(name, help=text).add_argument("draft", type=Path, help="the draft's .md file")
    args = parser.parse_args(argv)

    root = (args.root or find_root(Path.cwd()) or Path.cwd()).resolve()
    now = now or datetime.now().astimezone().replace(tzinfo=None)  # the candidate's local time
    try:
        if args.command in ("check", "render"):
            found = problems(root, args.draft)
            for line in found:
                print(line, file=out)
            if found:
                return 1
            if args.command == "check":
                print(f"draft ok: {args.draft.name}", file=out)
                return 0
            return _render(args.draft, out)
        if args.command == "latest":
            print(latest_application(root), file=out)
            return 0
        draft = new_draft(root, args.id, now)
    except CvTailorError as error:
        print(error, file=err)
        return error.exit_code
    print(draft.path, file=out)
    print(draft.header, file=out)
    return 0


def _render(path: Path, out: TextIO) -> int:
    pdf = path.with_suffix(".pdf")
    result = render(read(path.read_text(encoding="utf-8")), pdf)
    if isinstance(result, Overflow):
        print(f"over {MAX_PAGES} pages: {result.section} runs onto page {MAX_PAGES + 1}", file=out)
        return 3
    print(f"rendered {pdf.name}: {result} page{'s' if result > 1 else ''}", file=out)
    return 0
