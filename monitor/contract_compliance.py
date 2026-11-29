"""Conformidade contratual: o que o plano promete x o que foi medido.

Núcleo puro (só stdlib, sem I/O): recebe o perfil do plano e as evidências já
carregadas e devolve uma lista de verificações.  Nenhuma operadora, país ou
norma está embutida na lógica: os limites vêm de um *preset* de referência
(tabela ``PRESETS``) e dos ajustes do próprio plano.  Para outro país, basta
acrescentar um preset.

Cada plano só gera as linhas que lhe dizem respeito: campo não informado no
perfil = linha ausente, nunca "conforme" por omissão.
"""

from __future__ import annotations

import calendar
import datetime
from dataclasses import dataclass, field
from statistics import fmean, median
from typing import Iterable, Mapping, Sequence

from monitor.outage_log import SCOPE_ISP, Outage, QualitySample, monitored_seconds
from monitor.plan_profiles import (
    DEFAULT_REFERENCE_PRESET,
    PlanKind,
    PlanProfile,
    SpeedSample,
    current_cycle,
    quota_status,
)
from monitor.tickets import STATUS_OPEN, Ticket

# Situações de uma verificação.
OK = "ok"
BELOW = "below"  # abaixo do exigido
WARN = "warn"  # atenção, sem ser descumprimento
PENDING = "pending"  # evidência ainda insuficiente
NO_DATA = "no_data"
INFO = "info"  # só informativo, sem veredito

WIRED = "ethernet"
MIN_QUALITY_SAMPLES = 4
MIN_MONITORED_SECONDS = 3600.0
_VERDICT_IDS = ("download", "upload", "latency", "jitter", "loss", "availability")


@dataclass(frozen=True, slots=True)
class QualityReference:
    """Régua usada para dizer se o serviço está dentro do esperado."""

    avg_min_pct: float = 80.0  # média do período, % da velocidade contratada
    instant_min_pct: float = 40.0  # qualquer medição, % da velocidade contratada
    latency_max_ms: float = 80.0
    jitter_max_ms: float = 50.0
    loss_max_pct: float = 2.0
    availability_min_pct: float = 99.0
    compliance_pct: float = 95.0  # % das amostras que precisam respeitar o limite
    peak_start: int = 10  # janela de medição (hora local, início incluso)
    peak_end: int = 22  # fim excluso; start == end = o dia todo
    min_tests: int = 10  # testes válidos para o conjunto de prova (0 = não exige)
    min_days: int = 2


@dataclass(frozen=True, slots=True)
class ReferencePreset:
    id: str
    reference: QualityReference = field(default_factory=QualityReference)
    verdict: bool = True  # False = só mede, não julga
    # Provedores de teste aceitos como canal oficial de medição (casefold).
    official_providers: tuple[str, ...] = ()


PRESETS: dict[str, ReferencePreset] = {
    # Brasil: indicadores históricos SCM4-SCM9 da ANATEL e o conjunto mínimo de
    # testes em dias e horários diferentes no canal oficial.
    "br_anatel": ReferencePreset(
        id="br_anatel",
        official_providers=("brasil banda larga", "brasilbandalarga", "eaq", "simet"),
    ),
    # Mesmos valores de partida, sem canal oficial: o usuário ajusta os limites.
    "custom": ReferencePreset(
        id="custom", reference=QualityReference(min_tests=0, min_days=0)
    ),
    "measure_only": ReferencePreset(
        id="measure_only",
        reference=QualityReference(min_tests=0, min_days=0),
        verdict=False,
    ),
}


def reference_for(profile: PlanProfile | None) -> tuple[ReferencePreset, QualityReference]:
    """Preset do plano com os limites próprios aplicados por cima."""
    preset = PRESETS.get(
        getattr(profile, "reference_preset", "") or DEFAULT_REFERENCE_PRESET,
        PRESETS[DEFAULT_REFERENCE_PRESET],
    )
    base = preset.reference
    if profile is None:
        return preset, base
    return preset, QualityReference(
        avg_min_pct=profile.ref_avg_pct or base.avg_min_pct,
        instant_min_pct=profile.ref_instant_pct or base.instant_min_pct,
        latency_max_ms=profile.ref_latency_ms or base.latency_max_ms,
        jitter_max_ms=profile.ref_jitter_ms or base.jitter_max_ms,
        loss_max_pct=profile.ref_loss_pct or base.loss_max_pct,
        availability_min_pct=profile.ref_availability_pct or base.availability_min_pct,
        compliance_pct=base.compliance_pct,
        peak_start=base.peak_start,
        peak_end=base.peak_end,
        min_tests=base.min_tests,
        min_days=base.min_days,
    )


