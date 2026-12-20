---
name: ubiquitous-language
description: "Extract the canonical game glossary from the GDD into design/ubiquitous-language.md and flag synonyms, ambiguities and undefined terms. Use after large GDD additions and before you write specs."
---

## Steps

1. Read `design/GDD.md`, each `design/sections/*.md`, and `design/ubiquitous-language.md` if it exists. Update its terms. Do not duplicate them.
2. Find domain terms: systems, entities, mechanics, UI and meta-game concepts, invented words. Group them by the GDD's own section areas.
3. Flag:
   - **Synonyms:** two words for one thing
   - **Ambiguities:** one word for different things
   - **Undefined:** used with no definition

   For each flag, recommend the canonical term and the term to retire.
4. Write `design/ubiquitous-language.md` in this format:

```markdown
# Ubiquitous language

*Canonical terminology. Use these exact terms in all design docs, specs, and code.*
*Last updated: [date]*

## [Domain Area]

| Term | Definition | Aliases to avoid |
|------|------------|-----------------|
| **[Term]** | [Definition] | [synonyms to retire] |

## Relationships

- [Term A] contains one or more [Term B]
- [Term C] is a type of [Term D]

## Flagged Ambiguities

- **[Term]**: [the ambiguity and recommendation]

## Example Usage

> [3–5 sentence dialogue with correct usage between designer and developer]
```

## Output

Report: number of terms, synonyms and ambiguities found with the recommendation, undefined terms that need a definition in the GDD.
