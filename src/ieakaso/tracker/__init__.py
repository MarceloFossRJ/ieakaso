"""The applications tracker: the only reader and writer of db/ieakaso_db.json (model in docs/database.md).

Deterministic code like the CV parser. Modes call its command line; the viewer imports it.
"""

from ieakaso.tracker.cv_versions import (
    add_cv_version,
    link_applied_records,
    next_cv_version_id,
    set_cv_version_label,
    set_record_cv_version,
)
from ieakaso.tracker.errors import (
    ConflictError,
    InvalidDbError,
    InvalidRecordError,
    RecordNotFoundError,
    TrackerError,
)
from ieakaso.tracker.ops import (
    EDIT_KEYS,
    add_contact,
    add_mock_interview,
    no_answer_suggestions,
    set_company_research,
    set_cover_letter,
    set_evidence_bank,
    set_personal_motivation,
    set_screening_prep,
    set_status,
    update_record,
    upsert_from_analysis,
)
from ieakaso.tracker.schema import (
    CLOSED_STATUSES,
    CONTACT_TYPES,
    PERIODS,
    STATUS_LIFECYCLE,
    STATUSES,
    VERDICTS,
    describe_cv_version,
    fits_application,
    problems,
    validate,
)
from ieakaso.tracker.store import DB_PATH, Db, current_cv_version, load, save

__all__ = [
    "CLOSED_STATUSES",
    "CONTACT_TYPES",
    "DB_PATH",
    "EDIT_KEYS",
    "PERIODS",
    "STATUSES",
    "STATUS_LIFECYCLE",
    "VERDICTS",
    "ConflictError",
    "Db",
    "InvalidDbError",
    "InvalidRecordError",
    "RecordNotFoundError",
    "TrackerError",
    "add_contact",
    "add_cv_version",
    "add_mock_interview",
    "current_cv_version",
    "describe_cv_version",
    "fits_application",
    "link_applied_records",
    "load",
    "next_cv_version_id",
    "no_answer_suggestions",
    "problems",
    "save",
    "set_company_research",
    "set_cover_letter",
    "set_cv_version_label",
    "set_evidence_bank",
    "set_personal_motivation",
    "set_record_cv_version",
    "set_screening_prep",
    "set_status",
    "update_record",
    "upsert_from_analysis",
    "validate",
]
