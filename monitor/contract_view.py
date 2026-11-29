"""View-model da conformidade contratual.

Transforma o resultado de ``monitor/contract_compliance.py`` em texto pronto
para exibir.  Não conhece widgets nem cores: qualquer interface (a TUI Textual,
o laudo PDF, um app nativo, uma API) consome o mesmo ``ContractPanelState``,
que é feito só de tipos simples e pode ser serializado com ``asdict``.

Só stdlib + i18n; a leitura dos arquivos de evidência acontece apenas quando
``build_report`` é chamado.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass, field
from typing import Iterable

from i18n import format_datetime, t
from monitor.contract_compliance import (
    BELOW,
    INFO,
    NO_DATA,
    ClauseCheck,
    ComplianceReport,
    evaluate_contract,
    evidence_window,
)
from monitor.outage_log import SCOPE_ISP, Outage
from monitor.plan_profiles import PlanProfile, SpeedSample
from monitor.tickets import STATUS_OPEN, Ticket

_DATE = "%d/%m/%Y"


@dataclass(frozen=True, slots=True)
class ContractRow:
    id: str
    label: str
    required: str
    measured: str
    status: str  # ok | below | warn | pending | no_data | info
    status_label: str


@dataclass(frozen=True, slots=True)
class AdapterRow:
    text: str
    status: str  # ok | warn | info
    active: bool = False


@dataclass(frozen=True, slots=True)
class ContractPanelState:
    has_plan: bool = False
    title: str = ""
    subtitle: str = ""
    overall: str = NO_DATA
    overall_label: str = ""
    rows: tuple[ContractRow, ...] = ()
    notes: tuple[str, ...] = ()
    adapters: tuple[AdapterRow, ...] = ()
    can_whatsapp: bool = False


@dataclass(frozen=True, slots=True)
class Evidence:
    report: ComplianceReport
    outages: tuple[Outage, ...] = field(default_factory=tuple)
    tickets: tuple[Ticket, ...] = field(default_factory=tuple)


def _num(value: object) -> str:
    number = float(value)  # type: ignore[arg-type]
    return f"{number:.0f}" if abs(number) >= 100 or number == int(number) else f"{number:.1f}"


def _money(value: object, currency: object) -> str:
    return f"{currency} {float(value):.2f}".replace(".", ",")  # type: ignore[arg-type]


def format_duration(seconds: float) -> str:
    minutes = int(round(seconds / 60))
    if minutes < 1:
        return t("contract.dur_seconds", s=int(round(seconds)))
    hours, minutes = divmod(minutes, 60)
    if hours >= 24:
        days, hours = divmod(hours, 24)
        return t("contract.dur_days", d=days, h=hours)
    if hours:
        return t("contract.dur_hours", h=hours, m=f"{minutes:02d}")
    return t("contract.dur_minutes", m=minutes)


def _status_label(status: str) -> str:
    return t(f"contract.status_{status}")


def _row(check: ClauseCheck, wired_only: bool) -> ContractRow:
    v = check.values
    cid = check.id
    required = measured = ""
    if cid in {"download", "upload"}:
        required = t(
            "contract.req_speed",
            required=_num(v["required"]),
            pct=_num(v["avg_min_pct"]),
            contracted=_num(v["contracted"]),
        )
        if check.status == NO_DATA:
            measured = t("contract.nodata_wired" if wired_only else "contract.nodata_tests")
        else:
            measured = t(
                "contract.meas_speed",
                avg=_num(v["avg"]),
                pct=_num(v["pct"]),
                samples=v["samples"],
            )
            if v["violations"]:
                measured += " · " + t(
                    "contract.meas_speed_violations",
                    count=v["violations"],
                    limit=_num(v["instant_min"]),
                )
    elif cid == "other_media":
        required = t("contract.req_other_media")
        measured = t(
            "contract.meas_other_media",
            samples=v["samples"],
            down=_num(v["avg_down"]),
            up=_num(v["avg_up"]) if v["avg_up"] else "—",
        )
    elif cid == "link_speed":
        required = t("contract.req_link", contracted=_num(v["contracted"]))
        measured = t("contract.meas_link", link=_num(v["link"]))
    elif cid == "test_set":
        required = t(
            "contract.req_test_set", tests=v["min_tests"], days=v["min_days"]
        )
        measured = t(
            "contract.meas_test_set",
            tests=v["tests"],
            days=v["days"],
            official=v["official"],
        )
    elif cid in {"latency", "jitter", "loss"}:
        unit = "%" if cid == "loss" else " ms"
        required = t(
            "contract.req_quality",
            limit=f"{_num(v['limit'])}{unit}",
            pct=_num(v["required_pct"]),
            start=v["peak_start"],
            end=v["peak_end"],
        )
        if check.status == NO_DATA:
            measured = t("contract.nodata_monitor")
        else:
            measured = t(
                "contract.meas_quality",
                within=_num(v["within_pct"]),
                typical=f"{_num(v['typical'])}{unit}",
                samples=v["samples"],
            )
    elif cid == "availability":
        required = t("contract.req_availability", pct=_num(v["required"]))
        if check.status == NO_DATA:
            measured = t("contract.nodata_monitor")
        else:
            measured = t(
                "contract.meas_availability",
                pct=f"{float(v['pct']):.2f}",  # type: ignore[arg-type]
                outages=v["outages"],
                down=format_duration(float(v["down_seconds"])),  # type: ignore[arg-type]
            )
    elif cid == "quota":
        required = t("contract.req_quota", total=_num(v["total"]))
        measured = t(
            "contract.meas_quota",
            used=f"{float(v['used']):.2f}",  # type: ignore[arg-type]
            pct=_num(v["pct"]),
            remaining=f"{float(v['remaining']):.2f}",  # type: ignore[arg-type]
        )
        if v.get("projected") is not None:
            measured += " · " + t(
                "contract.meas_quota_projection",
                projected=f"{float(v['projected']):.1f}",  # type: ignore[arg-type]
            )
    elif cid == "validity":
        required = t("contract.req_validity", end=format_datetime(v["end"], _DATE))  # type: ignore[union-attr]
        measured = t("contract.meas_validity", days=v["days_left"])
    elif cid == "fidelity":
        required = t(
            "contract.req_fidelity",
            months=v["months_total"],
            end=format_datetime(v["end"], _DATE),  # type: ignore[union-attr]
        )
        if v["active"]:
            measured = t(
                "contract.meas_fidelity",
                left=v["months_left"],
                fine=_money(v["fine"], v["currency"]),
            )
        else:
            measured = t("contract.meas_fidelity_done")
    elif cid == "tickets":
        required = t("contract.req_tickets")
        measured = t(
            "contract.meas_tickets",
            total=v["total"],
            open=v["open"],
            resolved=v["resolved"],
        )
    return ContractRow(
        id=cid,
        label=t(f"contract.row_{cid}"),
        required=required,
        measured=measured,
        status=check.status,
        status_label=_status_label(check.status),
    )


def adapter_rows(adapters: Iterable[object], contracted_mbps: float = 0.0) -> tuple[AdapterRow, ...]:
    """Uma linha por adaptador: link em uso, link suportado e se comporta o plano."""
    from monitor.netinfo import WIFI_GENERATIONS

    rows: list[AdapterRow] = []
    for adapter in adapters:
        medium = getattr(adapter, "medium", "")
        active = bool(getattr(adapter, "active", False))
        connected = bool(getattr(adapter, "connected", False))
        link = float(getattr(adapter, "link_mbps", 0.0) or 0.0)
        maximum = float(getattr(adapter, "max_mbps", 0.0) or 0.0)
        standards = tuple(getattr(adapter, "standards", ()) or ())
        name = str(getattr(adapter, "name", "") or "")
        description = str(getattr(adapter, "description", "") or "")
        kind = t("contract.adapter_wifi" if medium == "wifi" else "contract.adapter_ethernet")
        title = f"{kind}: {name}" + (f" ({description})" if description else "")
        state = t(
            "contract.adapter_active"
            if active
            else ("contract.adapter_connected" if connected else "contract.adapter_disconnected")
        )
        parts = [state]
        if connected and link > 0:
            parts.append(t("contract.adapter_link", link=_num(link)))
        if maximum > 0:
            parts.append(t("contract.adapter_max", max=_num(maximum)))
        elif standards:
            label = dict(WIFI_GENERATIONS).get(standards[0], standards[0])
            best = label if label == standards[0] else f"{label} ({standards[0]})"
            parts.append(t("contract.adapter_standard", standard=best))
        else:
            parts.append(t("contract.adapter_unknown"))
        status = "info"
        if contracted_mbps > 0:
            plan = _num(contracted_mbps)
            if 0 < maximum < contracted_mbps:
                parts.append(t("contract.adapter_cannot", contracted=plan))
                status = "warn"
            elif connected and 0 < link < contracted_mbps:
                parts.append(t("contract.adapter_below", contracted=plan))
                status = "warn" if active else "info"
            elif (connected and link >= contracted_mbps) or (
                not connected and maximum >= contracted_mbps
            ):
                parts.append(t("contract.adapter_fits", contracted=plan))
                status = "ok" if active else "info"
        rows.append(AdapterRow(f"{title} — " + " · ".join(parts), status, active))
    rows.sort(key=lambda row: not row.active)
    return tuple(rows)


def build_report(
    profile: PlanProfile | None,
    *,
    session_samples: Iterable[SpeedSample] = (),
    usage_bytes: int | None = None,
    link_mbps: float = 0.0,
    now: datetime.datetime | None = None,
) -> Evidence:
    """Carrega as evidências do período do plano e avalia o contrato."""
    from monitor.data_usage import samples_for_report
    from monitor.outage_log import load_outages, load_quality_samples
    from monitor.tickets import load_tickets

    now = now or datetime.datetime.now()
    start, _end = evidence_window(profile, now)
    speed = samples_for_report(profile, session_samples, now=now) if profile else []
    quality = load_quality_samples(since=start)
    outages = load_outages(since=start, now=now)
    tickets = load_tickets(profile_id=profile.id, since=start) if profile else []
    if profile is not None and usage_bytes is None and profile.has_quota:
        try:
            from monitor.data_usage import get_usage_tracker

            usage_bytes = get_usage_tracker().cycle_bytes(profile, now.date())
        except Exception:
            usage_bytes = 0
    report = evaluate_contract(
        profile,
        speed_samples=speed,
        quality_samples=quality,
        outages=outages,
        tickets=tickets,
        usage_bytes=usage_bytes,
        link_mbps=link_mbps,
        now=now,
    )
    mine = tuple(
        o for o in outages if profile is None or not o.profile_id or o.profile_id == profile.id
    )
    return Evidence(report=report, outages=mine, tickets=tuple(tickets))


def build_contract_panel(
    profile: PlanProfile | None,
    report: ComplianceReport,
    *,
    current_medium: str = "",
    adapters: Iterable[object] = (),
) -> ContractPanelState:
    """Estado pronto para exibir; ``current_medium`` é o meio da rede ativa."""
    if profile is None:
        return ContractPanelState(
            title=t("contract.title"),
            subtitle=t("contract.no_plan"),
            adapters=adapter_rows(adapters),
        )
    rows = tuple(_row(check, profile.wired_only) for check in report.checks)
    end = min(report.window_end, datetime.datetime.now())
    subtitle = t(
        "contract.subtitle",
        plan=profile.name,
        start=format_datetime(report.window_start, "%d/%m"),
        end=format_datetime(end, "%d/%m"),
        reference=t(f"contract.preset_{report.preset_id}"),
    )
    notes: list[str] = []
    if profile.wired_only:
        if current_medium and current_medium != "ethernet":
            notes.append(t("contract.note_not_wired_now"))
        notes.append(t("contract.note_wired"))
    availability = report.check("availability")
    if availability is not None:
        notes.append(
            t(
                "contract.note_coverage",
                pct=_num(availability.values["monitored_pct"]),
                time=format_duration(float(availability.values["monitored_seconds"])),  # type: ignore[arg-type]
            )
        )
        credit = float(availability.values["credit"])  # type: ignore[arg-type]
        if credit >= 0.01:
            notes.append(
                t(
                    "contract.note_credit",
                    credit=_money(credit, availability.values["currency"]),
                )
            )
    if report.overall == BELOW and profile.has_fidelity:
        notes.append(t("contract.note_breach"))
    return ContractPanelState(
        has_plan=True,
        title=t("contract.title"),
        subtitle=subtitle,
        overall=report.overall,
        overall_label=t(f"contract.overall_{report.overall}"),
        rows=rows,
        notes=tuple(notes),
        adapters=adapter_rows(adapters, profile.down_mbps),
        can_whatsapp=bool(profile.whatsapp),
    )


def outage_lines(outages: Iterable[Outage], now: datetime.datetime | None = None) -> list[str]:
    """Uma linha por queda, da mais recente para a mais antiga."""
    now = now or datetime.datetime.now()
    lines = []
    for outage in sorted(outages, key=lambda item: item.start, reverse=True):
        scope = t("contract.scope_isp" if outage.scope == SCOPE_ISP else "contract.scope_local")
        ending = (
            outage.end.strftime("%H:%M")
            if outage.end is not None
            else t("contract.outage_ongoing")
        )
        lines.append(
            f"{format_datetime(outage.start, '%d/%m/%Y %H:%M')} - {ending}  "
            f"{format_duration(outage.seconds(now)):>10}  {scope}"
        )
    return lines


def ticket_lines(tickets: Iterable[Ticket]) -> list[str]:
    lines = []
    for ticket in sorted(tickets, key=lambda item: item.opened_at, reverse=True):
        status = t(
            "contract.ticket_open" if ticket.status == STATUS_OPEN else "contract.ticket_resolved"
        )
        parts = [
            format_datetime(ticket.opened_at, "%d/%m/%Y %H:%M"),
            t(f"contract.channel_{ticket.channel}"),
            ticket.protocol or t("contract.ticket_no_protocol"),
            status,
        ]
        line = "  ".join(parts)
        if ticket.reason:
            line += f"  {ticket.reason}"
        lines.append(line)
    return lines


def report_sections(
    profile: PlanProfile | None,
    evidence: Evidence,
    adapters: Iterable[object] = (),
) -> list[tuple[str, list[str]]]:
    """Seções de texto do laudo: quadro de conformidade, quedas e chamados."""
    if profile is None:
        return []
    panel = build_contract_panel(profile, evidence.report)
    sections: list[tuple[str, list[str]]] = []
    table: list[str] = []
    for row in panel.rows:
        table.append(f"{row.label}: {row.status_label.upper()}")
        if row.required:
            table.append(f"   {t('contract.col_required')}: {row.required}")
        if row.measured:
            table.append(f"   {t('contract.col_measured')}: {row.measured}")
    if table:
        sections.append((t("contract.pdf_table"), table))
    notes = list(panel.notes) + [t(f"contract.preset_note_{evidence.report.preset_id}")]
    sections.append((t("contract.pdf_notes"), notes))
    adapter_text = [row.text for row in adapter_rows(adapters, profile.down_mbps)]
    if adapter_text:
        sections.append((t("contract.adapters_title"), adapter_text))
    outages = outage_lines(evidence.outages)
    if outages:
        sections.append((t("contract.pdf_outages"), outages[:30]))
    tickets = ticket_lines(evidence.tickets)
    if tickets:
        sections.append((t("contract.pdf_tickets"), tickets[:20]))
    return sections


def complaint_text(profile: PlanProfile, evidence: Evidence) -> str:
    """Resumo para enviar à operadora: só medições, sem dado pessoal."""
    report = evidence.report
    end = min(report.window_end, datetime.datetime.now())
    lines = [
        t(
            "contract.msg_intro",
            plano=profile.plano or profile.name,
            start=format_datetime(report.window_start, _DATE),
            end=format_datetime(end, _DATE),
        )
    ]
    for cid in ("download", "upload", "latency", "jitter", "loss", "availability"):
        check = report.check(cid)
        if check is None or check.status in {NO_DATA, INFO}:
            continue
        row = _row(check, profile.wired_only)
        lines.append(f"- {row.label}: {row.measured} ({row.status_label}; {row.required})")
    isp = [o for o in evidence.outages if o.scope == SCOPE_ISP]
    if isp:
        total = sum(o.seconds(datetime.datetime.now()) for o in isp)
        lines.append(
            t("contract.msg_outages", count=len(isp), total=format_duration(total))
        )
    if profile.wired_only:
        lines.append(t("contract.msg_wired"))
    lines.append(t("contract.msg_request"))
    return "\n".join(lines)


__all__ = [
    "AdapterRow",
    "ContractPanelState",
    "adapter_rows",
    "ContractRow",
    "Evidence",
    "build_contract_panel",
    "build_report",
    "complaint_text",
    "format_duration",
    "outage_lines",
    "report_sections",
    "ticket_lines",
]
