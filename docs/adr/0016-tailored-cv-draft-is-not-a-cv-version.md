# A Tailored CV draft is not a CV version

The cv-tailor mode writes a Tailored CV draft (Markdown and PDF) in the Application's folder. The draft is not captured as a CV version and the tracker records nothing about it: no field on the record, no schema change. It names the CV version it was drafted from in its own header line (`**CV version:** <version id> (<label>)`), and its file name starts with that version's label. It becomes a Tailored CV only if the candidate sends it and saves the PDF in the CV inbox, where cv-parser captures it as today.

## Considered Options

- **Capture the draft as a Tailored CV when it is written.** Rejected: a CV version is what employers received, and most drafts are never sent, or are edited first. Capturing also moves the file out of the inbox; a draft lives in the Application's folder, so it would need a second capture path.
- **A `tailored_cv` field on the record, holding the draft and its base version.** Rejected: a schema change and a migration to store what the draft's own header already says, for a file the candidate may delete or redo several times.

## Consequences

- Several drafts can live side by side; each one's name carries its date and a hash of its Drafted timestamp.
- The base version's label in the file name can be renamed later in the viewer; its ID in the header can't, so the header is the reference.
- The tracker learns about a draft only when the candidate captures the sent PDF. Recognising a draft by its name at capture is on the Roadmap.
