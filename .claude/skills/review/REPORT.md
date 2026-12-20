# Review report format

```
# Code Review Report
**Scope:** <what was reviewed>
**Findings:** X critical, Y warnings, Z info

## CRITICAL
### [C1] <title>
**File:** `res://path/file.gd` lines XX-YY   **Category:** <category>
<1-5 line snippet>
**Issue:** ...   **Suggestion:** <concrete fix>

## WARNING   ([W1] ...)
## INFO      ([I1] ...)

## Spec (only with #<issue>)
- [ ] <criterion> - met / partial / missing (evidence: file:line)
- Scope creep: <behaviour the issue did not ask for, or "none">

## Summary
<overall health, top priorities>
```

| Severity | For |
| --- | --- |
| CRITICAL | Bugs, broken contracts, data-corruption risk |
| WARNING | Smells, pattern violations, refactors |
| INFO | Minor style |

- Keep the Spec axis apart from code-quality findings. Do not rank across them.
- Omit empty sections. Number findings in sequence.
