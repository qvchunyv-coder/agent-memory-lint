# Changelog

## 0.1.0 - 2026-12-22

- Initial release: offline linter for AI agent long-term memory Markdown.
- Checks exact and near-duplicate entries, suspected leaked secrets
  (masked evidence, error level), stale dated entries with configurable
  `--stale-days`, undated-fact ratio, overlong lines, and empty files.
- Text and JSON output, CI workflow, clean and messy example fixtures,
  unit tests. Python standard library only.
