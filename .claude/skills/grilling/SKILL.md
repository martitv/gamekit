---
name: grilling
description: Grill the user relentlessly about a plan or design until reaching shared understanding — the whole question frontier per round, answers collected before any are acted on. The interview primitive behind /grill-me and /grill-with-gdd. Use when the user wants to stress-test a plan or design, or uses any "grill" trigger phrase.
---

Interview me relentlessly about every aspect of this plan until we reach a shared understanding. Map the plan as a **design tree**: every decision branches into the decisions that hang off it.

## Rounds

Work the tree in **rounds**. The **frontier** is every decision whose prerequisites are already settled — the questions you can ask *now* without guessing at answers you haven't heard yet. A question whose answer depends on another question still open this round belongs to a later round, not this one.

Each round:

1. **Ask the whole frontier at once** — numbered questions, each with your recommended answer. Plain text in your response; **never the AskUserQuestion tool** — this is a conversation, not a form.
2. **Collect until the round closes.** The user may answer in any order, across several messages. After each message, reply with only: a one-line interpretation per answer just given (so misreadings surface immediately), and the still-open numbers ("Still open: 3, 5"). No follow-ups, no new questions, no acting on answers yet — just gather.
3. An answer may **moot or reshape** a still-open question in the round — say so in the acknowledgment and drop or restate it. The user may also **park** a question; parked counts as closed for the round.
4. The round closes when every question is answered, mooted, or parked. Only then process the answers: settled decisions push the frontier outward and unblock what hung on them. Recompute the frontier and ask the next round.

## Rules

- **Facts vs decisions.** A *fact* findable in the codebase, the GDD, or the glossary is your job — dig it up while composing the round, never ask it. A question blocked on a fact you haven't dug up yet waits for a later round. The *decisions* are the user's — put each one to them and wait for their answer. Never answer a decision on the user's behalf, even when another skill runs this one inside a resolve-the-ticket frame (a grilling session that answers its own questions has broken the loop).
- The session is done when the frontier is empty: every branch of the design tree visited, nothing left silently assumed. Do not enact the plan until the user confirms shared understanding has been reached.
