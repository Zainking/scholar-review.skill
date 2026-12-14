# Iron rules — the distilled reasoning core

Every rule carries its origin. These are the principles that survived translation
from three review traditions; they override habit and flourish when they conflict.

## The 13 rules

**IR-1.** **One primary contribution, four separate axes.** Name the primary
   contribution type before evaluating prose. Keep contribution form, research
   area, research tradition, and venue as four independent axes. Secondary
   contributions carry their own evidence requirements.
   [source: hci-paper-writing SKILL.md §Core Reasoning Rules 1]

**IR-2.** **Contribution ≠ activity.** A study is evidence; the knowledge it reveals or
   validates may be the contribution. Do not evaluate an experiment as if it were
   the contribution itself.
   [source: hci-paper-writing §Core Reasoning Rules 2]

**IR-3.** **Strong claims are bound.** Every strong claim maps to evidence, a citation,
   or a recommended weakening. No unbound claims survive.
   [source: hci-paper-writing §Core Reasoning Rules 3 + nature-review-studio review-axes.md §C]

**IR-4.** **Method follows tradition.** Evaluate methods by how the paper can legitimately
   know what it claims. Do not demand ablations of an interpretivist field study,
   or saturation of a controlled interaction-technique experiment.
   [source: hci-paper-writing method-lenses.md + reviewer-panel.md]

**IR-5.** **Contribution nouns are review contracts.** Do not call an artifact a
   framework, a checklist a theory, or a component combination a research gap
   unless the evidence satisfies that rubric.
   [source: hci-paper-writing §Core Reasoning Rules 9]

**IR-6.** **Retrieved work is a comparator, not ground truth.** Search proximity is a
   discovery aid, never evidence of novelty, quality, or likely acceptance.
   [source: hci-paper-writing §Core Reasoning Rules 8, 11]

**IR-7.** **Closest-work analysis is faceted.** Compare problem, claimed contribution,
   method, findings, and limitations separately. Include same-problem/different-method
   and same-method/different-problem contrasts rather than one generic neighbor list.
   [source: hci-paper-writing §Core Reasoning Rules 10]

**IR-8.** **Label epistemic status.** When the distinction could be unclear, mark a
   statement `Evidence`, `Inference`, or `Recommendation`.
   [source: hci-paper-writing §Core Reasoning Rules 7]

**IR-9.** **Evidence chain is inline, not dumped.** Each concern binds one
   `claim_pointer` (one-line paraphrase of the challenged claim) and one
   `evidence_pointer` (section / figure / table / page when verifiable).
   [source: nature-review-studio review-axes.md §C]

**IR-10.** **Role-only reviewers.** Reviewer labels are roles (`Methods Reviewer`,
    `Reproducibility Reviewer`), never names or bios. All names/emails/DOIs/ORCIDs
    are redacted from the deliverable.
    [source: nature-review-studio review-axes.md §D + adversarial-checklist.md §D]

**IR-11.** **Distinguish absence from failure.** A missing explanation is not a
    demonstrated flaw; absence of evidence is not evidence of failure. A small
    gain is not automatically trivial; a simpler method is not automatically
    better. Judge against stated goals and comparison uncertainty.
    [source: paper-review.skill SKILL.md §Phase 2]

**IR-12.** **Silent adversarial QA.** No fabricated fact (page/figure/p-value/n must be
    in the manuscript or marked `[unverified]`), no invented reviewer identity,
    no decision-prediction text, no status inflation, cross-review overlap < 35%.
    These checks run in the loop and never appear in the deliverable.
    [source: nature-review-studio adversarial-checklist.md §A–D]

**IR-13.** **Citation verification is two layers.** Identity/support (Crossref, Stage 5)
    and render correctness (BibTeX output, Stage 1) are independent gates. A
    `.bib` `note`/`annote`/`annotation` field, or venue+note concatenation in the
    rendered References, is a Major finding. Never report "audit clean" or
    "references verified" while such a defect is present or unchecked — passing
    the Crossref layer does not imply the render layer passed.
    [source: 2026-12-05 wav-waiting bib-note leak — elsarticle-num.bst appended
    six internal `note` fields onto journal names; two full reviews missed it]

