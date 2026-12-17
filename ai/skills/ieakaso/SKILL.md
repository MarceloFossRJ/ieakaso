# Ieakaso

Route `/ieakaso <mode> [args]` to the matching mode file, after the setup check.

Loaded through the pointer `.claude/skills/ieakaso/SKILL.md`, which holds the skill's name and description. All paths here and in the mode files are relative to the repository root.

Each mode also has a mode entry, so the candidate can pick it from the `/` menu instead of typing it: `/ieakaso:<mode>` in Claude Code (`.claude/skills/ieakaso/skills/<mode>/SKILL.md`) and `/ieakaso-<mode>` in OpenCode (`.opencode/commands/ieakaso-<mode>.md`). A mode entry names the mode for you; all the arguments it passes on belong to that mode.

## Modes

| Mode | Arguments | File | Does |
|---|---|---|---|
| `init` | — | `ai/skills/ieakaso/modes/init.md` | Checks the candidate's documents, collects `config.yml`, and reports where the other documents disagree with the CV |
| `cv-parser` | — | `ai/skills/ieakaso/modes/cv-parser.md` | Writes `input/parsed-documents/cv.md` and the other Parsed documents from the candidate's documents, word for word |
| `job-analyzer` | `<job-url or job-ad text>` | `ai/skills/ieakaso/modes/job-analyzer.md` | Scores the CV against one job ad and gives a verdict |
| `cv-tailor` | `[<application-id>]` | `ai/skills/ieakaso/modes/cv-tailor.md` | Drafts a Tailored CV for one Application from the current CV version and the Evidence bank, renders its 2-page PDF and re-scores it |
| `cover-letter` | `[<job-url or job-ad text>] [--motivation "<text>"]` | `ai/skills/ieakaso/modes/cover-letter.md` | Drafts a cover letter for one job ad and has it reviewed until it scores 90/100, plateaus, or 3 rounds pass |
| `interview-prep` | `<Application ID> <Interview stage> "<Interviewer name>" [<Interviewer LinkedIn URL>]` | `ai/skills/ieakaso/modes/interview-prep.md` | Writes the Interview prep for one Interview stage of an Application (recruiter screening or hiring-manager interview) and offers a Mock interview of it |
| `mock-interview` | `<Application ID> "<Interviewer name>" [<Interviewer LinkedIn URL>] [<Interview stage>] [--focus "<topic>"]` | `ai/skills/ieakaso/modes/mock-interview.md` | Plays the Interviewer of one Interview stage, one question at a time, then gives a Debrief and saves both as a Mock interview |
| `viewer` | — | `ai/skills/ieakaso/modes/viewer.md` | Opens the applications tracker in a new terminal window, to view and edit your Applications |

If the mode is missing, ask the user which mode to run, with a choice question listing the modes in the table if your tool has one; otherwise show this table and stop. If the mode is not in the table, show this table and stop.

If the user asks for something a mode covers without naming it (e.g. pastes a job ad URL), pick that mode and say which one you are running.

## Run start

Claude Code only: in any other tool (OpenCode), skip this section and the Run summary below.

The very first step of every Run, before the setup check, however the mode was chosen (`/ieakaso <mode>`, a mode entry, or you picking it for pasted text), is to run:

```
uv run python -m ieakaso.usage start <mode>
```

That command is how the Run is counted: it only prints a line, so just continue. Run it as a Bash call of its own, exactly as written, with nothing chained before or after it (no `cd …;`, no `&& …`). Do it once per Run. The setup check's init and cv-parser runs are part of the Run that triggered them and do not start another one.

## Run summary

Claude Code only, like the Run start.

When the mode's work ends, including when it stops early (setup incomplete, cv-parser failure, no job ad text), run `uv run python -m ieakaso.usage summary` and show its output verbatim to the candidate, as the last thing you print. If it prints a notice instead, show the notice. Do this once per mode, not for the init or cv-parser the setup check ran. A mode file can say its follow-ups stay in the same Run; such a mode shows the summary again after each follow-up.

## Setup check

Run steps 1 to 4 before every mode except `init`:

1. Read `db/system_status.json`. If it does not exist or is not valid JSON, copy `db/system_status_example.json` to `db/system_status.json` first.
2. Run `ai/skills/ieakaso/modes/init.md` first if any of these is true:
   - `init.status` is not `"completed"`
   - `config.yml` does not exist, or a mandatory field (listed in `ai/skills/ieakaso/modes/init.md`) is empty
   - the file at `documents.cv.path` no longer exists (a CV the candidate saved in `input/candidate/documents/cv/` since then is captured by the next step)
3. Unless the mode is `cv-parser` itself or `viewer` (which does not read the CV), run `ai/skills/ieakaso/modes/cv-parser.md`. It is quick when `input/parsed-documents/cv.md` is already up to date, and it captures any new CV file the candidate saved in `input/candidate/documents/cv/` (asking what it is, see its Step 3). If it ends without exit 0 or exit 4 (new files asked about), stop: the mode the user asked for does not run on a missing or out-of-date Parsed CV.
4. When init and the parser finish, continue with the mode the user asked for.

This check never blocks on, or reminds about, the LinkedIn profile. Only `/ieakaso init` does that.

Then read the mode file and follow it.
