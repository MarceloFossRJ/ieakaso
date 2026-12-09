# Ieakaso

Ieakaso helps professionals find jobs that truly fit where they want their career to go next: not just any opening, the right one.
It tracks applications from first listing to offer, so nothing slips through, and guides you through interview prep along the way.

## How it works

Paste a job ad, as a URL or as text. Is it a match for you? Would you be a top applicant?

1. **You paste the job ad** in the prompt: its URL, or its text when the page is behind a login.
2. **It tells you if you are a top applicant**, after weighing your CV against what the job ad asks for, and points out the job ad's own strong and weak points.
3. **It tells you what is next**: what the application form asks for and what you need to apply.
4. **It hands you two drafts**: a cover letter (when the form asks for one) and an application report.

You read them. You send them.

## Two agents, one review loop

The job-analyzer mode weighs your CV against the job ad, points out the ad's strong and weak points, and decides whether you are a top applicant. The cover letter then goes through two agents with opposite jobs:

- **Applicant Agent** writes. It drafts the cover letter from the application's evidence bank and rewrites it after each Review.
- **Seasoned Recruiter** judges. It reviews every cover letter draft as an experienced recruiter for the job ad's domain and gives it a Review score from 0 to 100.

A third role, the **Job Application Assistant**, is the conversation itself: it starts the two agents and passes drafts and Reviews between them.

Neither agent reads all your files. The job-analyzer mode reads them once and writes an **evidence bank** for the application: for each requirement of the ad, every fact from your files that supports it, plus what you want from a job and your other strong stories, each fact naming the file it comes from. The Applicant writes from it, and the Recruiter, which also sees your CV, checks every claim in the letter against it. Reading your files once instead of in every Round saves tokens.

A fourth, the **Company Researcher**, works for the job-analyzer mode: four of them research the company on the web in parallel, one topic each, and never see your files. The interview-prep mode starts one more on the person who will interview you, and for a recruiter screening one on market pay.

A cover letter reaches you once the Recruiter scores it at least 90/100, declares a plateau (no change backed by the evidence bank would raise the score), or 3 Rounds have run. Before the first Round, the Recruiter writes a plan for the letter (the needs to answer and the evidence for each); below 90, it gives the exact text to change and the Applicant rewrites, keeping your voice.

```mermaid
flowchart TD
    A[Read the job ad] --> B[Highlight strong & weak points]
    B --> C[Identify if you are a top applicant]
    C --> D[Read the application form]
    D --> E{Asks for a cover letter?}
    E -- Yes --> F[Prepare cover letter]
    F --> G[Review and score 0-100]
    G --> H{At least 90/100?}
    H -- No --> I[Suggest changes]
    I --> J[Rewrite]
    J --> G
    H -- Yes --> K[Prepare application report]
    E -- No --> K
```

## Getting started

