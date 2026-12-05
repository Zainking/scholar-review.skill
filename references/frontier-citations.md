# Frontier mapping and reference verification

[source: paper-review.skill SKILL.md Phases 1 & 4 + references/hallucination-patterns.md, condensed]

This module enforces the "建前沿 → 核引用" half of the workflow. Its central
principle: **a search snippet is a lead, not evidence for a technical claim.**

## Phase 1 — Build frontier knowledge

1. Map the subfield **independently of the paper's novelty narrative**. Use the
   available web search, browser, or scholarly tools. Start with 3–5 most
   relevant works, recent but retaining foundational methods. Include simpler or
   cheaper baselines that test the same claim.
2. Use primary sources: published papers, proceedings, author manuscripts,
   official benchmark documentation. Never fault authors for work published
   after their submission cutoff.
3. Compare results only after checking datasets, splits, metrics, supervision,
   compute, and evaluation protocols. Distinguish preprints from proceedings.
4. Save `frontier_<subfield>.md` with: scope + search date + submission cutoff,
   relevant methods with source links, comparable benchmark results and protocol
   differences, simpler baselines, unresolved problems, and coverage uncertainty.
5. **Never simulate a search from memory.** If external access is unavailable,
   build a provisional map from supplied sources, label the review as limited to
   them, and leave novelty unresolved.
6. Do not call a result state of the art unless evidence supports that scope.

## Phase 4 — Reference verification

Read every external reference against an accessible primary source. Three error
classes to check:

- **Identity errors**: plausible title with wrong authors, a similar paper
  confused with the intended one, or a fabricated title. Search the exact title,
  then inspect the original or an authoritative record; check full author list
  when using full-author style.
- **Publication errors**: preprints vs published versions can differ in title,
  year, authors, pagination. Confirm which version was read. Never fill missing
  pages or DOI from memory.
- **Support errors**: a real citation can still fail to support the criticism.
  Read the relevant method/experiment, check assumptions and evaluation protocol,
  and record where the supporting evidence appears. Similar names or benchmark
  labels do not establish equivalent contributions.

**Verification record** for each surviving reference (in frontier notes):
confirmed title/authors/status/venue/year; primary-source URL or stable ID with
access date; the section/result supporting the review claim; version differences
or unresolved ambiguity.

**Fail rule**: if a reference cannot be verified, omit it from the final review.
If a critique depends on it, remove or qualify the critique too — deleting the
citation must not leave an unsupported novelty accusation behind. Keep unresolved
leads in the notes, labeled `unverified`.

## Reference budget (default)

At most four external references in the final review, no minimum. Do not add
background citations merely to fill the section. Refer to works already in the
paper's bibliography by name and original reference number rather than duplicating.
A user- or venue-required citation format overrides this default.
