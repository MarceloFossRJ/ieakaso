# Database model

`db/ieakaso_db.json` holds one record per Application and the list of CV versions (terms in `CONTEXT.md`). It is User data: gitignored, never committed. A valid example lives in `db/ieakaso_db_example.json`.

Only the tracker module (`src/ieakaso/tracker/`) reads and writes the file. Modes call its CLI; the viewer imports it. Agents never edit the JSON by hand. The tracker creates the file on its first write.

## Rules

- **One record per Application.** The candidate applies at most once per Application. Two Job ads joined through `**Also at:**` are still one record.
- **Records are created only by modes.** job-analyzer creates a record as `lead`. The viewer edits records; it never creates or deletes them.
- **CV versions are created only by the CV parser.** It captures each new Source CV (`docs/adr/0005-cv-versions.md`). They are never changed or deleted, except for the label, which the candidate edits in the viewer. A record holds the ID of the CV version its application was sent with.
- **No text, only paths.** The ad, the Job analysis, the Cover letter, the Company research and the Interview preps stay in `output/applications/<id>/`; the db holds their paths, relative to the repo root.
- **Nothing derived is stored.** Counts by status or stage are computed when needed, and so is the current CV version.
- **Keys are snake_case.** Dates are `yyyy-mm-dd`. A value not known yet is `null`.

## Structure

```jsonc
{
  "meta": { "schema_version": 8 },
  "cv_versions": [
    {
      "id": "cv_2026-10-01",
      "label": "cv_en_333",
      "path": "input/candidate/documents/cv/cv_2026-10-01/cv_en_333.pdf",
      "captured_at": "2026-10-01",
      "tailored_for": null
    },
    {
      "id": "cv_2026-10-12",
      "label": "cv_for_acme",
      "path": "input/candidate/documents/cv/cv_2026-10-12/cv_for_acme.pdf",
      "captured_at": "2026-10-12",
      "tailored_for": "acme_senior-backend-engineer_2026-10-10"
    }
  ],
  "records": [
    {
      "id": "acme_senior-backend-engineer_2026-10-10",
      "company": "Acme",
      "position": "Senior Backend Engineer",
      "status": "applied",
      "status_history": [
        { "status": "lead", "on": "2026-10-10" },
        { "status": "applied", "on": "2026-10-12" }
      ],
      "stage": 1,
      "stages": [
        { "name": "recruiter screening", "description": "30 min call" },
        { "name": "technical interview", "description": "" }
      ],
      "created_at": "2026-10-10",
      "analysis": {
        "on": "2026-10-10",
        "doc": "output/applications/acme_senior-backend-engineer_2026-10-10/acme_senior-backend-engineer_2026-10-10_job-analysis.md",
        "score": 84,
        "verdict": "Apply"
      },
      "applied_on": "2026-10-12",
      "home_office": "twice a week in the office",
      "location": { "city": "Berlin", "country": "DE" },
      "salary_expectation": { "period": "yearly", "min": 95000, "max": 105000, "currency": "EUR" },
      "cover_letter": "output/applications/acme_senior-backend-engineer_2026-10-10/acme_senior-backend-engineer_2026-10-10_cover-letter.md",
      "company_research": "output/applications/acme_senior-backend-engineer_2026-10-10/acme_senior-backend-engineer_2026-10-10_company-research.md",
      "evidence_bank": "output/applications/acme_senior-backend-engineer_2026-10-10/acme_senior-backend-engineer_2026-10-10_evidence-bank.md",
      "preps": [{ "stage": "recruiter-screening", "path": "output/applications/acme_senior-backend-engineer_2026-10-10/acme_senior-backend-engineer_2026-10-10_screening-prep.md" }],
      "mock_interviews": [
        "output/applications/acme_senior-backend-engineer_2026-10-10/acme_senior-backend-engineer_2026-10-10_mock-interview-01.md"
      ],
      "source": {
        "board": "LinkedIn",
        "board_url": "https://www.linkedin.com/jobs/view/123",
        "form_url": "https://jobs.acme.example/apply/123",
        "job_ad": "output/applications/acme_senior-backend-engineer_2026-10-10/acme_senior-backend-engineer_2026-10-10_job-ad.md"
      },
      "contacts": [
        { "contact_type": "recruiter", "name": "Jane Doe", "linkedin_url": "https://www.linkedin.com/in/janedoe", "email": null }
      ],
      "notes": "",
      "cv_version": "cv_2026-10-12",
      "personal_motivation": "I have run payment systems for years and want to build them for a company whose product is the payment itself."
    }
  ]
}
```

