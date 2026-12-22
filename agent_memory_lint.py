#!/usr/bin/env python3
"""Audit the health of AI agent long-term memory Markdown files.

Scans a memory file (or every .md file under a directory) for exact and
near-duplicate entries, suspected leaked secrets, stale dated entries,
undated facts, overlong lines, and empty files. Offline, standard library
only, never modifies the scanned files.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path

LONG_LINE = 500
DATE_RE = re.compile(r"\b(20\d{2})-(\d{2})-(\d{2})\b")
SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("api-key", re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b")),
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("aws-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("bearer", re.compile(r"\bBearer\s+[A-Za-z0-9._-]{16,}", re.I)),
    ("assignment", re.compile(
        r"\b(api[_-]?key|access[_-]?token|password|secret)\s*[:=]\s*\S{8,}", re.I)),
    ("long-random", re.compile(r"\b[A-Za-z0-9+/=_-]{40,}\b")),
]


@dataclass
class Finding:
    rule: str
    severity: str  # error | warning | info
    path: str
    line: int
    message: str
    evidence: str


def mask(text: str) -> str:
    """Mask anything that looks like a secret value in evidence output."""
    def _mask(m: re.Match[str]) -> str:
        s = m.group(0)
        return s[:4] + "***" + s[-2:] if len(s) > 8 else "***"
    out = text
    for _, pat in SECRET_PATTERNS:
        out = pat.sub(_mask, out)
    return out[:120]


def normalize(line: str) -> str:
    s = line.strip().lower()
    s = re.sub(r"^[-*+>]\s*", "", s)          # list/quote markers
    s = re.sub(r"^\d+[.)]\s*", "", s)        # numbered markers
    s = re.sub(r"[^\w\u4e00-\u9fff]+", " ", s)  # punctuation/space
    return re.sub(r"\s+", " ", s).strip()


def is_fact_line(line: str) -> bool:
    s = line.strip()
    return bool(s) and not s.startswith(("#", "---", "```", "|"))


def lint_file(path: Path, root: Path, stale_days: int,
              today: date) -> list[Finding]:
    rel = str(path.relative_to(root)) if path != root else path.name
    findings: list[Finding] = []
    try:
        text = path.read_text(encoding="utf-8", errors="strict")
    except (UnicodeDecodeError, OSError) as exc:
        return [Finding("AML000", "error", rel, 0,
                        f"Unreadable file: {exc}", path.name)]
    if not text.strip():
        return [Finding("AML006", "warning", rel, 0,
                        "Empty memory file.", path.name)]

    lines = text.splitlines()
    seen_exact: dict[str, int] = {}
    seen_norm: dict[str, int] = {}
    fact_total = 0
    fact_undated = 0
    stale_before = today - timedelta(days=stale_days)

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if len(line) > LONG_LINE:
            findings.append(Finding(
                "AML005", "warning", rel, lineno,
                f"Overlong line ({len(line)} chars > {LONG_LINE}); "
                "split it so entries stay reviewable.", mask(stripped)))
        for name, pat in SECRET_PATTERNS:
            if pat.search(line):
                findings.append(Finding(
                    "AML003", "error", rel, lineno,
                    f"Suspected leaked secret ({name}); rotate it and "
                    "remove it from memory.", mask(stripped)))
                break
        if not is_fact_line(line):
            continue
        fact_total += 1
        dates = DATE_RE.findall(line)
        if not dates:
            fact_undated += 1
        else:
            for y, m, d in dates:
                try:
                    when = date(int(y), int(m), int(d))
                except ValueError:
                    continue
                if when < stale_before:
                    findings.append(Finding(
                        "AML004", "warning", rel, lineno,
                        f"Stale entry dated {when.isoformat()} "
                        f"(> {stale_days} days old); re-verify or prune.",
                        mask(stripped)))
                    break
        if stripped in seen_exact:
            findings.append(Finding(
                "AML001", "warning", rel, lineno,
                f"Exact duplicate of line {seen_exact[stripped]}.",
                mask(stripped)))
            continue
        seen_exact[stripped] = lineno
        norm = normalize(line)
        if norm and norm in seen_norm:
            findings.append(Finding(
                "AML002", "warning", rel, lineno,
                f"Near-duplicate of line {seen_norm[norm]} "
                "(same after normalization).", mask(stripped)))
        elif norm:
            seen_norm[norm] = lineno

    if fact_total and fact_undated:
        pct = round(100 * fact_undated / fact_total)
        if pct >= 50:
            findings.append(Finding(
                "AML007", "info", rel, 0,
                f"{fact_undated}/{fact_total} fact lines ({pct}%) have no "
                "date; undated facts are hard to age out.", ""))
    return findings


def lint(target: Path, stale_days: int,
         today: date | None = None) -> list[Finding]:
    today = today or date.today()
    if target.is_file():
        return lint_file(target, target.parent, stale_days, today)
    findings: list[Finding] = []
    for path in sorted(target.rglob("*.md")):
        if ".git" in path.parts:
            continue
        findings.extend(lint_file(path, target, stale_days, today))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Audit AI agent long-term memory Markdown files.")
    parser.add_argument("path", help="Memory file or directory to scan")
    parser.add_argument("--json", action="store_true", help="Emit JSON")
    parser.add_argument("--stale-days", type=int, default=180,
                        help="Entries older than this are stale (default 180)")
    args = parser.parse_args(argv)

    target = Path(args.path)
    if not target.exists():
        print(f"error: no such path: {target}", file=sys.stderr)
        return 2
    if args.stale_days < 0:
        print("error: --stale-days must be >= 0", file=sys.stderr)
        return 2

    findings = lint(target, args.stale_days)
    has_error = any(f.severity == "error" for f in findings)

    if args.json:
        print(json.dumps({
            "target": str(target),
            "findings": [asdict(f) for f in findings],
            "verdict": "errors-found" if has_error else "ok",
        }, ensure_ascii=False, indent=2))
    else:
        if not findings:
            print(f"OK: no findings in {target}")
        for f in findings:
            loc = f"{f.path}:{f.line}" if f.line else f.path
            print(f"[{f.severity.upper()}] {f.rule} {loc} - {f.message}")
            if f.evidence:
                print(f"    {f.evidence}")
        if findings:
            print(f"\n{len(findings)} finding(s).")
    return 1 if has_error else 0


if __name__ == "__main__":
    raise SystemExit(main())
