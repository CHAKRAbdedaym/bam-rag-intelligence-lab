"""Vérifie l'authentification via la liste des modèles ; aucune génération ni token facturé."""

import json
from pathlib import Path
from google import genai
from google.genai import types

values = dict(
    line.split("=", 1)
    for line in Path(".env.local").read_text().splitlines()
    if "=" in line
)
try:
    client = genai.Client(
        api_key=values["GEMINI_API_KEY"], http_options=types.HttpOptions(timeout=20000)
    )
    models = list(client.models.list())
    result = {
        "authentication": "accepted",
        "model_available": any("gemini-2.5-flash" in (m.name or "") for m in models),
        "generation_tested": False,
    }
except Exception as exc:
    result = {
        "authentication": "rejected_or_unavailable",
        "http_code": getattr(exc, "code", None),
        "generation_tested": False,
    }
Path("experiments/gemini-check.json").write_text(json.dumps(result, indent=2))
print(json.dumps(result))
