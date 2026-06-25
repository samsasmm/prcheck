# Contributing / 贡献指南

Thanks for helping! / 感谢参与！

## English
- Keep it dependency-free (standard library only).
- Add a test for any new or changed check (`python -m unittest -v`).
- One focused change per pull request.
- Before you open a PR, run prcheck on itself: `python -m prcheck.cli`

## 中文
- 保持零依赖（只用 Python 标准库）。
- 新增或修改任何检查项，都要在 `tests/test_prcheck.py` 加一个测试。
- 一个 PR 只做一件事。
- 提 PR 前，先用 prcheck 自检一遍：`python -m prcheck.cli`
