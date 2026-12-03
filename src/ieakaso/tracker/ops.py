"""What the tracker does to a loaded db. Each operation validates first and changes nothing when it refuses."""

import copy
from datetime import date

from ieakaso.tracker.errors import InvalidRecordError, RecordNotFoundError
from ieakaso.tracker.schema import CONTACT_TYPES, STATUSES, is_date, validate
from ieakaso.tracker.store import Db, current_cv_version

EDIT_KEYS = (
    "company",
    "position",
    "status",
    "stage",
    "stages",
    "applied_on",
    "home_office",
    "location",
    "salary_expectation",
    "source",
    "contacts",
    "notes",
)
EDIT_SOURCE_KEYS = ("board", "board_url", "form_url")
PAYLOAD_KEYS = ("id", "company", "position", "analysis", "home_office", "location", "source", "contacts")
NO_ANSWER_AFTER_DAYS = 30


def get_record(db: Db, record_id: str) -> dict:
    record = db.find(record_id)
    if record is None:
        raise RecordNotFoundError(f"no tracked Application has the ID {record_id!r}")
    return record


def replace_record(record: dict, new: dict) -> dict:
    validate(new)
    record.clear()
    record.update(new)
    return record


def is_empty(value) -> bool:
    return value is None or value == ""


def upsert_from_analysis(db: Db, payload: dict, today: date) -> tuple[dict, bool]:
    """Create the record of a Job analysis, or update an existing one. Returns the record and whether it is new.

    The re-run rule (docs/database.md): an existing record gets the new `analysis` and its still-empty fields filled;
    nothing already there is overwritten, and status, stage, stages, contacts, notes, salary_expectation,
    personal_motivation, evidence_bank, preps and mock_interviews stay.
    """
    if not isinstance(payload, dict):
        raise InvalidRecordError("the Job analysis payload must be a JSON object")
    unknown = sorted(set(payload) - set(PAYLOAD_KEYS))
    if unknown:
        raise InvalidRecordError(f"the Job analysis payload can't set {', '.join(unknown)}")
    missing = [key for key in ("id", "company", "position", "analysis", "source") if key not in payload]
    if missing:
        raise InvalidRecordError(f"the Job analysis payload needs {', '.join(missing)}")
    analysis = {"on": today.isoformat(), **payload["analysis"]} if isinstance(payload["analysis"], dict) else {}
    source = payload["source"] if isinstance(payload["source"], dict) else {}
    incoming = {
        "company": payload["company"],
        "position": payload["position"],
        "analysis": analysis,
        "home_office": payload.get("home_office"),
        "location": {"city": None, "country": None, **(payload.get("location") or {})},
        "source": {"board": None, "board_url": None, "form_url": None, **source},
    }
    existing = db.find(payload["id"]) if isinstance(payload["id"], str) else None
    if existing is None:
        record = {
            "id": payload["id"],
            "company": incoming["company"],
            "position": incoming["position"],
            "status": "lead",
            "status_history": [{"status": "lead", "on": today.isoformat()}],
            "stage": 0,
            "stages": [],
            "created_at": today.isoformat(),
            "analysis": analysis,
            "applied_on": None,
            "home_office": incoming["home_office"],
            "location": incoming["location"],
            "salary_expectation": None,
            "cover_letter": None,
            "company_research": None,
            "evidence_bank": None,
            "preps": [],
            "mock_interviews": [],
            "source": {**incoming["source"], "form_url": None},
            "contacts": copy.deepcopy(payload.get("contacts") or []),
            "notes": "",
            "cv_version": None,
            "personal_motivation": None,
        }
        validate(record)
        db.records.append(record)
        return record, True

    new = copy.deepcopy(existing)
    new["analysis"] = analysis
    for key in ("company", "position", "home_office"):
        if is_empty(new[key]):
            new[key] = incoming[key]
    for key in ("city", "country"):
        if is_empty(new["location"].get(key)):
            new["location"][key] = incoming["location"][key]
    for key in ("board", "board_url", "job_ad"):
        if is_empty(new["source"].get(key)) and key in incoming["source"]:
            new["source"][key] = incoming["source"][key]
    return replace_record(existing, new), False


def _change_status(record: dict, status: str, today: date, current_version: dict | None) -> None:
    if status not in STATUSES:
        raise InvalidRecordError(f"status must be one of {', '.join(STATUSES)}")
    if status == record["status"]:
        return
    record["status"] = status
    record["status_history"].append({"status": status, "on": today.isoformat()})
    if status == "applied" and is_empty(record["applied_on"]):
        record["applied_on"] = today.isoformat()
    if status == "applied" and is_empty(record["cv_version"]) and current_version:
        record["cv_version"] = current_version["id"]


