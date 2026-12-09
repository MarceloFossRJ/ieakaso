"""A Tailored CV draft's CV versions and names: naming a new draft, the latest Application, a version's Parsed CV."""

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path, PurePosixPath

from ieakaso.cv_tailor.errors import CvTailorError
from ieakaso.cv_tailor.template import Header
from ieakaso.layout import APPLICATIONS, FROZEN, PARSED_CV
from ieakaso.tracker import DB_PATH, Db, current_cv_version, load


@dataclass(frozen=True)
class NewDraft:
    path: PurePosixPath
    header: str


def stamp_hash(drafted: str) -> str:
    """The 5 hex characters that tell two drafts of the same day apart: SHA-256 of the Drafted timestamp."""
    return hashlib.sha256(drafted.encode()).hexdigest()[:5]


def file_stem(label: str, drafted: str) -> str:
    """`<label>_<yyyymmdd>_<hh><hash5>`: the label cut down to what is safe in a file name, the Drafted day, then its
    local hour and the hash with nothing between them."""
    return f"{_day_stem(label, drafted)}_{datetime.fromisoformat(drafted):%H}{stamp_hash(drafted)}"


def accepted_file_stems(label: str, drafted: str) -> tuple[str, ...]:
    """The names a draft may have: today's, then `<label>_<yyyymmdd>_<hash5>`, for drafts named before the hour."""
    return file_stem(label, drafted), f"{_day_stem(label, drafted)}_{stamp_hash(drafted)}"


def _day_stem(label: str, drafted: str) -> str:
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", label).strip("-.") or "cv"
    return f"{safe}_{datetime.fromisoformat(drafted):%Y%m%d}"


def current_version(root: Path) -> dict:
    version = current_cv_version(_db(root))
    if version is None:
        raise CvTailorError("no current CV version: run /ieakaso cv-parser first")
    return version


def parsed_cv_of(root: Path, version_id: str) -> PurePosixPath | None:
    """The Parsed CV a draft from this CV version is checked against, or None when the tracker has no such version.

    The current version's is `cv.md`; an older one's is its frozen copy, so a draft keeps its own base after a new CV.
    """
    db = _db(root)
    version = db.find_cv_version(version_id)
    if version is None:
        return None
    current = current_cv_version(db)
    path = PARSED_CV if current and current["id"] == version_id else FROZEN / f"{version_id}.md"
    if not (root / path).is_file():
        raise CvTailorError(f"no Parsed CV for CV version {version_id}: {path}")
    return path


def new_draft(root: Path, application_id: str, now: datetime) -> NewDraft:
    folder = APPLICATIONS / application_id
    if not (root / folder).is_dir():
        raise CvTailorError(f"no Application folder {folder}/")
    if not (root / folder / f"{application_id}_job-analysis.md").is_file():
        raise CvTailorError(f"no Job analysis for {application_id}: run /ieakaso job-analyzer first")
    version = current_version(root)
    drafted = now.isoformat(timespec="seconds")
    header = Header(application_id, version["id"], version["label"], drafted)
    return NewDraft(folder / f"{file_stem(version['label'], drafted)}.md", header.line)


def latest_application(root: Path) -> str:
    """The Application whose Job analysis is the most recent; a same-day tie goes to the most recently changed folder."""
    analysed = [record for record in _db(root).records if record.get("analysis")]
    if not analysed:
        raise CvTailorError("no Application has a Job analysis yet: run /ieakaso job-analyzer first")

    def modified(record: dict) -> float:
        folder = root / APPLICATIONS / record["id"]
        return folder.stat().st_mtime if folder.is_dir() else 0.0

    return max(analysed, key=lambda record: (record["analysis"]["on"], modified(record)))["id"]


def _db(root: Path) -> Db:
    db = load(root / DB_PATH, root)
    if db.error:
        raise CvTailorError(db.error)
    return db
