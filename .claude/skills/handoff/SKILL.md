---
name: handoff
description: Compact the current conversation into a handoff document for a fresh agent to pick up.
argument-hint: "[what the next session will focus on]"
disable-model-invocation: true
---

Write a handoff document summarising the current conversation so a fresh agent can continue. Save it to `.gk/handoff/<date>-<slug>.md` (gitignored), and post it as a comment on the issue if the work has one. Print the absolute path.

- Do not duplicate what durable artifacts already hold: GDD sections, specs, issues, commits, reference ledgers. Point at them by path, issue number or SHA.
- State the ticket's tier and what was deliberately left unpolished, so the next session does not "fix" it.
- List what a human has accepted, what is only agent-verified, and what nobody has looked at.
- Include a **Suggested skills** section naming the skills the next agent should invoke and when.
- Redact API keys, tokens and personal data.
- If arguments were passed, treat them as the next session's focus.
