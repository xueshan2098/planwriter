import json
from pathlib import Path
from fastapi import APIRouter

router = APIRouter(prefix="/api/settings", tags=["settings"])

CONFIG_FILE = Path(__file__).parent.parent.parent / "data" / "model_configs.json"


def _load_configs() -> list[dict]:
    """Load model configs from JSON file, seeded with .env defaults."""
    from app.core.config import settings

    defaults = []
    if settings.BAILIAN_API_KEY:
        defaults.append({
            "id": "bailian-default",
            "name": "百炼",
            "provider": "bailian",
            "modelId": "qwen-max",
            "apiKey": settings.BAILIAN_API_KEY,
            "baseUrl": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "priority": 1,
            "enabled": True,
        })
    if settings.OPENAI_API_KEY:
        defaults.append({
            "id": "openai-default",
            "name": "OpenAI",
            "provider": "openai",
            "modelId": "gpt-4o",
            "apiKey": settings.OPENAI_API_KEY,
            "baseUrl": "https://api.openai.com/v1",
            "priority": 2,
            "enabled": True,
        })
    if settings.DEEPSEEK_API_KEY:
        defaults.append({
            "id": "deepseek-default",
            "name": "DeepSeek",
            "provider": "deepseek",
            "modelId": "deepseek-chat",
            "apiKey": settings.DEEPSEEK_API_KEY,
            "baseUrl": "https://api.deepseek.com/v1",
            "priority": 3,
            "enabled": True,
        })

    if CONFIG_FILE.exists():
        try:
            saved = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            # Merge: saved overrides take precedence, but keep defaults that aren't in saved
            saved_ids = {c["id"] for c in saved}
            merged = saved + [d for d in defaults if d["id"] not in saved_ids]
            return merged
        except (json.JSONDecodeError, KeyError):
            pass

    return defaults


def _save_configs(configs: list[dict]):
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(configs, ensure_ascii=False, indent=2), encoding="utf-8")


@router.get("/models")
async def get_models():
    configs = _load_configs()
    # Mask API keys for display
    result = []
    for c in configs:
        item = dict(c)
        key = item.get("apiKey", "")
        if key:
            item["apiKey"] = key[:4] + "****" + key[-4:] if len(key) > 8 else "****"
        result.append(item)
    return result


@router.put("/models")
async def update_models(configs: list[dict]):
    """Save model configs. API keys with **** are preserved from existing config."""
    existing = _load_configs()
    existing_map = {c["id"]: c for c in existing}

    merged = []
    for c in configs:
        cid = c.get("id", "")
        # If apiKey is masked, preserve the original
        if c.get("apiKey", "").find("****") >= 0 and cid in existing_map:
            c["apiKey"] = existing_map[cid].get("apiKey", "")
        merged.append(c)

    _save_configs(merged)
    return {"ok": True}
