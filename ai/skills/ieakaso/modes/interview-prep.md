# Interview Prep

`/ieakaso interview-prep <Application ID> <Interview stage> "<Interviewer name>" [<Interviewer LinkedIn URL>]`: writes the Interview prep for one Interview stage of an Application, then offers a Mock interview of that stage (terms in `CONTEXT.md`; why one mode with a file per stage: `docs/adr/0015-one-interview-prep-mode-with-a-file-per-stage.md`).

This file holds the steps every stage shares. Each kind of stage has a **stage file**, `ai/skills/ieakaso/modes/interview-prep/<stage>.md`, which holds only what that stage needs:

- **Framing:** what the Interviewer of this stage is for, and what shapes the whole prep. Read it before Step 3 and keep it in mind to the end.
- **Inputs:** what this stage reads beyond the shared INPUTS, if anything.
- **Research:** what this stage adds to the Interviewer research (Step 4).
- **Questions:** what this stage asks the candidate beyond the shared ones (Step 5).
- **Facts from `config.yml`:** the fields this stage may use.
- **Template:** the prep's sections (Step 6).
- **File name**, **contact type** (Step 8), **report** lines (Step 9), **Mock interview** focus and any **follow-ups** of its own (Step 10).

Stage files today:

| Stage | Stage file | Prep |
|---|---|---|
| `recruiter-screening` | `ai/skills/ieakaso/modes/interview-prep/recruiter-screening.md` | Screening prep |
| `hiring-manager` | `ai/skills/ieakaso/modes/interview-prep/hiring-manager.md` | Hiring-manager prep |

You write the Interview prep yourself, in this conversation, in one pass: no Applicant Agent, no Seasoned Recruiter, no Review loop. The only Agent runs are the Company Researchers. This mode does not load the Job Application Assistant role (`ai/agents/job-application-assistant.md`): that role's rule is to manage, not write.

---

## INPUTS

**Application:** the first argument, an Application ID. See Step 1.

**Interview stage:** the second argument, one of the stages in the table above. See Step 1.

**Interviewer:** the next argument, their name (required), and then their LinkedIn URL (optional), recognised by `linkedin.com`.

**Facts about the candidate** come only from:
- the Application's **Evidence bank**, checked and written again when needed in Step 2;
- `config.yml`: the fields the stage file names;
- the candidate's answers in Step 5, once they are in a file (see there).

Read `writing-style.md` through the writing-style skill for every line the candidate will say. Never read any other file of the Personal knowledge base, except to write the Evidence bank in Step 2.

**Facts about the company** come only from the Job ad file, the Company research (Step 3) and the research of Step 4.

**From the Job analysis** (`<id>_job-analysis.md`): Strengths, Weaknesses, Screener risks, CV under-sells and Gaps to close. They say what to stress and where the gap is; they are not facts about the candidate.

**The stage file's inputs**, when it names any.

---

## STEPS

### Step 1: Find the Application, the stage and the Interviewer

1. Run `uv run python -m ieakaso.tracker applications` (tab-separated: ID, status, company, Position, CV version).
2. **The first argument is one of those IDs:** use it. **It is missing or not one of them:** ask with a choice question (if your tool has one) listing the Applications, `interviewing` first, then `applied`, then the rest, shown as company and Position. **Never pick one silently.**
3. **A Job ad URL or ad text instead of an ID:** say that an Interview prep needs an Application with a Job analysis, tell the candidate to run `/ieakaso job-analyzer <job ad>` first, and stop. Never run job-analyzer from this mode.
4. Run `uv run python -m ieakaso.tracker show <id>` and keep the record (JSON). If `analysis.doc` does not exist on disk, say the Application has no Job analysis, tell the candidate to run job-analyzer on its Job ad, and stop.
5. **The stage is missing:** when the record's `stages` has a stage after `stage` (the current one, counted from 1) whose name matches a stage in the table (ignoring case, spaces and hyphens), offer it as the default; otherwise ask with a choice question listing the stages in the table. **The stage is not in the table** (another name, or a quoted brief): say its prep is not designed yet, point to `/ieakaso mock-interview <id> "<Interviewer name>" "<brief>"` to practise it, and stop.
6. Read the stage file.
7. **The Interviewer's name is missing:** ask for it in chat. The LinkedIn URL is never asked for.

### Step 2: Check the Evidence bank

Exactly as cover-letter Step 2d (`ai/skills/ieakaso/modes/cover-letter.md`): `uv run python -m ieakaso.evidence_bank check <id>`, and on exit 1 or 2 write it with job-analyzer's EVIDENCE BANK Steps B1 and B2, inside this Run. Exit 3: stop. If the bank can't be written, stop and tell the candidate. Writing the bank is the one place this mode reads the Personal knowledge base.

### Step 3: Get the Company research

