# Mock Interview

`/ieakaso mock-interview <Application ID> "<Interviewer name>" [<Interviewer LinkedIn URL>] [<Interview stage>] [--focus "<topic>"]`: plays the Interviewer of one Interview stage of an Application, one question at a time, then gives the Debrief, and saves both as a Mock interview (terms in `CONTEXT.md`).

A Mock interview tests whether the candidate can deliver under questioning what they prepared. It is also where facts come out that aren't on file yet. **Honest, not flattering:** flattery here costs the candidate the real interview.

You run it yourself, in this conversation. The only Agent runs are the Company Researcher's (Step 3), and only when research is missing. This mode does not load the Job Application Assistant role (`ai/agents/job-application-assistant.md`).

**Run from recruiter-screening.** When recruiter-screening's Step 10 offers a Mock interview and the candidate says yes, it follows this file from Step 4 with the stage `recruiter-screening`, the Interviewer it just researched and the call length it just asked (so Step 4 does not ask it again), inside its own Run: no Run start, and the Run summary as recruiter-screening says.

---

## INPUTS

**Application:** the first argument, an Application ID. See Step 1.

**Interviewer:** the second argument, their name (required); then, optionally, their LinkedIn URL, recognised by `linkedin.com`. It is never fetched.

**Interview stage:** the next argument that is not a URL: `recruiter-screening`, `hiring-manager`, or a quoted free-text brief (e.g. `"45-min system design with two staff engineers"`). See Step 1.

**`--focus "<topic>"`:** optional; one topic to drill (e.g. "why leaving").

**What the Interviewer knows** (in character): only what the company has: the Job ad (`source.job_ad`), the CV version the Application was sent with (`cv_version`; its frozen Parsed CV in `input/parsed-documents/cv-versions/<version id>.md`, or `input/parsed-documents/cv.md` when the record has none), and the Cover letter (`cover_letter`) only when it was sent: the Application has `applied_on` set and the candidate has not said they applied without it. When unsure, ask in Step 4. Facts about the company: only the Job ad and the Company research.

**What the Debrief uses:** the Application's Evidence bank, `config.yml`, the stage's prep when there is one (today the Screening prep, `screening_prep`), the Job analysis's Strengths, Weaknesses, Screener risks and Gaps to close, earlier Mock interviews of the Application (`mock_interviews`), and the candidate's answers added in this Run. Read `writing-style.md` through the writing-style skill for every rewrite. Never read any other file of the Personal knowledge base, except to write the Evidence bank in Step 2.

---

## STEPS

### Step 1: Find the Application, the Interviewer and the stage

1. Run `uv run python -m ieakaso.tracker applications`. **The first argument is one of those IDs:** use it. **It is missing or not one of them:** ask with a choice question (if your tool has one), `interviewing` first, then `applied`, then the rest, as company and Position. **Never pick one silently.** **A Job ad URL or ad text instead:** say a Mock interview needs an Application with a Job analysis, tell the candidate to run `/ieakaso job-analyzer <job ad>` first, and stop.
2. Run `uv run python -m ieakaso.tracker show <id>` and keep the record. If `analysis.doc` does not exist on disk, say the Application has no Job analysis, point to job-analyzer, and stop.
3. **The Interviewer's name is missing:** ask for it in chat. The LinkedIn URL is never asked for.
4. **The Interview stage is missing:** when the record's `stages` has a stage after `stage` (the current one, counted from 1), offer it as the default; otherwise ask, with a choice question: `recruiter-screening`, `hiring-manager`, or "describe it".

### Step 2: Check the Evidence bank

Exactly as recruiter-screening Step 2. The Debrief needs it to tell new facts from known ones, to keep every rewrite to true facts, and to choose where to press.

### Step 3: Get the research

1. **Company research:** use the Application's (`company_research`) whatever its age. When there is none, run job-analyzer's COMPANY RESEARCH Steps R1 to R5 inside this Run, without its Verdict question. If it ends without a report, play the Interviewer from the Job ad alone and say so in the Debrief.
2. **The Interviewer:** when they are already in the record's `contacts` and were researched before (in a Screening prep's "Who you are actually talking to", or an earlier Mock interview's header), reuse that. Otherwise start one Agent run of the `company-researcher` agent, topic 5 (Interviewer), as recruiter-screening Step 4 does. Its findings go only into the Mock interview's header.

### Step 4: Ask the candidate

Before starting, in one go where you can, with choice questions where your tool has them:

1. **What they know about the Interviewer**: their role, what they read on LinkedIn, who sent the invitation. Always asked: what the candidate knows often beats the research.
2. **Call length**: the one recruiter-screening passed on, else the prep's header (`**Call:** [N] min`), else the brief; ask only when none gives it.
3. **Focus**, only when the Application already has a Mock interview for the same stage and no `--focus` was given: offer by default to focus on the last Debrief's misses, while still covering the rest.

1 and 3 are the candidate's plans for this Mock interview, not facts about them: use them as given and save nothing.

### Step 5: Play the Interviewer

Plan it before the first line, then stay in character until it ends.

**Size.** The exchanges fit the call length, leaving room for the candidate's questions and the close, like a prep's minute-by-minute plan: roughly 6 to 8 for a recruiter screening, 8 to 12 for a hiring-manager interview, a brief as it implies. Never past 12 without asking.

**What the stage presses on:**
- `recruiter-screening`: the pitch, motivation, why leaving, logistics, salary. Light on depth.
- `hiring-manager`: depth on two or three past examples, following up until a result or a number comes out; how the candidate would run *their* team; a conflict or a hard-people scenario; the candidate's questions. Salary only if the Interviewer would raise it.
- a brief: what the brief says, with the same follow-up rules.