@dataclass(frozen=True, slots=True)
class ClauseCheck:
    id: str
    status: str
    values: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class ComplianceReport:
    profile_id: str
    preset_id: str
    verdict_enabled: bool
    window_start: datetime.datetime
    window_end: datetime.datetime
    checks: tuple[ClauseCheck, ...] = ()
    overall: str = NO_DATA
    monitored_pct: float = 0.0

    def check(self, check_id: str) -> ClauseCheck | None:
        return next((item for item in self.checks if item.id == check_id), None)


def evidence_window(
    profile: PlanProfile | None, now: datetime.datetime
) -> tuple[datetime.datetime, datetime.datetime]:
    """Período avaliado: ciclo vigente do plano ou os últimos 30 dias."""
    if profile is not None and profile.cycle_start:
        cycle = current_cycle(profile, now.date())
        return (
            datetime.datetime.combine(cycle.start, datetime.time.min),
            datetime.datetime.combine(cycle.end, datetime.time.min),
        )
    return now - datetime.timedelta(days=30), now


def counts_for_verdict(profile: PlanProfile | None, network_kind: str) -> bool:
    """A medição feita nesse meio vale para o veredito do plano?"""
    if profile is None or not profile.wired_only:
        return True
    return network_kind == WIRED


def _in_peak(hour: int, reference: QualityReference) -> bool:
    start, end = reference.peak_start, reference.peak_end
    if start == end:
        return True
    if start < end:
        return start <= hour < end
    return hour >= start or hour < end


def _add_months(date: datetime.date, months: int) -> datetime.date:
    index = date.month - 1 + months
    year, month = date.year + index // 12, index % 12 + 1
    return datetime.date(year, month, min(date.day, calendar.monthrange(year, month)[1]))


def _months_elapsed(start: datetime.date, today: datetime.date) -> int:
    months = (today.year - start.year) * 12 + today.month - start.month
    if today.day < start.day:
        months -= 1
    return max(0, months)


@dataclass(frozen=True, slots=True)
class FidelityStatus:
    start: datetime.date
    end: datetime.date
    months_total: int
    months_left: int
    fine: float  # multa estimada se rescindir hoje (0 = fidelidade encerrada)

    @property
    def active(self) -> bool:
        return self.months_left > 0


def fidelity_status(
    profile: PlanProfile, today: datetime.date | None = None
) -> FidelityStatus | None:
    """Fidelidade do plano; multa proporcional aos meses que faltam."""
    if not profile.has_fidelity:
        return None
    today = today or datetime.date.today()
    try:
        start = datetime.date.fromisoformat(profile.contract_date)
    except ValueError:
        return None
    total = profile.fidelity_months
    left = max(0, total - _months_elapsed(start, today))
    fine = profile.fidelity_benefit * left / total if left else 0.0
    return FidelityStatus(start, _add_months(start, total), total, left, round(fine, 2))


def _speed_check(
    check_id: str,
    values: Sequence[float],
    contracted: float,
    reference: QualityReference,
    verdict: bool,
) -> ClauseCheck:
    data: dict[str, object] = {
        "contracted": contracted,
        "required": contracted * reference.avg_min_pct / 100,
        "avg_min_pct": reference.avg_min_pct,
        "instant_min": contracted * reference.instant_min_pct / 100,
        "instant_min_pct": reference.instant_min_pct,
        "samples": len(values),
    }
    if not values:
        return ClauseCheck(check_id, NO_DATA, data)
    average = fmean(values)
    pct = average / contracted * 100
    violations = sum(1 for value in values if value < data["instant_min"])
    data.update(avg=average, pct=pct, lowest=min(values), violations=violations)
    if not verdict:
        return ClauseCheck(check_id, INFO, data)
    passed = pct >= reference.avg_min_pct and not violations
    return ClauseCheck(check_id, OK if passed else BELOW, data)


def _quality_check(
    check_id: str,
    values: Sequence[float],
    limit: float,
    reference: QualityReference,
    verdict: bool,
) -> ClauseCheck:
    data: dict[str, object] = {
        "limit": limit,
        "required_pct": reference.compliance_pct,
        "samples": len(values),
        "peak_start": reference.peak_start,
        "peak_end": reference.peak_end,
    }
    if len(values) < MIN_QUALITY_SAMPLES:
        return ClauseCheck(check_id, NO_DATA, data)
    within = sum(1 for value in values if value <= limit) / len(values) * 100
    data.update(within_pct=within, typical=median(values), worst=max(values))
    if not verdict:
        return ClauseCheck(check_id, INFO, data)
    return ClauseCheck(check_id, OK if within >= reference.compliance_pct else BELOW, data)


