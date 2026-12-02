from __future__ import annotations
import yaml
from pathlib import Path

_LANGS: dict | None = None


def _load() -> dict:
    global _LANGS
    if _LANGS is None:
        p = Path(__file__).parents[1] / "config" / "languages.yaml"
        with open(p) as f:
            data = yaml.safe_load(f)
        _LANGS = data.get("languages", {})
    return _LANGS


def get_disclosure_text(language_code: str = "hi-IN") -> str:
    langs = _load()
    lang = langs.get(language_code, langs.get("hi-IN", {}))
    return lang.get("disclosure", "").strip()


def get_greeting(language_code: str = "hi-IN") -> str:
    langs = _load()
    lang = langs.get(language_code, langs.get("hi-IN", {}))
    return lang.get("greeting", "Hello")