Press hardest where the evidence is thin: the Job analysis's Screener risks and Gaps to close, the bank's "None" items, the last Debrief's misses, and `--focus`.

**In character:**
- A realistic greeting from the first line, then one question at a time, waiting for each answer. Do not narrate.
- Follow up on vague answers the way a real Interviewer would: ask for the result, the number, the candidate's own part.
- **The Interviewer knows only what was sent** (INPUTS). Never hint at facts from the Personal knowledge base; ask so that the candidate can bring them up.
- **No invented company facts.** State only what the Job ad and the research support. A question the files don't answer gets a realistic deflection ("I'd have to check with the hiring manager"). Never promise a start date, a salary or a next step.
- Other people on a panel come only from the brief, played under their own labels (e.g. "Staff Engineer 1"), with no research.
- English only.
- **Print nothing outside the role:** no tips, no fact prompts, no Run summary. Break character only for the Debrief, or when the candidate says "time" or "pause" (on "pause", wait; on anything else, carry on in character).

### Step 6: The Debrief

Break character and give the Debrief in chat, in the Mock interview's Debrief format (Step 7). Open it with the Company research date used (or "none") and, when the stage had no prep, that the Mock interview ran without one:

- **What landed:** specific answers, quoted briefly.
- **What was too long or missed:** each with what to do instead.
- **Timing:** estimate each answer's spoken length at about 130 words a minute; flag answers over about 2 minutes; compare the candidate's total talk time with the slot.
- **What the Interviewer would write down:** their note, as they would write it.
- **Verdict:** would advance, borderline, or would not advance. Never a numeric score.
- **One rewrite:** of the weakest answer, as a blockquote the candidate can say aloud, in their voice. Every fact in it is in the Evidence bank, `config.yml` or an answer added in this Run.
- **New facts:** each fact the candidate stated that isn't in the Evidence bank or `config.yml`, one per line.

Then the follow-ups, one at a time:

1. **Each new fact**, one at a time, as cover-letter Step 2e says: show the exact text and the memory file (`professional-experience-extended.md` for experience and logistics), and ask **"Add it"** or **"I'll add it myself"**; on "Add it", `uv run python -m ieakaso.candidate_answer append <file name> <id>` with their words on stdin. One yes never covers the next.
2. **Prep edits**, when the stage has a prep: offer to apply the Debrief's rewrites to it, editing it in place under its own mode's rules. Only on yes; say what changed. With no prep, the rewrites stay in the Debrief; never create a prep.

### Step 7: Save it

Write `output/applications/<id>/<id>_mock-interview-<nn>.md`, `<nn>` being the next two-digit number after the Application's existing `_mock-interview-*.md` files (`01` for the first). In English, Markdown only:

```markdown
# Mock interview [nn]: [Position] @ [Company]

> **Date:** [yyyy-mm-dd] | **Interviewer:** [name], [role], [in-house / agency: firm / unknown] | **Stage:** [recruiter-screening / hiring-manager / the brief] | **Call:** [N] min | **Exchanges:** [N] | **Prep:** [its file name, or "none"] | **Company research:** [its Date researched, or "none"] | **Verdict:** [would advance / borderline / would not advance]

[What is known about the Interviewer and where it comes from: the research, or what the candidate said.]

## Transcript

**[Interviewer's first name]:** [...]

**[Candidate's first name]:** [their words, exactly as typed]

[...]

## Debrief

### What landed
### What was too long or missed
### Timing
### What the Interviewer would write down
> [...]
### Verdict
### One rewrite
> [...]
### New facts
[Each fact said that isn't on file, one per line, and whether it was added; or "None".]

## Follow-ups done

[Facts added (file and text), prep edits made, or "None".]
```

The transcript is word for word: the candidate's answers as typed, typos included. Update "Follow-ups done" after each follow-up.

### Step 8: Record it in the tracker

```
uv run python -m ieakaso.tracker add-mock-interview <id> output/applications/<id>/<id>_mock-interview-<nn>.md
uv run python -m ieakaso.tracker add-contact <id> --type <recruiter|hiring_manager|other> --name "<Interviewer name>" [--linkedin <url>]
```

`add-mock-interview` prints `mock interview added to <id>`, or `mock interview already on <id>`. For `add-contact`, the type follows what is known about the Interviewer: `recruiter` for talent acquisition or an agency, `hiring_manager` when they are the hiring manager, otherwise `other`. Never change `status`, `stage` or `stages`. On any exit but 0, show the message from stderr and go on; the file is already written.

### Step 9: Report in chat

The file path, the verdict, the one rewrite, and what is left to settle before the real interview (facts the candidate didn't add, questions the Mock interview raised). Offer another Mock interview focused on the misses. Then the Run summary (see the router), as the last thing you print. Follow-ups stay in the same Run: after each one, show the Run summary again.

---

## RULES

1. **Evidence or nothing.** Every rewrite and every claim about the candidate in the Debrief traces to the Evidence bank, `config.yml` or an answer added in this Run. Never invent a metric, employer, date or outcome.
2. **The Interviewer is a private person.** Only public, professional facts, through the Company Researcher's topic 5, and what the candidate tells you; their LinkedIn page is never fetched.
3. **Practice only.** Never contact anyone. Never change the Application's status, `stage` or `stages`.
4. **Never weigh protected characteristics**, and never ask about health, family or anything that touches them, in or out of character.
5. **No Run start and no Run summary** for the job-analyzer steps or the Agent runs this mode runs inside its Run.
