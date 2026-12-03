# 安装与运行

## 安装到 Agent

把 `dist/novacomply-listing-compliance-<version>.zip` 解压到 Agent 的 skills 目录，保证目录内直接是 `SKILL.md`：

| Agent | 项目级 | 全局 |
|---|---|---|
| OpenCode | `.opencode/skills/novacomply-listing-compliance/` | `~/.config/opencode/skills/novacomply-listing-compliance/` |
| Claude Code | `.claude/skills/novacomply-listing-compliance/` | `~/.claude/skills/novacomply-listing-compliance/` |

也可以用仓库脚本生成 zip：

```bash
python scripts/package_skill.py
```

## 方式一：使用公开演示端点（默认，零安装）

技能脚本只用 Python 标准库，默认请求：

```text
https://novacomply.mira-wlyl5698.workers.dev
```

验证连通性：

```bash
python - <<'PY'
import json, urllib.request
req = urllib.request.Request(
    "https://novacomply.mira-wlyl5698.workers.dev/healthz",
    headers={"User-Agent": "NovaComply-Skill/1.0"},
)
print(json.dumps(json.load(urllib.request.urlopen(req, timeout=30)), ensure_ascii=False, indent=2))
PY
```

`healthz` 会返回默认市场、规则版本、政策索引版本和模型版本。

> 公开端点是演示环境，内置虚构规则/政策，并会把 listing 内容发送到远端。敏感数据请使用方式二。

## 方式二：本地运行完整引擎

```bash
cd novacomply
python -m pip install -e ".[dev]"
python scripts/serve.py
# http://127.0.0.1:8000/       演示页
# http://127.0.0.1:8000/docs   API
```

然后把技能指向本地：

```bash
export NOVACOMPLY_API_BASE=http://127.0.0.1:8000   # PowerShell: $env:NOVACOMPLY_API_BASE='http://127.0.0.1:8000'
python scripts/review_listing.py --input listing.json
```

不配置模型 key 时，本地服务只跑硬规则；配置后会启用 BM25 政策检索 + 语义审查。配置项：

```bash
NOVACOMPLY_LLM_API_KEY=sk-...
NOVACOMPLY_LLM_BASE_URL=https://api.openai.com/v1
NOVACOMPLY_LLM_MODEL=gpt-4o-mini
NOVACOMPLY_LLM_TIMEOUT=20
NOVACOMPLY_LLM_MAX_RETRIES=2
NOVACOMPLY_LLM_RETRY_BACKOFF=0.5
```

适配器走 OpenAI 兼容的 `/chat/completions`，可接 OpenAI、DeepSeek、Moonshot、vLLM、Ollama 等。

### Docker

```bash
docker build -t novacomply .
docker run --rm -p 8000:8000 --env-file .env novacomply
```

### 自定义规则包

规则是 JSON，政策是带 frontmatter 的 Markdown。新增市场时：

1. 在 `data/markets/<market>.json` 写市场清单，声明 `base_rules`、`rule_files`、`policy_dirs`。
2. 覆盖规则放在 `data/markets/<market>/rules.json`，政策放在 `data/markets/<market>/policies/`。
3. 重启本地服务；`GET /v1/markets` 应能看到新市场。

规则/政策改动后，旧缓存和旧冻结集结果不再可比；批量脚本请加 `--no-cache`。

## 网络与代理

- 脚本使用标准库 `urllib`，自动读取 `HTTPS_PROXY` / `HTTP_PROXY`。
- 如果只有 Windows 系统代理（IE/WinHTTP），需要显式导出：

  ```powershell
  $env:HTTPS_PROXY = 'http://127.0.0.1:7890'
  $env:HTTP_PROXY  = 'http://127.0.0.1:7890'
  ```

- 默认 Python User-Agent 可能被 Cloudflare 拦截；脚本已固定 `NovaComply-Skill/1.0`，不要去掉。

## 输出目录

```text
<cwd>/novacomply/<YYYY-MM-DD>/<session>/data/
```

- `SESSION_ID` 环境变量用于聚合同一任务；未设置时为 `default`。
- 目录必须可写；脚本不会回退到 `/tmp`。
- 缓存位于 `<cwd>/novacomply/.cache/novacomply-listing-compliance/`。

## 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| `HTTP 403` + Cloudflare 页面 | 默认 Python UA 被拦 | 使用技能脚本，或显式带 `User-Agent: NovaComply-Skill/1.0`。 |
| `无法连接 ...` | 未走代理 / 端点不可达 | 设置 `HTTPS_PROXY`；确认 `NOVACOMPLY_API_BASE`。 |
| `HTTP 422` | 未知市场或参数越界 | `GET /v1/markets` 确认市场；检查 `top_k` 等参数。 |
| `degraded_reason` 非空 | 模型超时、配额、schema 失败等 | 这是 fail closed 的 `manual_review`，不是 pass；按错误码处理后再决定是否重跑。 |
| 批量很慢 | Cloudflare 演示按轮询推进 | 等待脚本轮询；不要并发重复创建任务。 |
| `pass` 但用户仍担心 | `pass` 只覆盖当前规则与证据 | 说明边界；需要 IP/TRO 时改用专门技能。 |

## 安全

- 不要把 API key、店铺凭据、个人信息写入 listing 字段或日志。
- 公开演示端点不要发送未公开商品数据。
- 本地部署时 `.env` 不进入版本控制；容器运行时注入。
