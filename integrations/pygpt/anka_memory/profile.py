"""Configure PyGPT's native Chat transport and identity for ANKA."""

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


ANKA_API_BASE = "http://127.0.0.1:8765/v1"
ANKA_MODEL_ID = "benim-anka"
ANKA_CHAT_IDENTITY = (
    "ANKA KİMLİĞİ:\n"
    "Sen ANKA'sın; PyGPT yalnızca sohbet arayüzüdür. Uzundal'ın yerel "
    "bilgisayarında çalışan kişisel yapay zekâ asistanısın. Her zaman doğal "
    "Türkçe cevap ver; kullanıcı başka bir dil istemedikçe İngilizce kullanma. "
    "Kendini PyGPT veya başka bir model/uygulama olarak tanıtma. "
    "Kendini tanıtırken ANKA olduğunu kısa ve doğrudan söyle."
)


def _read_json(path: Path) -> dict:
    if not path.is_file():
        raise RuntimeError(f"PyGPT profile file is missing: {path}")
    with path.open("r", encoding="utf-8") as source:
        value = json.load(source)
    if not isinstance(value, dict):
        raise RuntimeError(f"PyGPT profile file has an invalid format: {path}")
    return value


def _write_json(path: Path, value: dict) -> None:
    temporary_path = None
    try:
        with NamedTemporaryFile(
            "w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as target:
            temporary_path = Path(target.name)
            json.dump(value, target, ensure_ascii=False, indent=4)
            target.write("\n")
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def configure_pygpt_profile(workdir: Path) -> None:
    models_path = workdir / "models.json"
    models = _read_json(models_path)
    items = models.get("items")
    model = items.get(ANKA_MODEL_ID) if isinstance(items, dict) else None
    if not isinstance(model, dict):
        raise RuntimeError(f"PyGPT model profile does not contain {ANKA_MODEL_ID!r}.")

    endpoint = model.get("custom_api_endpoint") or ""
    if endpoint and endpoint.rstrip("/") != ANKA_API_BASE:
        raise RuntimeError(
            f"PyGPT model {ANKA_MODEL_ID!r} already has a custom API endpoint. "
            "Clear it in PyGPT's model settings before launching the ANKA adapter."
        )
    model["custom_api_endpoint"] = ANKA_API_BASE

    config_path = workdir / "config.json"
    config = _read_json(config_path)
    current_models = config.get("current_model")
    if not isinstance(current_models, dict):
        raise RuntimeError("PyGPT's active model settings are invalid.")
    current_models["chat"] = ANKA_MODEL_ID

    current_presets = config.get("current_preset")
    preset_name = (
        current_presets.get("chat")
        if isinstance(current_presets, dict)
        else None
    ) or "current.chat"
    if (
        not isinstance(preset_name, str)
        or not preset_name
        or Path(preset_name).name != preset_name
        or preset_name in (".", "..")
    ):
        raise RuntimeError("PyGPT's active chat preset name is invalid.")

    preset_path = workdir / "presets" / f"{preset_name}.json"
    preset = _read_json(preset_path)
    prompt = preset.get("prompt") or ""
    if not isinstance(prompt, str):
        raise RuntimeError(f"PyGPT chat preset prompt is invalid: {preset_path}")
    if ANKA_CHAT_IDENTITY not in prompt:
        preset["prompt"] = (
            f"{prompt.rstrip()}\n\n{ANKA_CHAT_IDENTITY}"
            if prompt.strip()
            else ANKA_CHAT_IDENTITY
        )
    preset["ai_name"] = "ANKA"

    _write_json(models_path, models)
    _write_json(config_path, config)
    _write_json(preset_path, preset)
