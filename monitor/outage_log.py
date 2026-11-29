"""Evidência persistente de qualidade: amostras de latência/perda e quedas.

Duas fontes alimentam os mesmos arquivos:

- a TUI, enquanto o monitor de ping está ligado (precisão de segundos);
- o agendador headless (``monitor/auto_speed.py``), a cada 15 minutos, com uma
  rajada curta de pings (precisão de um intervalo).

``~/.varedura_quality.jsonl`` guarda uma amostra agregada por janela.  Cada
amostra também serve de "batimento": só o tempo coberto por amostras conta como
monitorado, então a disponibilidade nunca presume que a rede estava de pé
enquanto o aparelho estava desligado.

``~/.varedura_outages.json`` guarda as quedas (início, fim, escopo).  Escopo
``isp`` = o gateway responde mas a internet não; ``local`` = nem o gateway
responde (cabo, Wi-Fi, energia) e não entra na conta da operadora.

Só stdlib e nenhum I/O no import.
"""

from __future__ import annotations

import datetime
import json
import os
import threading
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean, pstdev
from typing import Iterable, Sequence

QUALITY_FILE = Path.home() / ".varedura_quality.jsonl"
OUTAGE_FILE = Path.home() / ".varedura_outages.json"
SLOT_MINUTES = 15
MAX_QUALITY_RECORDS = 20000  # ~7 meses de amostras de 15 min
MAX_OUTAGES = 2000
OPEN_AFTER_FAILURES = 5
# Queda aberta sem notícia há mais que isso é encerrada na última observação:
# o aparelho foi desligado, não dá para afirmar que a rede continuou fora.
STALE_SECONDS = 2 * SLOT_MINUTES * 60
TOUCH_SECONDS = 60.0
AGGREGATE_SECONDS = 300.0

SCOPE_ISP = "isp"
SCOPE_LOCAL = "local"


def _atomic_write(path: Path, text: str) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


# ---------------------------------------------------------------------------
# Amostras de qualidade
# ---------------------------------------------------------------------------
@dataclass(frozen=True, slots=True)
class QualitySample:
    timestamp: datetime.datetime
    latency_ms: float | None  # None = nenhuma resposta na janela
    jitter_ms: float = 0.0
    loss_pct: float = 0.0
    probes: int = 0
    profile_id: str = ""
    network_kind: str = ""


def summarize_pings(values: Sequence[float | None]) -> tuple[float | None, float, float]:
    """``(latência média, jitter, perda %)`` de uma sequência de pings."""
    if not values:
        return None, 0.0, 0.0
    valid = [float(value) for value in values if value is not None]
    loss = (len(values) - len(valid)) / len(values) * 100
    if not valid:
        return None, 0.0, loss
    jitter = pstdev(valid) if len(valid) > 1 else 0.0
    return fmean(valid), jitter, loss


_quality_lock = threading.Lock()


def record_quality_sample(sample: QualitySample, path: Path | None = None) -> None:
    """Acrescenta uma amostra ao histórico (falhas de disco são ignoradas)."""
    target = path or QUALITY_FILE
    line = json.dumps(
        {
            "ts": sample.timestamp.isoformat(timespec="seconds"),
            "lat": None if sample.latency_ms is None else round(sample.latency_ms, 1),
            "jit": round(float(sample.jitter_ms), 1),
            "loss": round(float(sample.loss_pct), 1),
            "n": int(sample.probes),
            "profile": sample.profile_id,
            "net": sample.network_kind,
        }
    )
    with _quality_lock:
        try:
            with target.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")
        except OSError:
            pass


def load_quality_samples(
    *,
    profile_id: str | None = None,
    since: datetime.datetime | None = None,
    path: Path | None = None,
) -> list[QualitySample]:
    target = path or QUALITY_FILE
    with _quality_lock:
        try:
            lines = target.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
    samples: list[QualitySample] = []
    for line in lines[-MAX_QUALITY_RECORDS:]:
        try:
            raw = json.loads(line)
            latency = raw.get("lat")
            sample = QualitySample(
                timestamp=datetime.datetime.fromisoformat(str(raw["ts"])),
                latency_ms=None if latency is None else float(latency),
                jitter_ms=float(raw.get("jit") or 0.0),
                loss_pct=float(raw.get("loss") or 0.0),
                probes=int(raw.get("n") or 0),
                profile_id=str(raw.get("profile") or ""),
                network_kind=str(raw.get("net") or ""),
            )
        except (KeyError, TypeError, ValueError):
            continue
        if profile_id is not None and sample.profile_id != profile_id:
            continue
        if since is not None and sample.timestamp < since:
            continue
        samples.append(sample)
    return samples


