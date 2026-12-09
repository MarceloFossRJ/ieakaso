"""Naming a new Tailored CV draft: its path and its header line."""

import hashlib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path, PurePosixPath

from ieakaso.cv_tailor.errors import CvTailorError
from ieakaso.layout import APPLICATIONS
from ieakaso.tracker.store import current_cv_version, load

DB = Path("db/ieakaso_db.json")


@dataclass(frozen=True)
class Draft:
    path: PurePosixPath
    header: str


def stamp_hash(drafted: str) -> str:
    """The 5 hex characters that tell two drafts of the same day apart: SHA-256 of the Drafted timestamp."""
    return hashlib.sha256(drafted.encode()).hexdigest()[:5]


def file_stem(label: str, drafted: str) -> str:
    return f"{label}_{drafted[:10].replace('-', '')}_{stamp_hash(drafted)}"


def header_line(application_id: str, version: dict, drafted: str) -> str:
    return (
        f"> **Application:** {application_id} | **CV version:** {version['id']} ({version['label']}) "
        f"| **Drafted:** {drafted}"
    )


def new_draft(root: Path, application_id: str, now: datetime) -> Draft:
    db = load(root / DB, root)
    if db.error:
        raise CvTailorError(db.error)
    if not (root / APPLICATIONS / application_id).is_dir():
        raise CvTailorError(f"No Application folder {APPLICATIONS}/{application_id}/")
    version = current_cv_version(db)
    if version is None:
        raise CvTailorError("No current CV version: run /ieakaso cv-parser first")
    drafted = now.isoformat(timespec="seconds")
    path = APPLICATIONS / application_id / f"{file_stem(version['label'], drafted)}.md"
    return Draft(path, header_line(application_id, version, drafted))


def latest_application(root: Path) -> str:
    """The Application whose Job analysis is the most recent; a same-day tie goes to the most recently changed folder."""
    db = load(root / DB, root)
    if db.error:
        raise CvTailorError(db.error)
    analysed = [r for r in db.records if r.get("analysis")]
    if not analysed:
        raise CvTailorError("No Application has a Job analysis yet: run /ieakaso job-analyzer first")

    def modified(record: dict) -> float:
        folder = root / APPLICATIONS / record["id"]
        return folder.stat().st_mtime if folder.is_dir() else 0.0

    return max(analysed, key=lambda r: (r["analysis"]["on"], modified(r)))["id"]
