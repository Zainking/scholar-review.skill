# Output contract — Markdown only

[source: user instruction 2026-12-05 (Markdown-only) + nature-review-studio §Locked output contract (structure adapted)]

## Exactly one file

Produce exactly one `.md` deliverable in the user's output directory (or `outputs/`
in the working project when unspecified). No `.docx`, no companion files, no
separate frontier/QA/compliance report files. Name it descriptively, e.g.
`review_<case>_<YYYYMMDD>.md`. Do not overwrite an existing review without
authorization.

## Review structure

```markdown
# Review of <paper title or submission ID>

## Scope and limitations
<1–3 sentences: what was read, what sources were accessible, what could not be assessed>

## Summary
<2–4 factual sentences on task, method, claimed contribution — show understanding, no endorsement>

## Strengths
<concrete merits with their evidence; credit negative results, careful controls,
accessible resources, simpler formulations when warranted>

## Reviewer A — <Role>
**Overall.** <60–120 words: significance + headline concerns>

**Major concerns**
1. <short heading> — <body with inline claim_pointer + evidence_pointer>
2. ...

**Minor concerns**
1. ...

**Confidence:** high | medium | low

## Reviewer B — <Role>
...

## Cross-review consensus
Cc.1 — <description> | raised by: Reviewer A, B | axis: <axis> | severity: major
<1–3 sentence rationale>

## Revision band
<one of the four bounded bands>

## Revision task table
| ID | Reviewer | Concern | Strategy | Status | Input needed | Output | Blocks response? |
...
```

## Respond structure

Same shell, but inside each Major/Minor block include: paraphrased reviewer
concern (≤30 words) → proposed reply → evidence already in manuscript with
pointer → revised-MS pointer if supplied → structured argument if proposing
disagreement → status, confidence, follow-up risk. Editor letter first (band +
1–4 paragraphs + `Sincerely,` + `[Authors]`).

## What must NOT appear in the file

- Preamble explaining that this is a multi-perspective review.
- Compliance / coverage / claim–evidence-map / adversarial-check / divergence /
  severity-change / editor-decision blocks. These run silently and stay in chat
  only if the user asks.
- Acceptance probabilities, scores (unless verified rubric + explicit request),
  "likely accept/reject", scope-fit verdicts.
- Real reviewer names, author identities, emails, DOIs, ORCIDs, grant numbers —
  redact with `[REDACTED]`.
- Markdown artifacts inside body text beyond the structural headings/tables above.

## Language

Follow the language of the user's request unless explicitly overridden. Chinese
requests return Chinese reviews; English requests return English reviews. Keep
technical terms (p-value, n=, Figure, KEV, EPSS, AUC etc.) in English.

## Citation-audit disclosure

In the Scope and limitations section, state the outcome of **both** citation
layers: identity/support verification (Stage 5) and BibTeX render hygiene
(Stage 1). If any `.bib` working-note field (`note` / `annote` / `annotation`) or
venue+note concatenation was found — or if the `.bib` / rendered References could
not be checked — disclose it there and carry it as at least a Major concern in a
reviewer block. The phrases "references verified" and "audit clean" are forbidden
while a layer-2 defect is present, unresolved, or unverified.

## Delivery check

Before finishing: confirm the file exists, report its absolute path, and state only
the checks actually performed. If sources were incomplete or unverifiable, say so
in the Scope section rather than silently.