def monitored_seconds(
    samples: Iterable[QualitySample],
    start: datetime.datetime,
    end: datetime.datetime,
) -> float:
    """Tempo coberto por amostras em ``[start, end)``, em intervalos de 15 min."""
    slot = SLOT_MINUTES * 60
    slots = {
        int(sample.timestamp.timestamp() // slot)
        for sample in samples
        if start <= sample.timestamp < end
    }
    return float(min(len(slots) * slot, max(0.0, (end - start).total_seconds())))


class QualityAggregator:
    """Junta os pings de 1 s da TUI em uma amostra a cada cinco minutos."""

    def __init__(self, window_seconds: float = AGGREGATE_SECONDS) -> None:
        self._window = window_seconds
        self._values: list[float | None] = []
        self._started: datetime.datetime | None = None
        self._last_when: datetime.datetime | None = None
        self._profile_id: str = ""
        self._network_kind: str = ""

    def flush(self, now: datetime.datetime | None = None) -> QualitySample | None:
        """Fecha a janela parcial atual se houver ao menos um probe."""
        if not self._values:
            return None
        stamp = now or self._last_when or self._started or datetime.datetime.now()
        latency, jitter, loss = summarize_pings(self._values)
        sample = QualitySample(
            timestamp=stamp,
            latency_ms=latency,
            jitter_ms=jitter,
            loss_pct=loss,
            probes=len(self._values),
            profile_id=self._profile_id,
            network_kind=self._network_kind,
        )
        self._values = []
        self._started = None
        self._last_when = None
        self._profile_id = ""
        self._network_kind = ""
        return sample

    def add(
        self,
        when: datetime.datetime,
        latency_ms: float | None,
        *,
        profile_id: str = "",
        network_kind: str = "",
    ) -> QualitySample | None:
        """Devolve a amostra fechada quando a janela termina (senão ``None``)."""
        if self._values and (
            (self._profile_id and profile_id != self._profile_id)
            or (self._network_kind and network_kind != self._network_kind)
        ):
            flushed = self.flush()
            self._started = when
            self._last_when = when
            self._profile_id = profile_id
            self._network_kind = network_kind
            self._values.append(latency_ms)
            return flushed
        if self._started is None:
            self._started = when
        if profile_id and not self._profile_id:
            self._profile_id = profile_id
        if network_kind and not self._network_kind:
            self._network_kind = network_kind
        self._last_when = when
        self._values.append(latency_ms)
        if (when - self._started).total_seconds() < self._window:
            return None
        return self.flush(when)


# ---------------------------------------------------------------------------
# Quedas
# ---------------------------------------------------------------------------
@dataclass(frozen=True, slots=True)
class Outage:
    start: datetime.datetime
    end: datetime.datetime | None  # None = em andamento
    scope: str = SCOPE_ISP
    profile_id: str = ""
    network_kind: str = ""
    last_seen: datetime.datetime | None = None

    def effective_end(self, now: datetime.datetime) -> datetime.datetime:
        if self.end is not None:
            return self.end
        seen = self.last_seen or self.start
        return seen if (now - seen).total_seconds() > STALE_SECONDS else now

    def seconds(self, now: datetime.datetime) -> float:
        return max(0.0, (self.effective_end(now) - self.start).total_seconds())

    def overlap_seconds(
        self, start: datetime.datetime, end: datetime.datetime, now: datetime.datetime
    ) -> float:
        begin = max(self.start, start)
        finish = min(self.effective_end(now), end)
        return max(0.0, (finish - begin).total_seconds())


def _outage_to_dict(outage: Outage) -> dict:
    return {
        "start": outage.start.isoformat(timespec="seconds"),
        "end": outage.end.isoformat(timespec="seconds") if outage.end else None,
        "scope": outage.scope,
        "profile": outage.profile_id,
        "net": outage.network_kind,
        "seen": outage.last_seen.isoformat(timespec="seconds")
        if outage.last_seen
        else None,
    }


def _outage_from_dict(raw: object) -> Outage | None:
    if not isinstance(raw, dict):
        return None
    try:
        start = datetime.datetime.fromisoformat(str(raw["start"]))
        end = datetime.datetime.fromisoformat(str(raw["end"])) if raw.get("end") else None
        seen = datetime.datetime.fromisoformat(str(raw["seen"])) if raw.get("seen") else None
    except (KeyError, TypeError, ValueError):
        return None
    scope = str(raw.get("scope") or SCOPE_ISP)
    return Outage(
        start=start,
        end=end,
        scope=scope if scope in {SCOPE_ISP, SCOPE_LOCAL} else SCOPE_ISP,
        profile_id=str(raw.get("profile") or ""),
        network_kind=str(raw.get("net") or ""),
        last_seen=seen,
    )


class OutageTracker:
    """Abre uma queda após falhas seguidas e fecha na primeira resposta."""

    def __init__(
        self, path: Path | None = None, open_after: int = OPEN_AFTER_FAILURES
    ) -> None:
        self._explicit_path = path
        self._open_after = max(1, int(open_after))
        self._lock = threading.Lock()
        self._streak = 0
        self._streak_start: datetime.datetime | None = None
        self._last_touch: datetime.datetime | None = None
        self._last_seen_mtime_ns: int | None = None

    @property
    def _path(self) -> Path:
        return self._explicit_path or OUTAGE_FILE

    def _stat_mtime_ns(self) -> int | None:
        try:
            return self._path.stat().st_mtime_ns
        except OSError:
            return None

    def _load(self) -> list[Outage]:
        self._last_seen_mtime_ns = self._stat_mtime_ns()
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        items = raw.get("events") if isinstance(raw, dict) else None
        if not isinstance(items, list):
            return []
        return [outage for outage in map(_outage_from_dict, items) if outage is not None]

    def _save(self, outages: list[Outage]) -> None:
        payload = {"events": [_outage_to_dict(item) for item in outages[-MAX_OUTAGES:]]}
        try:
            _atomic_write(self._path, json.dumps(payload, indent=1))
            self._last_seen_mtime_ns = self._stat_mtime_ns()
        except OSError:
            pass

    def observe(
        self,
        when: datetime.datetime,
        *,
        external_ok: bool,
        gateway_ok: bool | None = None,
        profile_id: str = "",
        network_kind: str = "",
        open_after: int | None = None,
    ) -> str:
        """Registra uma observação. Devolve ``"opened"``, ``"closed"`` ou ``""``."""
        threshold = self._open_after if open_after is None else max(1, int(open_after))
        with self._lock:
            if external_ok:
                had_streak = self._streak >= threshold
                self._streak = 0
                self._streak_start = None
                # Só lê o disco quando pode haver queda aberta por este processo,
                # na primeira observação boa, ou se outro processo alterou o arquivo.
                if not had_streak and self._last_touch is not None:
                    current_mtime = self._stat_mtime_ns()
                    if current_mtime is None or current_mtime == self._last_seen_mtime_ns:
                        return ""
                self._last_touch = when
                outages = self._load()
                if not outages or outages[-1].end is not None:
                    return ""
                last = outages[-1]
                end = last.effective_end(when)
                outages[-1] = Outage(
                    last.start, end, last.scope, last.profile_id, last.network_kind, end
                )
                self._save(outages)
                return "closed"

            self._streak += 1
            if self._streak_start is None:
                self._streak_start = when
            if self._streak < threshold:
                return ""
            outages = self._load()
            scope = SCOPE_LOCAL if gateway_ok is False else SCOPE_ISP
            if outages and outages[-1].end is None:
                last = outages[-1]
                if (when - (last.last_seen or last.start)).total_seconds() > STALE_SECONDS:
                    # Queda antiga sem acompanhamento: encerra e abre outra.
                    seen = last.last_seen or last.start
                    outages[-1] = Outage(
                        last.start, seen, last.scope, last.profile_id,
                        last.network_kind, seen,
                    )
                else:
                    touched = self._last_touch
                    if (
                        touched is not None
                        and (when - touched).total_seconds() < TOUCH_SECONDS
                    ):
                        return ""
                    self._last_touch = when
                    outages[-1] = Outage(
                        last.start, None, last.scope, last.profile_id,
                        last.network_kind, when,
                    )
                    self._save(outages)
                    return ""
            self._last_touch = when
            outages.append(
                Outage(
                    start=self._streak_start or when,
                    end=None,
                    scope=scope,
                    profile_id=profile_id,
                    network_kind=network_kind,
                    last_seen=when,
                )
            )
            self._save(outages)
            return "opened"

    def outages(
        self,
        *,
        since: datetime.datetime | None = None,
        profile_id: str | None = None,
        now: datetime.datetime | None = None,
    ) -> list[Outage]:
        now = now or datetime.datetime.now()
        with self._lock:
            items = self._load()
        result = []
        for outage in items:
            if profile_id is not None and outage.profile_id != profile_id:
                continue
            if since is not None and outage.effective_end(now) < since:
                continue
            result.append(outage)
        return result


def load_outages(
    *,
    since: datetime.datetime | None = None,
    profile_id: str | None = None,
    now: datetime.datetime | None = None,
    path: Path | None = None,
) -> list[Outage]:
    return OutageTracker(path).outages(since=since, profile_id=profile_id, now=now)


_tracker: OutageTracker | None = None
_tracker_lock = threading.Lock()


def get_outage_tracker() -> OutageTracker:
    global _tracker
    with _tracker_lock:
        if _tracker is None:
            _tracker = OutageTracker()
        return _tracker


__all__ = [
    "OUTAGE_FILE",
    "QUALITY_FILE",
    "SCOPE_ISP",
    "SCOPE_LOCAL",
    "SLOT_MINUTES",
    "Outage",
    "OutageTracker",
    "QualityAggregator",
    "QualitySample",
    "get_outage_tracker",
    "load_outages",
    "load_quality_samples",
    "monitored_seconds",
    "record_quality_sample",
    "summarize_pings",
]
