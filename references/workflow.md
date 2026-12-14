# Workflow — six-stage orchestration

[source: paper-review.skill §four-phase process (stages 2–5) + nature-review-studio workflow.md (stages 1, 6) + hci-paper-writing SKILL.md (preflight, privacy)]

Run all six stages for a full review. For a focused request, run the relevant
stages and state the scope explicitly. Keep evidence notes separate from final
prose throughout.

## Stage 1 — Preflight

1. Privacy gate from SKILL.md hard constraint #4. State local vs external.
2. If a Markdown/LaTeX/text manuscript is supplied and tool execution is
   available, run the local deterministic audit:
   ```
   python3 scripts/manuscript_audit.py <manuscript> --format markdown --strict \
       --bib <*.bib> [--rendered-text <refs.txt>]
   ```
   Pass the manuscript's `.bib` explicitly when it exists; `--rendered-text` is
   optional (a `.bbl` or `pdftotext`-extracted References section) and confirms
   layer-2 leaks reached the output. A non-zero `--strict` exit on a
   deterministic defect (including a `.bib` working-note field) is a **blocker**:
   fix it and re-audit before reviewing. Use all other findings as **leads, not
   verdicts**. It detects structure, strong claims, RQ/contribution markers,
   evidence markers, figure/table labels, unfinished text, and BibTeX render
   hygiene, entirely locally (no network).
   **Citation verification is two layers — both are mandatory:** identity and
   support (Stage 5, Crossref / primary sources) and render correctness (this
   stage: `.bib` working-note fields and venue+note concatenation in the
   rendered References). Completing only Stage 5 does NOT clear the citation
   audit. A `.bib` `note`/`annote`/`annotation` field or a venue+note glue in the
   References is a Major finding; never write "references verified / audit
   clean" while one is present or unverified.
   [source: 2026-12-05 wav-waiting bib-note leak — a `note` field printed into
   journal names by elsarticle-num.bst survived two full reviews]
3. Structural extraction: abstract / intro / methods / results / discussion /
   figures & tables / references. Mark `MISSING: <name>` silently. If a `.bbl`
   or extracted References text is available, scan it for note leaks per step 2.
4. Medical exclusion check (hard constraint #1). Stop if medical.

## Stage 2 — Frontier

Build the field map **independently of the paper's own novelty narrative**.
See `frontier-citations.md`. Produce a `frontier_<subfield>.md` note (this is an
evidence note, not a user-facing deliverable — share only in authorized context).

## Stage 3 — Claim–evidence analysis

1. Detect mainline (eye-tracking / gig / UAV / general) → load `mainline-routing.md`.
2. Name one primary contribution; keep the four axes separate.
3. For each contribution, assess four things [source: paper-review.skill Phase 2]:
   - **Novelty**: what differs from closest work? Similar terminology ≠ equivalence.
   - **Necessity**: does the benefit justify the added complexity (accuracy,
     compute, data, usability, scope together)?
   - **Support**: do tables, derivations, conditions support the stated claim?
   - **Isolation**: do ablations isolate the mechanism, or do architecture, data,
     and optimization change together?
4. Bind each material concern to a `claim_pointer` + `evidence_pointer`. Use
   exact table/figure/section references and numbers. For conceptual concerns,
   identify the assumption or derivation instead of forcing a numeric comparison.

## Stage 4 — Panel review

Load `method-lenses.md` and `reviewer-panel.md`. Select 2–5 role-separated
reviewers appropriate to the paper's contribution types and tradition. Do not
add generic reviewers whose checklists do not fit. Collect each reviewer's report
before synthesis; preserve disagreement. No acceptance probability.

**Isolation, executed (2026-12-14).** The panel used to be "role-separated" only
in wording: one context played every role, so every reviewer had already read the
others' conclusions and converged. Fix the execution, not the vocabulary:

1. If the environment exposes a subagent/delegation tool, spawn **one agent per
   reviewer**. Each agent receives only the shared intake and the manuscript. It
   must not receive another reviewer's report, the meta-review, or the chat
   history — write its prompt self-contained for exactly that reason.
2. Have each agent write its report to `verification/panel/<reviewer_id>.md`
   following the per-reviewer contract in `reviewer-panel.md`. Do not summarise
   inside the prompt; let the file be the artifact.
3. Read all panel files **only after all are written**, then synthesise. A
   disagreement that survives isolation is a finding; a disagreement produced by
   shared context is noise.
4. If no delegation tool exists, run the lenses sequentially and say so in the
   deliverable — `role-separated, not statistically independent`. Never describe
   a sequential simulation as multiple reviewers.
5. Cost discipline: 2–3 reviewers is the default; add a fourth only for
   human-subjects, sensitive data, or deployment, per `reviewer-panel.md`. A
   five-agent panel is reserved for a submission-blocking decision.

## Stage 5 — Verify

Load `frontier-citations.md` §Reference verification. Check every external
reference against a primary source. Omit unverifiable references and qualify
dependent critiques. Check that each material weakness has traceable evidence.

## Stage 6 — Silent QA → deliver

Write the draft Markdown deliverable per `output-contract.md`, then run the bound quantitative assistant (`exit 0`, local-only) before presenting it:

```bash
python3 scripts/assist_review.py --review <review.md> --manuscript <manuscript> [--bib <*.bib>] [--other-review <prev.md>]
```

Review its measurements for the silent adversarial checklist (`IR-12`: zero acceptance/score predictions, every decimal in the review matched in `<manuscript>` or marked `[unverified]`, panel independence disclosed, sibling overlap `<35%`), inline `claim_pointer` + `evidence_pointer` coverage (`HC-5`/`IR-9`), 5-facet closest-work contrasts (`IR-7`), and two-layer citation status (`HC-8`/`IR-13`). Fix any genuine defect in `<review.md>` — internal QA metrics, claim–evidence dumps, coverage notes, and decision hints never enter the deliverable itself (report them in chat only if the user asks).

## Failure handling

- Empty/unreadable manuscript → report error, do not produce a review.
- Conflicting user-provided reviewer report → note in chat, do not surface in file.
- Requested medical topic → stop per hard constraint #1.
- No independent ground truth for a UAV-swarm metric → refuse to review on those
  terms per `mainline-routing.md`.
