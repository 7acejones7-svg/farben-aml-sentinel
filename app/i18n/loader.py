from __future__ import annotations

import json

from app.config import LOCALES_DIR

SUPPORTED = {"zh-CN", "en-US", "pt-BR"}


def load_locale(locale: str) -> dict | None:
    if locale not in SUPPORTED:
        return None
    return json.loads((LOCALES_DIR / f"{locale}.json").read_text(encoding="utf-8"))


def flatten_keys(value: dict, prefix: str = "") -> set[str]:
    keys = set()
    for key, item in value.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(item, dict):
            keys |= flatten_keys(item, path)
        else:
            keys.add(path)
    return keys


def validate_locale_parity() -> dict:
    packs = {locale: load_locale(locale) for locale in SUPPORTED}
    base = flatten_keys(packs["en-US"])
    missing = {locale: sorted(base - flatten_keys(pack)) for locale, pack in packs.items()}
    extra = {locale: sorted(flatten_keys(pack) - base) for locale, pack in packs.items()}
    return {"valid": all(not v for v in missing.values()) and all(not v for v in extra.values()), "missing": missing, "extra": extra, "key_count": len(base)}
