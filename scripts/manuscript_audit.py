#!/usr/bin/env python3
"""Local, deterministic preflight for HCI manuscripts.

This script makes no network requests and does not modify the input file. Its
findings are review leads, not judgments about research quality.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any
from xml.etree import ElementTree


STRONG_CLAIMS = {
    "trust": r"\btrust(?:ed|ing|worthy)?\b",
    "understanding": r"\bunderstand(?:s|ing|able)?\b|\bcomprehension\b",
    "usability": r"\busab(?:le|ility)\b",
    "usefulness": r"\buseful(?:ness)?\b|\butility\b",
    "interpretability": r"\binterpretab(?:le|ility)\b|\bexplainab(?:le|ility)\b",
    "transparency": r"\btransparen(?:t|cy)\b",
    "collaboration": r"\bcollaborat(?:e|es|ed|ing|ion|ive)\b",
    "engagement": r"\bengag(?:e|es|ed|ing|ement)\b",
    "agency": r"\bagency\b|\bautonomy\b",
    "workload": r"\bworkload\b|\bcognitive load\b",
    "fairness": r"\bfair(?:ness)?\b|\bbias(?:ed)?\b",
    "safety": r"\bsafe(?:ty)?\b|\bharm(?:ful|s)?\b",
    "accessibility": r"\baccessib(?:le|ility)\b",
    "adoption": r"\badopt(?:s|ed|ing|ion)\b",
    "improvement": r"\bimprov(?:e|es|ed|ing|ement)\b|\boutperform(?:s|ed|ing)?\b",
}

EVIDENCE_MARKERS = {
    "participants": ("participant", "respondent", "interviewee", "recruit"),
    "qualitative": ("interview", "thematic", "coding", "fieldnote", "observation"),
    "quantitative": ("experiment", "condition", "effect size", "confidence interval", "p ="),
    "deployment": ("deployment", "field study", "in the wild", "log data"),
    "design": ("prototype", "design process", "research through design", "artifact"),
    "ethics": ("ethics", "irb", "institutional review", "informed consent"),
    "limitations": ("limitation", "boundary", "generalizability", "transferability"),
}

CONTRIBUTION_PATTERN = re.compile(
    r"\bwe\s+(?:propose|introduce|present|develop|design|build|identify|"
    r"characteri[sz]e|demonstrate|contribute|offer|release|show|find)\b",
    re.IGNORECASE,
)

RQ_PATTERN = re.compile(r"\bRQ\s*[-:]?\s*\d+[A-Za-z]?\b|\bresearch questions?\b", re.IGNORECASE)
TODO_PATTERN = re.compile(r"\b(?:TODO|TBD|FIXME|XXX)\b|\[\?\]|\\todo\b", re.IGNORECASE)
FLOAT_REF_PATTERN = re.compile(
    r"\\(?:ref|autoref|cref|Cref)\*?\{([^{}]+)\}", re.IGNORECASE
)
ANONYMITY_PATTERNS = (
    ("email address", re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)),
    ("ORCID", re.compile(r"\bORCID\b|orcid\.org/\d{4}-\d{4}-\d{4}-\d{3}[\dX]", re.I)),
    ("identifying URL", re.compile(r"https?://(?:www\.)?(?:github\.com|gitlab\.com|[\w.-]+\.edu)/[^\s})]+", re.I)),
    ("author metadata", re.compile(r"\\(?:author|affiliation|institution|email)\s*\{", re.I)),
    ("acknowledgment", re.compile(r"\\section\*?\{acknowledg(?:e)?ments?\}|^#{1,6}\s+acknowledg(?:e)?ments?\b", re.I | re.M)),
    ("funding or grant text", re.compile(r"\b(?:grant (?:number|no\.?|#)|funded by|supported by)\b", re.I)),
)

# BibTeX render hygiene — citation verification has two layers: identity/support
# (Stage 5, Crossref) and render correctness (Stage 1, here). A `.bib` working-note
# field is a deterministic defect: bibliography styles such as elsarticle-num.bst
# append `note` straight onto the journal name with no separator, printing internal
# notes into the rendered References. [source: 2026-12-05 wav-waiting bib-note leak]
BIB_NOTE_FIELD_PATTERN = re.compile(
    r"^\s*(note|annote|annotation)\s*=\s*(.+)$", re.IGNORECASE
)
VENUE_NOTE_GLUE_PATTERN = re.compile(
    r"\b(?:Journal|Proceedings|Transactions|Research|Operations|Geography|Letters|"
    r"Management|Review|Science|Systems|Policy|Part\s+[A-Z])"
    r"(?:\s+(?:of|on|in|and|for|the|Part\s+[A-Z]|[A-Z][a-z]+)){0,5}"
    r"[a-z][A-Z][a-z]{3,}"
)
WORKING_NOTE_PHRASE_PATTERN = re.compile(
    r"\b(?:used\s+only\s+as|method-heavy|conceptual\s+background\s+on|"
    r"demand-weighted|see\s+\w+\s+summaries\s+for|paired\s+ride\s+requests|"
    r"analysis\s+of\s+\d[\d,]*\s+paired)\b",
    re.IGNORECASE,
)


def read_manuscript(path: Path) -> str:
    if path.suffix.lower() == ".docx":
        with zipfile.ZipFile(path) as archive:
            xml = archive.read("word/document.xml")
        root = ElementTree.fromstring(xml)
        namespace = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        paragraphs: list[str] = []
        for paragraph in root.findall(".//w:p", namespace):
            parts = [node.text or "" for node in paragraph.findall(".//w:t", namespace)]
            if parts:
                paragraphs.append("".join(parts))
        return "\n\n".join(paragraphs)
    if path.suffix.lower() not in {".md", ".markdown", ".tex", ".txt"}:
        raise ValueError("Supported inputs are .docx, .md, .markdown, .tex, and .txt")
    return path.read_text(encoding="utf-8")


def expand_latex_inputs(path: Path, visited: set[Path] | None = None) -> str:
    """Expand readable local input/include files for semantic checks, without writing."""
    resolved_path = path.resolve()
    seen = set() if visited is None else set(visited)
    if resolved_path in seen:
        return f"% recursive input skipped: {resolved_path.name}\n"
    seen.add(resolved_path)
    raw = resolved_path.read_text(encoding="utf-8", errors="replace")

    def replace(match: re.Match[str]) -> str:
        value = match.group(1).strip()
        dependency = _resolve_dependency(resolved_path.parent, value, (".tex",))
        if dependency is None:
            return match.group(0)
        return "\n" + expand_latex_inputs(dependency, seen) + "\n"

    return re.sub(r"\\(?:input|include|subfile)\s*\{([^{}]+)\}", replace, raw, flags=re.I)


def extract_anonymity_risks(raw: str) -> list[dict[str, Any]]:
    risks: list[dict[str, Any]] = []
    for label, pattern in ANONYMITY_PATTERNS:
        for match in pattern.finditer(raw):
            line = raw.count("\n", 0, match.start()) + 1
            start = max(0, match.start() - 55)
            end = min(len(raw), match.end() + 55)
            snippet = re.sub(r"\s+", " ", raw[start:end]).strip()
            risks.append({"type": label, "line": line, "snippet": snippet})
            break
    return risks


def _resolve_dependency(base_dir: Path, value: str, extensions: tuple[str, ...]) -> Path | None:
    candidate = base_dir / value.strip()
    if candidate.is_file():
        return candidate
    if candidate.suffix:
        return None
    for extension in extensions:
        expanded = candidate.with_suffix(extension)
        if expanded.is_file():
            return expanded
    return None


def extract_latex_project_integrity(
    raw: str, base_dir: Path | None, semantic_raw: str | None = None
) -> dict[str, Any]:
    empty = {
        "checked": base_dir is not None,
        "missing_inputs": [],
        "missing_graphics": [],
        "missing_bibliographies": [],
        "citation_keys": [],
        "undefined_citation_keys": [],
    }
    if base_dir is None:
        return empty

    source = re.sub(r"(?m)(?<!\\)%.*$", "", raw)
    citation_source = re.sub(
        r"(?m)(?<!\\)%.*$", "", raw if semantic_raw is None else semantic_raw
    )
    inputs = re.findall(r"\\(?:input|include|subfile)\s*\{([^{}]+)\}", source, re.I)
    graphics = re.findall(r"\\includegraphics(?:\[[^]]*\])?\s*\{([^{}]+)\}", source, re.I)
    bib_groups = re.findall(r"\\bibliography\s*\{([^{}]+)\}", source, re.I)
    bib_groups += re.findall(r"\\addbibresource(?:\[[^]]*\])?\s*\{([^{}]+)\}", source, re.I)
    bibliographies = [item.strip() for group in bib_groups for item in group.split(",") if item.strip()]
    citation_groups = re.findall(
        r"\\(?:cite|citep|citet|parencite|textcite|autocite)\w*\s*(?:\[[^]]*\]\s*)*\{([^{}]+)\}",
        citation_source,
        re.I,
    )
    citation_keys = sorted(
        {item.strip() for group in citation_groups for item in group.split(",") if item.strip()}
    )

    missing_inputs = sorted(
        value for value in inputs if _resolve_dependency(base_dir, value, (".tex",)) is None
    )
    missing_graphics = sorted(
        value
        for value in graphics
        if _resolve_dependency(base_dir, value, (".pdf", ".png", ".jpg", ".jpeg", ".svg", ".eps"))
        is None
    )
    resolved_bibs = [
        resolved
        for value in bibliographies
        if (resolved := _resolve_dependency(base_dir, value, (".bib",))) is not None
    ]
    missing_bibliographies = sorted(
        value for value in bibliographies if _resolve_dependency(base_dir, value, (".bib",)) is None
    )
    bib_keys: set[str] = set()
    for bib_path in resolved_bibs:
        bib_text = bib_path.read_text(encoding="utf-8", errors="replace")
        bib_keys.update(re.findall(r"@\w+\s*\{\s*([^,\s]+)\s*,", bib_text, re.I))

    return {
        "checked": True,
        "missing_inputs": missing_inputs,
        "missing_graphics": missing_graphics,
        "missing_bibliographies": missing_bibliographies,
        "citation_keys": citation_keys,
        "undefined_citation_keys": sorted(set(citation_keys) - bib_keys) if resolved_bibs else [],
    }


def extract_bib_hygiene(
    raw: str,
    base_dir: Path | None,
    bib_paths: list[Path] | None = None,
    rendered_text_path: Path | None = None,
) -> dict[str, Any]:
    """Layer-2 citation check: BibTeX render hygiene.

    Deterministic and local-only. Two independent signals:
      (a) forbidden working-note fields in .bib (`note`/`annote`/`annotation`) —
          a hard defect, since many bst styles print them into References;
      (b) venue+note concatenation or leaked note phrases in a rendered-text
          artifact (.bbl or extracted PDF text), when supplied — a lead that
          confirms the defect reached the output.
    """
    empty = {
        "checked": False,
        "bib_files": [],
        "forbidden_note_fields": [],
        "rendered_leaks": [],
    }
    paths = list(bib_paths or [])
    if base_dir is not None:
        source = re.sub(r"(?m)(?<!\\)%.*$", "", raw)
        for group in re.findall(r"\\bibliography\s*\{([^{}]+)\}", source, re.I):
            for value in group.split(","):
                resolved = _resolve_dependency(base_dir, value.strip(), (".bib",))
                if resolved is not None and resolved not in paths:
                    paths.append(resolved)
    if not paths and rendered_text_path is None:
        return empty

    forbidden: list[dict[str, Any]] = []
    seen_files: set[str] = set()
    for bib_path in paths:
        try:
            bib_text = bib_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        seen_files.add(bib_path.name)
        current_key = ""
        for lineno, line in enumerate(bib_text.splitlines(), 1):
            key_match = re.match(r"@\w+\s*\{\s*([^,\s]+)\s*,", line)
            if key_match:
                current_key = key_match.group(1)
            if line.lstrip().startswith("%"):
                continue
            field_match = BIB_NOTE_FIELD_PATTERN.match(line)
            if not field_match:
                continue
            value = field_match.group(2).strip()
            if value in {"{}", '""', "''"}:
                continue
            forbidden.append(
                {
                    "file": bib_path.name,
                    "line": lineno,
                    "entry": current_key,
                    "field": field_match.group(1),
                    "value": re.sub(r"\s+", " ", value)[:90],
                }
            )

    rendered_leaks: list[dict[str, str]] = []
    if rendered_text_path is not None and rendered_text_path.is_file():
        rendered = rendered_text_path.read_text(encoding="utf-8", errors="replace")
        for pattern, label in (
            (VENUE_NOTE_GLUE_PATTERN, "venue+note concatenation"),
            (WORKING_NOTE_PHRASE_PATTERN, "raw working-note phrase"),
        ):
            for match in pattern.finditer(rendered):
                start = max(0, match.start() - 30)
                end = min(len(rendered), match.end() + 50)
                snippet = re.sub(r"\s+", " ", rendered[start:end]).strip()
                rendered_leaks.append(
                    {"kind": label, "snippet": snippet[:140]}
                )
        seen_files.add(f"rendered:{rendered_text_path.name}")

    return {
        "checked": bool(seen_files),
        "bib_files": sorted(f for f in seen_files if not f.startswith("rendered:")),
        "forbidden_note_fields": forbidden,
        "rendered_leaks": rendered_leaks,
    }


def visible_text(raw: str, suffix: str) -> str:
    text = raw
    if suffix.lower() == ".tex":
        text = re.sub(r"(?m)(?<!\\)%.*$", "", text)
        text = re.sub(r"\\(?:cite|ref|label|url|href)\*?(?:\[[^]]*\])?\{[^{}]*\}", " ", text)
        text = re.sub(r"\\[A-Za-z@]+\*?(?:\[[^]]*\])?", " ", text)
        text = text.replace("{", " ").replace("}", " ")
    paragraphs: list[str] = []
    current: list[str] = []

    def flush() -> None:
        if current:
            paragraphs.append(" ".join(current))
            current.clear()

    for raw_line in text.splitlines():
        line = re.sub(r"[ \t]+", " ", raw_line).strip()
        if not line:
            flush()
            continue
        if re.match(r"^#{1,6}\s+", line):
            flush()
            paragraphs.append(re.sub(r"^#{1,6}\s+", "", line))
            continue
        current.append(line)
    flush()
    return "\n".join(paragraphs)


def extract_sections(raw: str) -> list[str]:
    markdown = [m.group(2).strip() for m in re.finditer(r"(?m)^(#{1,6})\s+(.+?)\s*$", raw)]
    latex = (["Abstract"] if re.search(r"\\begin\{abstract\}", raw, re.I) else []) + [
        m.group(1).strip()
        for m in re.finditer(r"\\(?:sub)*section\*?\{([^{}]+)\}", raw, re.IGNORECASE)
    ]
    sections: list[str] = []
    for name in markdown + latex:
        if name and name not in sections:
            sections.append(name)
    return sections


def extract_section_blocks(raw: str, suffix: str) -> list[dict[str, str]]:
    """Return a compact reverse outline without trying to parse all Markdown/LaTeX."""
    if suffix.lower() == ".tex":
        pattern = re.compile(
            r"\\(?:section|subsection|subsubsection)\*?\{([^{}]+)\}", re.IGNORECASE
        )
    else:
        pattern = re.compile(r"(?m)^#{1,6}\s+(.+?)\s*$")

    matches = list(pattern.finditer(raw))
    outline: list[dict[str, str]] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(raw)
        body = visible_text(raw[match.end() : end], suffix)
        sentences = split_sentences(body)
        outline.append(
            {
                "section": match.group(1).strip(),
                "opening_move": sentences[0] if sentences else "",
            }
        )
    return outline


def extract_float_integrity(raw: str, suffix: str) -> dict[str, Any]:
    """Inventory figure/table definitions and references using conservative patterns."""
    if suffix.lower() == ".tex":
        float_pattern = re.compile(
            r"\\begin\{(figure|table|teaserfigure)\*?\}(.*?)\\end\{\1\*?\}",
            re.IGNORECASE | re.DOTALL,
        )
        definitions: list[dict[str, str]] = []
        labels: set[str] = set()
        for kind, body in float_pattern.findall(raw):
            label_match = re.search(r"\\label\{([^{}]+)\}", body)
            caption_match = re.search(r"\\caption(?:\[[^]]*\])?\{([^{}]*)\}", body, re.DOTALL)
            label = label_match.group(1).strip() if label_match else ""
            caption = re.sub(r"\s+", " ", caption_match.group(1)).strip() if caption_match else ""
            if label:
                labels.add(label)
            definitions.append({"kind": kind.lower(), "label": label, "caption": caption})

        references = {
            key.strip()
            for group in FLOAT_REF_PATTERN.findall(raw)
            for key in group.split(",")
            if key.strip()
        }
        float_like_references = {
            key for key in references if re.match(r"^(?:fig|figure|tab|table)[:._-]", key, re.I)
        }
        return {
            "definitions": definitions,
            "defined_labels": sorted(labels),
            "referenced_labels": sorted(references & labels),
            "unreferenced_labels": sorted(labels - references),
            "undefined_float_references": sorted(float_like_references - labels),
            "missing_label_count": sum(1 for item in definitions if not item["label"]),
            "missing_caption_count": sum(1 for item in definitions if not item["caption"]),
        }

    images = [
        {"kind": "figure", "label": target.strip(), "caption": alt.strip()}
        for alt, target in re.findall(r"!\[([^]]*)\]\(([^)]+)\)", raw)
    ]
    return {
        "definitions": images,
        "defined_labels": [item["label"] for item in images],
        "referenced_labels": [],
        "unreferenced_labels": [],
        "undefined_float_references": [],
        "missing_label_count": 0,
        "missing_caption_count": sum(1 for item in images if not item["caption"]),
    }


def split_sentences(text: str) -> list[str]:
    candidates = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\[])|\n+", text)
    return [re.sub(r"\s+", " ", item).strip() for item in candidates if item.strip()]


def excerpts(sentences: list[str], pattern: re.Pattern[str], limit: int) -> list[str]:
    found: list[str] = []
    for sentence in sentences:
        if pattern.search(sentence):
            clipped = sentence if len(sentence) <= 240 else sentence[:237].rstrip() + "..."
            found.append(clipped)
            if len(found) >= limit:
                break
    return found


def analyze(
    raw: str,
    suffix: str,
    max_excerpts: int = 2,
    *,
    anonymous: bool = False,
    base_dir: Path | None = None,
    semantic_raw: str | None = None,
    bib_paths: list[Path] | None = None,
    rendered_text_path: Path | None = None,
) -> dict[str, Any]:
    content = raw if semantic_raw is None else semantic_raw
    text = visible_text(content, suffix)
    sentences = split_sentences(text)
    sections = extract_sections(content)
    reverse_outline = extract_section_blocks(content, suffix)
    float_integrity = extract_float_integrity(content, suffix)
    anonymity_risks = extract_anonymity_risks(raw) if anonymous else []
    project_integrity = (
        extract_latex_project_integrity(raw, base_dir, content)
        if suffix.lower() == ".tex"
        else extract_latex_project_integrity("", None)
    )
    bib_hygiene = (
        extract_bib_hygiene(raw, base_dir, bib_paths, rendered_text_path)
        if suffix.lower() == ".tex"
        else {"checked": False, "bib_files": [], "forbidden_note_fields": [], "rendered_leaks": []}
    )

    strong_claims: dict[str, dict[str, Any]] = {}
    for label, regex in STRONG_CLAIMS.items():
        pattern = re.compile(regex, re.IGNORECASE)
        matches = pattern.findall(text)
        if matches:
            strong_claims[label] = {
                "count": len(matches),
                "excerpts": excerpts(sentences, pattern, max_excerpts),
            }

    contribution_excerpts = excerpts(sentences, CONTRIBUTION_PATTERN, max(3, max_excerpts))
    rq_matches = sorted({re.sub(r"\s+", "", match) for match in RQ_PATTERN.findall(text)})
    evidence_counts = {
        label: sum(text.lower().count(marker) for marker in markers)
        for label, markers in EVIDENCE_MARKERS.items()
    }
    evidence_counts = {label: count for label, count in evidence_counts.items() if count}

    section_tokens = Counter(
        token
        for section in sections
        for token in re.findall(r"[A-Za-z]+", section.lower())
    )
    warnings: list[str] = []
    lowered_sections = " ".join(sections).lower()
    if sections and "abstract" not in lowered_sections:
        warnings.append("No Abstract heading was detected.")
    if sections and "introduction" not in lowered_sections:
        warnings.append("No Introduction heading was detected.")
    if not contribution_excerpts:
        warnings.append("No explicit contribution sentence was detected; check framing manually.")
    if not rq_matches:
        warnings.append("No explicit RQ marker was detected; this may be intentional.")
    if strong_claims and not evidence_counts:
        warnings.append("Strong-claim terms were detected but no common evidence markers were found.")
    todo_count = len(TODO_PATTERN.findall(content))
    if todo_count:
        warnings.append(f"Detected {todo_count} unfinished-text marker(s).")
    if float_integrity["missing_label_count"]:
        warnings.append(
            f"Detected {float_integrity['missing_label_count']} figure/table environment(s) without a label."
        )
    if float_integrity["missing_caption_count"]:
        warnings.append(
            f"Detected {float_integrity['missing_caption_count']} figure/table item(s) without a caption or alt text."
        )
    if float_integrity["unreferenced_labels"]:
        warnings.append(
            "Defined figure/table labels not referenced in text: "
            + ", ".join(float_integrity["unreferenced_labels"])
        )
    if float_integrity["undefined_float_references"]:
        warnings.append(
            "Figure/table references without a detected definition: "
            + ", ".join(float_integrity["undefined_float_references"])
        )
    empty_openings = [item["section"] for item in reverse_outline if not item["opening_move"]]
    if empty_openings:
        warnings.append("Sections with no detectable prose opening: " + ", ".join(empty_openings))
    for key, label in (
        ("missing_inputs", "Missing LaTeX inputs"),
        ("missing_graphics", "Missing graphics"),
        ("missing_bibliographies", "Missing bibliography files"),
        ("undefined_citation_keys", "Citation keys absent from detected bibliography"),
    ):
        if project_integrity[key]:
            warnings.append(f"{label}: " + ", ".join(project_integrity[key]))
    if anonymity_risks:
        warnings.append(
            f"Detected {len(anonymity_risks)} potential anonymity leak type(s); review manually."
        )
    if bib_hygiene["forbidden_note_fields"]:
        items = ", ".join(
            f"{item['file']}:{item['line']} ({item['entry']}.{item['field']})"
            for item in bib_hygiene["forbidden_note_fields"]
        )
        warnings.append(
            "BibTeX working-note fields will be printed into References by many "
            f"bst styles — strip them: {items}"
        )
    if bib_hygiene["rendered_leaks"]:
        warnings.append(
            f"Detected {len(bib_hygiene['rendered_leaks'])} possible rendered-reference "
            "note leak(s); confirm against the supplied .bbl / PDF text."
        )

    return {
        "schema_version": "0.4.0",
        "summary": {
            "characters": len(content),
            "approx_words": len(re.findall(r"\b\w+\b", text)),
            "sections_detected": len(sections),
            "unfinished_markers": todo_count,
        },
        "sections": sections,
        "reverse_outline": reverse_outline,
        "research_question_markers": rq_matches,
        "contribution_candidates": contribution_excerpts,
        "strong_claim_terms": strong_claims,
        "evidence_marker_counts": evidence_counts,
        "section_vocabulary": dict(section_tokens.most_common(12)),
        "figure_table_integrity": float_integrity,
        "latex_project_integrity": project_integrity,
        "bib_render_hygiene": bib_hygiene,
        "anonymity_check": {"enabled": anonymous, "risks": anonymity_risks},
        "warnings": warnings,
        "interpretation_note": (
            "These are deterministic review leads. Absence or presence of a marker does not establish quality."
        ),
    }


def markdown_report(path: Path, result: dict[str, Any]) -> str:
    summary = result["summary"]
    lines = [
        "# Local Manuscript Preflight",
        "",
        f"- File: `{path.name}`",
        f"- Approximate words: {summary['approx_words']}",
        f"- Sections detected: {summary['sections_detected']}",
        f"- Unfinished markers: {summary['unfinished_markers']}",
        "- Privacy: local read-only scan; no network requests",
        "",
        "## Sections",
        "",
    ]
    lines.extend(f"- {section}" for section in result["sections"] or ["None detected"])
    lines.extend(["", "## Reverse Outline", "", "| Section | Opening move |", "|---|---|"])
    if result["reverse_outline"]:
        for item in result["reverse_outline"]:
            opening = item["opening_move"].replace("|", "\\|") or "No prose detected"
            lines.append(f"| {item['section']} | {opening} |")
    else:
        lines.append("| None detected | |")
    lines.extend(["", "## Contribution Candidates", ""])
    lines.extend(f"- {item}" for item in result["contribution_candidates"] or ["None detected"])
    lines.extend(["", "## Strong-Claim Terms", "", "| Construct | Count | Example |", "|---|---:|---|"])
    if result["strong_claim_terms"]:
        for label, data in result["strong_claim_terms"].items():
            example = (data["excerpts"] or [""])[0].replace("|", "\\|")
            lines.append(f"| {label} | {data['count']} | {example} |")
    else:
        lines.append("| None detected | 0 | |")
    lines.extend(["", "## Evidence Markers", ""])
    lines.extend(
        f"- {label}: {count}" for label, count in result["evidence_marker_counts"].items()
    )
    if not result["evidence_marker_counts"]:
        lines.append("- None detected")
    integrity = result["figure_table_integrity"]
    lines.extend(
        [
            "",
            "## Figure and Table Integrity",
            "",
            f"- Items detected: {len(integrity['definitions'])}",
            f"- Missing labels: {integrity['missing_label_count']}",
            f"- Missing captions or alt text: {integrity['missing_caption_count']}",
            "- Unreferenced labels: " + (", ".join(integrity["unreferenced_labels"]) or "None"),
            "- Undefined figure/table references: "
            + (", ".join(integrity["undefined_float_references"]) or "None"),
        ]
    )
    project = result["latex_project_integrity"]
    if project["checked"]:
        lines.extend(
            [
                "",
                "## LaTeX Project Integrity",
                "",
                "- Missing inputs: " + (", ".join(project["missing_inputs"]) or "None"),
                "- Missing graphics: " + (", ".join(project["missing_graphics"]) or "None"),
                "- Missing bibliography files: "
                + (", ".join(project["missing_bibliographies"]) or "None"),
                "- Undefined citation keys: "
                + (", ".join(project["undefined_citation_keys"]) or "None"),
            ]
        )
    hygiene = result.get("bib_render_hygiene", {})
    if hygiene.get("checked"):
        lines.extend(
            [
                "",
                "## BibTeX Render Hygiene (citation layer 2)",
                "",
                "- Bib files checked: "
                + (", ".join(hygiene["bib_files"]) or "None"),
                "- Forbidden working-note fields: "
                + (str(len(hygiene["forbidden_note_fields"]))),
            ]
        )
        for item in hygiene["forbidden_note_fields"]:
            lines.append(
                f"  - `{item['file']}:{item['line']}` entry `{item['entry']}` "
                f"has `{item['field']}`: {item['value']}"
            )
        lines.append(
            "- Rendered-reference note leaks: "
            + (str(len(hygiene["rendered_leaks"])) if hygiene["rendered_leaks"] else "None")
        )
        for item in hygiene["rendered_leaks"][:5]:
            lines.append(f"  - {item['kind']}: `{item['snippet']}`")
    anonymity = result["anonymity_check"]
    if anonymity["enabled"]:
        lines.extend(["", "## Anonymization Warnings", ""])
        if anonymity["risks"]:
            for risk in anonymity["risks"]:
                snippet = risk["snippet"].replace("`", "'")
                lines.append(f"- Line {risk['line']}, {risk['type']}: `{snippet}`")
        else:
            lines.append("- No common leak patterns detected. Manual review is still required.")
    lines.extend(["", "## Review Leads", ""])
    lines.extend(f"- {item}" for item in result["warnings"] or ["No structural warnings detected."])
    lines.extend(["", f"> {result['interpretation_note']}", ""])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manuscript", type=Path, nargs="?", default=None, help="Path to a .docx, .md, .tex, or .txt manuscript")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--max-excerpts", type=int, default=2)
    parser.add_argument("--anonymous", action="store_true", help="Report common identity-leak patterns")
    parser.add_argument(
        "--bib",
        type=Path,
        nargs="*",
        default=[],
        help="Explicit .bib file(s) to audit for working-note fields (auto-detected from \\bibliography when omitted)",
    )
    parser.add_argument(
        "--rendered-text",
        type=Path,
        help="A .bbl or pdftotext-extracted References text to scan for rendered note leaks",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit 1 on deterministic integrity defects (including .bib note fields); semantic warnings do not fail",
    )
    parser.add_argument("--self-test", action="store_true", help="Run offline positive + negative preflight self-tests")
    return parser


def strict_issue_count(result: dict[str, Any]) -> int:
    summary = result["summary"]
    floats = result["figure_table_integrity"]
    project = result["latex_project_integrity"]
    anonymity = result["anonymity_check"]
    hygiene = result.get("bib_render_hygiene", {})
    return (
        summary["unfinished_markers"]
        + floats["missing_label_count"]
        + floats["missing_caption_count"]
        + len(floats["undefined_float_references"])
        + len(project["missing_inputs"])
        + len(project["missing_graphics"])
        + len(project["missing_bibliographies"])
        + len(project["undefined_citation_keys"])
        + len(anonymity["risks"])
        + len(hygiene.get("forbidden_note_fields", []))
    )
    # Note: rendered_leaks are regex-based leads, not deterministic defects, so
    # they do NOT trip --strict on their own. A .bib note field (deterministic)
    # is the hard blocker; a rendered leak corroborates it and is escalated to a
    # Major finding by the reviewer per workflow.md / ironrules.md #13.


def self_test() -> int:
    import tempfile

    with tempfile.TemporaryDirectory(prefix="sr_audit_test_") as td:
        root = Path(td)
        # 1. Clean LaTeX project -> 0 strict issues
        (root / "fig1.pdf").write_bytes(b"%PDF-1.4\n")
        (root / "refs.bib").write_text(
            "@article{smith2025,\n  author={Smith, J.},\n  title={Clean},\n  journal={CHI},\n  year={2025}\n}\n",
            encoding="utf-8",
        )
        ok_tex = root / "ok.tex"
        ok_tex.write_text(
            r"\documentclass{article}" "\n"
            r"\begin{document}" "\n"
            r"\section{Introduction}" "\n"
            r"How does gaze drift affect review accuracy? We contribute a benchmark \cite{smith2025}, shown in Figure~\ref{fig:one}." "\n"
            r"\begin{figure}\includegraphics{fig1.pdf}\caption{Result.}\label{fig:one}\end{figure}" "\n"
            r"\bibliography{refs}" "\n"
            r"\end{document}" "\n",
            encoding="utf-8",
        )
        res_ok = analyze(
            read_manuscript(ok_tex),
            ".tex",
            2,
            anonymous=True,
            base_dir=root,
            semantic_raw=expand_latex_inputs(ok_tex),
        )
        assert strict_issue_count(res_ok) == 0, res_ok

        # 2. Defective LaTeX project -> catches TODO, missing float label/caption, undefined ref/cite, missing graphic/input, .bib note, and anonymity leak
        (root / "bad.bib").write_text(
            "@article{k2025,\n  author={K.},\n  note={Working note leaked into bib}\n}\n",
            encoding="utf-8",
        )
        bad_tex = root / "bad.tex"
        bad_tex.write_text(
            r"\section{Intro}" "\n"
            r"TODO: finish paragraph. In our previous work https://github.com/jane-doe/secret we proved causal superiority \cite{ghost2026}." "\n"
            r"See Figure~\ref{fig:missing} and \input{missing_sec.tex}." "\n"
            r"\begin{figure}\includegraphics{missing_plot.pdf}\end{figure}" "\n"
            r"\bibliography{bad}" "\n",
            encoding="utf-8",
        )
        res_bad = analyze(
            read_manuscript(bad_tex),
            ".tex",
            2,
            anonymous=True,
            base_dir=root,
            semantic_raw=expand_latex_inputs(bad_tex),
        )
        assert res_bad["summary"]["unfinished_markers"] >= 1, res_bad["summary"]
        assert res_bad["figure_table_integrity"]["missing_label_count"] >= 1, res_bad["figure_table_integrity"]
        assert res_bad["figure_table_integrity"]["missing_caption_count"] >= 1, res_bad["figure_table_integrity"]
        assert "fig:missing" in res_bad["figure_table_integrity"]["undefined_float_references"], res_bad["figure_table_integrity"]
        assert res_bad["latex_project_integrity"]["missing_inputs"], res_bad["latex_project_integrity"]
        assert res_bad["latex_project_integrity"]["missing_graphics"], res_bad["latex_project_integrity"]
        assert "ghost2026" in res_bad["latex_project_integrity"]["undefined_citation_keys"], res_bad["latex_project_integrity"]
        assert res_bad["bib_render_hygiene"]["forbidden_note_fields"], res_bad["bib_render_hygiene"]
        assert res_bad["anonymity_check"]["risks"], res_bad["anonymity_check"]
        assert strict_issue_count(res_bad) >= 7, strict_issue_count(res_bad)

    print("self-test ok: clean LaTeX preflight (0 strict issues) and all 8 integrity/bib-note/anonymity defect detectors verified")
    return 0


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if args.manuscript is None:
        parser.error("the following arguments are required: manuscript (or pass --self-test)")
    if not args.manuscript.is_file():
        print(f"error: manuscript file not found: {args.manuscript}", file=sys.stderr)
        return 2
    if args.max_excerpts < 1:
        raise SystemExit("--max-excerpts must be at least 1")
    try:
        raw = read_manuscript(args.manuscript)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print(f"error: cannot read manuscript {args.manuscript}: {exc}", file=sys.stderr)
        return 2
    semantic_raw = (
        expand_latex_inputs(args.manuscript) if args.manuscript.suffix.lower() == ".tex" else None
    )
    result = analyze(
        raw,
        args.manuscript.suffix,
        args.max_excerpts,
        anonymous=args.anonymous,
        base_dir=args.manuscript.resolve().parent,
        semantic_raw=semantic_raw,
        bib_paths=args.bib or None,
        rendered_text_path=args.rendered_text,
    )
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(markdown_report(args.manuscript, result))
    return 1 if args.strict and strict_issue_count(result) else 0


if __name__ == "__main__":
    raise SystemExit(main())
