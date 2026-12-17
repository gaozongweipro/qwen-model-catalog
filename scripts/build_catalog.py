#!/usr/bin/env python3
"""Build a Codex-native model catalog from the QwenCloud Token Plan /models endpoint."""

import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path

DEFAULT_MODELS_URL = "https://token-plan.maas.qianwenaiapi.com/compatible-mode/v1/models"

INTERNAL_ROUTERS = {"auto", "decision-model", "happywan"}
NON_CHAT_PREFIXES = (
    "qwen-audio-",
    "qwen-image-",
    "wan",
)

LEVEL_DESCRIPTIONS = {
    "low": "Fast responses with lighter reasoning",
    "medium": "Balances speed and reasoning depth for everyday tasks",
    "high": "Greater reasoning depth for complex problems",
    "xhigh": "Extra high reasoning depth",
    "max": "Maximum reasoning effort",
}

# Capabilities mirrored from ~/.qwen/settings.json modelProviders.openai[]
KNOWN_MODELS = {
    "qwen3.8-max": {"levels": ["low", "medium", "xhigh"], "default": "xhigh", "image": True},
    "qwen4-max": {"levels": ["low", "high", "xhigh"], "default": "high", "image": True},
    "qwen3.8-flash": {"levels": ["low", "medium", "xhigh"], "default": "xhigh", "image": True},
    "qwen3.7-plus": {"levels": ["medium"], "default": "medium", "image": True},
    "qwen3.6-flash": {"levels": ["medium"], "default": "medium", "image": True},
    "qwen3.7-max": {"levels": ["medium"], "default": "medium", "image": False},
    "glm-5.2": {"levels": ["medium"], "default": "medium", "image": False},
    "glm-5.3": {"levels": ["medium"], "default": "medium", "image": False},
    "glm-5.4": {"levels": ["medium"], "default": "medium", "image": True},
    "deepseek-v4-pro": {"levels": ["low", "high", "xhigh"], "default": "high", "image": False},
    "deepseek-v4-pro-0813": {"levels": ["low", "high", "xhigh"], "default": "high", "image": False},
    "deepseek-v4-flash-0731": {"levels": ["low", "high", "xhigh"], "default": "high", "image": False},
    "deepseek-v4.1-flash": {"levels": ["low", "high", "xhigh"], "default": "high", "image": True},
    "deepseek-v4.1-flash-1017": {"levels": ["low", "high", "xhigh"], "default": "high", "image": False},
    "deepseek-v4.1-flash-1214": {"levels": ["low", "high", "xhigh"], "default": "high", "image": False},
}

DEFAULT_CAPABILITIES = {"levels": ["low", "medium", "high"], "default": "medium", "image": False}
CONTEXT_WINDOW = 1_000_000


def is_chat_model(model_id: str) -> bool:
    if model_id in INTERNAL_ROUTERS:
        return False
    return not model_id.startswith(NON_CHAT_PREFIXES)


def fetch_model_ids(url: str, api_key: str) -> list[str]:
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json",
            "User-Agent": "qwen-model-catalog-builder/1.0",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    return [entry["id"] for entry in payload["data"]]


def build_model_entry(model_id: str, priority: int) -> dict:
    caps = KNOWN_MODELS.get(model_id, DEFAULT_CAPABILITIES)
    levels = caps["levels"]
    modalities = ["text", "image"] if caps["image"] else ["text"]
    return {
        "slug": model_id,
        "display_name": model_id,
        "description": f"{model_id} via QwenCloud Token Plan (OpenAI-compatible gateway)",
        "default_reasoning_level": caps["default"],
        "supported_reasoning_levels": [
            {"effort": level, "description": LEVEL_DESCRIPTIONS[level]} for level in levels
        ],
        "shell_type": "unified_exec",
        "visibility": "list",
        "supported_in_api": True,
        "priority": priority,
        "additional_speed_tiers": [],
        "service_tiers": [],
        "available_access_programs": None,
        "availability_nux": None,
        "upgrade": None,
        # Codex 0.177.4 requires these keys; a null instructions_template fails decoding.
        "model_messages": {
            "instructions_template": "",
            "approvals": None,
            "collaboration_modes": None,
            "auto_review": None,
            "permissions": None,
            "multi_agent": None,
        },
        "include_skills_usage_instructions": False,
        "include_plugin_usage_instructions": False,
        "include_apps_usage_instructions": False,
        "default_reasoning_summary": "none",
        "support_verbosity": False,
        "default_verbosity": None,
        "apply_patch_tool_type": "freeform",
        "web_search_tool_type": "text",
        "truncation_policy": {"mode": "tokens", "limit": 10000},
        "supports_image_detail_original": False,
        "context_window": CONTEXT_WINDOW,
        "max_context_window": CONTEXT_WINDOW,
        "comp_hash": None,
        "effective_context_window_percent": 95,
        "experimental_supported_tools": [],
        "input_modalities": modalities,
        "supports_search_tool": False,
        "supports_experimental_context": False,
        "use_responses_lite": False,
        "supports_reasoning_effort_updates": False,
        "node_repl_auto_review_required": False,
        "node_repl_disabled": False,
        "tool_mode": None,
        "multi_agent_version": None,
        "multi_agent_reasoning_effort": None,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=os.environ.get("MODEL_LIST_URL", DEFAULT_MODELS_URL))
    parser.add_argument("--out", default="site", help="output directory for catalog.json")
    args = parser.parse_args()

    api_key = os.environ.get("QWEN_TOKEN_PLAN") or os.environ.get("QWENCLOUD_TOKEN_PLAN_API_KEY")
    if not api_key:
        print("error: set QWEN_TOKEN_PLAN or QWENCLOUD_TOKEN_PLAN_API_KEY", file=sys.stderr)
        return 2

    model_ids = fetch_model_ids(args.url, api_key)
    chat_ids = [model_id for model_id in model_ids if is_chat_model(model_id)]
    if not chat_ids:
        print("error: no chat models found in provider response", file=sys.stderr)
        return 1

    catalog = {
        "models": [
            build_model_entry(model_id, priority)
            for priority, model_id in enumerate(chat_ids, start=1)
        ]
    }

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "catalog.json"
    out_path.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"{len(model_ids)} ids from provider, {len(chat_ids)} chat models -> {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
