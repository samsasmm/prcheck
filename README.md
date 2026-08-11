# prcheck

[![test](https://github.com/samsasmm/prcheck/actions/workflows/test.yml/badge.svg)](https://github.com/samsasmm/prcheck/actions/workflows/test.yml)
![python](https://img.shields.io/badge/python-3.8%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)
![no dependencies](https://img.shields.io/badge/runtime_dependencies-none-brightgreen)

**A local PR readiness check before you ask someone else to review your code.**

`prcheck` reads your Git diff and points out easy-to-miss review problems:
missing tests, vague commits, oversized changes, possible secrets, debug output,
dependency edits, and review-sensitive paths. It uses no API, sends no code
anywhere, and never changes your repository.

```bash
pipx install git+https://github.com/samsasmm/prcheck.git
cd your-project
prcheck
```

![prcheck terminal output](https://raw.githubusercontent.com/samsasmm/prcheck/main/demo.png)

*中文说明见下方。*

## Why use it?

Pull requests often lose time on preventable review comments: “Where are the
tests?”, “Why did the lockfile change?”, “Is that debug line intentional?”, or
“What is the rollback plan for this migration?”

Run `prcheck` before opening the PR to get a small, deterministic checklist
based on the change you are about to submit.

- **Local and private:** only invokes local `git`; your diff is never uploaded.
- **Zero runtime dependencies:** Python 3.8+ and Git are enough.
- **Zero configuration:** it automatically compares with `origin/main`,
  `origin/master`, `main`, or `master`.
- **Report only:** it does not edit files, post comments, or merge anything.

## Install

The first PyPI release is not published yet. Install the current version from
GitHub with [`pipx`](https://pipx.pypa.io/), which keeps CLI tools isolated:

```bash
pipx install git+https://github.com/samsasmm/prcheck.git
```

Alternatively:

```bash
python -m pip install git+https://github.com/samsasmm/prcheck.git
```

To try it without installing:

```bash
git clone https://github.com/samsasmm/prcheck.git
cd prcheck
python -m prcheck --base HEAD~1
```

## Use

Run it inside the feature branch you plan to submit:

```bash
prcheck                  # auto-detect main/master
prcheck --base develop   # compare with a different base
prcheck --strict         # exit 1 when warnings are present
```

Example report:

```text
# prcheck - PR self-check

Comparing against `origin/main` | 4 file(s) | +86 / -12

- [!] No tests touched - 2 code file(s) changed but no tests were updated.
- [i] Dependency files changed - pyproject.toml. Verify the change is intentional.
- [i] Review-sensitive area changed - src/auth/token.py. Call out risk and rollback.
- [ok] No obvious secrets - no credential-looking strings in added lines.

1 thing worth a look before you open the PR.
```

## What it checks

| Check | What it flags |
|---|---|
| Tests | Code changed without a test file changing |
| Commit messages | Empty or vague messages such as `update`, `wip`, or `fix` |
| Size and scope | Very large diffs or changes spread across many top-level areas |
| Dependency files | Manifests and lockfiles that deserve an explicit explanation |
| Sensitive areas | Auth, permissions, payments, security, and migration paths |
| Secrets | Common credential patterns in added lines |
| Leftovers | Debug output, TODO/FIXME, conflict markers, and CI changes |

## What it does not do

`prcheck` is a fast heuristic check, not a full code reviewer. It does not run
your tests, prove correctness, replace a security scanner, or decide whether a
PR should merge. Read the diff and run the project’s own verification before
you submit it.

## Optional pre-push hook

On macOS or Linux:

```bash
printf '#!/bin/sh\nprcheck --strict\n' > .git/hooks/pre-push
chmod +x .git/hooks/pre-push
```

The hook is deliberately opt-in. `--strict` returns a non-zero exit code when
warnings are present; the default command only reports.

## Feedback and contributing

This is an early project. If a warning was useful, noisy, or missing, please
[open an issue](https://github.com/samsasmm/prcheck/issues/new/choose). Small,
focused pull requests are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md).

MIT licensed.

---

# prcheck（中文）

**在请别人审查代码之前，先在本地做一次 PR 就绪检查。**

`prcheck` 会读取当前 Git 改动，提醒容易在代码审查中反复出现的问题：缺少测试、
提交信息含糊、改动过大、疑似密钥、调试输出、依赖文件变化，以及认证、支付、
数据库迁移等需要额外说明的区域。

它不需要 API、不上传代码、不修改仓库，也不会替你决定 PR 能不能合并。

## 30 秒开始

PyPI 首个版本尚未发布，目前请从 GitHub 安装：

```bash
pipx install git+https://github.com/samsasmm/prcheck.git
cd 你的项目
prcheck
```

也可以使用普通 pip：

```bash
python -m pip install git+https://github.com/samsasmm/prcheck.git
```

不安装直接体验：

```bash
git clone https://github.com/samsasmm/prcheck.git
cd prcheck
python -m prcheck --base HEAD~1
```

## 常用命令

```bash
prcheck                  # 自动寻找 main/master
prcheck --base develop   # 指定对比分支
prcheck --strict         # 有 warning 时返回退出码 1
```

## 它会检查什么

| 检查项 | 提醒内容 |
|---|---|
| 测试 | 修改了代码，但测试文件没有变化 |
| 提交信息 | `update`、`wip`、`fix` 等过于含糊的描述 |
| 体量与范围 | Diff 很大，或横跨过多顶层目录 |
| 依赖文件 | manifest、lockfile 等需要主动解释的变化 |
| 敏感区域 | 认证、权限、支付、安全、数据库迁移等路径 |
| 密钥 | 新增代码中常见的凭据格式 |
| 遗留内容 | 调试输出、TODO/FIXME、冲突标记和 CI 修改 |

## 明确边界

`prcheck` 是快速、确定性的启发式检查，不是完整代码审查器。它不会替你运行测试，
不能证明代码正确，也不能代替安全扫描和人工审查。提交 PR 前，仍然应该阅读完整
Diff，并运行项目自己的验证命令。

如果某条提醒帮到了你、误报了，或者漏掉了重要问题，请
[提交反馈](https://github.com/samsasmm/prcheck/issues/new/choose)。贡献代码前请阅读
[贡献指南](CONTRIBUTING.md)。

MIT License.
