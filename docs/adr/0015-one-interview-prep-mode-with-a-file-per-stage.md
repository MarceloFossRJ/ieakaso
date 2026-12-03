# One interview-prep mode, with a file per Interview stage

Every Interview prep is written by one mode, `/ieakaso interview-prep <Application ID> <stage> "<Interviewer name>" [<Interviewer LinkedIn URL>]`. That mode replaces `recruiter-screening`, which is removed with no alias. Its mode file holds the steps every stage shares: find the Application and the Interviewer, check the Evidence bank, get the Company research, research the Interviewer, ask the candidate, check every claim, record the result in the tracker, report, and offer a Mock interview. Each kind of stage has a file of its own in `modes/interview-prep/<stage>.md`, which holds only that stage's framing, any extra research, its questions to the candidate, its template and its file name. Today one stage has a stage file, `recruiter-screening`; `hiring-manager` is next. Stages are named as mock-interview names them. The tracker keeps one prep per stage in a `preps` list of `{stage, path}`, which replaces `screening_prep`.

## Considered Options

- **A second mode, `hiring-manager`, beside `recruiter-screening`.** Rejected: about 60% of recruiter-screening is not specific to screenings. A second mode either copies those steps, and the copies drift apart, or it says "as recruiter-screening Step N", which ties one mode to another mode's internal step numbers.
- **One mode file with branches for each stage.** Rejected: it would run past 300 lines, and every stage added later would make it longer still.
- **A tracker field per stage** (`hiring_manager_prep` beside `screening_prep`). Rejected: every new stage would need a schema change.

## Consequences

- Adding a stage means adding a stage file, and a viewer key to open its prep. The shared steps and the schema stay as they are.
- A stage with no stage file is refused, with a note that it is not designed yet. Mock interview still accepts a free-text brief, because it writes no prep.
- The schema version goes up, and the migration moves an existing `screening_prep` into `preps`.
- Mock interview reads the prep for its stage from `preps`. Its follow-up from the prep mode now runs from interview-prep.
