"""The tracker's side of a Tailored CV draft: the current CV version, naming a new draft, the latest Application."""

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path, PurePosixPath

from ieakaso.cv_tailor.errors import CvTailorError
from ieakaso.layout import APPLICATIONS
from ieakaso.tracker import DB_PATH, Db, current_cv_version, load


@dataclass(frozen=True)
class NewDraft:
    path: PurePosixPath
    header: str


def stamp_hash(drafted: str) -> str:
    """The 5 hex characters that tell two drafts of the same day apart: SHA-256 of the Drafted timestamp."""
    return hashlib.sha256(drafted.encode()).hexdigest()[:5]


def file_stem(label: str, drafted: str) -> str:
    """`<label>_<yyyymmdd>_<hash5>`, the label cut down to what is safe in a file name."""
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", label).strip("-.") or "cv"
    return f"{safe}_{drafted[:10].replace('-', '')}_{stamp_hash(drafted)}"


def current_version(root: Path) -> dict:
    version = current_cv_version(_db(root))
    if version is None:
        raise CvTailorError("no current cv version: run /ieakaso cv-parser first")
    return version


def new_draft(root: Path, application_id: str, now: datetime) -> NewDraft:
    folder = APPLICATIONS / application_id
    if not (root / folder).is_dir():
        raise CvTailorError(f"no application folder {folder}/")
    if not (root / folder / f"{application_id}_job-analysis.md").is_file():
        raise CvTailorError(f"no job analysis for {application_id}: run /ieakaso job-analyzer first")
    version = current_version(root)
    drafted = now.isoformat(timespec="seconds")
    header = (
        f"> **Application:** {application_id} | **CV version:** {version['id']} ({version['label']}) "
        f"| **Drafted:** {drafted}"
    )
    return NewDraft(folder / f"{file_stem(version['label'], drafted)}.md", header)


def latest_application(root: Path) -> str:
    """The Application whose Job analysis is the most recent; a same-day tie goes to the most recently changed folder."""
    analysed = [record for record in _db(root).records if record.get("analysis")]
    if not analysed:
        raise CvTailorError("no application has a job analysis yet: run /ieakaso job-analyzer first")

    def modified(record: dict) -> float:
        folder = root / APPLICATIONS / record["id"]
        return folder.stat().st_mtime if folder.is_dir() else 0.0

    return max(analysed, key=lambda record: (record["analysis"]["on"], modified(record)))["id"]


def _db(root: Path) -> Db:
    db = load(root / DB_PATH, root)
    if db.error:
        raise CvTailorError(db.error)
    return db
