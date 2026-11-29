"""Internationalization (i18n) module for Varedura.

Provides a simple JSON-based translation system with:
- Auto-detection of system language
- User preference persistence
- Fallback to Portuguese (original language)
"""

from __future__ import annotations

import json
import locale
import os
import re
import threading
from pathlib import Path
from typing import Optional

_LOCALES_DIR = Path(__file__).parent
_SUPPORTED_LANGUAGES = ("pt", "en")
_DEFAULT_LANGUAGE = "pt"
_PREFS_FILE = Path.home() / ".varedura_lang.json"

_LOCALE_ALIASES = {
    "pt": "pt",
    "por": "pt",
    "portuguese": "pt",
    "português": "pt",
    "en": "en",
    "eng": "en",
    "english": "en",
}

_state_lock = threading.RLock()
_translations: dict[str, str] = {}
_current_language: str = _DEFAULT_LANGUAGE


def _normalize_locale(system_locale: str | None) -> str:
    """Normalize OS locale strings (e.g. 'English_United States', 'pt-BR.UTF-8') to supported codes."""
    if not system_locale:
        return ""
    head = str(system_locale).split(".", 1)[0].split("@", 1)[0].strip()
    if not head:
        return ""
    token = re.split(r"[_-]", head, maxsplit=1)[0].strip().lower()
    return _LOCALE_ALIASES.get(token, "")


def _detect_system_language() -> str:
    """Detect the system language and return a supported language code."""
    candidates: list[str | None] = []
    try:
        candidates.append(locale.getlocale()[0])
    except Exception:
        pass
    for env_var in ("LC_ALL", "LC_MESSAGES", "LANG"):
        val = os.environ.get(env_var)
        if val:
            candidates.append(val)
    other_language = False
    for raw in candidates:
        lang_code = _normalize_locale(raw)
        if lang_code in _SUPPORTED_LANGUAGES:
            return lang_code
        token = re.split(r"[_.@-]", str(raw or "").strip(), maxsplit=1)[0].lower()
        if token and token not in {"c", "posix"}:
            other_language = True
    # Sistema num idioma sem tradução: inglês serve a mais gente que português.
    # Sem nenhum idioma detectável (ex.: Termux sem LANG) fica o original.
    return "en" if other_language else _DEFAULT_LANGUAGE


def _load_preference() -> Optional[str]:
    """Load user language preference from disk."""
    try:
        if _PREFS_FILE.exists():
            data = json.loads(_PREFS_FILE.read_text(encoding="utf-8"))
            lang = data.get("language", "").lower()
            if lang in _SUPPORTED_LANGUAGES:
                return lang
    except Exception:
        pass
    return None


def save_preference(language: str) -> None:
    """Save user language preference to disk."""
    try:
        _PREFS_FILE.write_text(
            json.dumps({"language": language}, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def _load_translations(language: str) -> dict[str, str]:
    """Load translation file for a given language."""
    path = _LOCALES_DIR / f"{language}.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        # Fallback to default language
        fallback = _LOCALES_DIR / f"{_DEFAULT_LANGUAGE}.json"
        return json.loads(fallback.read_text(encoding="utf-8"))


def init(language: Optional[str] = None) -> str:
    """Initialize the i18n system.

    Args:
        language: Force a specific language. If None, checks user preference
                  then falls back to system language detection.

    Returns:
        The language code that was loaded.
    """
    global _translations, _current_language

    if language and language in _SUPPORTED_LANGUAGES:
        chosen = language
    else:
        pref = _load_preference()
        chosen = pref if pref else _detect_system_language()

    loaded = _load_translations(chosen)
    with _state_lock:
        _current_language = chosen
        _translations = loaded
        return _current_language


def set_language(language: str) -> str:
    """Switch language at runtime and save preference.

    Returns:
        The language code that was set.
    """
    global _translations, _current_language

    if language not in _SUPPORTED_LANGUAGES:
        language = _DEFAULT_LANGUAGE

    loaded = _load_translations(language)
    with _state_lock:
        _current_language = language
        _translations = loaded
    save_preference(language)
    return language


def get_language() -> str:
    """Return the current language code."""
    with _state_lock:
        return _current_language


def get_supported_languages() -> tuple[str, ...]:
    """Return tuple of supported language codes."""
    return _SUPPORTED_LANGUAGES


def format_datetime(value, fmt: str) -> str:
    """``strftime`` com a ordem de data do idioma ativo.

    Os formatos do código são escritos em dia/mês/ano (português).  Fora do
    português a data sai em ISO (ano-mês-dia), que nenhum leitor confunde:
    ``03/04/2026`` é 3 de abril no Brasil e 4 de março nos EUA.
    """
    return value.strftime(date_format(fmt))


def date_format(fmt: str) -> str:
    """Formato ``strftime`` na ordem de data do idioma ativo (ver acima)."""
    if _current_language != "pt":
        fmt = fmt.replace("%d/%m/%Y", "%Y-%m-%d").replace("%d/%m", "%m-%d")
    return fmt


def t(key: str, **kwargs) -> str:
    """Translate a key, with optional format arguments.

    Args:
        key: Dot-separated translation key (e.g. "menu.title")
        **kwargs: Format arguments for string interpolation

    Returns:
        Translated string, or the key itself if not found.
    """
    with _state_lock:
        if not _translations:
            init()
        value = _translations.get(key, key)
    if kwargs:
        try:
            return value.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            return value
    return value
