# Response ledger — strategies, statuses, and the bounded band

[source: nature-review-studio response-axes.md (21 strategies, 8 statuses, failure modes) + hci-paper-writing rebuttal-and-revision (ledger)]

Use for `respond` mode and for the revision task table in full reviews.

## 21 response strategies (closed vocabulary)

Acknowledging/supplementing:
`acknowledge_and_correct`, `clarify_existing_content`, `add_textual_explanation`,
`add_reference`, `add_method_detail`, `add_statistical_analysis`,
`add_robustness_analysis`, `add_control`, `add_experiment`,
`add_validation_dataset`, `provide_data_or_code`

Limiting/adjusting:
`moderate_claim`, `change_terminology`, `restructure_figure`,
`move_content_to_supplement`, `withdraw_claim`

Declining/delegating:
`explain_infeasibility`, `respectfully_disagree`,
`request_editor_adjudication`, `defer_to_future_work`

Each reviewer comment gets exactly one strategy.

## 8 action statuses

`DONE` (only with revised MS or explicit user statement of completed work),
`DRAFTED`, `TODO_ANALYSIS`, `TODO_EXPERIMENT`, `TODO_TEXT`,
`TODO_AUTHOR_CONFIRM`, `NOT_FEASIBLE`, `PROPOSED_DISAGREEMENT`.

**Never mark `DONE` without a revised manuscript or an explicit user statement.**
If the user says "we already did X" but supplies no revised MS, flag `DRAFTED`
with a quiet inline note.

## Bounded revision band (replaces acceptance prediction)

Exactly one of these four, as the first line of the editor letter:

- `Major revision` — at least one Major concern not closable by text alone.
- `Accept with minor revisions` — all Major concerns closable by text/minor analyses.
- `Reject in present form` — core conclusion unsupported; needs a different study.
- `Cannot be assessed` — materials missing or unreadable.

These are deliberately coarser than any real decision letter. Never claim a verdict
that has not been earned; never add "likely accept" or scope-fit predictions.

## Revision task table (mandatory last block)

| ID | Reviewer | Concern | Strategy | Status | Input needed | Output | Blocks response? |
|---|---|---|---|---|---|---|---|

`Blocks response?` is `Yes` only for tasks the author must complete before a
credible resubmission.

## 10 failure modes to detect internally (silent)

1. Empty agreement — "we agree" with no action.
2. Decorative thanks — gratitude with no concession.
3. Status inflation — `DONE` without supporting material.
4. Repeat-the-manuscript — quoting text instead of addressing the concern.
5. Oversold experiment — claims a new experiment the revised MS lacks.
6. Hedge-without-action — "interesting point" with no follow-up.
7. Over-defensiveness — rhetoric without evidence.
8. Out-of-scope expansion — a major new study unrelated to the concern.
9. Lost sub-question — a multi-part comment answered only partly.
10. Status-symbol citation — a citation that does not support the claim.

Each may silently downgrade a strategy from `DRAFTED` to `TODO_AUTHOR_CONFIRM`.
None of these checks appear in the deliverable.

## Editor-letter anti-patterns

No "we have fully addressed all concerns". No decision predictions. No decorative
thank-you opening — the first sentence states the revision band.
