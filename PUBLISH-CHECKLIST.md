# 发布就绪核查清单（供站长 L2 审批）

> 当前状态：**仅本地 worktree 骨架，未 push、未建公开仓库、未发 Release、未发 issue/PR、未评论、未 Star/Follow**。
> 所有对外动作都停在下方步骤里，等 L2 逐条批准后由 github 管家执行。

## 1. 本地验证命令与真实结果

执行目录：`oss-project/`（Python 3.15.3，本机无 pytest / ruff / setuptools，故全部采用标准库工具，无外网依赖）。

| 命令 | 结果 |
| --- | --- |
| `python3 -m compileall -q src tests scripts` | 退出码 0，无输出 |
| `python3 scripts/lint.py` | `lint: 干净（语法、风格、未使用导入、脱敏自检通过）`，退出码 0 |
| `PYTHONPATH=src python3 -m unittest discover -s tests -v` | `Ran 19 tests ... OK`（0 失败 / 0 错误 / 0 跳过） |
| `PYTHONPATH=src python3 -m gh_pulse demo --summary --date 20261222` | stdout 输出完整 JSON 报告；stderr：`{"ok": true, "dry_run": true, "source": "fixtures", "candidate_count": 15, "count": 14, "new_reported_count": 14, "top_increment": 1240, "failed_pages": 0}` |
| `PYTHONPATH=src python3 -m gh_pulse collect --offline --fixtures examples/fixtures --state <临时去重库> --commit ...` | 单测已覆盖：首次写入 14 条，二次 `--dry-run` 返回空列表；Markdown 渲染含 `## 今日观察` |
| 无效参数组合（`--dry-run --commit`、`--offline --source http`、不存在的 `--fixtures`） | 退出码 1，stderr 输出 `{"ok": false, "error": "..."}`，不写状态 |

**离线降级**：`demo` 与 `collect --offline --fixtures examples/fixtures` 完全不访问网络、不需要 `gh` CLI、不需要模型或任何 token；`pip install .` 若无构建后端可用，则用 `PYTHONPATH=src python3 -m gh_pulse ...` 直接运行。在线模式（默认 `--source http`）仅访问 `https://github.com/trending` 白名单路径，可选 `--gh-enrich` 走只读 `gh api`。

## 2. 依赖与许可审查

| 组件 | 用途 | 许可 | 备注 |
| --- | --- | --- | --- |
| Python 标准库 | 全部运行时与测试、lint | PSF License（OSI 认可） | 无第三方运行时依赖 |
| `setuptools>=61`（仅打包时） | `pyproject.toml` 构建后端 | MIT / PSF（OSI 认可） | 不作为运行时依赖 |
| `ruff>=0.6`（可选 `dev` extra） | 维护者可选 lint | MIT（OSI 认可） | CI 不依赖它，CI 用零依赖 `scripts/lint.py` |

- 非 OSI / FSL 依赖：**无**。
- 来源不明或未公证的二进制：**无**（仓库仅含源码、Markdown、YAML 与合成文本夹具）。
- 脱敏核查：代码、文档、示例数据与夹具均无密钥、真值、内网 IP、主机绝对路径；`scripts/lint.py` 对凭证形状、私钥头、主机绝对路径和内网 IP 做带自检的扫描。示例仓库名一律为合成 `example-org/*`、`example-lab/*`。

## 3. 发布到 GitHub 的逐条步骤（全部待 L2 批准）

1. **L2 审批确认**：仓库名 `gh-pulse-collect`、License `MIT`、公开可见、`README.md` 首屏与 `SELECTION.md` 选型依据；确认第 4 节简历写法。
2. **本地终审**（在 gh-scout worktree 的 `oss-project/`）：
   - `python3 scripts/lint.py`
   - `PYTHONPATH=src python3 -m unittest discover -s tests -v`
   - `PYTHONPATH=src python3 -m gh_pulse demo --summary`
   - 人工核查 `git status --short`、`git diff --stat`，确认无 `.env`、无私仓数据、无 `__pycache__`。
3. **落地为独立仓库**（由管家执行，尚未执行）：
   - 将 `oss-project/` 内容作为新仓库根：`git init` → `git add .` → `git commit -m "feat: initial gh-pulse-collect release-ready skeleton"`。
   - 仅创建远端、不自动推送：`gh repo create fergus9083/gh-pulse-collect --public --source=. --remote=origin`（需 L2 明确授权建公开仓）。
   - 复核待推提交：`git log -1 --stat`、`git status`。
   - `git push -u origin HEAD:main`（需 L2 明确授权 push）。
4. **CI 与首屏核验**：打开 Actions 页确认 `.github/workflows/ci.yml` 在 3.10 / 3.12 / 3.13 全绿；确认 README 安装命令与 `demo` 输出一致；必要时补 `.gitignore` 中本机生成文件。
5. **可选 Release**（默认不做，需单独审批）：确认 CI 绿后再打 `v0.1.0` tag 与 Release 说明（引用 `CHANGELOG.md`）。
6. **对外互动边界**：发布后**不**主动求 Star / Watch / Follow，**不**发 issue/PR 自推，**不**刷评论或冒充人类；如后续向 `gabrimatic/qwen3-asr-mlx` 等上游引用本工具，必须另走管家四问 + L2 审批。

## 4. 简历可写的一行与验证链接位

> **简历可写的一行**：开源 `gh-pulse-collect`——把生产环境的 GitHub 增速榜增量采集脚本工程化为零依赖、离线可测、原子去重的 Python CLI 与库，CI 全绿（MIT，19 个单测）。

| 验证项 | 链接位（发布后填写，当前不虚构） |
| --- | --- |
| 公开仓库 | `https://github.com/fergus9083/gh-pulse-collect`（待 L2 批准后生效） |
| CI 绿勾 | `<仓库>/actions/workflows/ci.yml`（待发布） |
| Release | `<仓库>/releases/tag/v0.1.0`（未创建） |
| 选型与真实来源依据 | 本目录 `SELECTION.md`（本地可核验） |

当前真实 Star / Fork / 外部引用数：**0 / 数据不足（未发布）**，不得在简历或对外文案中提前宣称人气指标。
