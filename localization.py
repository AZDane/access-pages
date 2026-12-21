"""Guest text and optional owner translations; no authorization decisions."""
from functools import lru_cache
import json
from pathlib import Path
import re

LANGUAGES = ("en", "th", "nl", "es", "fr", "de")


def language_code(value):
    return value if isinstance(value, str) and value in LANGUAGES else "en"


def browser_language(header):
    choices = []
    for index, entry in enumerate(str(header or "").split(",")[:20]):
        parts = entry.strip().split(";")
        language = parts[0].lower().split("-")[0]
        try:
            quality = float(parts[1].strip().removeprefix("q=")) if len(parts) > 1 else 1
        except ValueError:
            continue
        if language in LANGUAGES and 0 < quality <= 1:
            choices.append((-quality, index, language))
    return min(choices)[2] if choices else "en"


@lru_cache(maxsize=1)
def _catalog():
    return json.loads((Path(__file__).parent / "static" / "guest-translations.json").read_text(encoding="utf-8"))


def translate(key, language="en", **values):
    text = _catalog().get(language_code(language), {}).get(key, key)
    return re.sub(r"\{([a-z_]+)\}", lambda match: str(values.get(match[1], match[0])), text)


def validate_translations(value, resource_ids):
    if not isinstance(value, dict) or set(value) - set(LANGUAGES):
        raise ValueError("Choose only the six supported guest languages")
    result = {}
    for language, fields in value.items():
        if not isinstance(fields, dict) or set(fields) - {"title", "description", "resource_names"}:
            raise ValueError("Invalid translated page fields")
        translated = {}
        for key, limit in (("title", 80), ("description", 240)):
            if key in fields:
                text = fields[key]
                if not isinstance(text, str) or len(text) > limit:
                    raise ValueError(f"Translated {key} must be at most {limit} characters")
                if text.strip():
                    translated[key] = text.strip()
        names = fields.get("resource_names", {})
        if not isinstance(names, dict) or len(names) > 500:
            raise ValueError("Invalid translated device names")
        translated_names = {}
        for resource_id, name in names.items():
            if not isinstance(name, str) or len(name) > 120:
                raise ValueError("Translated device names must be at most 120 characters")
            if resource_id in resource_ids and name.strip():
                translated_names[resource_id] = name.strip()
        if translated_names:
            translated["resource_names"] = translated_names
        if translated:
            result[language] = translated
    return result
