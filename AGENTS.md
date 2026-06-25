# AGENTS.md

Context for AI coding agents working in this repo.

## What this is
`prcheck` is a small Python CLI. It reads `git diff` and prints a self-check
report for a pull request. No third-party dependencies, no network, no API keys.

## Setup & test
- Python >= 3.8, standard library only.
- Run the tests: `python -m unittest -v`
- Run the tool locally: `python -m prcheck --base main`

## Code style
- Standard library only — do not add runtime dependencies.
- Keep functions small and pure where possible (`analyze()` takes data, returns
  data — no I/O). That is what makes it testable.

## PR rules
- Any change to checking logic needs a test in `tests/test_prcheck.py`.
- The tool must never write, comment, close, or block. It only reports.