Ieakaso runs locally inside a coding-assistant CLI: [Claude Code](https://claude.com/claude-code) or [OpenCode](https://opencode.ai).

On first launch it asks for your memory, in chat. Nothing to configure by hand:

- your CV
- who you are as a professional
- your most important projects
- your biggest achievements

You run Ieakaso as `/ieakaso <mode>`. You can also pick the mode from the `/` menu: type `/ieakaso:` in Claude Code or `/ieakaso-` in OpenCode. In Claude Code, start it from the repo root. Plain `/ieakaso` asks which mode to run.

To set up, put your CV in `input/candidate/documents/cv/` and run:

```
/ieakaso init
```

It checks your documents, strongly recommends your LinkedIn "Save to PDF" export (`input/candidate/documents/linkedin/`), points you to `input/candidate/professional-experience-extended.md` for facts your CV leaves out (a team size, a project's result), and asks you to confirm your details, target positions, and search location. It saves them in `config.yml`. Run it again any time to review or update them. Other modes run it for you if setup is incomplete.

At the end, init compares your LinkedIn profile and `config.yml` with your CV, and lists where they disagree: a different title, date, number or language level, each rated High, Medium or Low by how likely a recruiter is to notice. Your CV counts as the right version. Only two statements that can't both be true are conflicts: one employer on the CV and two on LinkedIn, or different wording, are listed apart as presented differently. If you made a difference on purpose (say, a number kept off your public profile), add a line to `input/candidate/deliberate-differences.md` with the document, what differs and why (for example `- LinkedIn profile: the team budget is left out. Why: it is private.`); init then lists it with your reason, never as a conflict, and suggests the line to add when it finds a new contradiction. Ieakaso only reads that file. Each run saves a new report in `output/conflict-reports/`, named with its date and time, and keeps the older ones. Fix the document that disagrees, put it back in its folder, and run init again to check.

To open the applications viewer from any terminal, without a coding assistant, install its command once, from the repo: `uv tool install --editable .`. Then type `ieakaso-view` anywhere (see [The viewer](#the-viewer)).

Init also turns your CV into `input/parsed-documents/cv.md`, word for word: nothing reworded, added, or left out. When you have a new CV, save the file in `input/candidate/documents/cv/`; the next mode you run captures it, or run it yourself:

```
/ieakaso cv-parser
```

`input/candidate/documents/cv/` works like an inbox. Ieakaso keeps every CV as a **CV version**: it moves the file into its own folder `input/candidate/documents/cv/cv_<date>/` (only your file is in it), keeps its Parsed CV, frozen as it was parsed, in `input/parsed-documents/cv-versions/`, and `input/parsed-documents/cv.md` always holds the current version. When a new file arrives, it asks whether it is your new main CV, a **Tailored CV** for one Application (a version in another language, or one shaped for a Job ad), or not a CV at all, which stays where it is. A file with the same content as a version is never captured twice, whatever its name. Each version has an ID (`cv_<date>`) and a label, by default the file name without its extension; edit the label in the viewer. The viewer shows which CV version each Application was sent with: the current one the day you applied, unless you pick another.

It does the same for your LinkedIn profile (`input/parsed-documents/linkedin.md`) so Ieakaso can use it when it writes for you. Everything you write goes in `input/candidate/`; `input/parsed-documents/` is written by Ieakaso, so edit your documents, not those Markdown files: they are regenerated from the documents. If you used Ieakaso before this split, its files are moved to the new folders the next time you run a mode.

Then ask whether a job ad is worth applying to. Give its URL, or paste its text:

```
/ieakaso job-analyzer <job-url or job-ad text>
```

It answers in chat with a verdict, a score out of 100, the reason, and your top three strengths and weaknesses for the Position. Everything for one job ad goes into its own folder, `output/applications/<company>_<position>_<yyyy-mm-dd>/` (the date of the first analysis). The full job analysis is saved there as `<id>_job-analysis.md`, with the ad itself as `<id>_job-ad.md`, where `<id>` is the folder name. It also adds the Application to your tracker, `db/ieakaso_db.json`, with the status Lead, and says so in chat.

| Score | Verdict | Advice |
|---|---|---|
| 90-100 | Top applicant | Apply, leading with your strongest matches |
| 80-89 | Apply | Apply, and close the gaps in your cover letter |
| 60-79 | Stretch | Don't apply; it says why |
| 0-59 | Don't apply | Don't apply; it names the deciding gap |

The advice is yours to override. A missing must-have, like a required work permit or language, caps the score at 59.

The score reads only your CV, as a recruiter would. Your other memory files never raise it: they show what your CV under-sells, with wording you can add to your CV to score higher next time. If the URL can't be read, it asks you to paste the ad. Running it again for the same company and position on the same day replaces that day's analysis.

Alongside the analysis it writes the evidence bank the cover letter agents work from, `<id>_evidence-bank.md`: the facts from your files that this ad can use, each with the file it comes from. It never changes the score.

Then it researches the company: what it does, its product and latest releases, its financial moment (funding, acquisitions, profit, layoffs), its culture, what employees say about it, how much impact the Position can have, and red flags. Every fact has a dated source from the last 24 months; anything it can't find says "Not found". It runs on its own for Top applicant and Apply, and asks first for Stretch and Don't apply. The report is saved as `<id>_company-research.md` and reused for 30 days. It never changes the score.

To turn the "CV under-sells" suggestions into a CV for that job:

```
/ieakaso cv-tailor [<application-id>]
```

Without an argument it offers the application you analysed last. It starts from your current CV version and changes it lightly: the headline, the summary and the bullets in the ad's words, and at most three bullets added from the evidence bank. Every role, title and date stays as on your CV: the code checks that every heading the draft keeps is on your CV, and the mode never drops a role or a section. Each changed line carries a hidden note saying where it comes from. It is saved in the application's folder as `<cv label>_<yyyymmdd>_<hh><hash>.md` (the hour it was drafted, then a short hash), with a single-column PDF of at most two A4 pages under the same name. It then re-scores the application with that CV and adds the new score at the end of the job analysis, keeping the original score. It is a draft: if you send it, save the PDF in `input/candidate/documents/cv/` and pick **Tailored CV** for the application, so the tracker records what you sent.

When the job is worth it, write the cover letter:

```
/ieakaso cover-letter [<job-url or job-ad text>] [--motivation "<text>"]
```

Without an argument it uses the last job ad of the session, or asks. It runs the job analysis first if there is none for that ad. If the evidence bank has nothing for a must-have of the ad, it first asks you up to three questions; you can skip them, and each answer is added to your files only if you say so. Then the Recruiter plans the letter, the Applicant drafts it from the plan and the Recruiter reviews it, Round after Round, until the score is 90/100, the Recruiter sees no way to raise it from the evidence bank, or 3 Rounds have run. The final letter is saved in the same folder as `<id>_cover-letter.md` (one A4 page, body of at most 350 words) and every Round's draft and Review as `<id>_cover-letter-review.md` (the full texts also stay in the `rounds/` folder). The tracker keeps the letter's path. When the Application has a company research, the letter can use its public facts (the product, a recent release, funding, culture) to make the motivation specific; it never uses the red flags or employee reviews, and the Recruiter checks every company claim against the research like it checks claims about you. With no research yet, it asks whether to research the company first. Facts you only tell it in chat are never used: add them to your files and it runs another Round. Whenever one of your files has changed since the evidence bank was written, or the application has none yet, it writes the bank again first (`<id>_evidence-bank.md`, next to the job analysis).

You can also give your own reason for wanting this one job, your personal motivation, in your own words, with `--motivation "<text>"`; with none given, it asks ("Add a personal motivation" or "Write without one"), and it never blocks the letter. It is kept with the Application in the tracker, shown read-only in the viewer, and used again without asking the next time you write a letter for that Application. Giving a new one while one is stored shows the stored text and asks whether to replace it, keep it or remove it; it never merges them. The Applicant reformulates it in your voice and may tie it to a fact from the ad or the company research, but never pastes it; it leaves out what doesn't belong in a letter (salary, visa, a partner's move, health, anything about protected characteristics) and tells you what it left out. The Recruiter checks the letter's motive claims against it and, with none given and a low Motivation score, may ask for one: re-run the command with `--motivation`. A re-run is a fresh Run: it replaces the Round files, the letter and the review log, so copy the current letter first if you want to keep it. The review log's header says whether one was used. Reasons that hold for any job belong in `professional-self-reflection.md` instead.

When a recruiter calls you back, prepare the screening call:

```
/ieakaso interview-prep <application-id> recruiter-screening "<interviewer name>" [<interviewer linkedin url>]
```

The interviewer is the person on the call: a talent acquisition manager at the company or a recruiter at an agency. They don't decide; they decide what to write down and pass on. So the screening prep, `<id>_screening-prep.md`, is built to make you easy to represent: the three things they must be able to repeat, who they are (only public, professional facts; their LinkedIn page is never opened), a minute-by-minute plan, your opening pitch, the gap most likely to end the process with a script that names it honestly, the logistics to volunteer, the salary ask with market benchmarks, questions to ask, a company cheat sheet with the problem nobody advertises, and how to close. Every line you would say is drafted in your voice, from the application's evidence bank only. It first asks the call length, what worries you, what you will ask for (anchored on your salary expectation when you entered one), and your notice period; facts about you are added to your files only if you say so. It adds the interviewer to the application's contacts and offers to set the status to Interviewing. Then it offers a mock interview of the screening (below). A new run replaces the prep; changes you ask for in the same conversation edit it. The application needs a job analysis first.

When the hiring manager invites you, prepare that interview the same way:

```
/ieakaso interview-prep <application-id> hiring-manager "<interviewer name>" [<interviewer linkedin url>]
```

The hiring manager is the first interviewer who decides, and they test depth. The hiring-manager prep, `<id>_hiring-manager-prep.md`, covers who you're meeting (their path, what they published, what they run: public, professional facts only), the one dynamic of this pairing to get right, what they screen for, a question bank with each answer drafted from your evidence bank (about 90 seconds each), how to handle each gap, questions to ask, tone notes, and a night-before checklist. When your files hold no story for a question they will ask (a conflict, a time you were wrong, growing someone), it says so and gives you a structure to write it, instead of inventing one; tell it when you have written it and it adds it to your files (only if you say so), writes the evidence bank again and redrafts that answer. It asks the length and format of the interview and what worries you, keeps your pitch and main gap consistent with your screening prep, and drills hardest where your earlier mock interviews missed. The evidence bank now keeps the interview stories your files hold; a bank written before that is written again the next time a mode needs it.

To practise any interview, as often as you like:

```
/ieakaso mock-interview <application-id> "<interviewer name>" [<interviewer linkedin url>] [recruiter-screening | hiring-manager | "<a short brief>"] [--focus "<topic>"]
```

It plays the interviewer, one question at a time, and stays in character until the end. The interviewer knows only what the company has, the job ad, the CV you sent and your cover letter, and says nothing about the company that the job ad and the company research don't support. A recruiter screening presses on your pitch, why you are leaving, logistics and salary; a hiring-manager interview goes deep on two or three of your examples until a result or a number comes out. It first asks what you know about the interviewer, and the call length when your prep doesn't give it. Then it gives an honest debrief: what landed, what was too long, how long each answer ran, what the interviewer would write down, a verdict (would advance, borderline, would not advance) and one rewrite. Facts you said that aren't in your files are offered one at a time, and added only if you say so; the debrief's rewrites go into your prep only if you say so. Each mock interview is saved as `<id>_mock-interview-01.md`, `02`, and so on, with the full transcript, and the next one offers to focus on the last one's misses.

The first runs are rough. It does not know you yet.
Talk to it: what you want, what you refuse.
Think of it as a recruiter's first week.

## Token usage

Ieakaso shows the Token usage of each Run, in Claude Code. A **Run** is one `/ieakaso <mode>` call, including the setup it triggers and your follow-up questions about its result. A Run's Token usage includes that of its **Agent runs**, the calls to the Applicant Agent and the Seasoned Recruiter. When a mode finishes, even when it stops early, it prints a summary of the Run so far:

```
── Ieakaso · job-analyzer (so far) ───────────────
Model     claude-opus-5-5
Tokens    in 12.4k · out 3.1k · cache read 48.0k
Context   84k / 200k (42%)
  Agent run  recruiter (claude-sonnet-5-5)   in 4.0k · out 0.8k · cache read 9.0k
Session   3 Runs · in 31.0k · out 7.9k · cache read 120k
```

It lists the models used, the Token usage (input includes cache writes), the Context fill, one line per Agent run and the total for the Session: the Runs since you started or cleared Claude Code. Other activity in the Session is not counted. It shows tokens only, never a price, and nothing is saved: it is read from the Claude Code transcript each time.

The status line at the bottom of Claude Code shows the same, live: `opus-5-5 · ctx 42%` before any Run, and `ieakaso ▸ job-analyzer · opus-5-5 · ctx 42% · run 15.5k new · session 39k new` after. "new" is input plus output, without cache reads. It is set in `.claude/settings.json`.

## Your data

Every application lives on your machine. Its files (the ad, the job analysis, the evidence bank, the letter context, the cover letter, the company research, the screening prep) sit in its own folder, `output/applications/<id>/`, and the folder never moves. Where the application stands is not a folder but a field in the tracker, `db/ieakaso_db.json` (the fields are in [`docs/database.md`](docs/database.md)).

The status is one of Lead (analysed, not applied yet), Desisted, Applied, No answer, Interviewing, Offer or Not selected. A new application starts as Lead, and you can change it to any status at any time. Ieakaso suggests No answer for applications you made more than 30 days ago, and only you confirm it.

## The viewer

```
/ieakaso viewer
```

Opens a table of your applications in a new terminal window (if it can't, it gives you the command). It shows company, position, status, interview stage, verdict and score, location and the dates, newest first. Click a column header to sort by it (once for its first order, again to reverse, a third time for newest first again), or press `o` to move the sort to the next column and `O` to reverse it; the arrow in each header shows the sort. Press `c` to change the order of the columns: choose a column with the arrows, move it with Shift+arrows (or the Move buttons), and apply; the order lasts until you quit. Press Enter on a row to edit its fields: status, interview stages, contacts, the salary expectation you entered in the form, notes. Each edit is saved at once (the personal motivation is shown, never edited there). The filter bar above the table filters by status, interview stage, verdict, country and city: click a filter (or press `f`, then the arrows and Enter) and tick the values to keep; `x` clears every filter. `h` hides Desisted and Not selected applications (it unticks them in the status filter), `a`, `j`, `l`, `r` and `s` open the job ad, the job analysis, the cover letter, the company research and the screening prep, `q` quits. On launch it lists applications with no answer after 30 days, and you tick which become No answer.

The viewer only edits: applications are created by `job-analyzer`, and nothing is deleted. If you change the file elsewhere while the viewer is open, it reloads.

To open it in the terminal you are in, from any folder, install the command once, from the repo:

```
uv tool install --editable .
```

Then type `ieakaso-view` anywhere. It opens the repo you are in, or else the one `/ieakaso init` remembered (in `~/.config/ieakaso/repo.toml`); `--root <path>` opens another. Without the install, run `uv run ieakaso-view` from the repo.

Ieakaso learns from every application it follows and folds what it learns back into its memory of you. Your data leaves your machine only to reach the AI provider you chose.

## What Ieakaso will not do

- **Submit an application.** It drafts; you review and click Submit.
- **Send or check emails.** Drafts only. You paste them in your email client, you send.
- **Invent your CV.** It reformulates your experience; it never fabricates it. Read every draft before you send it.

## Roadmap

- **Interview prep flow.** Guidance from first call to offer. The recruiter screening and hiring-manager interview preps are done (`interview-prep`), and any stage can be practised (`mock-interview`); preps for later stages (panel, technical) are next.
- **Still open?** Check that a job ad is still live, and spot reposts, before you write a word.
- **Richer fit score.** Score the position against your LinkedIn profile too. You can override the score.
- **Form answers.** Draft answers for every field of the application form.
- **More from CV tailoring.** A Tailored CV draft in the ad's language, and cv-parser recognising a sent draft by its name instead of asking.
- **Who do I talk to?** Find the hiring manager or recruiter and draft a note. It never sends it.
- **What should I learn?** After a run of rejections, name the gap.
- **OpenCode usage.** The token summary and status line, in OpenCode too.
- **`/ieakaso usage`.** A mode to ask for the usage on demand.
- **Fabrication check.** Block any CV draft whose facts or numbers are not in your memory.

## License

[AGPL-3.0](LICENSE)