def evaluate_contract(
    profile: PlanProfile | None,
    *,
    speed_samples: Iterable[SpeedSample] = (),
    quality_samples: Iterable[QualitySample] = (),
    outages: Iterable[Outage] = (),
    tickets: Iterable[Ticket] = (),
    usage_bytes: int | None = None,
    link_mbps: float = 0.0,
    now: datetime.datetime | None = None,
) -> ComplianceReport:
    """Monta as verificações aplicáveis ao plano com as evidências do período."""
    now = now or datetime.datetime.now()
    preset, reference = reference_for(profile)
    start, end = evidence_window(profile, now)
    if profile is None:
        return ComplianceReport("", preset.id, preset.verdict, start, end)

    verdict = preset.verdict
    fixed = profile.kind is PlanKind.FIXED
    checks: list[ClauseCheck] = []
    # Sem cycle_start, ``end == now``: incluir amostras exatamente em ``now``.
    if profile.cycle_start:
        in_window = [s for s in speed_samples if start <= s.timestamp < end]
    else:
        in_window = [s for s in speed_samples if start <= s.timestamp <= end]
    counted = [s for s in in_window if counts_for_verdict(profile, s.network_kind)]
    other = [s for s in in_window if not counts_for_verdict(profile, s.network_kind)]

    # --- Velocidade -------------------------------------------------------
    if profile.down_mbps > 0:
        checks.append(
            _speed_check(
                "download",
                [max(0.0, s.down_mbps) for s in counted],
                profile.down_mbps,
                reference,
                verdict,
            )
        )
    if profile.up_mbps > 0:
        # Upload 0 = o provedor de teste não mede; fica fora.
        checks.append(
            _speed_check(
                "upload",
                [s.up_mbps for s in counted if s.up_mbps > 0],
                profile.up_mbps,
                reference,
                verdict,
            )
        )
    if profile.has_speed_reference and other:
        ups = [s.up_mbps for s in other if s.up_mbps > 0]
        checks.append(
            ClauseCheck(
                "other_media",
                INFO,
                {
                    "samples": len(other),
                    "avg_down": fmean(max(0.0, s.down_mbps) for s in other),
                    "avg_up": fmean(ups) if ups else 0.0,
                },
            )
        )
    if (
        profile.has_speed_reference
        and profile.wired_only
        and link_mbps > 0
        and link_mbps < profile.down_mbps
    ):
        checks.append(
            ClauseCheck(
                "link_speed", WARN, {"link": link_mbps, "contracted": profile.down_mbps}
            )
        )

    # --- Conjunto de testes de prova --------------------------------------
    if profile.has_speed_reference and reference.min_tests > 0 and verdict:
        slots = {(s.timestamp.date(), s.timestamp.hour) for s in counted}
        days = {slot[0] for slot in slots}
        official = sum(
            1
            for s in counted
            if any(name in s.provider.casefold() for name in preset.official_providers)
        )
        complete = len(slots) >= reference.min_tests and len(days) >= reference.min_days
        checks.append(
            ClauseCheck(
                "test_set",
                OK if complete else (PENDING if counted else NO_DATA),
                {
                    "tests": len(slots),
                    "min_tests": reference.min_tests,
                    "days": len(days),
                    "min_days": reference.min_days,
                    "official": official,
                    "wired_only": profile.wired_only,
                },
            )
        )

    # --- Latência, variação e perda (banda larga fixa) ---------------------
    quality = [
        q
        for q in quality_samples
        if (start <= q.timestamp < end if profile.cycle_start else start <= q.timestamp <= end)
        and (not q.profile_id or q.profile_id == profile.id)
    ]
    if fixed:
        peak = [
            q
            for q in quality
            if _in_peak(q.timestamp.hour, reference)
            and counts_for_verdict(profile, q.network_kind)
        ]
        answered = [q for q in peak if q.latency_ms is not None]
        checks.append(
            _quality_check(
                "latency",
                [float(q.latency_ms or 0.0) for q in answered],
                reference.latency_max_ms,
                reference,
                verdict,
            )
        )
        checks.append(
            _quality_check(
                "jitter",
                [q.jitter_ms for q in answered],
                reference.jitter_max_ms,
                reference,
                verdict,
            )
        )
        checks.append(
            _quality_check(
                "loss", [q.loss_pct for q in peak], reference.loss_max_pct, reference, verdict
            )
        )

        # --- Disponibilidade -----------------------------------------------
        window_end = min(end, now)
        monitored = monitored_seconds(quality, start, window_end)
        isp = [
            o
            for o in outages
            if o.scope == SCOPE_ISP and (not o.profile_id or o.profile_id == profile.id)
        ]
        down = sum(o.overlap_seconds(start, window_end, now) for o in isp)
        count = sum(1 for o in isp if o.overlap_seconds(start, window_end, now) > 0)
        elapsed = max(1.0, (window_end - start).total_seconds())
        cycle_seconds = max(1.0, (end - start).total_seconds())
        data: dict[str, object] = {
            "required": reference.availability_min_pct,
            "outages": count,
            "down_seconds": down,
            "monitored_seconds": monitored,
            "monitored_pct": min(100.0, monitored / elapsed * 100),
            "credit": profile.effective_price * down / cycle_seconds,
            "currency": profile.currency,
        }
        if monitored < MIN_MONITORED_SECONDS:
            checks.append(ClauseCheck("availability", NO_DATA, data))
        else:
            pct = max(0.0, 100.0 - min(down, monitored) / monitored * 100)
            data["pct"] = pct
            status = (
                INFO
                if not verdict
                else (OK if pct >= reference.availability_min_pct else BELOW)
            )
            checks.append(ClauseCheck("availability", status, data))
        monitored_pct = float(data["monitored_pct"])
    else:
        monitored_pct = 0.0

    # --- Franquia e validade (planos com franquia/ciclo) --------------------
    if profile.has_quota:
        status = quota_status(profile, int(usage_bytes or 0), now.date())
        checks.append(
            ClauseCheck(
                "quota",
                BELOW if status.exceeded else (WARN if status.will_exceed else OK),
                {
                    "used": status.used_gb,
                    "total": status.quota_gb,
                    "pct": status.used_pct,
                    "remaining": status.remaining_gb,
                    "projected": status.projected_gb,
                },
            )
        )
    if profile.kind is PlanKind.MOBILE and profile.cycle_start:
        cycle = current_cycle(profile, now.date())
        left = cycle.days_left(now.date())
        checks.append(
            ClauseCheck(
                "validity",
                WARN if left <= 3 else INFO,
                {"days_left": left, "end": cycle.end - datetime.timedelta(days=1)},
            )
        )

    # --- Fidelidade ----------------------------------------------------------
    fidelity = fidelity_status(profile, now.date())
    if fidelity is not None:
        checks.append(
            ClauseCheck(
                "fidelity",
                INFO,
                {
                    "months_left": fidelity.months_left,
                    "months_total": fidelity.months_total,
                    "end": fidelity.end,
                    "fine": fidelity.fine,
                    "currency": profile.currency,
                    "active": fidelity.active,
                    "price": profile.effective_price,
                    "full_price": profile.monthly_price,
                },
            )
        )

    # --- Chamados --------------------------------------------------------------
    mine = [
        ticket
        for ticket in tickets
        if (not ticket.profile_id or ticket.profile_id == profile.id)
        and ticket.opened_at >= start
    ]
    if mine:
        opened = sum(1 for ticket in mine if ticket.status == STATUS_OPEN)
        checks.append(
            ClauseCheck(
                "tickets",
                WARN if opened else INFO,
                {"total": len(mine), "open": opened, "resolved": len(mine) - opened},
            )
        )

    judged = [check for check in checks if check.id in _VERDICT_IDS]
    if not verdict:
        overall = INFO
    elif any(check.status == BELOW for check in judged):
        overall = BELOW
    elif any(check.status == OK for check in judged if check.id in {"download", "upload"}):
        overall = OK
    elif not profile.has_speed_reference and any(c.status == OK for c in judged):
        overall = OK
    else:
        overall = NO_DATA
    return ComplianceReport(
        profile_id=profile.id,
        preset_id=preset.id,
        verdict_enabled=verdict,
        window_start=start,
        window_end=end,
        checks=tuple(checks),
        overall=overall,
        monitored_pct=monitored_pct,
    )


__all__ = [
    "BELOW",
    "INFO",
    "NO_DATA",
    "OK",
    "PENDING",
    "PRESETS",
    "WARN",
    "ClauseCheck",
    "ComplianceReport",
    "FidelityStatus",
    "QualityReference",
    "ReferencePreset",
    "counts_for_verdict",
    "evaluate_contract",
    "evidence_window",
    "fidelity_status",
    "reference_for",
]
