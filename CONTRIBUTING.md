# Contributing / 贡献指南

Thanks for helping make `prcheck` more useful and less noisy.

感谢你帮助 `prcheck` 变得更实用、误报更少。

## Before you start

- For a bug, open a bug report with a minimal reproduction.
- For a new check or behavior change, open a feature request first so we can
  agree on the user problem and avoid adding noisy rules.
- Keep each pull request focused on one problem.
- Never include real credentials, private source code, or sensitive diffs in an
  issue or test fixture.

如果是 Bug，请提供最小复现；如果要新增检查规则，请先提交功能建议，说明它解决的
真实问题和可能的误报。一个 PR 只解决一件事，也不要在 Issue 或测试中放入真实密钥、
私有代码或敏感 Diff。

## Local setup

`prcheck` supports Python 3.8+ and has no runtime dependencies.

```bash
git clone https://github.com/samsasmm/prcheck.git
cd prcheck
python -m unittest -v
python -m prcheck --base main
```

## Pull request checklist

- Add or update a test for every behavior change.
- Keep production code dependency-free; use only the Python standard library.
- Make warning text actionable and explain why a reviewer should care.
- Prefer `info` for review context; reserve `warn` for a concrete issue the
  contributor should inspect before submitting.
- Run `python -m unittest -v`.
- Run `python -m prcheck --base main` and read the result.
- Update the README when the command line or visible behavior changes.

## Design boundary

`prcheck` is a local mirror, not a gate. It must not upload source code, require
an account or API key, edit the repository, post comments, close issues, or
merge pull requests.

`prcheck` 是本地“镜子”，不是自动闸门。它不能上传源码、要求账号或 API Key、修改
用户仓库、自动发评论、关闭 Issue 或合并 PR。
