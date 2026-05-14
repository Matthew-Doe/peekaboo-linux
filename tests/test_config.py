import json

from peekaboo_linux.config import default_config_path, load_config, provider_names


def test_load_config_reads_json_file(tmp_path):
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps({"providers": {"openai": {"model": "gpt-4.1"}}}), encoding="utf-8")

    config = load_config(config_path=config_path)

    assert config["providers"]["openai"]["model"] == "gpt-4.1"


def test_provider_names_prefers_env(monkeypatch):
    monkeypatch.setenv("PEEKABOO_AI_PROVIDERS", "openai,anthropic,ollama")

    assert provider_names({}) == ["openai", "anthropic", "ollama"]


def test_default_config_path_uses_xdg_config_home(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))

    assert default_config_path() == tmp_path / "peekaboo-linux" / "config.json"