def set_status(db: Db, record_id: str, status: str, today: date) -> dict:
    """Set the Application status (any to any), appending to `status_history`.

    `applied` fills an empty `applied_on` with today and an empty `cv_version` with the current CV version.
    """
    record = get_record(db, record_id)
    new = copy.deepcopy(record)
    _change_status(new, status, today, current_cv_version(db))
    return replace_record(record, new)


def _set_path(db: Db, record_id: str, key: str, path: str) -> dict:
    record = get_record(db, record_id)
    new = copy.deepcopy(record)
    new[key] = path
    return replace_record(record, new)


def set_cover_letter(db: Db, record_id: str, path: str) -> dict:
    return _set_path(db, record_id, "cover_letter", path)


def set_company_research(db: Db, record_id: str, path: str) -> dict:
    return _set_path(db, record_id, "company_research", path)


def set_evidence_bank(db: Db, record_id: str, path: str) -> dict:
    return _set_path(db, record_id, "evidence_bank", path)


def prep_of(record: dict, stage: str) -> dict | None:
    """The record's Interview prep entry, `{stage, path}`, for one stage, or None when it has none."""
    return next((prep for prep in record["preps"] if prep["stage"] == stage), None)


def set_prep(db: Db, record_id: str, stage: str, path: str) -> dict:
    """Set the path of an Application's Interview prep for one stage: replaced in place when the stage has one."""
    record = get_record(db, record_id)
    new = copy.deepcopy(record)
    prep = prep_of(new, stage)
    if prep is None:
        new["preps"].append({"stage": stage, "path": path})
    else:
        prep["path"] = path
    return replace_record(record, new)


def add_mock_interview(db: Db, record_id: str, path: str) -> tuple[dict, bool]:
    """Append a Mock interview's path to an Application, unless it is already there.

    Returns the record and whether the path was added.
    """
    record = get_record(db, record_id)
    if path in record["mock_interviews"]:
        return record, False
    new = copy.deepcopy(record)
    new["mock_interviews"].append(path)
    return replace_record(record, new), True


def _same_linkedin(a: str | None, b: str | None) -> bool:
    return bool(a and b) and a.strip().rstrip("/").lower() == b.strip().rstrip("/").lower()


def add_contact(
    db: Db, record_id: str, contact_type: str, name: str, linkedin_url: str | None, email: str | None
) -> tuple[dict, bool]:
    """Append a contact to an Application, unless one with the same name or LinkedIn URL is already there.

    Returns the record and whether the contact was added.
    """
    record = get_record(db, record_id)
    if contact_type not in CONTACT_TYPES:
        raise InvalidRecordError(f"contact_type must be one of {', '.join(CONTACT_TYPES)}")
    name = (name or "").strip()
    if not name:
        raise InvalidRecordError("a contact needs a name")
    for contact in record["contacts"]:
        if contact["name"].strip().casefold() == name.casefold() or _same_linkedin(
            contact["linkedin_url"], linkedin_url
        ):
            return record, False
    new = copy.deepcopy(record)
    new["contacts"].append(
        {
            "contact_type": contact_type,
            "name": name,
            "linkedin_url": (linkedin_url or "").strip() or None,
            "email": (email or "").strip() or None,
        }
    )
    return replace_record(record, new), True


def set_personal_motivation(db: Db, record_id: str, text: str | None) -> dict:
    """Set the candidate's Personal motivation for one Application, trimmed; `None` removes it. Empty text is refused."""
    record = get_record(db, record_id)
    if text is not None and not text.strip():
        raise InvalidRecordError("the personal motivation is empty; nothing was saved")
    new = copy.deepcopy(record)
    new["personal_motivation"] = None if text is None else text.strip()
    return replace_record(record, new)


def update_record(db: Db, record_id: str, changes: dict, today: date) -> dict:
    """Apply the candidate's edits to the editable fields (docs/database.md). Refuses anything else."""
    record = get_record(db, record_id)
    unknown = sorted(set(changes) - set(EDIT_KEYS))
    if unknown:
        raise InvalidRecordError(f"can't edit {', '.join(unknown)}")
    new = copy.deepcopy(record)
    for key, value in changes.items():
        if key == "status":
            continue
        if key == "source":
            if not isinstance(value, dict) or set(value) - set(EDIT_SOURCE_KEYS):
                raise InvalidRecordError(f"can't edit source fields other than {', '.join(EDIT_SOURCE_KEYS)}")
            new["source"].update(value)
        else:
            new[key] = copy.deepcopy(value)
    if "status" in changes:
        _change_status(new, changes["status"], today, current_cv_version(db))
    return replace_record(record, new)


def no_answer_suggestions(db: Db, today: date) -> list[dict]:
    """Applied records whose application is more than 30 days old: the viewer suggests No answer for them."""
    found = []
    for record in db.records:
        applied_on = record.get("applied_on")
        if record["status"] != "applied" or not is_date(applied_on):
            continue
        if (today - date.fromisoformat(applied_on)).days > NO_ANSWER_AFTER_DAYS:
            found.append(record)
    return found
