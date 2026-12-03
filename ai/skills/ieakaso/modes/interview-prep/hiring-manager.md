# Interview stage: hiring-manager

The stage file of the Hiring-manager prep, for `ai/skills/ieakaso/modes/interview-prep.md` (terms in `CONTEXT.md`). Follow that file's steps; this file fills in what they leave to the stage.

## Framing

The hiring manager is the person the Position would report to, and the first Interviewer who decides. **They test depth: whether the candidate's examples hold up under follow-up questions, and whether they would want this person on their team.** The prep exists so the candidate walks in with their best true stories already shaped, the one risk of this pairing named, and good questions of their own. Three consequences shape the whole document:

- **Drafted answers, not advice.** The question bank is the core: each likely question gets the answer itself, drafted from the Evidence bank, short enough to say in about 90 seconds, and told as STAR (situation, task, action, result) compressed: the situation in one line, the action in detail, the result with a number.
- **A missing story is said, never filled.** When the bank holds no story for a question the Interviewer will ask, the prep says so, marks it ⚠️, and gives the candidate a structure to write it. Never invent one.
- **The pairing matters more than the Position.** Who this Interviewer is (their path, what they wrote, what they run) decides what they listen for, and usually one unspoken risk between the two of them.

## Inputs

- **The Screening prep** of the Application, when `preps` has one (`recruiter-screening`): keep its opening pitch and its primary gap consistent with this prep. Its facts are not new facts: use only what the bank holds.
- **The Debriefs** of the Application's earlier Mock interviews (`mock_interviews`): what was missed or too long there is drilled hardest here.

## Research (Step 4)

No topic beyond the Interviewer. Topic 5, given the stage `hiring-manager`, also looks for their career path, what they published, their scope and their education (`ai/agents/company-researcher.md`). There is no Compensation research: pay is settled at the recruiter screening.

## Questions (Step 5)

1. **Format:** behavioural, technical, mixed, or the candidate's short description of it. A plan for this interview, not a fact about them: not saved. It decides which sections get the most weight.

The length (shared question 1) sizes the question bank: about 6 questions for 30 minutes, 8 for 45, 10 to 12 for an hour, and in proportion for any other length. "Why are you leaving" is a missing fact (shared question 4) when the bank does not hold it, even if the Screening prep answered it: facts come from the bank only. Missing interview stories are **not** asked here: they go into the prep as ⚠️, and the follow-up below saves them once the candidate writes them.

## Facts from `config.yml`

`candidate.location` and `candidate.languages`, only when the Job ad or the Interviewer makes them matter.

## Template (Step 6)

**File name:** `<id>_hiring-manager-prep.md`. Readable in one sitting: about 3,500 words at most, most of them in section 4.

```markdown
# Hiring-manager prep: [Position] @ [Company]

> **Date:** [yyyy-mm-dd] | **Interviewer:** [name], [title] | **Interview:** [N] min, [format] | **Job ad:** [URL, or "pasted text"] | **Company research:** [its Date researched, or "none"] | **Screening prep:** [its path, or "none"]

## 1. Who you're meeting

| | |
|---|---|
| Role and scope | [title; teams or managers reporting to them, or "not found"] |
| Path | [grew up inside the company or joined from outside; when they were last an individual contributor] |
| Before this | [prior companies and roles] |
| Education | [public, professional facts only, or "not found"] |
| Public writing and talks | [each with its link and date, or "none found"] |

**What this profile tells you:** [Three to five inferences, each ending in what to do or avoid in the room. "Not found" said plainly; never guess.]

## 2. The one dynamic you must get right

[The single biggest unspoken risk of this pairing, from the bank, the Interviewer research and the Job ad: for example a seniority inversion (the candidate has run more than the Position asks, or more than the Interviewer runs), an overlap with the Interviewer's own expertise where the candidate is weaker, or a tenure or stability question. Name the silent questions the Interviewer is likely to have.]

> [Drafted framing that answers them unprompted, early in the conversation. Adapt to your own words.]

## 3. What they're screening for

| Priority | What they're testing | Your strongest evidence |
|---|---|---|

[From the Job ad's own language against the Interviewer's background. Evidence from the bank only. Mark the weakest-prepared row ⚠️.]

## 4. Question bank

[For each question: the drafted answer as a blockquote, compressed STAR (the situation in one line, the action in detail, the result with a number), about 90 seconds spoken. Then, where it applies, **The point to state out loud:** the lesson the story carries, and **Watch out:** how it could land badly and how to avoid that.]

[Core questions, always: tell me about yourself; why this company and role; a time you were wrong; a conflict; how your team or colleagues would describe you; why you're leaving.]

[When the Position manages people (from the Job ad and the Job analysis), also: your management style; growing someone; underperformance; staying hands-on; operational excellence; changing a team practice.]

[Then the topics the Job analysis shows the ad pressing hard (e.g. AI use, a domain, scale).]

[⚠️ **No story on file** for a question: say so plainly, then give the structure to write it (situation, what you did, the outcome and its number, what you would do differently), and add it to section 8.]

## 5. The gaps

[Every mismatch between the bank and the Job ad, each with: the gap named plainly; the adjacent, real experience from the bank; what the Position actually requires of the candidate there.]

> [Drafted wording for each. Never overclaim.]

## 6. Questions to ask

[Five to seven in all, ranked, the risky ones among them and flagged; pick three or four:]
1. [About something the Interviewer wrote or built, when the research found any: the highest-value question.]
2. [The team's current state, and what they want changed in six months.]
3. [The hardest problem in the domain.]
4. [The boundary with product or other partners, when relevant.]
5. [One probing a claim the Job ad makes loudly: what it looks like today, and where it has not lived up to the claim.]

[A risky question (funding, runway, headcount) is flagged ⚠️ with how to frame it safely, or a note to skip it.]

**Don't ask:** [at least one question to avoid, and why.]

## 7. Tone notes

[Short, blunt bullets, from `writing-style.md` and the earlier Debriefs. Always: use the numbers; don't over-talk; let the Interviewer talk; depth over breadth.]

## 8. Night-before checklist

- [ ] [Write each ⚠️ story of section 4, by name.]
- [ ] Rehearse two stories out loud: [which].
- [ ] Rehearse the framing of section 2.
- [ ] Pick three or four questions from section 6.
- [ ] Re-read the Interviewer's writing: [links].
```

## Tracker and report (Steps 8 and 9)

- **Contact type:** `hiring_manager`.
- **Report lines:** the one dynamic of section 2 in a line, and each ⚠️ story of section 4 by name.

## Mock interview (Step 10)

It goes deep on two or three of the question bank's stories, pressing hardest on the ⚠️ ones and section 2's dynamic.

## Follow-ups (Step 10)

**"I wrote the story."** When the candidate writes a missing story: show the exact text and the memory file it goes into, and ask **"Add it"** or **"I'll add it myself"**, as Step 5 says (ADR 0010). Then write the Evidence bank again (job-analyzer's Steps B1 and B2), rewrite that answer of section 4 from the bank, remove its ⚠️ and its line in section 8, and say what changed.
