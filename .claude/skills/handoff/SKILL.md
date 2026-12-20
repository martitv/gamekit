---
name: handoff
description: "Write the current conversation into a handoff document for a fresh agent. Use when a session ends before the work does. Usage: /handoff [next focus]"
argument-hint: "[what the next session will focus on]"
disable-model-invocation: true
---

Arguments, if given, are the next session's focus.

## Steps

1. Write the document. Include:
   - pointers to durable artifacts (GDD sections, specs, issues, commits, reference ledgers) by path, issue number or SHA. Do not copy their content.
   - the ticket's tier and what is rough on purpose, so the next session does not polish it
   - what a human accepted, what is only agent-verified, what nobody looked at
   - **Suggested skills**: the skills the next agent runs, and when
2. Remove API keys, tokens and personal data.

## Output

- `.gk/handoff/<date>-<slug>.md` (gitignored). Print the absolute path.
- The same text as a comment on the issue, if the work has one.
