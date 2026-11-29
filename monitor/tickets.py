"""Registro de chamados na operadora (protocolos de atendimento).

Guarda em ``~/.varedura_tickets.json`` o histórico de reclamações de cada
plano, para anexar ao laudo.  O protocolo é opcional: atendimento por WhatsApp
nem sempre gera número.

Só stdlib e nenhum I/O no import.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import threading
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import quote

TICKETS_FILE = Path.home() / ".varedura_tickets.json"
CHANNELS = ("whatsapp", "phone", "app", "email", "store", "other")
STATUS_OPEN = "open"
STATUS_RESOLVED = "resolved"
MAX_TICKETS = 500

_lock = threading.Lock()


def _clean(value: object, limit: int) -> str:
    return "".join(ch for ch in str(value or "") if ch.isprintable()).strip()[:limit]


@dataclass(frozen=True, slots=True)
class Ticket:
    id: str
    opened: str  # ISO, data e hora
    channel: str = "other"
    protocol: str = ""
    reason: str = ""
    status: str = STATUS_OPEN
    resolved: str = ""  # ISO, quando resolvido
    profile_id: str = ""

    @property
    def opened_at(self) -> datetime.datetime:
        try:
            return datetime.datetime.fromisoformat(self.opened)
        except ValueError:
            return datetime.datetime.min

    @classmethod
    def from_dict(cls, raw: object) -> "Ticket | None":
        if not isinstance(raw, dict):
            return None
        try:
            opened = datetime.datetime.fromisoformat(str(raw.get("opened") or ""))
        except ValueError:
            return None
        channel = str(raw.get("channel") or "other")
        status = str(raw.get("status") or STATUS_OPEN)
        resolved = str(raw.get("resolved") or "")
        try:
            resolved = datetime.datetime.fromisoformat(resolved).isoformat(timespec="minutes")
        except ValueError:
            resolved = ""
        return cls(
            id=_clean(raw.get("id"), 24) or _new_id(opened.isoformat()),
            opened=opened.isoformat(timespec="minutes"),
            channel=channel if channel in CHANNELS else "other",
            protocol=_clean(raw.get("protocol"), 60),
            reason=_clean(raw.get("reason"), 200),
            status=status if status in {STATUS_OPEN, STATUS_RESOLVED} else STATUS_OPEN,
            resolved=resolved,
            profile_id=_clean(raw.get("profile_id"), 40),
        )


def _new_id(seed: str) -> str:
    stamp = datetime.datetime.now().isoformat()
    return "tk_" + hashlib.sha256(f"{seed}|{stamp}".encode("utf-8")).hexdigest()[:10]


def _read(path: Path) -> list[Ticket]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(raw, list):
        return []
    return [ticket for ticket in map(Ticket.from_dict, raw) if ticket is not None]


def _write(path: Path, tickets: list[Ticket]) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(
        json.dumps([asdict(item) for item in tickets[-MAX_TICKETS:]], indent=1,
                   ensure_ascii=False),
        encoding="utf-8",
    )
    os.replace(tmp, path)


def load_tickets(
    *,
    profile_id: str | None = None,
    since: datetime.datetime | None = None,
    path: Path | None = None,
) -> list[Ticket]:
    """Chamados em ordem cronológica, filtrados por plano e data."""
    with _lock:
        tickets = _read(path or TICKETS_FILE)
    result = [
        ticket
        for ticket in tickets
        if (profile_id is None or ticket.profile_id == profile_id)
        and (since is None or ticket.opened_at >= since)
    ]
    result.sort(key=lambda item: item.opened_at)
    return result


def add_ticket(
    *,
    channel: str,
    protocol: str = "",
    reason: str = "",
    profile_id: str = "",
    opened: datetime.datetime | None = None,
    path: Path | None = None,
) -> Ticket:
    opened = opened or datetime.datetime.now()
    ticket = Ticket.from_dict(
        {
            "id": _new_id(f"{profile_id}|{protocol}"),
            "opened": opened.isoformat(timespec="minutes"),
            "channel": channel,
            "protocol": protocol,
            "reason": reason,
            "profile_id": profile_id,
        }
    )
    assert ticket is not None
    target = path or TICKETS_FILE
    with _lock:
        tickets = _read(target)
        tickets.append(ticket)
        _write(target, tickets)
    return ticket


def resolve_ticket(
    ticket_id: str,
    *,
    when: datetime.datetime | None = None,
    path: Path | None = None,
) -> bool:
    """Marca como resolvido (ou reabre, se já estava). Devolve se encontrou."""
    target = path or TICKETS_FILE
    stamp = (when or datetime.datetime.now()).isoformat(timespec="minutes")
    with _lock:
        tickets = _read(target)
        for index, ticket in enumerate(tickets):
            if ticket.id != ticket_id:
                continue
            data = asdict(ticket)
            if ticket.status == STATUS_RESOLVED:
                data.update(status=STATUS_OPEN, resolved="")
            else:
                data.update(status=STATUS_RESOLVED, resolved=stamp)
            tickets[index] = Ticket(**data)
            _write(target, tickets)
            return True
    return False


def delete_ticket(ticket_id: str, *, path: Path | None = None) -> bool:
    target = path or TICKETS_FILE
    with _lock:
        tickets = _read(target)
        kept = [ticket for ticket in tickets if ticket.id != ticket_id]
        if len(kept) == len(tickets):
            return False
        _write(target, kept)
    return True


def whatsapp_link(number: str, text: str = "") -> str:
    """Link ``wa.me`` para o número (só dígitos, com DDI); vazio se inválido."""
    digits = "".join(ch for ch in str(number or "") if ch.isdigit())
    if not 8 <= len(digits) <= 15:
        return ""
    url = f"https://wa.me/{digits}"
    return f"{url}?text={quote(text)}" if text else url


__all__ = [
    "CHANNELS",
    "STATUS_OPEN",
    "STATUS_RESOLVED",
    "TICKETS_FILE",
    "Ticket",
    "add_ticket",
    "delete_ticket",
    "load_tickets",
    "resolve_ticket",
    "whatsapp_link",
]