## Script bindings (GATE vs ASSIST)

| Rule ID | Mode | Bound script & check |
|---|---|---|
| `HC-4` | ASSIST (`exit 0`) | `scripts/assist_review.py#HC-4` — local/external privacy scope line & PII/email/ORCID redaction scan |
| `HC-5` | ASSIST (`exit 0`) | `scripts/assist_review.py#HC-5` — per-concern manuscript section/figure/table/page/quote anchor ratio |
| `HC-8` / `IR-13` | GATE + ASSIST | `scripts/manuscript_audit.py --strict --bib` (Stage 1 gate) + `scripts/assist_review.py#HC-8` + `scripts/assist_review.py#IR-13` (Stage 6 two-layer coverage check) |
| `IR-3` | ASSIST (`exit 0`) | `scripts/assist_review.py#IR-3` — strong-claim critiques mapped to evidence/citation/weakening |
| `IR-7` | ASSIST (`exit 0`) | `scripts/assist_review.py#IR-7` — 5-facet closest-work comparison & same/different problem-method contrasts |
| `IR-8` | ASSIST (`exit 0`) | `scripts/assist_review.py#IR-8` — `Evidence` / `Inference` / `Recommendation` epistemic tag distribution |
| `IR-9` / `IR-10` | ASSIST (`exit 0`) | `scripts/assist_review.py#IR-9` — inline `claim_pointer` + `evidence_pointer` pairing & role-only reviewer headings |
| `IR-11` | ASSIST (`exit 0`) | `scripts/assist_review.py#IR-11` — absence-vs-failure wording calibration |
| `IR-12` | ASSIST (`exit 0`) | `scripts/assist_review.py#IR-12` — review-to-manuscript decimal cross-check, no acceptance/score prediction, panel independence note, `<35%` sibling-review overlap |
| `SKILL-8` | ASSIST (`exit 0`) | `scripts/assist_review.py#SKILL-8` — bilingual & meaning-preserving frontier search query markers |

### Script lifecycle (增 / 改 / 删 / 查)
- **增 (Create)**: When a new confirmed `HC-*` / `IR-*` rule enters this file, check the 3-question funnel (formally measurable without semantic judgement → zero-exception `GATE` vs LLM blind-spot `ASSIST`, else `HUMAN`). Every new `ASSIST` rule requires `@register("<ID>")` + `neg["<ID>"]` & `pos["<ID>"]` assertions in `scripts/assist_review.py --self-test` + a row in the table above.
- **改 (Runtime reporting vs maintenance)**: Never edit `manuscript_audit.py` or `assist_review.py` mid-review. Log `ASSIST` false positives/crashes via `python3 scripts/assist_review.py --report-issue --issue-rule <ID> --issue-kind <false_positive|false_negative|crash|drift> --repro "<snippet>"` (writes gitignored `.local/script-issues.jsonl`) and surface open tickets (`--list-issues`) in 1 line at handoff; stop and ask the user if a `GATE` misfires.
- **删 & 查 (Delete & Query)**: Unbind and physically delete `@register("<ID>")` when retiring a rule or when `>= 2` `false_positive` tickets trigger an `ASSIST` → `HUMAN` downgrade. Verify bijection via `assist_review.py --self-test` or `idea2paper/scripts/script_lifecycle.py audit`.

## Prohibited moves (all sources agree)

- Inventing faults to fill a quota; assuming a paper deserves rejection.
- "实验不充分 / 对比不全面" without naming the missing experiment and which
  conclusion it affects.
- Criticizing novelty without identifying the closest prior work and the actual
  delta in method, assumptions, or conditions.
- Citing from memory; a citation that cannot be verified is omitted, and any
  critique depending on it is dropped or qualified.
- Repeating the manuscript back as if it were a response.
- Turning Questions into a list of "please run another experiment" demands.
