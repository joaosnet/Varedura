"""Thread-safe, target-aware ping history and privacy-preserving exports."""

from __future__ import annotations

import csv
import ipaddress
import threading
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from statistics import fmean
from typing import Iterable

from monitor.ping_targets import PingProbeResult, PingTarget, TargetCategory


def mask_ip(value: str) -> str:
    """Mask an endpoint as IPv4 /24 or IPv6 /64 while retaining correlation."""
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        return value
    prefix = 24 if address.version == 4 else 64
    return str(ipaddress.ip_network(f"{address}/{prefix}", strict=False))


@dataclass(frozen=True, slots=True)
class NetworkHistoryRecord:
    timestamp_utc: datetime
    target_id: str
    generation: int
    label: str
    target_kind: str
    configured_host: str
    resolved_ip: str
    remote_port: int | None
    probe_method: str
    status: str
    latency_ms: float | None
    session_id: str | None = None


class NetworkSessionHistory:
    """Own all ping samples for one application session without mixing targets."""

    def __init__(self, *, max_records: int = 50_000) -> None:
        self._max_records = max(100, int(max_records))
        self._records: list[NetworkHistoryRecord] = []
        self._lock = threading.RLock()

    def add_result(
        self,
        result: PingProbeResult,
        target: PingTarget,
        *,
        remote_port: int | None = None,
        session_id: str | None = None,
    ) -> NetworkHistoryRecord:
        resolved = ""
        try:
            resolved = str(ipaddress.ip_address(result.host))
        except ValueError:
            pass
        record = NetworkHistoryRecord(
            timestamp_utc=result.observed_at.astimezone(timezone.utc),
            target_id=result.target_id,
            generation=result.generation,
            label=target.label,
            target_kind=target.category.value,
            configured_host=target.host,
            resolved_ip=resolved,
            remote_port=remote_port,
            probe_method=result.method,
            status=result.status.value,
            latency_ms=result.latency_ms,
            session_id=session_id,
        )
        with self._lock:
            self._records.append(record)
            overflow = len(self._records) - self._max_records
            if overflow > 0:
                del self._records[:overflow]
        return record

    def snapshot(self) -> tuple[NetworkHistoryRecord, ...]:
        with self._lock:
            return tuple(self._records)

    def grouped(self) -> dict[tuple[str, int, str | None], list[NetworkHistoryRecord]]:
        groups: dict[tuple[str, int, str | None], list[NetworkHistoryRecord]] = (
            defaultdict(list)
        )
        for record in self.snapshot():
            groups[(record.target_id, record.generation, record.session_id)].append(
                record
            )
        return dict(groups)

    @staticmethod
    def _private_host(
        record: NetworkHistoryRecord, include_full_ips: bool
    ) -> tuple[str, str]:
        if include_full_ips or record.target_kind != TargetCategory.LEAGUE_MATCH.value:
            return record.configured_host, record.resolved_ip
        return mask_ip(record.configured_host), mask_ip(record.resolved_ip)

    def export_csv(self, path: Path, *, include_full_ips: bool = False) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(
                (
                    "timestamp_utc",
                    "target_id",
                    "generation",
                    "label",
                    "target_kind",
                    "configured_host",
                    "resolved_ip",
                    "remote_port",
                    "probe_method",
                    "status",
                    "latency_ms",
                    "session_id",
                )
            )
            groups = self.grouped()
            for group_key in sorted(
                groups,
                key=lambda key: (key[0], key[1], key[2] or ""),
            ):
                for record in groups[group_key]:
                    host, resolved = self._private_host(record, include_full_ips)
                    writer.writerow(
                        (
                            record.timestamp_utc.isoformat(),
                            record.target_id,
                            record.generation,
                            record.label,
                            record.target_kind,
                            host,
                            resolved,
                            record.remote_port or "",
                            record.probe_method,
                            record.status,
                            ""
                            if record.latency_ms is None
                            else f"{record.latency_ms:.3f}",
                            record.session_id or "",
                        )
                    )
        return path

    def summary_rows(
        self, *, include_full_ips: bool = False
    ) -> list[tuple[str, str, str, str, str, str]]:
        """Uma linha por destino: (rótulo, amostras, mín, média, máx, perda)."""
        rows: list[tuple[str, str, str, str, str, str]] = []
        for (_target_id, _generation, _session), records in self.grouped().items():
            first = records[0]
            host, _ = self._private_host(first, include_full_ips)
            successful = [
                record.latency_ms for record in records if record.latency_ms is not None
            ]
            loss = 100.0 * (len(records) - len(successful)) / len(records)
            rows.append(
                (
                    f"{first.label} ({host})",
                    str(len(records)),
                    f"{min(successful):.1f}" if successful else "-",
                    f"{fmean(successful):.1f}" if successful else "-",
                    f"{max(successful):.1f}" if successful else "-",
                    f"{loss:.1f}%",
                )
            )
        return rows

    def export_pdf(self, path: Path, *, include_full_ips: bool = False) -> Path:
        """Generate a compact report with one statistics block per target generation."""
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.lib.units import mm
            from reportlab.platypus import (
                Paragraph,
                SimpleDocTemplate,
                Spacer,
                Table,
                TableStyle,
            )
        except ImportError as exc:
            raise ImportError(
                "reportlab is required to export PDF network reports"
            ) from exc

        from xml.sax.saxutils import escape as _xml_escape

        from i18n import t

        def _clean_text(value: object) -> str:
            text = str(value or "")
            cleaned = "".join(
                ch for ch in text if ord(ch) <= 0xFFFF and not (0xFE00 <= ord(ch) <= 0xFE0F)
            )
            return _xml_escape(cleaned)

        font_regular = "Helvetica"
        font_bold = "Helvetica-Bold"
        try:
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont

            for candidate in (
                ("DejaVuSans", "DejaVuSans-Bold"),
            ):
                if candidate[0] in pdfmetrics.getRegisteredFontNames():
                    font_regular, font_bold = candidate
                    break
            else:
                ttf_regular = ""
                ttf_bold = ""
                try:
                    from matplotlib import font_manager

                    ttf_regular = font_manager.findfont("DejaVu Sans", fallback_to_default=False)
                    ttf_bold = font_manager.findfont(
                        font_manager.FontProperties(family="DejaVu Sans", weight="bold"),
                        fallback_to_default=False,
                    )
                except Exception:
                    pass
                if ttf_regular and Path(ttf_regular).is_file():
                    pdfmetrics.registerFont(TTFont("DejaVuSans", ttf_regular))
                    font_regular = "DejaVuSans"
                    if ttf_bold and Path(ttf_bold).is_file():
                        pdfmetrics.registerFont(TTFont("DejaVuSans-Bold", ttf_bold))
                        font_bold = "DejaVuSans-Bold"
                    else:
                        font_bold = "DejaVuSans"
        except Exception:
            font_regular = "Helvetica"
            font_bold = "Helvetica-Bold"

        path.parent.mkdir(parents=True, exist_ok=True)
        styles = getSampleStyleSheet()
        title_style = styles["Title"].clone("NetHistTitle")
        title_style.fontName = font_bold
        h2_style = styles["Heading2"].clone("NetHistH2")
        h2_style.fontName = font_bold
        body_style = styles["BodyText"].clone("NetHistBody")
        body_style.fontName = font_regular

        story: list = [
            Paragraph(_clean_text(t("pdf.network_history_title")), title_style),
            Spacer(1, 5 * mm),
        ]
        for (_target_id, generation, session_id), records in self.grouped().items():
            first = records[0]
            host, _ = self._private_host(first, include_full_ips)
            successful = [
                record.latency_ms for record in records if record.latency_ms is not None
            ]
            loss = 100.0 * (len(records) - len(successful)) / len(records)
            heading = f"{first.label} — geração {generation}"
            if session_id:
                heading += f" — sessão {session_id[:8]}"
            story.extend(
                [
                    Paragraph(_clean_text(heading), h2_style),
                    Paragraph(_clean_text(f"Destino: {host}"), body_style),
                    Table(
                        [
                            ["Amostras", "Mínimo", "Média", "Máximo", "Sem resposta"],
                            [
                                str(len(records)),
                                f"{min(successful):.1f} ms" if successful else "—",
                                f"{fmean(successful):.1f} ms" if successful else "—",
                                f"{max(successful):.1f} ms" if successful else "—",
                                f"{loss:.1f}%",
                            ],
                        ],
                        style=TableStyle(
                            [
                                ("FONTNAME", (0, 0), (-1, 0), font_bold),
                                ("FONTNAME", (0, 1), (-1, -1), font_regular),
                                (
                                    "BACKGROUND",
                                    (0, 0),
                                    (-1, 0),
                                    colors.HexColor("#164e63"),
                                ),
                                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                                ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                                ("PADDING", (0, 0), (-1, -1), 5),
                            ]
                        ),
                    ),
                    Spacer(1, 4 * mm),
                ]
            )
        document = SimpleDocTemplate(str(path), pagesize=A4)
        document.build(story)
        return path

    def export_bundle(
        self,
        directory: Path = Path("exports"),
        *,
        include_full_ips: bool = False,
    ) -> tuple[Path, Path | None]:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_path = directory / f"ping_targets_{stamp}.csv"
        pdf_path = directory / f"network_report_{stamp}.pdf"
        self.export_csv(csv_path, include_full_ips=include_full_ips)
        try:
            self.export_pdf(pdf_path, include_full_ips=include_full_ips)
        except ImportError:
            return csv_path, None
        return csv_path, pdf_path


def summarize_latencies(
    records: Iterable[NetworkHistoryRecord],
) -> tuple[float | None, float | None, float | None]:
    values = [record.latency_ms for record in records if record.latency_ms is not None]
    if not values:
        return None, None, None
    return min(values), fmean(values), max(values)


__all__ = [
    "NetworkHistoryRecord",
    "NetworkSessionHistory",
    "mask_ip",
    "summarize_latencies",
]
