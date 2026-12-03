# Interview stage: recruiter-screening

The stage file of the Screening prep, for `ai/skills/ieakaso/modes/interview-prep.md` (terms in `CONTEXT.md`). Follow that file's steps; this file fills in what they leave to the stage.

## Framing

A recruiter screening is not an interview. **The Interviewer does not decide: they decide what to write down and pass on.** Everything in the Screening prep serves one goal: make the candidate easy to represent. Short, repeatable, low-risk. Two consequences shape the whole document:

- **Three retellable lines beat twenty minutes of nuance.** The prep opens with the three sentences the Interviewer must be able to repeat afterwards.
- **An agency Interviewer is paid on placement, so their interest is aligned with the candidate's.** They are not an adversary, but they are burned by surprises at offer stage, so logistics volunteered early (location, notice, right to work, languages) make the candidate look low-risk.

## Research (Step 4)

- **6. Compensation:** give it the Position, the company, the location from the record (`location`, `home_office`) and the Job ad file, and today's date.

## Questions (Step 5)

The call length sizes section 3, the call minute by minute. The probable client of an agency ad (Step 3) is confirmed in section 3's structural move.

1. **Salary.** If the record's `salary_expectation` is set, show it and say the prep anchors on it, since the Interviewer has probably seen it; ask only whether to keep that anchor. If it is `null`, ask what they will ask for. Never invent a figure and never save the answer: what they say on the call is not their Salary expectation, which they edit in the viewer if they want to. A plan for this call, not a fact about them.
2. **Notice period**, unless the Evidence bank holds it. A fact about them: saved as Step 5 says.

The missing facts of Step 5 are most often a fact the primary gap (section 5) turns on.

## Facts from `config.yml`

`candidate.location`, `candidate.languages`, `search_location` (cities, timezone, `visa_status`).

## Template (Step 6)

**File name:** `<id>_screening-prep.md`. Keep it short enough to read twice in one sitting.

```markdown
# Screening prep: [Position] @ [Company]

> **Date:** [yyyy-mm-dd] | **Interviewer:** [name], [title], [in-house / agency: firm / unknown] | **Call:** [N] min | **Job ad:** [URL, or "pasted text"] | **Company research:** [its Date researched, or "none"]

## 1. The three things they must be able to repeat

[Three sentences, third person, as the Interviewer would write them in their notes. Scope and numbers first.]

## 2. Who you are actually talking to

[The Interviewer and their firm, in-house or agency, and what that implies for how they listen. Be easy to represent; never go deeper technically than they can follow. "Not found" research said plainly.]

## 3. The call, minute by minute

| Minutes | What happens | Your job |
|---|---|---|

[Sized to the call length. One **structural move** early, typically asking who the client is (agency) or what triggered the opening (in-house): it gets the answer, shows preparation and opens the company material.]

## 4. The opening pitch

> [A 90-second answer to "tell me about yourself". Two roles at most: the earliest that establishes scope, the current one that establishes relevance. It closes on why this Position.]

**Delivery notes:** [the two numbers to slow down on, and where to stop talking.]

## 5. The primary gap

[The one thing most likely to end the process, from the Job analysis's Screener risks and Gaps to close.]

- **What is true and can't be claimed:** [...]
- **What is also true:** [the adjacent, real experience from the bank that answers the concern underneath]

> [A script that volunteers the gap rather than defending it, ending in a line that names what the candidate is not.]

[Any fact this needs that the bank does not hold: a question to settle before the call.]

## 6. Secondary probes

[One or two things the ad signals hard (AI use, domain, scale, remote maturity). One calm drafted paragraph each. A growth area the bank holds is framed as a considered position, not hidden.]

## 7. Logistics: volunteer these

[Location and willingness to travel with a concrete rhythm, right to work (`visa_status`), notice period (an exact figure), languages with levels (`candidate.languages`), and a short forward-facing answer to "why are you leaving". Each a stated fact, not a hedge; a missing one is flagged to settle before the call.]

## 8. Salary

[The benchmarks with their sources; the country reading of the advertised figure; a drafted ask; a drafted fallback if the band is lower; how to handle "what do you earn now"; whether to name a figure above the published band, and why.]

## 9. Questions to ask

[Five; pick three. Always "Is this a new team or a replacement, and what happened?", and one that shows the company's real situation rather than its marketing.]

## 10. Company cheat sheet

[The research compressed to what can be read in a second window during the call, ending with **the unstated challenge**: the organisational problem nobody advertises, from the Company research and the research of Step 4, followed by a drafted blockquote naming it, for when the call turns substantive.]

## 11. Things to listen for

[Red flags and what they mean: churn in the role, turnaround language, whether remote is really optional, whether the Interviewer can answer product questions at all.]

## 12. How to close

> [A drafted closing line.]

[A short same-day thank-you referencing one specific thing from the call.]

## Quick reference

**Say these:** [...]

**Avoid these:** [...]
```

## Tracker and report (Steps 8 and 9)

- **Contact type:** `recruiter`.
- **Report lines:** the three lines of section 1 and the primary gap, in a line each; and, among what the research could not find, pay data.

## Mock interview (Step 10)

It pushes hardest on the primary gap (section 5), the salary question and "why are you leaving".
