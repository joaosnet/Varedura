"""Gerador de laudo PDF técnico elaborado pelo consumidor (ReportLab + Matplotlib).

Constrói um único documento A4 paginado via ReportLab Platypus com gráficos
embutidos em memória (300 DPI) e Termo de Verificação com campos ``/AcroForm``
nativos na última página. Importado apenas sob demanda pelo worker de exportação.
"""

from __future__ import annotations

import datetime
import io
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from statistics import fmean
from typing import Sequence
from xml.sax.saxutils import escape as _xml_escape

from i18n import date_format, format_datetime, t
from monitor.contract_compliance import (
    BELOW,
    INFO,
    NO_DATA,
    OK,
    PENDING,
    WARN,
    counts_for_verdict,
    reference_for,
)
from monitor.contract_view import (
    ContractPanelState,
    Evidence,
    adapter_rows,
    format_duration,
)
from monitor.outage_log import SCOPE_ISP
from monitor.plan_profiles import PlanProfile, QuotaStatus, SpeedSample
from monitor.tickets import STATUS_OPEN

_NAVY = "#0B2545"
_TEAL = "#0B4F6C"
_PURPLE = "#5B2C6F"
_GREEN = "#1E7E34"
_AMBER = "#B9770E"
_RED = "#B02A37"
_ORANGE = "#C05621"
_SURFACE = "#F4F7FA"
_BORDER = "#D0D9E2"
_TEXT = "#1B2631"
_MUTED = "#52606D"

_STATUS_STYLE: dict[str, tuple[str, str]] = {
    OK: (_GREEN, "#EBF7EE"),
    BELOW: (_RED, "#FCECEE"),
    WARN: (_AMBER, "#FEF6E7"),
    PENDING: (_AMBER, "#FEF6E7"),
    NO_DATA: (_MUTED, "#F1F4F8"),
    INFO: (_TEAL, "#EAF3F8"),
}

_MAX_SPEED_TABLE_ROWS = 200
_MAX_ANOMALY_ROWS = 100


@dataclass(slots=True)
class ReportPayload:
    """Dados completos consolidados para geração do laudo PDF."""

    generated_at: datetime.datetime
    profile: PlanProfile | None
    evidence: Evidence | None
    panel: ContractPanelState | None
    speed_samples: list[SpeedSample] = field(default_factory=list)
    ping_data: list[tuple[datetime.datetime, float | None, float | None]] = field(
        default_factory=list
    )
    gateway_ip: str = ""
    external_ip: str = ""
    lag_threshold_ms: int = 100
    network_label: str = ""
    network_kind: str = ""
    is_mobile: bool = False
    consumer_name: str = ""
    consumer_document: str = ""
    target_rows: list[tuple[str, str, str, str, str, str]] = field(
        default_factory=list
    )
    quota_status: QuotaStatus | None = None
    quota_measured_bytes: int = 0
    adapters: list[object] = field(default_factory=list)
    session_start: datetime.datetime | None = None
    ping_total_count: int = 0


def _sanitize_pdf_text(value: object) -> str:
    """Remove caracteres fora do BMP (emojis) e seletores de variação."""
    raw = str(value or "")
    cleaned = "".join(
        ch
        for ch in raw
        if ord(ch) <= 0xFFFF
        and not (0xFE00 <= ord(ch) <= 0xFE0F)
        and ch not in ("\u200d", "\u200b")
    )
    return re.sub(r"[ \t]{2,}", " ", cleaned).strip()


def _strip_app_brand(text: str) -> str:
    """Garante autoria exclusiva do consumidor sem referência ao nome do app."""
    cleaned = re.sub(r"\s*[·\-–—|]*\s*\bvaredura\b", "", text, flags=re.IGNORECASE)
    cleaned = re.sub(
        r"\bcom medições do\s*(?=;|,|\.|$)", "", cleaned, flags=re.IGNORECASE
    )
    cleaned = re.sub(
        r"\busing\s+measurements\b", "", cleaned, flags=re.IGNORECASE
    )
    return re.sub(r"\s{2,}", " ", cleaned).strip(" ·-")


def _xml(value: object) -> str:
    return _xml_escape(_sanitize_pdf_text(value))


def _num(value: float) -> str:
    return f"{value:.0f}" if abs(value) >= 100 or value == int(value) else f"{value:.1f}"


def _format_speed_ref(profile: PlanProfile | None) -> str:
    if profile is None or not profile.has_speed_reference:
        return t("pdf.lbl_speed_none")
    parts: list[str] = []
    if profile.down_mbps > 0:
        parts.append(f"{profile.down_mbps:.0f} Mbps (↓)")
    if profile.up_mbps > 0:
        parts.append(f"{profile.up_mbps:.0f} Mbps (↑)")
    return " / ".join(parts) if parts else t("pdf.lbl_speed_none")


def _analysis_period(payload: ReportPayload) -> tuple[datetime.datetime, datetime.datetime]:
    starts: list[datetime.datetime] = []
    ends: list[datetime.datetime] = [payload.generated_at]
    if payload.session_start is not None:
        starts.append(payload.session_start)
        ends.append(payload.session_start)
    if payload.profile is not None and payload.profile.cycle_start and payload.evidence:
        starts.append(payload.evidence.report.window_start)
    for sample in payload.speed_samples:
        starts.append(sample.timestamp)
        ends.append(sample.timestamp)
    for ts, _local, _ext in payload.ping_data:
        starts.append(ts)
        ends.append(ts)
    if payload.evidence is not None:
        for outage in payload.evidence.outages:
            starts.append(outage.start)
            ends.append(outage.effective_end(payload.generated_at))
        for ticket in payload.evidence.tickets:
            starts.append(ticket.opened_at)
            ends.append(ticket.opened_at)
    earliest = min(starts) if starts else payload.generated_at
    latest = max(ends) if ends else payload.generated_at
    return earliest, latest


