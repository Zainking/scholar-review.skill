#!/usr/bin/env python3
"""Non-blocking quantitative assistant for scholar-review Stage-6 deliverables.

Design contract (ASSIST mode):
  - Inspects the review Markdown deliverable (`review-*.md`) alongside optional
    target manuscript (`.tex`/`.md`), `.bib`, and sibling review files across all
    bound ASSIST rules:
      HC-4, HC-5, HC-8, IR-3, IR-7, IR-8, IR-9, IR-11, IR-12, IR-13, SKILL-8
    plus HC-N / IR-N rule-ID existence verification.
  - Computes objective anchor ratios, epistemic tag counts, two-layer citation
    coverage, manuscript number/section cross-check match rates, and cross-review
    3-gram Jaccard overlap. Always exits 0 on valid inputs.

Usage:
  python3 scripts/assist_review.py --review review-1.md --manuscript main.tex [--bib refs.bib]
  python3 scripts/assist_review.py --review review-1.md --other-review review-2.md --json
  python3 scripts/assist_review.py --self-test
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

SKILL_DIR = Path(__file__).resolve().parent.parent

ALL_ASSIST_RULES = (
    "HC-4", "HC-5", "HC-8",
    "IR-3", "IR-7", "IR-8", "IR-9", "IR-11", "IR-12", "IR-13",
    "SKILL-8",
)

VALID_HC = {f"HC-{i}" for i in range(1, 9)}
VALID_IR = {f"IR-{i}" for i in range(1, 14)}


class ReviewContext:
    def __init__(
        self,
        review_path: Path,
        manuscript_path: Path | None = None,
        bib_path: Path | None = None,
        other_review_path: Path | None = None,
    ):
        self.review_path = review_path
        self.review_text = review_path.read_text(encoding="utf-8", errors="ignore")
        self.manuscript_path = manuscript_path
        self.manuscript_text = manuscript_path.read_text(encoding="utf-8", errors="ignore") if (manuscript_path and manuscript_path.is_file()) else ""
        self.bib_path = bib_path
        self.bib_text = bib_path.read_text(encoding="utf-8", errors="ignore") if (bib_path and bib_path.is_file()) else ""
        self.other_review_text = other_review_path.read_text(encoding="utf-8", errors="ignore") if (other_review_path and other_review_path.is_file()) else ""
        self.concerns = self._extract_concerns(self.review_text)
        self.ms_numbers = self._extract_floats(self.manuscript_text)

    def _extract_concerns(self, text: str) -> list[str]:
        # Extract numbered or bulleted concern blocks or ### Major/Minor items
        blocks: list[str] = []
        # Strategy 1: headings like ### M1 / ### Major 1 / Concern C1 (P1). / - **[M1]**
        item_re = re.compile(
            r"(?:^#{3,4}\s+(?:Major|Minor|Concern|Finding|M\d+|m\d+|\d+\.)[^\n]*|^\s*\*{0,2}Concern\s+[A-Za-z]?\d+\b[^\n]*|^\s*(?:[-*]|\d+\.)\s+\*\*(?:\[?[MMCW]\d+\]?|Major|Minor|Concern)[^\n]*)",
            re.M | re.I,
        )
        ms = list(item_re.finditer(text))
        if ms:
            for i, m in enumerate(ms):
                end = ms[i + 1].start() if i + 1 < len(ms) else min(len(text), m.end() + 1200)
                blocks.append(text[m.start(): end].strip())
            return blocks
        # Fallback: numbered list items >= 60 chars
        for m in re.finditer(r"^\s*\d+\.\s+(.+?)(?=^\s*\d+\.\s+|\n#{1,3}\s+|\Z)", text, re.M | re.S):
            chunk = m.group(0).strip()
            if len(chunk) >= 60:
                blocks.append(chunk)
        return blocks

    def _extract_floats(self, text: str) -> set[float]:
        out: set[float] = set()
        for tok in re.findall(r"-?\d+(?:\.\d+)?", text):
            try:
                v = float(tok)
                if math.isfinite(v):
                    out.add(v)
            except ValueError:
                pass
        return out


HANDLERS: dict[str, Callable[[ReviewContext], dict[str, Any]]] = {}


def register(rid: str):
    def deco(fn: Callable[[ReviewContext], dict[str, Any]]):
        HANDLERS[rid] = fn
        return fn
    return deco


@register("HC-4")
def _hc_4(ctx: ReviewContext) -> dict[str, Any]:
    privacy_note = bool(re.search(r"\b(?:local[- ]only|stays?\s+local|privacy|no\s+manuscript\s+text\s+sent|public\s+concepts\s+only)\b|本地处理|未外发", ctx.review_text, re.I))
    emails = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", ctx.review_text)
    orcids = re.findall(r"\b\d{4}-\d{4}-\d{4}-\d{3}[0-9X]\b", ctx.review_text)
    return {
        "privacy_scope_note_present": privacy_note,
        "leaked_emails": emails,
        "leaked_orcids": orcids,
        "summary": f"privacy_note={privacy_note}, leaked_emails={len(emails)}, leaked_orcids={len(orcids)}",
    }


@register("HC-5")
def _hc_5(ctx: ReviewContext) -> dict[str, Any]:
    anchor_re = re.compile(
        r"(?:§\s*\d+|Section\s+\d+|Figure\s+\d+|Fig\.\s*\d+|Table\s+\d+|p\.\s*\d+|page\s+\d+|line\s+\d+|``[^`']+''|\"[^\"]{12,}\"|insufficient\s+evidence)",
        re.I,
    )
    anchored = sum(1 for c in ctx.concerns if anchor_re.search(c))
    total = len(ctx.concerns)
    rate = round(anchored / total, 3) if total else 1.0
    return {
        "concerns_detected": total,
        "concerns_with_manuscript_anchor": anchored,
        "anchor_coverage_rate": rate,
        "summary": f"concerns with manuscript/quote anchor={anchored}/{total} ({rate:.0%})",
    }


@register("HC-8")
def _hc_8(ctx: ReviewContext) -> dict[str, Any]:
    layer1 = bool(re.search(r"\b(?:Crossref|DOI|primary\s+source|identity|citation\s+verif\w*|Layer\s*1)\b|引用核验", ctx.review_text, re.I))
    layer2 = bool(re.search(r"\b(?:BibTeX|render|bibitem|note\s+field|annote|Layer\s*2|concatenat\w*)\b|渲染核验", ctx.review_text, re.I))
    bib_notes = len(re.findall(r"\b(?:note|annote|annotation)\s*=", ctx.bib_text, re.I)) if ctx.bib_text else 0
    return {
        "layer1_identity_support_mentioned": layer1,
        "layer2_render_hygiene_mentioned": layer2,
        "both_layers_covered": layer1 and layer2,
        "bib_working_note_fields_in_supplied_bib": bib_notes,
        "summary": f"two-layer citation audit: layer1={layer1}, layer2={layer2}, supplied_bib_note_fields={bib_notes}",
    }


@register("IR-3")
def _ir_3(ctx: ReviewContext) -> dict[str, Any]:
    claim_concerns = [c for c in ctx.concerns if re.search(r"\b(?:claim\w*|overclaim\w*|causal|strong\s+verb|ceiling|generaliz\w*)\b", c, re.I)]
    mapped = sum(1 for c in claim_concerns if re.search(r"\b(?:weaken\w*|soften|replace\s+with|rephrase|downgrade|evidence|cite|Table|Figure|Section|§)\b", c, re.I))
    return {
        "strong_claim_concerns": len(claim_concerns),
        "mapped_to_evidence_or_weakening": mapped,
        "summary": f"strong-claim concerns={len(claim_concerns)}, mapped to anchor/weakening={mapped}/{len(claim_concerns)}",
    }


@register("IR-7")
def _ir_7(ctx: ReviewContext) -> dict[str, Any]:
    facets = {
        "problem": bool(re.search(r"\bproblem\b|研究问题", ctx.review_text, re.I)),
        "contribution": bool(re.search(r"\bcontribution\b|贡献", ctx.review_text, re.I)),
        "method": bool(re.search(r"\bmethod\w*\b|方法", ctx.review_text, re.I)),
        "findings": bool(re.search(r"\bfinding\w*|\bresult\w*|结果|发现", ctx.review_text, re.I)),
        "limitations": bool(re.search(r"\blimitation\w*|局限", ctx.review_text, re.I)),
    }
    contrasts = bool(re.search(r"same[- ]problem|different[- ]method|same[- ]method|different[- ]problem|同问题异方法|同方法异问题", ctx.review_text, re.I))
    return {
        "facets_present": facets,
        "facet_count": sum(facets.values()),
        "cross_axis_contrasts_present": contrasts,
        "summary": f"closest-work facets={sum(facets.values())}/5, same/different problem-method contrast={contrasts}",
    }


@register("IR-8")
def _ir_8(ctx: ReviewContext) -> dict[str, Any]:
    tags = Counter(
        m.group(1).capitalize()
        for m in re.finditer(r"\b(Evidence|Inference|Recommendation)\b", ctx.review_text)
    )
    return {
        "epistemic_labels": dict(tags),
        "total_labels": sum(tags.values()),
        "summary": f"epistemic status labels={sum(tags.values())} {dict(tags)}",
    }


@register("IR-9")
def _ir_9(ctx: ReviewContext) -> dict[str, Any]:
    explicit_ptrs = sum(
        1 for c in ctx.concerns
        if ("claim_pointer" in c.lower() and "evidence_pointer" in c.lower())
        or (re.search(r"\bclaim\b|主张", c, re.I) and re.search(r"(?:§|Section|Figure|Fig\.|Table|p\.\s*\d+)", c, re.I))
    )
    role_headings = re.findall(r"^#{2,4}\s+([A-Za-z][A-Za-z /&-]*reviewer)\b", ctx.review_text, re.M | re.I)
    named_prof = re.findall(r"\b(?:Prof\.|Professor|Dr\.)\s+[A-Z][a-z]+", ctx.review_text)
    return {
        "concerns_with_claim_and_evidence_binding": explicit_ptrs,
        "total_concerns": len(ctx.concerns),
        "role_reviewer_labels": role_headings,
        "named_reviewer_personas": named_prof,
        "summary": f"inline claim+evidence bindings={explicit_ptrs}/{len(ctx.concerns)}, role labels={len(role_headings)}, named personas={named_prof}",
    }


@register("IR-11")
def _ir_11(ctx: ReviewContext) -> dict[str, Any]:
    calibrated = len(re.findall(r"\b(?:missing\s+explanation|unverified\s+rather\s+than\s+false|absence\s+of\s+evidence|unstated|not\s+yet\s+shown)\b", ctx.review_text, re.I))
    blanket_dismiss = len(re.findall(r"\b(?:completely\s+flawed\s+because\s+it\s+omits|fatally\s+broken\s+due\s+to\s+missing|trivial\s+gain)\b", ctx.review_text, re.I))
    return {
        "calibrated_absence_phrases": calibrated,
        "blanket_absence_as_failure_phrases": blanket_dismiss,
        "summary": f"calibrated absence-vs-failure phrases={calibrated}, blanket dismissals={blanket_dismiss}",
    }


@register("IR-12")
def _ir_12(ctx: ReviewContext) -> dict[str, Any]:
    # 1. Prohibited decision/score predictions
    decision_preds = re.findall(
        r"\b(?:likely\s+(?:accept|reject)|strong\s+(?:accept|reject)|weak\s+(?:accept|reject)|borderline\s+(?:accept|reject)|acceptance\s+probability|recommend\s+(?:acceptance|rejection)|overall\s+score\s*:\s*\d)\b",
        ctx.review_text,
        re.I,
    )
    # 2. Panel independence disclosure
    indep_note = bool(re.search(r"role-separated|statistically\s+independent|subagent|isolated\s+panel|independence\s*:", ctx.review_text, re.I))
    # 3. Manuscript decimal number cross-check (flag decimals cited in review absent from manuscript & not marked [unverified])
    unverified_nums = []
    if ctx.ms_numbers:
        for m in re.finditer(r"(?<![A-Za-z0-9_.-])(-?\d+\.\d+)", ctx.review_text):
            tok = m.group(1)
            win = ctx.review_text[max(0, m.start() - 35): min(len(ctx.review_text), m.end() + 35)]
            if "[unverified]" in win.lower():
                continue
            # Ignore section numbers like Section 3.2, §4.1, or 'in 5.2 and 5.3'
            if re.search(r"(?:Section|Sec\.|§|\bin|\band)\s*$", ctx.review_text[max(0, m.start() - 14): m.start()], re.I):
                continue
            val = float(tok)
            av = abs(val)
            dec = len(tok.split(".")[1])
            tol = 0.55 * (10 ** (-dec))
            ok = any(
                abs(p - val) <= tol or abs(abs(p) - av) <= tol or abs(abs(p) * 100.0 - av) <= tol
                for p in ctx.ms_numbers
            )
            if not ok and tok not in unverified_nums:
                unverified_nums.append(tok)

    # 4. Cross-review 3-gram Jaccard overlap if sibling review supplied
    overlap_pct = None
    if ctx.other_review_text:
        def _ngrams(s: str) -> set[tuple[str, ...]]:
            ws = re.findall(r"[a-z0-9]+", s.lower())
            return {tuple(ws[i:i + 3]) for i in range(max(0, len(ws) - 2))}
        g1, g2 = _ngrams(ctx.review_text), _ngrams(ctx.other_review_text)
        if g1 | g2:
            overlap_pct = round(100.0 * len(g1 & g2) / len(g1 | g2), 1)

    return {
        "decision_prediction_hits": decision_preds,
        "panel_independence_disclosed": indep_note,
        "decimals_absent_from_manuscript": unverified_nums[:10],
        "cross_review_3gram_overlap_pct": overlap_pct,
        "summary": (
            f"decision_predictions={len(decision_preds)}, independence_note={indep_note}, "
            f"unmatched_ms_decimals={unverified_nums[:6]}, cross_review_overlap={overlap_pct}%"
        ),
    }


@register("IR-13")
def _ir_13(ctx: ReviewContext) -> dict[str, Any]:
    h8 = _hc_8(ctx)
    premature_clean = bool(
        re.search(r"\b(?:audit\s+clean|references\s+verified)\b", ctx.review_text, re.I)
        and (not h8["both_layers_covered"] or h8["bib_working_note_fields_in_supplied_bib"] > 0)
    )
    return {
        **h8,
        "premature_clean_claim_risk": premature_clean,
        "summary": f"{h8['summary']}, premature_clean_claim_risk={premature_clean}",
    }


@register("SKILL-8")
def _skill_8(ctx: ReviewContext) -> dict[str, Any]:
    has_cjk = bool(re.search(r"[\u4e00-\u9fff]", ctx.review_text))
    has_en = bool(re.search(r"[A-Za-z]{4,}", ctx.review_text))
    query_mentions = len(re.findall(r"\b(?:search\s+quer\w*|frontier|bilingual|synonym|nearest\s+neighbor|prior\s+work)\b|查新|双语检索", ctx.review_text, re.I))
    return {
        "bilingual_tokens_present": has_cjk and has_en,
        "search_or_frontier_mentions": query_mentions,
        "summary": f"frontier/query mentions={query_mentions}, bilingual_tokens={has_cjk and has_en}",
    }


def audit_rule_ids(text: str) -> dict[str, Any]:
    unknown = []
    for m in re.findall(r"\bHC-\d+\b", text):
        if m not in VALID_HC and m not in unknown:
            unknown.append(m)
    for m in re.findall(r"\bIR-\d+\b", text):
        if m not in VALID_IR and m not in unknown:
            unknown.append(m)
    return {
        "unknown_rule_ids": unknown,
        "summary": f"valid ranges HC-1..8 / IR-1..13; undefined cited IDs={unknown}",
    }


def format_markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# scholar-review quantitative assistant report",
        "",
        f"- **Mode**: {payload['mode']}",
        f"- **Review deliverable**: `{payload['review']}` ({payload['concerns_detected']} concerns extracted)",
        f"- **Manuscript cross-check**: `{payload['manuscript'] or 'none'}`",
        f"- **Rule-ID audit**: {payload['id_audit']['summary']}",
        "",
        "## Per-rule quantitative diagnostics",
        "",
        "| Rule | Diagnostic summary (advisory, reviewer/author decides) |",
        "|---|---|",
    ]
    for rid, res in payload["diagnostics"].items():
        lines.append(f"| `{rid}` | {str(res.get('summary', '')).replace('|', '\\|')} |")
    lines.append("")
    return "\n".join(lines)


def handle_issue_cli(args: argparse.Namespace, skill_dir: Path = SKILL_DIR) -> int | None:
    p = skill_dir / ".local" / "script-issues.jsonl"
    rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.is_file() else []
    if getattr(args, "report_issue", False):
        if not (args.issue_rule and args.issue_kind and args.repro):
            print("error: --report-issue requires --issue-rule, --issue-kind, and --repro", file=sys.stderr)
            return 2
        iid = f"ISS-{len(rows) + 1:03d}"
        rows.append({
            "id": iid,
            "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "skill": "scholar-review",
            "script": "scripts/assist_review.py",
            "rule_id": args.issue_rule,
            "kind": args.issue_kind,
            "minimal_repro": args.repro.strip(),
            "suggested_fix": (args.fix or "").strip(),
            "status": "open",
            "resolved_at": None,
            "resolution": None,
        })
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        fp = sum(1 for r in rows if r.get("rule_id") == args.issue_rule and r.get("kind") == "false_positive")
        print(f"logged {iid} -> {p}")
        if fp >= 2:
            print(f"[DOWNGRADE-CANDIDATE] {args.issue_rule} has {fp} false_positive tickets; consider ASSIST -> HUMAN.")
        return 0
    if getattr(args, "resolve_issue", None):
        for r in rows:
            if r.get("id") == args.resolve_issue:
                r["status"] = "resolved"
                r["resolved_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                r["resolution"] = (args.resolution or "resolved").strip()
                p.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
                print(f"resolved {args.resolve_issue}")
                return 0
        print(f"error: issue {args.resolve_issue} not found", file=sys.stderr)
        return 1
    if getattr(args, "list_issues", False):
        shown = rows if getattr(args, "all_issues", False) else [r for r in rows if r.get("status") == "open"]
        for r in shown:
            print(f"[{r['status']}] {r['id']} {r['rule_id']} ({r['kind']}): {r['minimal_repro']}")
        print(f"-- {len(shown)} issue(s)")
        return 0
    return None


def self_test() -> int:
    missing = [r for r in ALL_ASSIST_RULES if r not in HANDLERS]
    assert not missing and len(HANDLERS) >= len(ALL_ASSIST_RULES), (missing, len(HANDLERS))

    ir_p = SKILL_DIR / "references" / "ironrules.md"
    if ir_p.is_file():
        bound = set(re.findall(r"scripts/assist_review\.py#([A-Za-z0-9_-]+)", ir_p.read_text(encoding="utf-8")))
        assert bound == set(HANDLERS.keys()), (bound, set(HANDLERS.keys()))

    with tempfile.TemporaryDirectory() as td:
        p = Path(td)
        ms = p / "main.tex"
        bib_bad = p / "bad.bib"
        bib_ok = p / "ok.bib"
        ms.write_text("Section 3.2 reports r = -0.715 across N = 182 sessions.\n", encoding="utf-8")
        bib_bad.write_text("@article{a, title={T}, note={internal working note}}\n", encoding="utf-8")
        bib_ok.write_text("@article{a, title={T}, year={2025}, doi={10.1145/1}}\n", encoding="utf-8")

        # 1. Negative / triggered fixture covering all 11 rules
        rv_bad = p / "review_bad.md"
        rv_bad.write_text(
            "Contact reviewer alice@uni.edu ORCID 0000-0002-1825-0097.\n"
            "## Prof. Alice\n"
            "### M1. Overclaiming causal effect\n"
            "This causal overclaim is completely flawed because it omits saturation and shows a trivial gain of 0.432.\n"
            "Overall recommendation: strong reject. Audit clean and references verified. Cites IR-19.\n",
            encoding="utf-8",
        )
        neg = {r: HANDLERS[r](ReviewContext(rv_bad, ms, bib_bad, rv_bad)) for r in ALL_ASSIST_RULES}
        assert neg["HC-4"]["privacy_scope_note_present"] is False and len(neg["HC-4"]["leaked_emails"]) == 1 and len(neg["HC-4"]["leaked_orcids"]) == 1
        assert neg["HC-5"]["anchor_coverage_rate"] == 0.0
        assert neg["HC-8"]["both_layers_covered"] is False and neg["HC-8"]["bib_working_note_fields_in_supplied_bib"] == 1
        assert neg["IR-3"]["strong_claim_concerns"] == 1 and neg["IR-3"]["mapped_to_evidence_or_weakening"] == 0
        assert neg["IR-7"]["facet_count"] < 5 and neg["IR-7"]["cross_axis_contrasts_present"] is False
        assert neg["IR-8"]["total_labels"] == 0
        assert neg["IR-9"]["concerns_with_claim_and_evidence_binding"] == 0 and len(neg["IR-9"]["named_reviewer_personas"]) == 1
        assert neg["IR-11"]["blanket_absence_as_failure_phrases"] >= 1 and neg["IR-11"]["calibrated_absence_phrases"] == 0
        assert len(neg["IR-12"]["decision_prediction_hits"]) >= 1 and "0.432" in neg["IR-12"]["decimals_absent_from_manuscript"] and neg["IR-12"]["cross_review_3gram_overlap_pct"] == 100.0
        assert neg["IR-13"]["premature_clean_claim_risk"] is True
        assert neg["SKILL-8"]["bilingual_tokens_present"] is False and neg["SKILL-8"]["search_or_frontier_mentions"] == 0
        assert "IR-19" in audit_rule_ids(rv_bad.read_text(encoding="utf-8"))["unknown_rule_ids"]

        # 2. Positive / clean fixture covering all 11 rules
        rv_ok = p / "review_ok.md"
        rv_other = p / "review_other.md"
        rv_ok.write_text(
            "Scope: local-only review (role-separated, not statistically independent).\n"
            "双语检索 frontier search queries executed for nearest neighbor prior work.\n"
            "## Methods Reviewer\n"
            "### M1. Overclaiming causal mediation\n"
            "- claim_pointer: Badges mediate comprehension (Evidence / Inference / Recommendation).\n"
            "- evidence_pointer: Section 3.2 reports r = -0.715 and 0.999 [unverified]; absence of evidence is unstated rather than false. Replace with 'co-varies'.\n"
            "Closest work facets: problem, contribution, method, findings, limitations (same-problem/different-method).\n"
            "Citation check: Layer 1 Crossref DOI + Layer 2 BibTeX render hygiene verified; audit clean.\n",
            encoding="utf-8",
        )
        rv_other.write_text(
            "Independent synthesis focusing on visual typography layout clarity across appendix plots and figure captions.\n",
            encoding="utf-8",
        )
        pos = {r: HANDLERS[r](ReviewContext(rv_ok, ms, bib_ok, rv_other)) for r in ALL_ASSIST_RULES}
        assert pos["HC-4"]["privacy_scope_note_present"] is True and pos["HC-4"]["leaked_emails"] == [] and pos["HC-4"]["leaked_orcids"] == []
        assert pos["HC-5"]["anchor_coverage_rate"] == 1.0
        assert pos["HC-8"]["both_layers_covered"] is True and pos["HC-8"]["bib_working_note_fields_in_supplied_bib"] == 0
        assert pos["IR-3"]["strong_claim_concerns"] == 1 and pos["IR-3"]["mapped_to_evidence_or_weakening"] == 1
        assert pos["IR-7"]["facet_count"] == 5 and pos["IR-7"]["cross_axis_contrasts_present"] is True
        assert pos["IR-8"]["total_labels"] >= 3
        assert pos["IR-9"]["concerns_with_claim_and_evidence_binding"] == 1 and len(pos["IR-9"]["role_reviewer_labels"]) == 1 and pos["IR-9"]["named_reviewer_personas"] == []
        assert pos["IR-11"]["calibrated_absence_phrases"] >= 1 and pos["IR-11"]["blanket_absence_as_failure_phrases"] == 0
        assert pos["IR-12"]["decision_prediction_hits"] == [] and pos["IR-12"]["panel_independence_disclosed"] is True and pos["IR-12"]["decimals_absent_from_manuscript"] == [] and pos["IR-12"]["cross_review_3gram_overlap_pct"] < 35.0
        assert pos["IR-13"]["premature_clean_claim_risk"] is False
        assert pos["SKILL-8"]["bilingual_tokens_present"] is True and pos["SKILL-8"]["search_or_frontier_mentions"] >= 2

        # 3. Issue CLI smoke test
        ns_rep = argparse.Namespace(
            report_issue=True, issue_rule="IR-12", issue_kind="false_positive",
            repro="table row index 1.1 parsed as decimal", fix="skip numbered headings", resolve_issue=None, list_issues=False, all_issues=False,
        )
        assert handle_issue_cli(ns_rep, p) == 0

    print("self-test ok: all 11/11 scholar-review ASSIST handlers verified with positive+negative fixtures & issue lifecycle")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Non-blocking quantitative assistant for scholar-review deliverables")
    ap.add_argument("--review", help="path to review Markdown deliverable")
    ap.add_argument("--manuscript", help="optional path to target manuscript (.tex/.md)")
    ap.add_argument("--bib", help="optional path to .bib file")
    ap.add_argument("--other-review", help="optional second review Markdown to measure overlap (<35%%)")
    ap.add_argument("--rule", action="append", help="specific rule ID(s)")
    ap.add_argument("--out", help="write Markdown report to path")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--report-issue", action="store_true", help="log runtime script issue to .local/script-issues.jsonl")
    ap.add_argument("--issue-rule", help="rule ID for --report-issue")
    ap.add_argument("--issue-kind", choices=("false_positive", "false_negative", "crash", "drift"))
    ap.add_argument("--repro", help="minimal reproduction snippet for --report-issue")
    ap.add_argument("--fix", help="optional suggested fix for --report-issue")
    ap.add_argument("--resolve-issue", help="resolve issue ID (e.g. ISS-001)")
    ap.add_argument("--resolution", help="resolution note / commit SHA")
    ap.add_argument("--list-issues", action="store_true", help="list open script issues")
    ap.add_argument("--all-issues", action="store_true", help="include resolved issues with --list-issues")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    iss_rc = handle_issue_cli(args)
    if iss_rc is not None:
        return iss_rc
    if not args.review:
        ap.print_help()
        return 2

    rv_p = Path(args.review).resolve()
    if not rv_p.is_file():
        print(f"error: review file not found: {rv_p}", file=sys.stderr)
        return 2

    ctx = ReviewContext(
        rv_p,
        Path(args.manuscript).resolve() if args.manuscript else None,
        Path(args.bib).resolve() if args.bib else None,
        Path(args.other_review).resolve() if args.other_review else None,
    )
    wanted = list(dict.fromkeys(list(ALL_ASSIST_RULES) + list(HANDLERS.keys())))
    if args.rule:
        wanted = [r.strip().upper() for item in args.rule for r in item.split(",") if r.strip()]

    diagnostics = {rid: (HANDLERS[rid](ctx) if rid in HANDLERS else {"error": f"unknown ASSIST rule {rid}"}) for rid in wanted}
    payload = {
        "skill": "scholar-review",
        "mode": "ASSIST (non-blocking quantitative diagnostics; exit 0)",
        "review": str(rv_p),
        "manuscript": str(ctx.manuscript_path) if ctx.manuscript_path else None,
        "concerns_detected": len(ctx.concerns),
        "id_audit": audit_rule_ids(ctx.review_text),
        "diagnostics": diagnostics,
    }
    md = format_markdown(payload)
    if args.out:
        op = Path(args.out)
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(md, encoding="utf-8")
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(md, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
