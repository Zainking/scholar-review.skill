# Reviewer panel — role separation and meta-review

[source: hci-paper-writing references/reviewer-panel.md + nature-review-studio review-axes.md §B/D/E]

The goal is to expose instability across justified readings, **not** to manufacture
consensus or imitate a program-committee decision.

## Independence boundary

When the platform and user permit independent agents, give each reviewer only the
shared intake and manuscript; collect reports before synthesis, and do not show
one reviewer's conclusion to another. When independent execution is unavailable,
run the lenses sequentially and say so: role-separated but **not statistically
independent**. Never describe sequential simulation as multiple human reviewers.

## Core panel (2–5 reviewers)

1. **Contribution reviewer** — thesis, originality, significance, closest-work
   positioning, and whether contribution nouns are earned.
2. **Method-tradition reviewer** — fit among claims, context, population,
   artifact, method, analysis, and epistemic tradition.
3. **Reader / venue reviewer** — contribution recoverability, narrative, figures,
   track fit, presentation risk.

Add a **reproducibility & statistics reviewer** for experimental/measurement work
(seeds, baselines, confounds, rival explanations, code/data availability).
Add an **ethics / accessibility / deployment reviewer** when human subjects,
sensitive data, disability, vulnerable groups, automated decisions, or real-world
deployment are involved. Add a domain expert only when the domain is material to
validity.

**Do not add generic reviewers whose checklists do not fit the paper.** No
ablation demands on interpretivist field studies; no saturation demands on
controlled technique experiments.

## Per-reviewer contract

```text
reviewer_id:
lens and relevant expertise:
artifacts read:
one-sentence interpretation of the paper:
strongest defensible contribution:
major concerns:
  - concern_id:
    claim_pointer:
    evidence_pointer:
    consequence:
    severity: blocking / major / moderate / minor
    repair or decision-changing evidence:
missing information:
champion sentence:
killer concern:
confidence boundary:
```

Every concern must cite manuscript evidence or say `insufficient evidence` and
name what is missing. No acceptance probability. Reproduce a venue score only
when the user asks and the current official form has been verified.

## Meta-review

Synthesize **by concern, not by averaging reviewer sentiment**:

| Concern | Reviewers | Shared evidence | Disagreement | Severity | Repair | Verification |
|---|---|---|---|---|---|---|

Then report: stable strengths surviving skeptical lenses; stable risks found by
more than one lens; lens-specific risks that must not be averaged away;
disagreements caused by different readings or standards; missing evidence
blocking resolution; the next three highest-leverage actions.

An identical concern can lead to different recommendations because readers expect
different repairs — state that hinge rather than reporting who is more positive.
**Agreement is evidence a reading is stable under this panel, not proof the claim
is true or that venue reviewers will agree.**

## Cross-review consensus

Only concerns raised by ≥2 reviewers enter the consensus block, formatted as:
`Cc.N — description | raised by: Reviewer X, Y | axis: <axis> | severity: major`
plus a 1–3 sentence rationale. Keep cross-review overlap under 35% (silent check).
Do not emit divergence, severity-escalation, or editor-decision blocks.