def _register_fonts() -> tuple[str, str, str]:
    """Registra fontes TTF Unicode quando disponíveis; senão usa Helvetica/Courier."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    registered = set(pdfmetrics.getRegisteredFontNames())
    if {"DejaVuSans", "DejaVuSans-Bold", "DejaVuSansMono"} <= registered:
        return "DejaVuSans", "DejaVuSans-Bold", "DejaVuSansMono"

    search_dirs: list[Path] = []
    try:
        import matplotlib

        search_dirs.append(Path(matplotlib.__file__).resolve().parent / "mpl-data" / "fonts" / "ttf")
    except Exception:
        pass
    search_dirs.extend(
        [
            Path("/usr/share/fonts/truetype/dejavu"),
            Path("/usr/share/fonts/TTF"),
            Path("/data/data/com.termux/files/usr/share/fonts/TTF"),
            Path(os.environ.get("PREFIX", "")) / "share" / "fonts" / "TTF",
        ]
    )

    def _find_ttf(filename: str, family_hint: str = "", weight: str = "normal") -> Path | None:
        for directory in search_dirs:
            candidate = directory / filename
            if candidate.is_file():
                return candidate
        if family_hint:
            try:
                from matplotlib import font_manager

                found = font_manager.findfont(
                    font_manager.FontProperties(family=family_hint, weight=weight),
                    fallback_to_default=False,
                )
                path = Path(found)
                if path.is_file() and path.suffix.lower() == ".ttf":
                    return path
            except Exception:
                pass
        return None

    reg_path = _find_ttf("DejaVuSans.ttf", "DejaVu Sans", "normal")
    bold_path = _find_ttf("DejaVuSans-Bold.ttf", "DejaVu Sans", "bold")
    mono_path = _find_ttf("DejaVuSansMono.ttf", "DejaVu Sans Mono", "normal")

    if reg_path is None:
        return "Helvetica", "Helvetica-Bold", "Courier"

    try:
        if "DejaVuSans" not in registered:
            pdfmetrics.registerFont(TTFont("DejaVuSans", str(reg_path)))
        bold_name = "DejaVuSans"
        if bold_path is not None:
            if "DejaVuSans-Bold" not in registered:
                pdfmetrics.registerFont(TTFont("DejaVuSans-Bold", str(bold_path)))
            bold_name = "DejaVuSans-Bold"
        mono_name = "Courier"
        if mono_path is not None:
            if "DejaVuSansMono" not in registered:
                pdfmetrics.registerFont(TTFont("DejaVuSansMono", str(mono_path)))
            mono_name = "DejaVuSansMono"
        return "DejaVuSans", bold_name, mono_name
    except Exception:
        return "Helvetica", "Helvetica-Bold", "Courier"


@dataclass(frozen=True, slots=True)
class _ConclusionState:
    status: str
    title: str
    detail: str
    fg_hex: str
    bg_hex: str


def _resolve_conclusion(payload: ReportPayload) -> _ConclusionState:
    profile = payload.profile
    evidence = payload.evidence
    report = evidence.report if evidence is not None else None
    overall = report.overall if report is not None else NO_DATA
    preset_id = report.preset_id if report is not None else "br_anatel"

    if preset_id == "measure_only" or (report is not None and not report.verdict_enabled):
        return _ConclusionState(
            INFO,
            t("pdf.concl_measure_only_title"),
            t("pdf.concl_measure_only_detail"),
            _TEAL,
            "#EAF3F8",
        )
    if overall == BELOW and report is not None:
        failing_ids = [
            check.id
            for check in report.checks
            if check.status == BELOW
            and check.id
            in {"download", "upload", "latency", "jitter", "loss", "availability", "quota"}
        ]
        clauses = ", ".join(t(f"contract.row_{cid}") for cid in failing_ids)
        return _ConclusionState(
            BELOW,
            t("pdf.concl_below_title"),
            t("pdf.concl_below_detail", clauses=clauses or "—"),
            _RED,
            "#FCECEE",
        )
    if overall == OK:
        return _ConclusionState(
            OK,
            t("pdf.concl_ok_title"),
            t("pdf.concl_ok_detail"),
            _GREEN,
            "#EBF7EE",
        )
    if profile is None or not profile.has_speed_reference:
        return _ConclusionState(
            INFO,
            t("pdf.concl_no_ref_title"),
            t("pdf.concl_no_ref_detail"),
            _TEAL,
            "#EAF3F8",
        )
    excluded = sum(
        1
        for sample in payload.speed_samples
        if not counts_for_verdict(profile, sample.network_kind)
    )
    detail = (
        t("pdf.concl_no_data_wired", excluded=excluded)
        if profile.wired_only and excluded > 0
        else t("pdf.concl_no_data_empty")
    )
    return _ConclusionState(
        NO_DATA,
        t("pdf.concl_no_data_title"),
        detail,
        _AMBER,
        "#FEF6E7",
    )


def _network_label(payload: "ReportPayload") -> str:
    """Descrição da rede medida no idioma do laudo (mantém o nome do Wi-Fi)."""
    kind = payload.network_kind
    if kind == "ethernet":
        return t("pdf.net_ethernet")
    if kind == "mobile":
        return t("pdf.net_mobile")
    if kind == "wifi":
        label = payload.network_label
        return label if label.startswith("Wi-Fi") else t("network.medium_wifi")
    return payload.network_label or t("pdf.lbl_network_unknown")


def _medium_label(kind: str) -> str:
    if kind == "ethernet":
        return t("network.medium_ethernet")
    if kind == "wifi":
        return t("network.medium_wifi")
    if kind == "mobile":
        return t("network.medium_mobile")
    return t("pdf.lbl_network_unknown")


def _speed_averages_for_chart(payload: ReportPayload) -> tuple[float, float | None]:
    """Calcula médias exatamente alinhadas a ``evaluate_contract()``."""
    profile = payload.profile
    report = payload.evidence.report if payload.evidence is not None else None
    dl_check = report.check("download") if report is not None else None
    ul_check = report.check("upload") if report is not None else None

    counted = [
        sample
        for sample in payload.speed_samples
        if counts_for_verdict(profile, sample.network_kind)
    ]
    basis = counted or payload.speed_samples

    if dl_check is not None and "avg" in dl_check.values:
        avg_down = float(dl_check.values["avg"])  # type: ignore[arg-type]
    else:
        avg_down = fmean([max(0.0, s.down_mbps) for s in basis]) if basis else 0.0

    if ul_check is not None and "avg" in ul_check.values:
        avg_up: float | None = float(ul_check.values["avg"])  # type: ignore[arg-type]
    else:
        ups = [s.up_mbps for s in basis if s.up_mbps > 0]
        avg_up = fmean(ups) if ups else None

    return avg_down, avg_up


def _render_speed_chart(payload: ReportPayload) -> bytes | None:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.dates as mdates
        import matplotlib.pyplot as plt
    except ImportError:
        return None

    samples = sorted(payload.speed_samples, key=lambda item: item.timestamp)
    if not samples:
        return None

    profile = payload.profile
    preset, ref = reference_for(profile)
    has_ref = bool(profile and profile.has_speed_reference)

    wired = [s for s in samples if counts_for_verdict(profile, s.network_kind)]
    other = [s for s in samples if not counts_for_verdict(profile, s.network_kind)]

    fig = plt.figure(figsize=(6.8, 4.5), dpi=300, facecolor="white")
    ax_down = fig.add_subplot(211)
    ax_up = fig.add_subplot(212, sharex=ax_down)

    all_times = [s.timestamp for s in samples]
    ax_down.plot(
        all_times,
        [max(0.0, s.down_mbps) for s in samples],
        color=_TEAL,
        linewidth=1.3,
        alpha=0.55,
    )
    if wired:
        ax_down.scatter(
            [s.timestamp for s in wired],
            [max(0.0, s.down_mbps) for s in wired],
            color=_TEAL,
            marker="o",
            s=28,
            zorder=4,
            label=_sanitize_pdf_text(t("pdf.chart_down_label")),
        )
    if other:
        ax_down.scatter(
            [s.timestamp for s in other],
            [max(0.0, s.down_mbps) for s in other],
            color=_TEAL,
            facecolors="white",
            edgecolors=_TEAL,
            marker="D",
            s=32,
            linewidths=1.2,
            zorder=4,
            label=_sanitize_pdf_text(t("pdf.chart_other_media_label")),
        )
    if has_ref and profile is not None and profile.down_mbps > 0:
        ax_down.axhline(
            y=profile.down_mbps,
            color=_GREEN,
            linestyle="--",
            linewidth=1.4,
            label=_sanitize_pdf_text(
                t("pdf.chart_plan_label", mbps=f"{profile.down_mbps:.0f}")
            ),
        )
        if preset.verdict:
            ax_down.axhline(
                y=profile.down_mbps * ref.avg_min_pct / 100,
                color=_AMBER,
                linestyle=":",
                linewidth=1.4,
                label=_sanitize_pdf_text(
                    t("pdf.chart_ref_label", pct=f"{ref.avg_min_pct:.0f}")
                ),
            )
            ax_down.axhline(
                y=profile.down_mbps * ref.instant_min_pct / 100,
                color=_RED,
                linestyle=":",
                linewidth=1.4,
                label=_sanitize_pdf_text(
                    t("pdf.chart_ref_label", pct=f"{ref.instant_min_pct:.0f}")
                ),
            )

    ax_down.set_ylabel("Mbps", fontsize=8.5, fontweight="bold", color=_TEXT)
    ax_down.set_title(
        _sanitize_pdf_text(t("pdf.chart_down_label")),
        fontsize=9,
        fontweight="bold",
        color=_NAVY,
        loc="left",
    )
    ax_down.legend(loc="upper right", fontsize=6.5, framealpha=0.9, ncol=2)
    ax_down.grid(True, alpha=0.25, linestyle="-")
    ax_down.set_facecolor("#FAFBFD")

    up_samples = [s for s in samples if s.up_mbps > 0]
    up_wired = [s for s in up_samples if counts_for_verdict(profile, s.network_kind)]
    up_other = [s for s in up_samples if not counts_for_verdict(profile, s.network_kind)]

    if up_samples:
        ax_up.plot(
            [s.timestamp for s in up_samples],
            [s.up_mbps for s in up_samples],
            color=_PURPLE,
            linewidth=1.3,
            alpha=0.55,
        )
    if up_wired:
        ax_up.scatter(
            [s.timestamp for s in up_wired],
            [s.up_mbps for s in up_wired],
            color=_PURPLE,
            marker="s",
            s=26,
            zorder=4,
            label=_sanitize_pdf_text(t("pdf.chart_up_label")),
        )
    if up_other:
        ax_up.scatter(
            [s.timestamp for s in up_other],
            [s.up_mbps for s in up_other],
            color=_PURPLE,
            facecolors="white",
            edgecolors=_PURPLE,
            marker="D",
            s=30,
            linewidths=1.2,
            zorder=4,
            label=_sanitize_pdf_text(t("pdf.chart_other_media_label")),
        )
    if has_ref and profile is not None and profile.up_mbps > 0:
        ax_up.axhline(
            y=profile.up_mbps,
            color=_GREEN,
            linestyle="--",
            linewidth=1.4,
            label=_sanitize_pdf_text(
                t("pdf.chart_plan_label", mbps=f"{profile.up_mbps:.0f}")
            ),
        )
        if preset.verdict:
            ax_up.axhline(
                y=profile.up_mbps * ref.avg_min_pct / 100,
                color=_AMBER,
                linestyle=":",
                linewidth=1.4,
                label=_sanitize_pdf_text(
                    t("pdf.chart_ref_label", pct=f"{ref.avg_min_pct:.0f}")
                ),
            )
            ax_up.axhline(
                y=profile.up_mbps * ref.instant_min_pct / 100,
                color=_RED,
                linestyle=":",
                linewidth=1.4,
                label=_sanitize_pdf_text(
                    t("pdf.chart_ref_label", pct=f"{ref.instant_min_pct:.0f}")
                ),
            )

    ax_up.set_xlabel(
        _sanitize_pdf_text(t("pdf.chart_time_axis")),
        fontsize=8.5,
        fontweight="bold",
        color=_TEXT,
    )
    ax_up.set_ylabel("Mbps", fontsize=8.5, fontweight="bold", color=_TEXT)
    ax_up.set_title(
        _sanitize_pdf_text(t("pdf.chart_up_label")),
        fontsize=9,
        fontweight="bold",
        color=_NAVY,
        loc="left",
    )
    if up_samples or (has_ref and profile is not None and profile.up_mbps > 0):
        ax_up.legend(loc="upper right", fontsize=6.5, framealpha=0.9, ncol=2)
    ax_up.grid(True, alpha=0.25, linestyle="-")
    ax_up.set_facecolor("#FAFBFD")

    if len(set(all_times)) == 1:
        pad = datetime.timedelta(minutes=30)
        ax_down.set_xlim(all_times[0] - pad, all_times[0] + pad)

    ax_up.xaxis.set_major_formatter(mdates.DateFormatter(date_format("%d/%m %H:%M")))
    fig.autofmt_xdate(rotation=25, ha="right")
    for axis in (ax_down, ax_up):
        axis.tick_params(labelsize=7.5, colors=_TEXT)

    avg_down, avg_up = _speed_averages_for_chart(payload)
    up_txt = f"{avg_up:.1f} Mbps" if avg_up is not None else "—"
    fig.suptitle(
        _sanitize_pdf_text(
            f"{t('pdf.chart_speed_title', count=len(samples))}  ·  "
            f"↓ {avg_down:.1f} Mbps  |  ↑ {up_txt}"
        ),
        fontsize=9.5,
        fontweight="bold",
        color=_NAVY,
        y=0.98,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.93))

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=300, facecolor="white")
    plt.close(fig)
    return buf.getvalue()


def _render_ping_chart(payload: ReportPayload) -> bytes | None:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.dates as mdates
        import matplotlib.pyplot as plt
    except ImportError:
        return None

    ping_data = payload.ping_data
    if not ping_data:
        return None

    times = [row[0] for row in ping_data]
    local_vals = [row[1] for row in ping_data]
    ext_vals = [row[2] for row in ping_data]

    fig = plt.figure(figsize=(6.8, 3.2), dpi=300, facecolor="white")
    ax = fig.add_subplot(111)

    gw_label = _sanitize_pdf_text(t("stalker.graph_gateway"))
    ext_label = _sanitize_pdf_text(t("stalker.graph_external"))
    if any(v is not None for v in local_vals):
        ax.plot(
            times,
            local_vals,
            label=f"{gw_label} ({payload.gateway_ip or '—'})",
            color=_TEAL,
            linewidth=1.4,
        )
    if any(v is not None for v in ext_vals):
        ax.plot(
            times,
            ext_vals,
            label=f"{ext_label} ({payload.external_ip or '—'})",
            color=_ORANGE,
            linewidth=1.4,
        )
    ax.axhline(
        y=payload.lag_threshold_ms,
        color=_RED,
        linestyle="--",
        linewidth=1.3,
        label=f"{payload.lag_threshold_ms} ms",
    )

    if len(set(times)) == 1:
        pad = datetime.timedelta(minutes=5)
        ax.set_xlim(times[0] - pad, times[0] + pad)

    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
    fig.autofmt_xdate(rotation=25, ha="right")
    ax.set_title(
        _sanitize_pdf_text(t("pdf.chart_ping_title")),
        fontsize=9.5,
        fontweight="bold",
        color=_NAVY,
    )
    ax.set_xlabel(
        _sanitize_pdf_text(t("pdf.chart_time_axis")),
        fontsize=8.5,
        fontweight="bold",
        color=_TEXT,
    )
    ax.set_ylabel("ms", fontsize=8.5, fontweight="bold", color=_TEXT)
    ax.tick_params(labelsize=7.5, colors=_TEXT)
    ax.legend(loc="upper right", fontsize=7, framealpha=0.9)
    ax.grid(True, alpha=0.25)
    ax.set_facecolor("#FAFBFD")
    fig.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=300, facecolor="white")
    plt.close(fig)
    return buf.getvalue()


def _select_anomalies(
    ping_data: Sequence[tuple[datetime.datetime, float | None, float | None]],
    threshold_ms: int,
    limit: int = _MAX_ANOMALY_ROWS,
) -> tuple[list[tuple[datetime.datetime, float | None, float | None, bool]], int]:
    """Filtra timeouts e picos acima de ``threshold_ms`` e prioriza os mais críticos."""
    anomalies: list[tuple[datetime.datetime, float | None, float | None, bool, float]] = []
    for ts, local_ms, ext_ms in ping_data:
        is_timeout = local_ms is None or ext_ms is None
        is_high = (local_ms is not None and local_ms > threshold_ms) or (
            ext_ms is not None and ext_ms > threshold_ms
        )
        if not (is_timeout or is_high):
            continue
        peak = max(
            local_ms if local_ms is not None else 0.0,
            ext_ms if ext_ms is not None else 0.0,
        )
        anomalies.append((ts, local_ms, ext_ms, is_timeout, peak))

    total = len(anomalies)
    if total > limit:
        anomalies.sort(key=lambda item: (not item[3], -item[4], item[0]))
        anomalies = anomalies[:limit]
    anomalies.sort(key=lambda item: item[0])
    return [(ts, loc, ext, is_to) for ts, loc, ext, is_to, _peak in anomalies], total


def build_consumer_report_pdf(
    payload: ReportPayload, output_path: Path
) -> tuple[Path, list[str]]:
    """Gera o laudo PDF completo em ``output_path`` e devolve ``(caminho, avisos)``."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.platypus import (
        Flowable,
        Image,
        PageBreak,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    font_regular, font_bold, font_mono = _register_fonts()
    warnings: list[str] = []

    page_w, page_h = A4
    margin_lr = 18 * mm
    margin_top = 20 * mm
    margin_bottom = 18 * mm
    content_w = page_w - 2 * margin_lr

    c_navy = colors.HexColor(_NAVY)
    c_teal = colors.HexColor(_TEAL)
    c_surface = colors.HexColor(_SURFACE)
    c_border = colors.HexColor(_BORDER)
    c_text = colors.HexColor(_TEXT)
    c_muted = colors.HexColor(_MUTED)

    base = getSampleStyleSheet()
    s_kicker = ParagraphStyle(
        "PdfKicker",
        parent=base["Normal"],
        fontName=font_bold,
        fontSize=9,
        leading=12,
        textColor=colors.white,
        alignment=TA_CENTER,
    )
    s_cover_title = ParagraphStyle(
        "PdfCoverTitle",
        parent=base["Normal"],
        fontName=font_bold,
        fontSize=16,
        leading=20,
        textColor=colors.white,
        alignment=TA_CENTER,
    )
    s_cover_sub = ParagraphStyle(
        "PdfCoverSub",
        parent=base["Normal"],
        fontName=font_regular,
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#DCE8F2"),
        alignment=TA_CENTER,
    )
    s_section = ParagraphStyle(
        "PdfSection",
        parent=base["Normal"],
        fontName=font_bold,
        fontSize=11.5,
        leading=15,
        textColor=c_navy,
        spaceBefore=8,
        spaceAfter=4,
    )
    s_subsection = ParagraphStyle(
        "PdfSubSection",
        parent=base["Normal"],
        fontName=font_bold,
        fontSize=9.5,
        leading=13,
        textColor=c_teal,
        spaceBefore=6,
        spaceAfter=3,
    )
    s_body = ParagraphStyle(
        "PdfBody",
        parent=base["Normal"],
        fontName=font_regular,
        fontSize=8.8,
        leading=12.5,
        textColor=c_text,
        spaceAfter=3,
    )
    s_muted = ParagraphStyle(
        "PdfMuted",
        parent=s_body,
        fontSize=8,
        leading=11,
        textColor=c_muted,
    )
    s_th = ParagraphStyle(
        "PdfTH",
        parent=base["Normal"],
        fontName=font_bold,
        fontSize=8,
        leading=10.5,
        textColor=colors.white,
    )
    s_td = ParagraphStyle(
        "PdfTD",
        parent=base["Normal"],
        fontName=font_regular,
        fontSize=7.8,
        leading=10.5,
        textColor=c_text,
    )
    s_td_bold = ParagraphStyle(
        "PdfTDBold",
        parent=s_td,
        fontName=font_bold,
    )
    s_td_right = ParagraphStyle(
        "PdfTDRight",
        parent=s_td,
        alignment=TA_RIGHT,
    )
    s_kv_key = ParagraphStyle(
        "PdfKVKey",
        parent=s_td,
        fontName=font_bold,
        textColor=c_navy,
        alignment=TA_LEFT,
    )

    footer_text = _strip_app_brand(
        _sanitize_pdf_text(
            t("pdf.footer_text", date=format_datetime(payload.generated_at, "%d/%m/%Y %H:%M"))
        )
    )
    cover_title_clean = _strip_app_brand(_sanitize_pdf_text(t("pdf.cover_title")))
    page_counter_sample = t("pdf.page_counter", page=1, total=1)

    class _NumberedCanvas(rl_canvas.Canvas):
        def __init__(self, *args, **kwargs) -> None:
            super().__init__(*args, **kwargs)
            self._saved_page_states: list[dict] = []

        def showPage(self) -> None:
            self._saved_page_states.append(dict(self.__dict__))
            self._startPage()

        def save(self) -> None:
            total = len(self._saved_page_states)
            for page_num, state in enumerate(self._saved_page_states, start=1):
                self.__dict__.update(state)
                self._draw_page_chrome(page_num, total)
                super().showPage()
            super().save()

        def _draw_page_chrome(self, page_num: int, total: int) -> None:
            self.saveState()
            if page_num > 1:
                y_hdr = page_h - 12 * mm
                self.setFont(font_bold, 7.5)
                self.setFillColor(c_navy)
                self.drawString(margin_lr, y_hdr + 2, cover_title_clean)
                self.setStrokeColor(c_border)
                self.setLineWidth(0.5)
                self.line(margin_lr, y_hdr - 2, page_w - margin_lr, y_hdr - 2)

            y_ftr = 10 * mm
            self.setStrokeColor(c_border)
            self.setLineWidth(0.5)
            self.line(margin_lr, y_ftr + 7, page_w - margin_lr, y_ftr + 7)
            self.setFont(font_regular, 7.5)
            self.setFillColor(c_muted)
            self.drawString(margin_lr, y_ftr - 2, footer_text)
            counter_txt = _sanitize_pdf_text(
                t("pdf.page_counter", page=page_num, total=total)
            )
            self.drawRightString(page_w - margin_lr, y_ftr - 2, counter_txt)
            self.restoreState()

    class _VerificationTermFlowable(Flowable):
        """Bloco nativo /AcroForm para assinaturas e observações na última página."""

        def __init__(self) -> None:
            super().__init__()
            self.width = content_w
            self.height = 175 * mm

        def draw(self) -> None:
            c = self.canv
            c.saveState()
            form = c.acroForm
            fill_bg = colors.HexColor("#F8FAFC")
            border_c = c_border
            text_c = c_text

            def _field(
                name: str,
                x: float,
                y: float,
                w: float,
                h: float,
                value: str = "",
                multiline: bool = False,
            ) -> None:
                kwargs: dict = dict(
                    name=name,
                    x=x,
                    y=y,
                    width=w,
                    height=h,
                    borderWidth=0.75,
                    borderColor=border_c,
                    fillColor=fill_bg,
                    textColor=text_c,
                    fontName="Helvetica",
                    fontSize=9,
                    value=_sanitize_pdf_text(value),
                    # Sem isto o ReportLab trata x/y como absolutos da página e
                    # os campos saem deslocados dos rótulos do Flowable.
                    relative=True,
                )
                if multiline:
                    kwargs["fieldFlags"] = "multiline"
                form.textfield(**kwargs)

            y = self.height - 6 * mm
            # Seção Cliente
            c.setFont(font_bold, 10)
            c.setFillColor(c_navy)
            c.drawString(0, y, _sanitize_pdf_text(t("pdf.verif_client_section")))
            y -= 2 * mm
            c.setStrokeColor(c_teal)
            c.setLineWidth(1)
            c.line(0, y, self.width, y)

            y -= 9 * mm
            c.setFont(font_regular, 8.8)
            c.setFillColor(c_text)
            c.drawString(0, y, _sanitize_pdf_text(t("pdf.verif_name")))
            _field("cliente_nome", 32 * mm, y - 2 * mm, self.width - 34 * mm, 6.5 * mm, payload.consumer_name)

            y -= 10 * mm
            c.drawString(0, y, _sanitize_pdf_text(t("pdf.verif_cpf_cnpj")))
            _field("cliente_cpf", 32 * mm, y - 2 * mm, 60 * mm, 6.5 * mm, payload.consumer_document)
            c.drawString(98 * mm, y, _sanitize_pdf_text(t("pdf.verif_date")))
            _field(
                "cliente_data",
                114 * mm,
                y - 2 * mm,
                34 * mm,
                6.5 * mm,
                format_datetime(payload.generated_at, "%d/%m/%Y"),
            )

            y -= 12 * mm
            c.drawString(0, y, _sanitize_pdf_text(t("pdf.verif_signature")))
            c.setStrokeColor(c_text)
            c.setLineWidth(0.75)
            c.line(26 * mm, y - 1, 125 * mm, y - 1)

            # Seção Técnico
            y -= 13 * mm
            c.setFont(font_bold, 10)
            c.setFillColor(c_navy)
            c.drawString(0, y, _sanitize_pdf_text(t("pdf.verif_tech_section")))
            y -= 2 * mm
            c.setStrokeColor(c_teal)
            c.setLineWidth(1)
            c.line(0, y, self.width, y)

            y -= 9 * mm
            c.setFont(font_regular, 8.8)
            c.setFillColor(c_text)
            c.drawString(0, y, _sanitize_pdf_text(t("pdf.verif_name")))
            _field("tecnico_nome", 32 * mm, y - 2 * mm, self.width - 34 * mm, 6.5 * mm)

            y -= 10 * mm
            c.drawString(0, y, _sanitize_pdf_text(t("pdf.verif_cpf")))
            _field("tecnico_cpf", 32 * mm, y - 2 * mm, 45 * mm, 6.5 * mm)
            c.drawString(82 * mm, y, _sanitize_pdf_text(t("pdf.verif_reg")))
            _field("tecnico_registro", 116 * mm, y - 2 * mm, self.width - 118 * mm, 6.5 * mm)

            y -= 10 * mm
            c.drawString(0, y, _sanitize_pdf_text(t("pdf.verif_date")))
            _field(
                "tecnico_data",
                32 * mm,
                y - 2 * mm,
                34 * mm,
                6.5 * mm,
                format_datetime(payload.generated_at, "%d/%m/%Y"),
            )

            y -= 12 * mm
            c.drawString(0, y, _sanitize_pdf_text(t("pdf.verif_signature")))
            c.setStrokeColor(c_text)
            c.setLineWidth(0.75)
            c.line(26 * mm, y - 1, 125 * mm, y - 1)

            # Observações
            y -= 13 * mm
            c.setFont(font_bold, 10)
            c.setFillColor(c_navy)
            c.drawString(0, y, _sanitize_pdf_text(t("pdf.verif_notes_section")))
            y -= 2 * mm
            c.setStrokeColor(c_teal)
            c.setLineWidth(1)
            c.line(0, y, self.width, y)

            y -= 28 * mm
            _field("observacoes", 0, y, self.width, 24 * mm, multiline=True)

            # Rodapé da operadora
            prof = payload.profile
            op_parts: list[str] = []
            if prof is not None and prof.operadora:
                op_parts.append(f"{t('pdf.lbl_provider')}: {prof.operadora}")
            if prof is not None and prof.telefone:
                op_parts.append(f"Tel: {prof.telefone}")
            if prof is not None and prof.whatsapp:
                op_parts.append(f"WhatsApp: {prof.whatsapp}")
            if prof is not None and prof.email:
                op_parts.append(f"E-mail: {prof.email}")

            c.setFont(font_regular, 7.8)
            c.setFillColor(c_muted)
            if op_parts:
                c.drawCentredString(
                    self.width / 2,
                    12 * mm,
                    _strip_app_brand(_sanitize_pdf_text(" | ".join(op_parts))),
                )
            c.drawCentredString(
                self.width / 2,
                6 * mm,
                _strip_app_brand(
                    _sanitize_pdf_text(
                        t(
                            "pdf.verif_footer_private"
                            if preset_id == "br_anatel"
                            else "pdf.verif_footer_private_generic"
                        )
                    )
                ),
            )
            c.restoreState()

    story: list = []
    profile = payload.profile
    evidence = payload.evidence
    report = evidence.report if evidence is not None else None
    preset, reference = reference_for(profile)
    preset_id = report.preset_id if report is not None else preset.id
    conclusion = _resolve_conclusion(payload)

    # ======================================================================
    # 1. CAPA
    # ======================================================================
    _generic = "" if preset_id == "br_anatel" else "_generic"
    subtitle = t(
        ("pdf.subtitle_mobile" if payload.is_mobile else "pdf.subtitle_fixed") + _generic
    )
    banner = Table(
        [
            [Paragraph(_xml(_strip_app_brand(t("pdf.cover_kicker"))), s_kicker)],
            [Paragraph(_xml(_strip_app_brand(t("pdf.cover_title"))), s_cover_title)],
            [Paragraph(_xml(subtitle), s_cover_sub)],
        ],
        colWidths=[content_w],
    )
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), c_navy),
                ("TOPPADDING", (0, 0), (-1, 0), 14),
                ("BOTTOMPADDING", (0, -1), (-1, -1), 14),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
                ("LINEBELOW", (0, -1), (-1, -1), 3, colors.HexColor("#F59E0B")),
            ]
        )
    )
    story.append(banner)
    story.append(Spacer(1, 7 * mm))

    # Pílula de veredito unificada (idêntica à conclusão)
    pill_fg = colors.HexColor(conclusion.fg_hex)
    pill_bg = colors.HexColor(conclusion.bg_hex)
    s_pill = ParagraphStyle(
        "PdfPill",
        parent=base["Normal"],
        fontName=font_bold,
        fontSize=10.5,
        leading=14,
        textColor=pill_fg,
        alignment=TA_CENTER,
    )
    pill = Table([[Paragraph(_xml(conclusion.title), s_pill)]], colWidths=[content_w])
    pill.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), pill_bg),
                ("BOX", (0, 0), (-1, -1), 1.2, pill_fg),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    story.append(pill)
    story.append(Spacer(1, 7 * mm))

    # Identificação e contrato
    story.append(Paragraph(_xml(t("pdf.section_identification")), s_section))
    period_start, period_end = _analysis_period(payload)
    ping_count = payload.ping_total_count or len(payload.ping_data)
    id_rows: list[list[Paragraph]] = []

    def _add_id_row(label_key: str, value: str) -> None:
        id_rows.append(
            [Paragraph(_xml(t(label_key)), s_kv_key), Paragraph(_xml(value), s_td)]
        )

    if payload.consumer_name.strip():
        _add_id_row("pdf.lbl_consumer", payload.consumer_name.strip())
    if payload.consumer_document.strip():
        _add_id_row("pdf.lbl_document", payload.consumer_document.strip())
    if profile is not None and profile.contract_number.strip():
        _add_id_row("pdf.lbl_contract_number", profile.contract_number.strip())
    if profile is not None and profile.installation_address.strip():
        _add_id_row("pdf.lbl_address", profile.installation_address.strip())

    _add_id_row(
        "pdf.lbl_provider",
        (profile.operadora if profile and profile.operadora else "")
        or t("pdf.lbl_not_informed"),
    )
    _add_id_row(
        "pdf.lbl_plan",
        ((profile.plano or profile.name) if profile else "")
        or t("pdf.lbl_not_informed"),
    )
    _add_id_row(
        "pdf.lbl_speed_mobile" if payload.is_mobile else "pdf.lbl_speed_fixed",
        _format_speed_ref(profile),
    )
    _add_id_row(
        "pdf.lbl_network",
        _network_label(payload),
    )
    _add_id_row(
        "pdf.lbl_period",
        f"{format_datetime(period_start, '%d/%m/%Y %H:%M:%S')} — "
        f"{format_datetime(period_end, '%d/%m/%Y %H:%M:%S')}",
    )
    id_rows.append(
        [
            Paragraph(_xml(t("pdf.sec_test_points")), s_kv_key),
            Paragraph(
                _xml(
                    t(
                        "pdf.lbl_measurements",
                        ping=ping_count,
                        speed=len(payload.speed_samples),
                    )
                ),
                s_td,
            ),
        ]
    )

    id_table = Table(id_rows, colWidths=[48 * mm, content_w - 48 * mm])
    id_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), c_surface),
                ("GRID", (0, 0), (-1, -1), 0.5, c_border),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(id_table)
    story.append(Spacer(1, 7 * mm))

    # Fundamentação legal (apenas br_anatel) + aviso particular
    private_notice = _strip_app_brand(
        _sanitize_pdf_text(t("pdf.private_notice" + _generic))
    )
    if preset_id == "br_anatel":
        legal_rows = [
            [Paragraph(_xml(t("pdf.legal_title")), s_subsection)],
            [Paragraph("• " + _xml(t("pdf.legal_cdc")), s_td)],
            [Paragraph("• " + _xml(t("pdf.legal_rgc")), s_td)],
            [Paragraph("• " + _xml(t("pdf.legal_rqual")), s_td)],
            [Paragraph(_xml(private_notice), s_muted)],
        ]
        legal_box = Table(legal_rows, colWidths=[content_w])
        legal_box.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), c_surface),
                    ("BOX", (0, 0), (-1, -1), 0.75, c_border),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        story.append(legal_box)
    else:
        notice_box = Table([[Paragraph(_xml(private_notice), s_muted)]], colWidths=[content_w])
        notice_box.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), c_surface),
                    ("BOX", (0, 0), (-1, -1), 0.75, c_border),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        story.append(notice_box)

    story.append(PageBreak())

    # ======================================================================
    # 2. METODOLOGIA DE AFERIÇÃO
    # ======================================================================
    story.append(Paragraph(_xml(t("pdf.sec_methodology")), s_section))
    story.append(Paragraph(_xml(t("pdf.sec_reference_params")), s_subsection))
    if preset_id == "measure_only":
        meth_body = t("pdf.meth_measure_only_body")
    elif preset_id == "custom":
        meth_body = t(
            "pdf.meth_custom_body",
            avg_pct=f"{reference.avg_min_pct:.0f}",
            inst_pct=f"{reference.instant_min_pct:.0f}",
        )
    else:
        meth_body = t(
            "pdf.meth_anatel_body",
            avg_pct=f"{reference.avg_min_pct:.0f}",
            inst_pct=f"{reference.instant_min_pct:.0f}",
        )
    story.append(Paragraph(_xml(meth_body), s_body))

    story.append(Paragraph(_xml(t("pdf.sec_procedure")), s_subsection))
    story.append(
        Paragraph(
            _xml(
                t(
                    "pdf.proc_network",
                    network=_network_label(payload),
                )
            ),
            s_body,
        )
    )
    if payload.is_mobile:
        story.append(Paragraph("• " + _xml(t("pdf.proc_mobile_1")), s_body))
        story.append(Paragraph("• " + _xml(t("pdf.proc_mobile_2")), s_body))
    else:
        story.append(Paragraph("• " + _xml(t("pdf.proc_fixed_1")), s_body))
        story.append(Paragraph("• " + _xml(t("pdf.proc_fixed_2")), s_body))
    story.append(Paragraph("• " + _xml(t("pdf.proc_common")), s_body))
    if profile is not None and profile.wired_only:
        story.append(Paragraph("• " + _xml(t("contract.note_wired")), s_body))

    story.append(Paragraph(_xml(t("pdf.sec_test_points")), s_subsection))
    tp_rows = [
        [
            Paragraph(_xml(t("pdf.lbl_gateway")), s_kv_key),
            Paragraph(_xml(payload.gateway_ip or t("pdf.lbl_not_informed")), s_td),
        ],
        [
            Paragraph(_xml(t("pdf.lbl_external")), s_kv_key),
            Paragraph(_xml(payload.external_ip or t("pdf.lbl_not_informed")), s_td),
        ],
        [
            Paragraph(_xml(t("pdf.lbl_lag_threshold")), s_kv_key),
            Paragraph(_xml(f"{payload.lag_threshold_ms} ms"), s_td),
        ],
    ]
    tp_table = Table(tp_rows, colWidths=[45 * mm, content_w - 45 * mm])
    tp_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), c_surface),
                ("GRID", (0, 0), (-1, -1), 0.5, c_border),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(tp_table)

    # Adaptadores de rede
    adapters = (
        adapter_rows(payload.adapters, profile.down_mbps if profile else 0.0)
        if payload.adapters
        else (payload.panel.adapters if payload.panel else ())
    )
    if adapters:
        story.append(Paragraph(_xml(t("contract.adapters_title")), s_subsection))
        ad_rows = [
            [
                Paragraph(_xml(t("contract.adapters_title")), s_th),
                Paragraph(_xml(t("pdf.col_status")), s_th),
            ]
        ]
        for row in adapters:
            ad_status = row.status if preset.verdict or row.status != "ok" else "info"
            st_fg, st_bg = _STATUS_STYLE.get(ad_status, (_TEXT, "#FFFFFF"))
            ad_rows.append(
                [
                    Paragraph(_xml(row.text), s_td),
                    Paragraph(
                        _xml(t(f"contract.status_{ad_status}")),
                        ParagraphStyle("AdSt", parent=s_td_bold, textColor=colors.HexColor(st_fg)),
                    ),
                ]
            )
        ad_table = Table(
            ad_rows,
            colWidths=[content_w - 28 * mm, 28 * mm],
            repeatRows=1,
        )
        ad_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), c_navy),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, c_surface]),
                    ("GRID", (0, 0), (-1, -1), 0.4, c_border),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(ad_table)

    # ======================================================================
    # 3. CONFORMIDADE CONTRATUAL, QUEDAS E CHAMADOS
    # ======================================================================
    panel = payload.panel
    if panel is not None and panel.has_plan and panel.rows:
        story.append(Spacer(1, 4 * mm))
        story.append(Paragraph(_xml(t("pdf.sec_compliance")), s_section))
        comp_rows: list[list[Paragraph]] = [
            [
                Paragraph(_xml(t("pdf.col_clause")), s_th),
                Paragraph(_xml(t("pdf.col_required")), s_th),
                Paragraph(_xml(t("pdf.col_measured")), s_th),
                Paragraph(_xml(t("pdf.col_status")), s_th),
            ]
        ]
        comp_styles: list[tuple] = [
            ("BACKGROUND", (0, 0), (-1, 0), c_navy),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, c_surface]),
            ("GRID", (0, 0), (-1, -1), 0.4, c_border),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ]
        for idx, row in enumerate(panel.rows, start=1):
            fg_hex, bg_hex = _STATUS_STYLE.get(row.status, (_TEXT, "#FFFFFF"))
            comp_rows.append(
                [
                    Paragraph(_xml(row.label), s_td_bold),
                    Paragraph(_xml(row.required or "—"), s_td),
                    Paragraph(_xml(row.measured or "—"), s_td),
                    Paragraph(
                        _xml(row.status_label),
                        ParagraphStyle(
                            f"CompSt{idx}",
                            parent=s_td_bold,
                            textColor=colors.HexColor(fg_hex),
                        ),
                    ),
                ]
            )
            comp_styles.append(("BACKGROUND", (3, idx), (3, idx), colors.HexColor(bg_hex)))

        comp_table = Table(
            comp_rows,
            colWidths=[34 * mm, 44 * mm, content_w - 104 * mm, 26 * mm],
            repeatRows=1,
        )
        comp_table.setStyle(TableStyle(comp_styles))
        story.append(comp_table)

        note_items = list(panel.notes) + [t(f"contract.preset_note_{preset_id}")]
        for note in note_items:
            story.append(Paragraph("• " + _xml(note), s_muted))

    if evidence is not None and evidence.outages:
        story.append(
            Paragraph(_xml(t("contract.pdf_outages").upper()), s_subsection)
        )
        out_rows = [
            [
                Paragraph(_xml(t("pdf.ping_col_when")), s_th),
                Paragraph(_xml(t("pdf.col_measured")), s_th),
                Paragraph(_xml(t("pdf.col_status")), s_th),
            ]
        ]
        for outage in sorted(evidence.outages, key=lambda o: o.start, reverse=True):
            ending = (
                format_datetime(outage.end, "%d/%m %H:%M")
                if outage.end is not None
                else t("contract.outage_ongoing")
            )
            scope = t(
                "contract.scope_isp" if outage.scope == SCOPE_ISP else "contract.scope_local"
            )
            out_rows.append(
                [
                    Paragraph(
                        _xml(f"{format_datetime(outage.start, '%d/%m/%Y %H:%M')} — {ending}"),
                        s_td,
                    ),
                    Paragraph(_xml(format_duration(outage.seconds(payload.generated_at))), s_td),
                    Paragraph(_xml(scope), s_td),
                ]
            )
        out_table = Table(
            out_rows,
            colWidths=[54 * mm, 34 * mm, content_w - 88 * mm],
            repeatRows=1,
        )
        out_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), c_teal),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, c_surface]),
                    ("GRID", (0, 0), (-1, -1), 0.4, c_border),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(out_table)

    if evidence is not None and evidence.tickets:
        story.append(
            Paragraph(_xml(t("contract.pdf_tickets").upper()), s_subsection)
        )
        tk_rows = [
            [
                Paragraph(_xml(t("contract.ticket_col_when")), s_th),
                Paragraph(_xml(t("contract.ticket_channel")), s_th),
                Paragraph(_xml(t("contract.ticket_protocol")), s_th),
                Paragraph(_xml(t("contract.ticket_col_status")), s_th),
                Paragraph(_xml(t("contract.ticket_reason")), s_th),
            ]
        ]
        for ticket in sorted(evidence.tickets, key=lambda tk: tk.opened_at, reverse=True):
            status_lbl = t(
                "contract.ticket_open"
                if ticket.status == STATUS_OPEN
                else "contract.ticket_resolved"
            )
            tk_rows.append(
                [
                    Paragraph(_xml(format_datetime(ticket.opened_at, "%d/%m/%Y %H:%M")), s_td),
                    Paragraph(_xml(t(f"contract.channel_{ticket.channel}")), s_td),
                    Paragraph(_xml(ticket.protocol or t("contract.ticket_no_protocol")), s_td),
                    Paragraph(_xml(status_lbl), s_td),
                    Paragraph(_xml(ticket.reason or "—"), s_td),
                ]
            )
        tk_table = Table(
            tk_rows,
            colWidths=[28 * mm, 24 * mm, 28 * mm, 22 * mm, content_w - 102 * mm],
            repeatRows=1,
        )
        tk_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), c_teal),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, c_surface]),
                    ("GRID", (0, 0), (-1, -1), 0.4, c_border),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(tk_table)

    # ======================================================================
    # 4. MEDIÇÕES DE VELOCIDADE
    # ======================================================================
    if payload.speed_samples:
        story.append(Spacer(1, 4 * mm))
        story.append(Paragraph(_xml(t("pdf.sec_speed")), s_section))

        speed_png = _render_speed_chart(payload)
        if speed_png is not None:
            story.append(
                Image(
                    io.BytesIO(speed_png),
                    width=content_w,
                    height=content_w * (4.5 / 6.8),
                )
            )
            story.append(Spacer(1, 3 * mm))
        else:
            if "matplotlib" not in warnings:
                warnings.append("matplotlib")
            story.append(Paragraph(_xml(t("pdf.no_charts_note")), s_muted))

        sorted_speed = sorted(payload.speed_samples, key=lambda item: item.timestamp)
        shown_speed = sorted_speed[-_MAX_SPEED_TABLE_ROWS:]
        story.append(
            Paragraph(
                _xml(
                    t(
                        "pdf.speed_table_note",
                        shown=len(shown_speed),
                        total=len(sorted_speed),
                    )
                ),
                s_muted,
            )
        )

        has_speed_ref = bool(profile and profile.has_speed_reference)
        sp_rows: list[list[Paragraph]] = [
            [
                Paragraph(_xml(t("pdf.speed_col_idx")), s_th),
                Paragraph(_xml(t("pdf.speed_col_when")), s_th),
                Paragraph(_xml(t("pdf.speed_col_provider")), s_th),
                Paragraph(_xml(t("pdf.speed_col_medium")), s_th),
                Paragraph(_xml(t("pdf.speed_col_down")), s_th),
                Paragraph(_xml(t("pdf.speed_col_up")), s_th),
                Paragraph(_xml(t("pdf.speed_col_pct")), s_th),
                Paragraph(_xml(t("pdf.speed_col_status")), s_th),
            ]
        ]
        for idx, sample in enumerate(shown_speed, start=1):
            counted_flag = counts_for_verdict(profile, sample.network_kind)
            pcts: list[float] = []
            if profile is not None:
                if profile.down_mbps > 0:
                    pcts.append(max(0.0, sample.down_mbps) / profile.down_mbps * 100)
                if profile.up_mbps > 0 and sample.up_mbps > 0:
                    pcts.append(sample.up_mbps / profile.up_mbps * 100)
            pct_str = f"{min(pcts):.0f}%" if pcts else "—"
            if not counted_flag:
                st_text = t("pdf.speed_status_excluded")
                st_color = _AMBER
            elif not has_speed_ref or not preset.verdict:
                st_text = t("pdf.speed_status_measured")
                st_color = _TEAL
            elif min(pcts) < reference.instant_min_pct:
                st_text = f"< {reference.instant_min_pct:.0f}%"
                st_color = _RED
            elif min(pcts) < reference.avg_min_pct:
                st_text = f"< {reference.avg_min_pct:.0f}%"
                st_color = _AMBER
            else:
                st_text = t("pdf.speed_status_ok")
                st_color = _GREEN

            sp_rows.append(
                [
                    Paragraph(str(idx), s_td_right),
                    Paragraph(_xml(format_datetime(sample.timestamp, "%d/%m %H:%M")), s_td),
                    Paragraph(_xml((sample.provider or "—")[:18]), s_td),
                    Paragraph(_xml(_medium_label(sample.network_kind)), s_td),
                    Paragraph(f"{sample.down_mbps:.1f} Mbps", s_td_right),
                    Paragraph(
                        f"{sample.up_mbps:.1f} Mbps" if sample.up_mbps > 0 else "—",
                        s_td_right,
                    ),
                    Paragraph(pct_str, s_td_right),
                    Paragraph(
                        _xml(st_text),
                        ParagraphStyle(
                            f"SpSt{idx}",
                            parent=s_td_bold,
                            textColor=colors.HexColor(st_color),
                        ),
                    ),
                ]
            )

        sp_table = Table(
            sp_rows,
            colWidths=[
                8 * mm,
                22 * mm,
                28 * mm,
                16 * mm,
                22 * mm,
                22 * mm,
                14 * mm,
                content_w - 132 * mm,
            ],
            repeatRows=1,
        )
        sp_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), c_navy),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, c_surface]),
                    ("GRID", (0, 0), (-1, -1), 0.35, c_border),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(sp_table)

    # ======================================================================
    # 5. LATÊNCIA, ANOMALIAS, DESTINOS E FRANQUIA
    # ======================================================================
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph(_xml(t("pdf.sec_latency")), s_section))

    ping_data = payload.ping_data
    if ping_data:
        valid_local = [row[1] for row in ping_data if row[1] is not None]
        valid_ext = [row[2] for row in ping_data if row[2] is not None]
        timeouts = sum(1 for _ts, loc, ext in ping_data if loc is None or ext is None)
        high_lat = sum(
            1
            for _ts, loc, ext in ping_data
            if (loc is not None and loc > payload.lag_threshold_ms)
            or (ext is not None and ext > payload.lag_threshold_ms)
        )
        to_pct = timeouts / len(ping_data) * 100 if ping_data else 0.0
        story.append(
            Paragraph(
                _xml(
                    t(
                        "pdf.ping_summary_total",
                        total=len(ping_data),
                        timeouts=timeouts,
                        timeout_pct=f"{to_pct:.1f}",
                        high=high_lat,
                        threshold=payload.lag_threshold_ms,
                    )
                ),
                s_body,
            )
        )
        if valid_local:
            story.append(
                Paragraph(
                    _xml(
                        t(
                            "pdf.ping_summary_host",
                            label=_sanitize_pdf_text(t("stalker.graph_gateway")),
                            host=payload.gateway_ip or "—",
                            min=f"{min(valid_local):.1f}",
                            avg=f"{fmean(valid_local):.1f}",
                            max=f"{max(valid_local):.1f}",
                        )
                    ),
                    s_body,
                )
            )
        if valid_ext:
            story.append(
                Paragraph(
                    _xml(
                        t(
                            "pdf.ping_summary_host",
                            label=_sanitize_pdf_text(t("stalker.graph_external")),
                            host=payload.external_ip or "—",
                            min=f"{min(valid_ext):.1f}",
                            avg=f"{fmean(valid_ext):.1f}",
                            max=f"{max(valid_ext):.1f}",
                        )
                    ),
                    s_body,
                )
            )

        ping_png = _render_ping_chart(payload)
        if ping_png is not None:
            story.append(
                Image(
                    io.BytesIO(ping_png),
                    width=content_w,
                    height=content_w * (3.2 / 6.8),
                )
            )
            story.append(Spacer(1, 3 * mm))
        else:
            if "matplotlib" not in warnings:
                warnings.append("matplotlib")
            story.append(Paragraph(_xml(t("pdf.no_charts_note")), s_muted))

        anomalies, total_anomalies = _select_anomalies(
            ping_data, payload.lag_threshold_ms
        )
        if anomalies:
            story.append(
                Paragraph(
                    _xml(
                        t(
                            "pdf.ping_anomalies_title",
                            shown=len(anomalies),
                            total=total_anomalies,
                        )
                    ),
                    s_subsection,
                )
            )
            an_rows: list[list[Paragraph]] = [
                [
                    Paragraph(_xml(t("pdf.ping_col_when")), s_th),
                    Paragraph(_xml(t("pdf.ping_col_gateway")), s_th),
                    Paragraph(_xml(t("pdf.ping_col_external")), s_th),
                    Paragraph(_xml(t("pdf.ping_col_status")), s_th),
                ]
            ]
            for idx, (ts, loc, ext, is_to) in enumerate(anomalies, start=1):
                st_label = t("pdf.status_timeout") if is_to else t("pdf.status_high")
                st_hex = _RED if is_to else _AMBER
                an_rows.append(
                    [
                        Paragraph(_xml(format_datetime(ts, "%d/%m/%Y %H:%M:%S")), s_td),
                        Paragraph(
                            f"{loc:.1f} ms" if loc is not None else "TIMEOUT", s_td_right
                        ),
                        Paragraph(
                            f"{ext:.1f} ms" if ext is not None else "TIMEOUT", s_td_right
                        ),
                        Paragraph(
                            _xml(st_label),
                            ParagraphStyle(
                                f"AnSt{idx}",
                                parent=s_td_bold,
                                textColor=colors.HexColor(st_hex),
                            ),
                        ),
                    ]
                )
            an_table = Table(
                an_rows,
                colWidths=[42 * mm, 32 * mm, 32 * mm, content_w - 106 * mm],
                repeatRows=1,
            )
            an_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), c_navy),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, c_surface]),
                        ("GRID", (0, 0), (-1, -1), 0.35, c_border),
                        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                        ("LEFTPADDING", (0, 0), (-1, -1), 5),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            story.append(an_table)
        else:
            story.append(Paragraph(_xml(t("pdf.ping_anomalies_none")), s_muted))
        story.append(Paragraph(_xml(t("pdf.ping_csv_note")), s_muted))
    else:
        story.append(Paragraph(_xml(t("pdf.ping_no_data")), s_muted))

    # Latência por destino
    if payload.target_rows:
        story.append(Spacer(1, 3 * mm))
        story.append(Paragraph(_xml(t("pdf.sec_targets")), s_section))
        tg_rows: list[list[Paragraph]] = [
            [
                Paragraph(_xml(t("pdf.target_col_dest")), s_th),
                Paragraph(_xml(t("pdf.target_col_samples")), s_th),
                Paragraph(_xml(t("pdf.target_col_min")), s_th),
                Paragraph(_xml(t("pdf.target_col_avg")), s_th),
                Paragraph(_xml(t("pdf.target_col_max")), s_th),
                Paragraph(_xml(t("pdf.target_col_loss")), s_th),
            ]
        ]
        for label, count, minimum, average, maximum, loss in payload.target_rows:
            tg_rows.append(
                [
                    Paragraph(_xml(label), s_td),
                    Paragraph(_xml(count), s_td_right),
                    Paragraph(_xml(minimum), s_td_right),
                    Paragraph(_xml(average), s_td_right),
                    Paragraph(_xml(maximum), s_td_right),
                    Paragraph(_xml(loss), s_td_right),
                ]
            )
        tg_table = Table(
            tg_rows,
            colWidths=[content_w - 86 * mm, 18 * mm, 17 * mm, 17 * mm, 17 * mm, 17 * mm],
            repeatRows=1,
        )
        tg_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), c_teal),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, c_surface]),
                    ("GRID", (0, 0), (-1, -1), 0.35, c_border),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(tg_table)

    # Franquia de dados
    if profile is not None and profile.has_quota and payload.quota_status is not None:
        qs = payload.quota_status
        story.append(Spacer(1, 3 * mm))
        story.append(Paragraph(_xml(t("pdf.sec_quota")), s_section))
        cycle_end = format_datetime(qs.cycle.end - datetime.timedelta(days=1), "%d/%m/%Y")
        quota_items = [
            t("pdf.quota_plan", gb=f"{qs.quota_gb:.2f}"),
            t("pdf.quota_used", gb=f"{qs.used_gb:.2f}", pct=f"{qs.used_pct:.1f}"),
            t("pdf.quota_remaining", gb=f"{qs.remaining_gb:.2f}"),
            t(
                "pdf.quota_cycle",
                start=format_datetime(qs.cycle.start, "%d/%m/%Y"),
                end=cycle_end,
                days=qs.days_left,
            ),
        ]
        if qs.projected_gb is not None:
            key = (
                "pdf.quota_projected_over"
                if qs.will_exceed
                else "pdf.quota_projected"
            )
            quota_items.append(t(key, gb=f"{qs.projected_gb:.2f}"))
        if qs.exceeded:
            quota_items.append(t("pdf.quota_exceeded"))
        quota_items.append(
            t(
                "pdf.quota_source",
                measured=f"{payload.quota_measured_bytes / 1024**3:.2f}",
                offset=f"{profile.used_offset_gb:.2f}",
            )
        )
        q_table = Table(
            [[Paragraph("• " + _xml(line), s_body)] for line in quota_items],
            colWidths=[content_w],
        )
        q_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), c_surface),
                    ("BOX", (0, 0), (-1, -1), 0.6, c_border),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        story.append(q_table)

    # ======================================================================
    # 6. CONCLUSÃO TÉCNICA
    # ======================================================================
    story.append(Spacer(1, 5 * mm))
    story.append(Paragraph(_xml(t("pdf.sec_conclusion")), s_section))
    concl_title_style = ParagraphStyle(
        "ConclTitle",
        parent=base["Normal"],
        fontName=font_bold,
        fontSize=11,
        leading=14,
        textColor=colors.HexColor(conclusion.fg_hex),
        alignment=TA_LEFT,
    )
    concl_box = Table(
        [
            [Paragraph(_xml(conclusion.title), concl_title_style)],
            [Paragraph(_xml(conclusion.detail), s_body)],
        ],
        colWidths=[content_w],
    )
    concl_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(conclusion.bg_hex)),
                ("BOX", (0, 0), (-1, -1), 1.2, colors.HexColor(conclusion.fg_hex)),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    story.append(concl_box)

    # ======================================================================
    # 7. TERMO DE VERIFICAÇÃO (ÚLTIMA PÁGINA COM /AcroForm NATIVO)
    # ======================================================================
    story.append(PageBreak())
    story.append(Paragraph(_xml(t("pdf.sec_verification")), s_section))
    story.append(Paragraph(_xml(t("pdf.verif_declaration")), s_body))
    story.append(Spacer(1, 4 * mm))
    story.append(_VerificationTermFlowable())

    # Garantir que o uso de page_counter_sample não dispare lint se não referenciado
    _ = page_counter_sample

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=margin_lr,
        rightMargin=margin_lr,
        topMargin=margin_top,
        bottomMargin=margin_bottom,
        title=_strip_app_brand(_sanitize_pdf_text(t("pdf.cover_title"))),
        author=_sanitize_pdf_text(payload.consumer_name or t("pdf.cover_kicker")),
    )
    doc.build(story, canvasmaker=_NumberedCanvas)
    return output_path, warnings


__all__ = [
    "ReportPayload",
    "build_consumer_report_pdf",
]
