# Contributing

Thanks for helping agents remember better.

- New checks need a fixture line in `examples/messy-memory/MEMORY.md`
  (fake data only — never real secrets or real memory) and an assertion
  in `tests/test_lint.py`.
- False-positive reports are as valuable as new checks: open an issue with
  the flagged line shape and why it is benign.
- Keep the linter dependency-free (Python standard library only), offline,
  and read-only: it must never modify scanned memory.
- Run `python3 -m unittest discover -s tests -v` before opening a PR.
