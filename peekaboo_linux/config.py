from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


DEFAULT_CONFIG: dict[str, Any] = {
    "providers": {
        "openai": {},
        "anthropic": {},
        "ollama": {"base_url": "http://localhost:11434"},
    }
}


def default_config_path() -> Path:
    root = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return root / "peekaboo-linux" / "config.json"


def default_state_dir() -> Path:
    root = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state"))
    return root / "peekaboo-linux"


def load_config(config_path: Path | str | None = None) -> dict[str, Any]:
    path = Path(config_path) if config_path else default_config_path()
    config = json.loads(json.dumps(DEFAULT_CONFIG))
    if path.exists():
        loaded = json.loads(path.read_text(encoding="utf-8"))
        for key, value in loaded.items():
            if isinstance(value, dict) and isinstance(config.get(key), dict):
                config[key].update(value)
            else:
                config[key] = value
    return config


def provider_names(config: dict[str, Any] | None = None) -> list[str]:
    env_value = os.environ.get("PEEKABOO_AI_PROVIDERS")
    if env_value:
        return [provider.strip() for provider in env_value.split(",") if provider.strip()]
    providers = (config or load_config()).get("providers", {})
    return list(providers)