## Fields

"Written by" says who sets the field: **analyzer** (the job-analyzer mode, including its Company research step), **cover-letter** (the cover-letter mode), **interview-prep** (the interview-prep mode), **candidate** (in the viewer) or **tracker** (automatically). Fields marked "no" in the Editable column are shown in the viewer but can't be changed there.

### `meta`

| Field | Type | Written by | Meaning |
|---|---|---|---|
| `schema_version` | integer | tracker | Version of this model. Currently `8`; see [Schema versions](#schema-versions). |

### `cv_versions[]`

One entry per CV version, oldest first. Written by the CV parser through the tracker; the viewer edits only `label`.

| Field | Type | Meaning |
|---|---|---|
| `id` | string | `cv_<yyyy-mm-dd>` (the day it was captured), with `_2`, `_3` for further versions captured the same day. Never changes. Also the name of the version's folder in `input/candidate/documents/cv/`. |
| `label` | string | What the candidate calls it. Defaults to the Source CV's file name without its extension (e.g. `cv_en_333`); the candidate edits it in the viewer. |
| `path` | path | The Source CV, as the candidate supplied it, in the version's folder. Its fingerprint (SHA-256 of the file) is the version's identity. |
| `captured_at` | date | The day the parser captured it. |
| `tailored_for` | Application ID or `null` | `null` for a main CV; the Application ID for a Tailored CV, which belongs to that Application only and is never the current version. |

The **current version** is the most recently captured one that is not a Tailored CV (the last such entry). It is derived whenever it is needed and never stored.

### Record

| Field | Type | Written by | Editable | Meaning |
|---|---|---|---|---|
| `id` | string | analyzer | no | The Application ID, `<company>_<position>_<yyyy-mm-dd>` in lowercase kebab-case, with an optional extra word after a collision. Never changes. |
| `company` | string | analyzer | yes | The company, as named in the Job ad. |
| `position` | string | analyzer | yes | The Position, as named in the Job ad. |
| `status` | enum | analyzer, interview-prep, candidate | yes | The Application status; see [Statuses](#statuses). New records start as `lead`. Any status can be changed to any other. interview-prep sets `interviewing` only when the candidate says yes (`set-status`). |
| `status_history` | list | tracker | no | Every status the record has had, oldest first: `{status, on}`. A change of `status` appends an entry. |
| `stage` | integer | candidate | yes | The current Interview stage: `0` before the interview process starts, otherwise a 1-based position in `stages`. Never more than the number of `stages`. |
| `stages` | list | candidate | yes | The company's interview process, in order: `{name, description}`. Empty until the candidate learns it. |
| `created_at` | date | tracker | no | The day the record was created, by the first Job analysis; the same date as in the `id`. Never changes, unlike `analysis.on`. |
| `analysis` | object | analyzer | no | The latest Job analysis; see below. |
| `applied_on` | date or `null` | candidate | yes | When the candidate sent the application. Filled with today when `status` becomes `applied` and it is empty. |
| `home_office` | string or `null` | analyzer, candidate | yes | Free text on how often the Position needs the office (e.g. "twice a week", "fully remote"). |
| `location` | object | analyzer, candidate | yes | `{city, country}`; `country` is an ISO 3166-1 alpha-2 code (`DE`). Either may be `null`. |
| `salary_expectation` | object or `null` | candidate | yes | The Salary expectation the candidate gave in the application form; see below. Never the salary the ad offers (that is in the Job analysis). |
| `cover_letter` | path or `null` | cover-letter | no | The kept Cover letter draft. |
| `company_research` | path or `null` | analyzer | no | The Company research, `<id>_company-research.md`. Set when job-analyzer writes or reuses the report; left as it is when the research is skipped or fails. |
| `evidence_bank` | path or `null` | analyzer, cover-letter | no | The Evidence bank, `<id>_evidence-bank.md`; see Evidence bank in `CONTEXT.md`. Set by `set-evidence-bank` when job-analyzer's bank step writes it, from job-analyzer or from cover-letter (a changed source file, or an Application analysed before version 5); `null` until then. `upsert` never touches it. |
| `preps` | list | interview-prep | no | The Application's Interview preps, at most one per Interview stage: `{stage, path}`, the stage in lowercase words joined by hyphens (`recruiter-screening`) and the path of the file its stage file names (e.g. `<id>_screening-prep.md`); see Interview prep in `CONTEXT.md`. Set by `set-prep` when interview-prep writes one; a rerun for the same stage overwrites the file and keeps its entry. `[]` until then. `upsert` never touches it. |
| `mock_interviews` | list of paths | mock-interview | no | The Application's Mock interviews, `<id>_mock-interview-<nn>.md`, oldest first; see Mock interview in `CONTEXT.md`. `add-mock-interview` appends one when the mock-interview mode writes it, and skips a path already listed. `[]` until then. `upsert` never touches it. |
| `source` | object | analyzer, candidate | partly | Where the ad was found and where to apply; see below. |
| `contacts` | list | analyzer, interview-prep, candidate | yes | People at the company or agency; see below. The analyzer adds one only when the ad names a person; interview-prep adds the Interviewer with `add-contact`, which skips a contact already there. |
| `notes` | string | candidate | yes | Free text, e.g. why the candidate desisted. |
| `cv_version` | CV version ID or `null` | tracker, CV parser, candidate | yes (picker) | The CV version the application was sent with. Filled with the current version when `status` becomes `applied` and it is empty (the same rule as `applied_on`); set to a Tailored CV when the parser captures one for this Application. The candidate can change it in the viewer and explains why in `notes`. `null` for a Lead. A Tailored CV can only be set on its own Application. |
| `personal_motivation` | string or `null` | cover-letter | no (shown read-only) | The candidate's own reason for wanting this Application's Job ad, in their own words, trimmed; see Personal motivation in `CONTEXT.md`. At most one per Application. Written by `set-personal-motivation` when the candidate gives or replaces one in the cover-letter mode, and set back to `null` by `set-personal-motivation --clear` when the candidate chooses Remove there; `null` when there is none. The viewer shows it and never edits it; job-analyzer never touches it. |

### `analysis`

Only job-analyzer writes it, on every run.

| Field | Type | Meaning |
|---|---|---|
| `on` | date | The date of the latest Job analysis. |
| `doc` | path | The Job analysis file, `<id>_job-analysis.md`. |
| `score` | integer | The final score, 0-100. |
| `verdict` | enum | `Top applicant`, `Apply`, `Stretch` or `Don't apply`. |

### `salary_expectation`

| Field | Type | Meaning |
|---|---|---|
| `period` | enum | `yearly`, `monthly`, `daily` or `hourly`. |
| `min` | number | The lower end; equal to `max` when the candidate gave one amount. |
| `max` | number | The upper end. |
| `currency` | string | ISO 4217 code (`EUR`). |

### `source`

| Field | Type | Written by | Editable | Meaning |
|---|---|---|---|---|
| `board` | string or `null` | analyzer, candidate | yes | The site where the candidate found the ad (e.g. LinkedIn, the company site). |
| `board_url` | URL or `null` | analyzer, candidate | yes | The ad's URL on that site; `null` for a pasted ad. Other copies of the same ad stay in the Job ad file's `**Also at:**` field. |
| `form_url` | URL or `null` | candidate | yes | Where the candidate applies. The same as `board_url` when they apply on the board itself. |
| `job_ad` | path | analyzer | no | The Job ad file, `<id>_job-ad.md`. |

### `contacts[]`

| Field | Type | Meaning |
|---|---|---|
| `contact_type` | enum | `recruiter`, `hiring_manager`, `referral` or `other`. |
| `name` | string | The person's name. |
| `linkedin_url` | URL or `null` | Their LinkedIn profile. |
| `email` | string or `null` | Their email address. |

## Statuses

| Value | Meaning |
|---|---|
| `lead` | The candidate had the Job ad analysed and has not applied yet. |
| `desisted` | The candidate stopped pursuing the Application, at any point, including a failed attempt to apply. |
| `applied` | The candidate sent the application. |
| `no_answer` | No feedback 30 days after applying. The viewer suggests it on launch; only the candidate sets it. |
| `interviewing` | The company started its interview process with the candidate. |
| `offer` | The company made the candidate an offer. |
| `not_selected` | The company decided not to go on with the application. |

The usual path is `lead` → `applied` or `desisted`, then `applied` → `no_answer`, `interviewing` or `not_selected`, then `interviewing` → `offer`, `not_selected` or `desisted`. These paths are guidance only: the viewer allows any change, so mistakes can be corrected.

Where statuses are listed in order (the viewer sorts its Status column this way), the order is `STATUS_LIFECYCLE` in `src/ieakaso/tracker/schema.py`: `lead`, `applied`, `no_answer`, `interviewing`, `offer`, `not_selected`, `desisted`. It is a display order, not a rule on which change can follow which.

## Schema versions

| Version | Change |
|---|---|
| 1 | First version. |
| 2 | Adds `company_research`. |
| 3 | Adds the top-level `cv_versions` list and the record's `cv_version`. |
| 4 | Adds the record's `personal_motivation`. |
| 5 | Adds the record's `evidence_bank`. |
| 6 | Adds the record's `screening_prep`. |
| 7 | Adds the record's `mock_interviews`. |
| 8 | Replaces the record's `screening_prep` with `preps`. |

The tracker reads version 8, and upgrades older files when it loads them. Version 1: every record gets `company_research`, set to `output/applications/<id>/<id>_company-research.md` when that file exists and `null` otherwise. Version 2: `cv_versions` is `[]` and every record's `cv_version` is `null`; the CV parser then captures the Source CV lying in `input/candidate/documents/cv/` as the first CV version and gives it to every record with `applied_on` set (Leads stay `null`). Version 3: every record's `personal_motivation` is `null`. Version 4: every record's `evidence_bank` is `null`; cover-letter writes the bank when it next runs for the Application. Version 5: every record's `screening_prep` is `null`. Version 6: every record's `mock_interviews` is `[]`. Version 7: a record's `screening_prep` moves into `preps` as `{stage: "recruiter-screening", path}`, and `preps` is `[]` when it was `null`. Loading writes nothing; the next save writes the file as version 8. Any other version is refused and left alone.

## When job-analyzer runs again

A later Job analysis of an existing Application updates `analysis` and fills fields that are still empty. It never overwrites a value that's already there, and never touches `status`, `stage`, `stages`, `contacts`, `notes`, `salary_expectation`, `personal_motivation`, `evidence_bank`, `preps` or `mock_interviews` (job-analyzer's bank step sets `evidence_bank` itself, with `set-evidence-bank`).

## How the tracker treats the file

- **Validation.** Every record is checked before a save, and again when the file is read (after any upgrade, see [Schema versions](#schema-versions)): all keys of the record are required, no other keys are allowed, and every key is snake_case. A file with an invalid record, a `schema_version` the tracker can't read or upgrade, or invalid JSON is not used and not overwritten; the viewer shows why.
- **CV versions.** A save is refused when a `cv_versions` entry is invalid, two share an ID, or a record's `cv_version` is not the ID of one. A `tailored_for` is not checked against the records: `clean --applications` empties the records and keeps the CV versions.
- **Same status.** Setting the status a record already has changes nothing and adds no `status_history` entry.
- **New records.** `created_at` and the first `status_history` entry are the day the record is created. `analysis.on` is today when the payload leaves it out.
- **Status and `applied_on`.** An edit that sets `applied_on` and `status: applied` together keeps the `applied_on` it was given. `status: applied` also fills an empty `cv_version` with the current CV version, when there is one.
- **Placeholders.** The viewer adds a stage as `New stage` and a contact as `New contact` (type `other`), saved at once, because a stage and a contact must have a name.
- **Salary expectation.** The viewer saves it once the period, both amounts and the currency are filled, and sets it to `null` when all four are empty.
