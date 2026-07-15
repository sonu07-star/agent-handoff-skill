# Handoff format reference

Use this reference to interpret or extend the `Agent Handoff` Markdown contract. Keep the canonical section names unchanged so the bundled validator can inspect the document.

## Required sections

| Section | Required content |
| --- | --- |
| Snapshot | Status, timezone-aware update time, workspace, branch or revision, and audience |
| Goal | One specific goal plus measurable checkbox success criteria |
| Scope and constraints | Authorized work, boundaries, and applicable user or repository rules |
| Current state | Verified facts first; clearly labeled inferences and unknowns second |
| Completed work | Actions and outcomes, not activity narration |
| Files and artifacts | Path or durable URL, current state, and relevance |
| Decisions | Decision, evidence or rationale, and condition that would justify reversal |
| Verification | Command or check, PASS/FAIL/NOT_RUN result, and concise evidence |
| Blockers, risks, and unknowns | Impact and a concrete unblock or resolution method |
| Next actions | Atomic actions in dependency order |
| Resume instructions | State checks to perform before the first action |

## Status semantics

| Status | Meaning | Minimum evidence |
| --- | --- | --- |
| `in-progress` | Work remains and can proceed | Verified current state and an executable next action |
| `blocked` | A named dependency prevents meaningful progress | Blocker, impact, owner or dependency, and unblock condition |
| `ready-for-review` | Implementation is done but review or approval remains | Relevant checks completed without a not-run substitute |
| `complete` | Every success criterion is satisfied | All criteria checked and at least one recorded successful verification result |

Do not use `complete` to mean that an agent stopped working. Use `blocked` when work cannot proceed, and `ready-for-review` when a human decision remains.

## Evidence rules

- Record `command` + summarized `result`, not an unsupported phrase such as "tests look good."
- Use a durable URL or artifact identifier for remote state.
- Record `NOT_RUN — <reason>` when a check was not executed. Never imply that it passed.
- Mark file state precisely: `modified`, `staged`, `committed`, `pushed`, `published`, `generated`, or `reference`.
- Use `Unknown — <how to resolve>` for a fact that could not be verified.
- Use `None — <why none applies>` only when a section genuinely has no entry.

## Drift rules during resume

Classify state that differs from the snapshot:

1. **Expected progress:** Another actor completed a recorded next action. Re-verify and advance the handoff.
2. **Harmless drift:** Metadata changed without invalidating the goal or artifacts. Record the new state.
3. **Conflict:** Files, revisions, requirements, authorization, or external state changed in a way that could invalidate or overwrite work. Stop and surface the conflict.

Never resolve a conflict by discarding changes or expanding authorization without the user.

## Sensitive-data rules

Include retrieval instructions, secret names, or credential-store locations only when necessary. Never include the secret value. Redact accidental secrets before transferring or committing a handoff, and rotate a credential if exposure may already have occurred.