1. **The Application's folder has `<id>_company-research.md` with a Date researched less than 30 days before today:** use it.
2. **It is older, or there is none:** run job-analyzer's COMPANY RESEARCH Steps R1 to R5 (`ai/skills/ieakaso/modes/job-analyzer.md`) now, inside this Run, without its Verdict question in R1 (the candidate is already interviewing). Its Agent runs belong to this Run. If it ends without a report, write the prep without one and say so.
3. **An agency ad that does not name its client** (R1 skips the research): name the **probable client** from the ad's fingerprints (headquarters town, product category, stack, department names, benefits), marked "probable, unconfirmed", or "unknown". Never research the guessed client and never change the record's `company`; the prep tells the candidate to confirm it early (where the stage file's template says), and they can correct `company` in the viewer and run this mode again.

### Step 4: Research the Interviewer, and what the stage adds

Start the Agent runs of the Company Researcher **in parallel**, in one message, with the `company-researcher` agent of your tool, as `ai/agents/company-researcher.md` numbers them:

- **5. Interviewer**, always: give it the Interviewer's name, their LinkedIn URL if given, the Interview stage, the company (and the end client of an agency ad), the path of the Job ad file and today's date.
- the topics the stage file adds, with what it says to give them.

Give them nothing from the Personal knowledge base, and never the candidate's Salary expectation. If one returns nothing usable, start it once more; if it fails again, write its part of the prep from the Job ad alone and say so. Their findings go only into the Interview prep, never into the Company research file.

### Step 5: Ask the candidate

Ask before writing, with choice questions where your tool has them, in one go where you can:

1. **Length** of the interview (30, 45 or 60 minutes, or another), so the prep fits it as the stage file says. Not saved.
2. **What worries them most** about this interview. Not saved; it decides what the prep drills hardest.
3. **The stage file's questions**, as it says.
4. **Missing facts**: anything the prep needs about the candidate that the bank and `config.yml` don't hold, most often a fact the prep's main gap turns on, or why they are leaving their current role. At most 3, never about health, family or protected characteristics.

**Facts about the candidate** (from 3 and 4) count only once they are in a file, as cover-letter Step 2e says: show the exact text and the memory file (`professional-experience-extended.md` for logistics such as the notice period), and ask **"Add it"** or **"I'll add it myself"**; on "Add it", `uv run python -m ieakaso.candidate_answer append <file name> <id>` with their words on stdin; on the other, wait until they say it is done. Ask for every answer; one yes never covers the next. Use the text as it went into the file; you need not write the bank again for it. A fact the candidate leaves out is written in the prep as a question to settle before the interview, never as an assumption. The length, the worry and the stage file's plans for this interview are not facts about them: use them as given.

### Step 6: Write the Interview prep

Write `output/applications/<id>/<the stage file's file name>`, in English, in Markdown only, with the stage file's template. A new Run of this mode for the same stage overwrites the file without asking; say in chat that it did.

**Drafted wording, not advice.** Every line the candidate will say is a blockquote they can say out loud, in their voice (`writing-style.md`): measured, direct, no hype, never "I am excited about". "Consider mentioning X" is not a deliverable. Refer to the candidate by name or as "you", never with a gendered pronoun.

### Step 7: Check it before saving

Re-read every claim about the candidate against the Evidence bank, `config.yml` and the answers added in Step 5. Remove any figure, employer, date or achievement they don't hold, and any drafted line that implies experience they don't show. Re-read every claim about the company and the Interviewer against the Job ad and the research, each with its source. Honesty about the gap beats polish: naming a real limit plainly is what makes the rest believable.

### Step 8: Record it in the tracker

```
uv run python -m ieakaso.tracker set-prep <id> <stage> output/applications/<id>/<the stage file's file name>
uv run python -m ieakaso.tracker add-contact <id> --type <the stage file's contact type> --name "<Interviewer name>" [--linkedin <url>]
```

`set-prep` prints `<stage> prep set for <id>`. `add-contact` prints `added contact to <id>`, or `contact already on <id>` when a contact with the same name or LinkedIn URL is there. Then, if the record's `status` is not `interviewing`, ask with a choice question (if your tool has one): **"Set it to Interviewing"** or **"Leave it"**, and on yes run `uv run python -m ieakaso.tracker set-status <id> interviewing`. Never change `stage` or `stages`. Exit codes are the tracker's: on any exit but 0, show the message from stderr and go on; the file is already written.

### Step 9: Report in chat

Show the candidate:
- the file path, and that it was overwritten, if so
- the stage file's report lines
- what the research could not find (the Interviewer, the client of an agency ad, and what the stage's topics missed)
- any fact left to settle before the interview
- the offer of a Mock interview (Step 10)

Then the Run summary (see the router), as the last thing you print. Follow-ups stay in the same Run: after each one, show the Run summary again.

### Step 10: Follow-ups, in the same Run

**The Mock interview.** On yes, follow `ai/skills/ieakaso/modes/mock-interview.md` from its Step 4, inside this Run, with this stage, the Interviewer researched in Step 4 and the length asked in Step 5. It pushes hardest where the stage file says, saves the transcript and its Debrief as `<id>_mock-interview-<nn>.md`, and records it in the tracker. Its prep edits are this Interview prep's.

**The stage file's follow-ups**, when it has any.

**Changes the candidate asks for** (from the Mock interview's Debrief or otherwise): edit the Interview prep in place, keeping its sections, under the same rules (Steps 6 and 7). A new fact goes into a file first, as in Step 5. Say what changed.

---

## RULES

1. **Evidence or nothing.** Every claim about the candidate traces to the Evidence bank, `config.yml` or an answer added to a file in this Run; every claim about the company to the Job ad or the research, with its source. Never invent a metric, employer, date, outcome or salary figure.
2. **The Interviewer is a private person.** Only public, professional facts about them, through the Company Researcher's topic 5; their LinkedIn page is never fetched.
3. **Draft only.** Never contact the Interviewer or anyone else, never send the thank-you; the candidate acts.
4. **Never weigh protected characteristics**, and never ask about health, family or anything that touches them.
5. **No Run start and no Run summary** for the job-analyzer steps or the Agent runs this mode runs inside its Run.
