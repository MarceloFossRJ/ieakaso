"""`uv run python -m ieakaso.cv_tailor new <id> | latest | check <draft.md> | render <draft.md>`: Tailored CV drafts.

The cv-tailor mode writes the draft (terms in `CONTEXT.md`, decision in
`docs/adr/0016-tailored-cv-draft-is-not-a-cv-version.md`); this command does the deterministic parts.

new: print the path of a new draft for the Application
(`output/applications/<id>/<label>_<yyyymmdd>_<hh><hash5>.md`: the current CV version's label, cut down to what is
safe in a file name; the Drafted day and local hour; and the first 5 hex characters of the SHA-256 of the Drafted
timestamp, local time with its offset) and, on the next line, the header line the draft starts with. check also
accepts `<label>_<yyyymmdd>_<hash5>.md`, the name of drafts made before the hour was in it.
latest: print the ID of the Application with the most recent Job analysis (a same-day tie: the most recently changed
folder), the default when the cv-tailor mode is given no Application.
check: check the draft against its template (the header line, its file name and folder, a CV version the tracker
has, one # line, - bullets and ###, #### headings only inside ## sections, ### and dated #### headings ending in their
dates, no parser leftovers, page footers, tables or numbered lists, source markers on one line) and each part of its
#, ### and #### headings, as whole words (case, dashes and line wraps aside), against the Parsed CV of the draft's
own CV version: `cv.md` for the current one, its frozen copy in `cv-versions/` for an older one. Prints
`draft ok: <name>`, or one line per problem.
render: check, then write the PDF next to the draft (A4, single column, at most 2 pages, footer
`Curriculum Vitae | <name> | <dd/mm/yyyy> | Page x of y`). Prints `rendered <name>.pdf: <n> page(s)`, or
`over 2 pages: <section> runs onto page 3 (<n> lines)`, the text lines past page 2, and writes nothing; a PDF
an earlier render left for this draft is removed first, with `removed <name>.pdf: it no longer matches the draft`.

Exit codes: 0 done, 1 the draft has problems (check, render), 2 the Application, the tracker db, a Job analysis, the
current CV version, the draft or the Parsed CV can't be found or used (message on stderr), 3 the PDF would run over
2 pages (render). The command never sends data anywhere.
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path
from typing import TextIO

from ieakaso.cv_tailor.check import checked
from ieakaso.cv_tailor.drafts import latest_application, new_draft
from ieakaso.cv_tailor.errors import OK, OVERFLOW, PROBLEMS, CvTailorError
from ieakaso.cv_tailor.render import Overflow, render
from ieakaso.repo import find_root


def main(
    argv: list[str] | None = None,
    out: TextIO | None = None,
    err: TextIO | None = None,
    now: datetime | None = None,
    cwd: Path | None = None,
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

    cwd = cwd or Path.cwd()
    root = (cwd / args.root if args.root else find_root(cwd) or cwd).resolve()
    now = now or datetime.now().astimezone()  # the candidate's local time, with its offset
    try:
        if args.command == "latest":
            print(latest_application(root), file=out)
            return OK
        if args.command == "new":
            draft = new_draft(root, args.id, now)
            print(draft.path, file=out)
            print(draft.header, file=out)
            return OK
        return _check_or_render(root, cwd / args.draft, args.command == "render", out)
    except CvTailorError as error:
        print(error, file=err)
        return error.exit_code


def _check_or_render(root: Path, path: Path, also_render: bool, out: TextIO) -> int:
    draft, problems = checked(root, path)
    for line in problems:
        print(line, file=out)
    if problems:
        return PROBLEMS
    if not also_render:
        print(f"draft ok: {path.name}", file=out)
        return OK
    pdf = path.with_suffix(".pdf")
    result = render(draft, pdf)
    if isinstance(result, Overflow):
        if pdf.exists():  # an earlier render of this draft no longer matches it
            pdf.unlink()
            print(f"removed {pdf.name}: it no longer matches the draft", file=out)
        print(result.message, file=out)
        return OVERFLOW
    print(f"rendered {pdf.name}: {result} page{'s' if result > 1 else ''}", file=out)
    return OK
