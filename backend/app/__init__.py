"""Configuration locale des secrets serveur, sans écrasement de l'environnement."""

import os
from pathlib import Path

_local = Path(__file__).resolve().parents[2] / ".env.local"
if _local.exists():
    for _line in _local.read_text().splitlines():
        if "=" in _line and not _line.lstrip().startswith("#"):
            _key, _value = _line.split("=", 1)
            if _key in {
                "GEMINI_API_KEY",
                "GEMINI_MODEL",
                "EMBEDDING_MODEL",
                "EMBEDDING_DEVICE",
            }:
                os.environ.setdefault(_key, _value)
