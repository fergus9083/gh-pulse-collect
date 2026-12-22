# 开源项目选型（派单 C｜层 2「被使用」）

> 决策日期：2026-12-22 · 决策人视角：gh-scout（侦察官）· 供站长 L2 审批
> 证据边界：只引用本机真实已有代码与真实 issue；不虚构使用场景、fork 数、star 数或用户数。

## 候选对比

| 维度 | A. `gh-pulse-collect`（**推荐**）GitHub 增速榜增量采集与去重工具 | B. `asr-hotword-regression` 中文技术词热词稳定性回归框架 | C. `csp-secret-guard` 静态站点严格 CSP / 密钥守卫 CLI |
| --- | --- | --- | --- |
| 真实素材来源 | `github 管家/scripts/top30_collect.py`（204 行：GitHub Trending 月榜多语言页抓取、`parse_trending` 正则解析、大小写不敏感去重、按 `monthly_new_stars` 排名、`gh api` 补元数据、`--dry-run`、写回 `shown-repos.json`）与 `github 管家/scripts/weekly_collect.py`（95 行：仅公开仓、结构化 JSON、逐仓错误隔离、`--dry-run`）；口径见 `github 管家/top30/rules.md` | `gabrimatic/qwen3-asr-mlx` issue #2（作者 `fergus9083`，OPEN）：`qwen3-asr-mlx==0.3.0` / Apple Silicon / MLX `Qwen3-ASR-1.7B-bf16` / `tokenizers<1` / 显式 `zh`，约 51 秒中英混说中 `token` 被识作「偷坑」，`首 token 输出` 出现「手指吐出」「首字吐出」，构建 `context` 热词表后三次复跑仍不稳定；无录音与笔记原文 | 本 worktree 的 `scripts/check-secrets.sh`（机械密钥正则 + 合成样例自检 + 历史新增行扫描，不回显命中内容）与 `scripts/check-dist.mjs`、`CONTEXT.md` 的严格 CSP 边界规则 3/4/7/15 |
| 目标用户 | 做 GitHub 周报/月报、技术雷达、开源情报自动化的个人与小团队；需要「口径可复现 + 不重复上报」的人 | 做中文 ASR/语音笔记的开发者与模型包装维护者，需要把热词稳定性变成可回归的测试 | 部署静态站点（Astro/Hugo/纯 HTML）且需要 CSP 与凭证防线的个人/小团队 |
| 复用价值 | 高：把两个真实生产脚本中耦合在硬编码绝对路径、`curl`/`gh` 子进程上的核心逻辑抽成零依赖库 + CLI；`FixtureFetcher` 让采集/去重/排名可完全离线测试；原子写状态与 `--dry-run` 可直接复用 | 中高：问题具体、有上游 issue 与真实术语模式，但完整价值依赖 Apple Silicon + MLX 权重 + 真实音频；只发离线合成夹具容易被误解为「玩具」 | 中：`check-secrets.sh` 已有可直接复用的思路，但与 `intranet-nav-git` 的目录、部署与 CSP 豁免清单耦合较深，脱离原仓库后泛化成本高 |
| 简历含金量 | 高：可展示「生产脚本 → 可复用开源库」的工程化能力（纯函数解析、可插拔数据源、状态机、原子写、错误隔离、CLI、CI）；面试官可一条命令离线复现 | 高：ASR + 中文热词 + 回归测试是稀缺交叉点，且与真实上游 issue 直接关联；但演示门槛（模型/硬件）会削弱「点开即验证」 | 中：安全方向可讲，但同类密钥/CSP 检查器较多，差异化主要来自项目内部约定 |
| 工作量 | 小（约 1 个工作会话可交付发布就绪骨架，Python 标准库零外部依赖） | 中～大（离线测试框架易，真实模型适配器、版本兼容与热词基线需要反复实测，且与派单 B 的上游 PR 工作重叠） | 中（需把 bash/Node 逻辑重写并去仓库耦合，且要覆盖 CSP 例外与静态产物规则） |
| 隐私风险 | **低**：只读公开 Trending 页，默认不采集私仓、不需要 token；示例数据全合成，无路径/IP/密钥/真值 | 低～中：issue #2 已无音频与原文，但演示材料若不小心引入真实转写文本会有泄露风险 | 中：规则与示例易带出内网路径、主机信息或豁免清单细节 |
| 「被使用」潜力 | 高：安装即用、无需 GPU/模型/账号，离线夹具可用于教学与 CI | 中：受众窄且需本地模型环境 | 中：与现有成熟工具（gitleaks / CSP 检查器）竞争 |

## 推荐结论：A `gh-pulse-collect`

1. **真实痛点驱动，不是凭空发明**：`top30_collect.py` 把 `BASE = Path(...)` 写死在本机目录，解析与 `curl`/`gh` 子进程强耦合，去重库非原子写，无法被第二个人直接运行，也无法离线单测。`weekly_collect.py` 的「仅公开仓 + 错误隔离 + `--dry-run`」是同一类确定性采集范式。抽成开源库正是把「自己能跑」升级为「别人也能用」。
2. **最低验证门槛 = 最高「被使用」概率**：Python 标准库零依赖，GitHub Actions 也零依赖；不要求 Apple Silicon、模型权重、API token 或任何私有数据。面试官/用户 clone 后一条命令即可跑出与 README 一致的输出。
3. **隐私与合规最干净**：只读 GitHub 官方公开 Trending 页，不抓私仓、不刷 Star、不冒充人类；可 `--offline` 纯本地运行，并显式限制 HTTP 只能访问 `github.com/trending`，示例数据全部合成。
4. **与派单 A/B 不冲突**：B 路线负责 `qwen3-asr-mlx` issue #2 的上游 PR 候选，热词回归框架留作后续独立项目，避免同一真实素材重复变现。

## 明确不采用的虚构项

- 不声称当前已有 Star / Fork / 外部用户 / 被收录；发布前这些数字均为 0 或「数据不足」。
- 不把 `top30` 报告中的「三判断」写进工具输出：工具只做确定性取数与去重，判断层留给用户（与 `top30/rules.md` 的分工一致）。
