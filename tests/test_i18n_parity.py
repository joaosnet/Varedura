"""Parity and integrity tests for i18n locale files."""

from __future__ import annotations

import json
from pathlib import Path
from string import Formatter

I18N_DIR = Path(__file__).resolve().parents[1] / "i18n"


def _load_locale(lang: str) -> dict[str, str]:
    path = I18N_DIR / f"{lang}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _field_names(template: str) -> set[str]:
    return {
        field_name
        for _, field_name, _, _ in Formatter().parse(template)
        if field_name is not None
    }


def test_i18n_pt_en_key_parity() -> None:
    pt = _load_locale("pt")
    en = _load_locale("en")
    assert set(pt.keys()) == set(en.keys())


def test_i18n_all_values_non_empty_strings() -> None:
    for lang in ("pt", "en"):
        data = _load_locale(lang)
        assert data, f"{lang}.json must not be empty"
        for key, value in data.items():
            assert isinstance(value, str), f"{lang}:{key} must be str"
            assert value.strip(), f"{lang}:{key} must not be empty"


def test_i18n_placeholder_parity() -> None:
    pt = _load_locale("pt")
    en = _load_locale("en")
    for key in pt:
        assert _field_names(pt[key]) == _field_names(en[key]), (
            f"Placeholder mismatch for {key}: pt={pt[key]!r} en={en[key]!r}"
        )


def test_i18n_locale_normalization_and_safe_format(monkeypatch, tmp_path) -> None:
    import i18n

    assert i18n._normalize_locale("English_United States.1252") == "en"
    assert i18n._normalize_locale("Portuguese_Brazil.1252") == "pt"
    assert i18n._normalize_locale("pt-BR.UTF-8") == "pt"
    assert i18n._normalize_locale("en-US") == "en"

    monkeypatch.setattr(i18n, "_PREFS_FILE", tmp_path / "missing_lang.json")
    monkeypatch.setattr(i18n.locale, "getlocale", lambda: ("English_United States", "1252"))
    assert i18n._detect_system_language() == "en"

    i18n.init("pt")
    # Missing/bad kwargs or ValueError format specifier must not crash t()
    raw = i18n.t("stalker.speed_subtitle", down="bad", up=10, min=80)
    assert isinstance(raw, str) and raw
    assert i18n.t("dashboard.gateway") == "Gateway ({ip})"


def test_unsupported_system_language_falls_back_to_english(monkeypatch):
    import i18n

    for name in ("LC_ALL", "LC_MESSAGES", "LANG"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(i18n.locale, "getlocale", lambda: ("Spanish_Spain", "1252"))
    assert i18n._detect_system_language() == "en"
    monkeypatch.setattr(i18n.locale, "getlocale", lambda: ("de_DE", "UTF-8"))
    assert i18n._detect_system_language() == "en"
    # Sem idioma detectável (ex.: Termux sem LANG) continua no idioma original.
    monkeypatch.setattr(i18n.locale, "getlocale", lambda: (None, None))
    assert i18n._detect_system_language() == "pt"
    monkeypatch.setattr(i18n.locale, "getlocale", lambda: ("C", None))
    assert i18n._detect_system_language() == "pt"
