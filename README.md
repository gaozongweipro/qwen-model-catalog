# qwen-model-catalog

QwenCloud Token Plan 的 Codex 原生模型目录（`catalog.json`），由 GitHub Actions 每 6 小时从网关 `/models` 自动生成并部署到 GitHub Pages。

- 目录地址：`https://<用户名>.github.io/qwen-model-catalog/catalog.json`
- 仅包含对话模型（已过滤 `qwen-audio-*`、`qwen-image-*`、`wan*` 及内部路由 `auto` / `decision-model` / `happywan`）
- 仓库内不保存 API key；`QWEN_TOKEN_PLAN` 配置在仓库 Secrets 中

## 仓库设置

1. Settings → Pages → Build and deployment → Source 选 **GitHub Actions**
2. Settings → Secrets and variables → Actions → New repository secret：`QWEN_TOKEN_PLAN` = 千问 Token Plan API key
3. Actions 里手动运行一次 **Update model catalog**，或直接 push 触发

## Codex 配置

`~/.codex/config.toml` 的提供商段里把 `model_catalog_url` 指向部署好的地址：

```toml
[model_providers.gateway]
name = "千问"
base_url = "https://token-plan.maas.qianwenaiapi.com/compatible-mode/v1"
wire_api = "responses"
env_key = "QWEN_TOKEN_PLAN"
model_catalog_url = "https://<用户名>.github.io/qwen-model-catalog/catalog.json"

[features]
api_key_model_discovery = true
```

注意：Codex 请求 `model_catalog_url` 时会带上 `Authorization: Bearer <QWEN_TOKEN_PLAN>` 请求头，也就是 key 会发送给 GitHub Pages 所在主机。
