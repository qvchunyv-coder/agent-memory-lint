# agent-memory-lint

**Audit the health of your AI agent's long-term memory before it quietly rots.**

Agents that keep memory in Markdown files accumulate the same problems every
notes system does: the same fact written three times in slightly different
words, entries from a year ago that are no longer true, undated claims nobody
can age out — and, worst of all, API keys and passwords pasted into memory
where they get loaded into context forever.

`agent-memory-lint` is a small, offline, dependency-free checker for those
files. It never modifies anything; it reports, you decide.

## Checks

- **Exact duplicates** — the same entry line repeated verbatim.
- **Near-duplicates** — entries identical after normalization (list markers,
  punctuation, case, and spacing ignored).
- **Suspected leaked secrets** — API-key, token, password-assignment, and
  long-random-string patterns. Evidence is masked in the report. This is
  the only error-level check.
- **Stale entries** — dated entries older than `--stale-days` (default 180).
- **Undated facts** — a summary note when half or more of the fact lines
  carry no date.
- **Overlong lines** — single lines over 500 characters that hide multiple
  facts in one unreviewable blob.
- **Empty files** — memory files with nothing in them.

## Usage

```bash
git clone https://github.com/qvchunyv-coder/agent-memory-lint.git
cd agent-memory-lint

# Scan one memory file, or a whole memory directory
python3 agent_memory_lint.py path/to/MEMORY.md
python3 agent_memory_lint.py path/to/memory-dir

# Machine-readable output, custom staleness window
python3 agent_memory_lint.py path/to/memory-dir --json --stale-days 90
```

Exit codes: `0` = no errors, `1` = errors found (suspected secret leak),
`2` = usage error. Warnings and info notes do not fail the run, so it is
safe to wire into CI or a weekly memory-review job.

Try the bundled examples:

```bash
python3 agent_memory_lint.py examples/clean-memory   # passes, exit 0
python3 agent_memory_lint.py examples/messy-memory   # flagged, exit 1
```

## Limitations

Pattern-based and deliberately conservative: a flagged "secret" may be a
harmless identifier, and a clean scan does not prove no secret is present.
Near-duplicate detection is normalization-based, not semantic — paraphrases
with different wording will not match. Dates are read as `YYYY-MM-DD`.
Always review findings before deleting memory; this tool reports, it does
not prune.

## Roadmap

- [ ] Semantic near-duplicate detection with optional local embeddings
- [ ] Contradiction hints (same subject, different values)
- [ ] Per-section age report and memory growth tracking
- [ ] SARIF output for GitHub code scanning
- [ ] Config file for custom secret patterns and ignore rules

## 中文说明

检查 AI Agent 长期记忆 Markdown 文件的健康度：完全重复与近似重复条目、
疑似密钥泄漏（证据打码、唯一 error 级）、超过 `--stale-days`（默认 180
天）的过时条目、无日期事实占比、超长单行和空文件。离线运行、零依赖、
只报告不修改，适合放进 CI 或每周记忆审查任务。扫描干净不等于绝对没有
密钥，删除记忆前请人工复核。

## License

MIT
