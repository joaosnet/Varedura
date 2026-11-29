"""Geolocalização de IP/host via ip-api.com (stdlib, com cache)."""

from __future__ import annotations

import json
import math
import threading
import urllib.request
from dataclasses import dataclass
from urllib.parse import quote

from rtsp.log import obter_logger

_log = obter_logger("geo")

# Cache em memória: host -> Geo | None (None = falhou/privado).
_cache: dict[str, "Geo | None"] = {}
_cache_lock = threading.Lock()


@dataclass(frozen=True)
class Geo:
    lat: float
    lon: float
    cidade: str
    pais: str
    query: str

    @property
    def local_txt(self) -> str:
        partes = [p for p in (self.cidade, self.pais) if p]
        return ", ".join(partes) or self.query


def geolocalizar(host: str = "", timeout: float = 5.0) -> Geo | None:
    """Geolocaliza um IP/hostname. host vazio = IP público desta máquina.

    Retorna None se falhar ou se for um IP privado (a API recusa).
    Resultados válidos (ou recusas explícitas da API) são cacheados por host.
    """
    chave = host or "__self__"
    with _cache_lock:
        if chave in _cache:
            return _cache[chave]

    url = (
        f"http://ip-api.com/json/{quote(host, safe='')}"
        if host
        else "http://ip-api.com/json/"
    )
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "varedura-rtsp/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
    except (OSError, ValueError) as exc:
        _log.warning("Geolocalização falhou (%s): %s", host or "self", exc)
        return None

    if not isinstance(dados, dict):
        return None

    if dados.get("status") != "success":
        _log.info("Geo sem sucesso (%s): %s", host or "self", dados.get("message"))
        with _cache_lock:
            _cache[chave] = None
        return None

    try:
        lat = float(dados["lat"])
        lon = float(dados["lon"])
    except (KeyError, TypeError, ValueError):
        return None
    if not (math.isfinite(lat) and math.isfinite(lon)):
        return None

    geo = Geo(
        lat=lat,
        lon=lon,
        cidade=str(dados.get("city", "") or ""),
        pais=str(dados.get("country", "") or ""),
        query=str(dados.get("query", host) or host),
    )
    _log.info("Geo %s -> %s (%.3f, %.3f)", host or "self", geo.local_txt, geo.lat, geo.lon)
    with _cache_lock:
        _cache[chave] = geo
    return geo
