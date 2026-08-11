# Changelog

All notable user-facing changes are recorded here.

## 0.1.1 — 2026-08-11

### Added

- Call out dependency manifests and lockfiles that deserve explicit review.
- Call out authentication, authorization, payments, permissions, security, and
  migration paths so contributors remember to explain risk and rollback.
- Add structured bug, feature, and pull request templates.
- Test the oldest and newest supported Python versions on Linux and Windows.

### Fixed

- Decode Git output as UTF-8 on Windows instead of relying on the system code
  page.
- Replace the unpublished PyPI install command with a working GitHub install.
- Correct the contributor self-check command and test-file location.

### Changed

- Rewrite the README around a 30-second quick start, example output, explicit
  limitations, and clearer English and Chinese explanations.
- Expand package metadata so repository and future PyPI searches describe the
  tool accurately.
