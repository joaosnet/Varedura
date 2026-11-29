"""Testes completos do gerador de laudo PDF (ReportLab + Matplotlib + /AcroForm)."""

from __future__ import annotations

import builtins
import datetime
import json
from pathlib import Path

import pytest

from i18n import get_language, set_language, t
from monitor import stalker
from monitor.contract_compliance import evaluate_contract
from monitor.contract_view import Evidence, build_contract_panel
from monitor.netinfo import AdapterInfo
from monitor.outage_log import SCOPE_ISP, Outage
from monitor.plan_profiles import PlanProfile, SpeedSample, quota_status
from monitor.report_pdf import ReportPayload, build_consumer_report_pdf
from monitor.tickets import Ticket


def _pdf_reader(path: Path):
    try:
        from pypdf import PdfReader
    except ImportError:
        from PyPDF2 import PdfReader
    return PdfReader(str(path))


def _extract_text(reader) -> str:
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _assert_a4(reader) -> None:
    for idx, page in enumerate(reader.pages, start=1):
        w = float(page.mediabox.width)
        h = float(page.mediabox.height)
        assert abs(w - 595.28) < 2.0 and abs(h - 841.89) < 2.0, f"page {idx}: {w}x{h}"


def test_fixed_br_anatel_report_pdf_full_features(tmp_path):
    pytest.importorskip("reportlab")
    pytest.importorskip("matplotlib")

    now = datetime.datetime(2026, 11, 28, 19, 30, 0)
    profile = PlanProfile.from_dict(
        {
            "id": "fibra_pro",
            "name": "Fibra 500",
            "operadora": "Operadora Exemplo",
            "plano": "Fibra 500 Plus",
            "down_mbps": 500,
            "up_mbps": 250,
            "contract_number": "CT-2026-001",
            "installation_address": "Av. Nazaré, 500 - Belém/PA",
            "telefone": "0800-000-0000",
            "whatsapp": "5591988887777",
            "email": "suporte@operadora.example",
            "reference_preset": "br_anatel",
        }
    )
    assert profile is not None

    speeds = [
        SpeedSample(now - datetime.timedelta(hours=4), 480.0, 240.0, 10.0, "Cloudflare", "FOR", profile.id, "ethernet"),
        SpeedSample(now - datetime.timedelta(hours=3), 460.0, 0.0, 12.0, "Fast.com", "FOR", profile.id, "ethernet"),
        SpeedSample(now - datetime.timedelta(hours=2), 95.0, 35.0, 22.0, "M-Lab NDT7", "GRU", profile.id, "wifi"),
    ]
    # 2.000 amostras de ping: deve gerar tabela compacta de anomalias, nunca 140 páginas.
    pings = [
        (
            now - datetime.timedelta(seconds=2000 - i),
            5.0 if i != 20 else None,
            25.0 if i not in (10, 20, 30) else (None if i == 20 else 180.0),
        )
        for i in range(2000)
    ]
    outages = [
        Outage(
            now - datetime.timedelta(hours=5),
            now - datetime.timedelta(hours=4, minutes=45),
            SCOPE_ISP,
            profile.id,
            "ethernet",
        )
    ]
    tks = [
        Ticket("tk_a", "2026-11-28T15:00", "whatsapp", "2026-77", "Queda de sinal", "open", "", profile.id)
    ]
    adapters = [
        AdapterInfo("Ethernet", "Realtek PCIe GbE", "ethernet", True, 1000.0, 1000.0, (), True),
        AdapterInfo("Wi-Fi", "Intel AX200", "wifi", False, 0.0, 0.0, ("802.11ax",), False),
    ]
    report = evaluate_contract(profile, speed_samples=speeds, outages=outages, tickets=tks, now=now)
    evidence = Evidence(report=report, outages=tuple(outages), tickets=tuple(tks))
    panel = build_contract_panel(profile, report, current_medium="ethernet", adapters=adapters)

    payload = ReportPayload(
        generated_at=now,
        profile=profile,
        evidence=evidence,
        panel=panel,
        speed_samples=speeds,
        ping_data=pings,
        gateway_ip="192.168.1.1",
        external_ip="1.1.1.1",
        lag_threshold_ms=100,
        network_label="Cabo (Ethernet)",
        network_kind="ethernet",
        is_mobile=False,
        consumer_name="João Consumidor",
        consumer_document="111.222.333-44",
        target_rows=[("Gateway 🏠 (192.168.1.1)", "2000", "5.0", "5.1", "25.0", "0.1%")],
        adapters=adapters,
        session_start=pings[0][0],
        ping_total_count=len(pings),
    )

    out_pdf, warnings = build_consumer_report_pdf(payload, tmp_path / "fixed.pdf")
    assert warnings == []
    reader = _pdf_reader(out_pdf)
    _assert_a4(reader)
    assert len(reader.pages) <= 10  # Anomalias compactas, sem dump de 2000 pings

    assert "/AcroForm" in reader.trailer["/Root"]
    fields = reader.get_fields() or {}
    expected_fields = {
        "cliente_nome",
        "cliente_cpf",
        "cliente_data",
        "tecnico_nome",
        "tecnico_cpf",
        "tecnico_registro",
        "tecnico_data",
        "observacoes",
    }
    assert expected_fields <= set(fields.keys())
    assert fields["cliente_nome"].get("/V") == "João Consumidor"
    assert fields["cliente_cpf"].get("/V") == "111.222.333-44"

    text = _extract_text(reader)
    assert "varedura" not in text.lower()
    assert "🏠" not in text
    assert "CT-2026-001" in text
    assert "Av. Nazaré, 500" in text
    assert "8.078/1990" in text
    assert "765/2023" in text
    assert "717/2019" in text
    assert "470 Mbps" in text  # (480 + 460) / 2 alinhado a evaluate_contract()
    assert "240 Mbps" in text  # upload=0 não entra na média de upload
    from monitor.report_pdf import _speed_averages_for_chart

    assert _speed_averages_for_chart(payload) == (470.0, 240.0)
    assert t("pdf.ping_csv_note") in text
    assert t("pdf.concl_ok_title") in text


def test_mobile_quota_and_custom_preset_omit_anatel_legal_basis(tmp_path):
    pytest.importorskip("reportlab")
    pytest.importorskip("matplotlib")

    now = datetime.datetime(2026, 11, 28, 12, 0, 0)
    profile = PlanProfile.from_dict(
        {
            "id": "mob1",
            "name": "Pré 10GB",
            "kind": "mobile",
            "operadora": "MovelTel",
            "quota_gb": 10,
            "cycle_start": "2026-11-01",
            "cycle_days": 30,
            "reference_preset": "custom",
        }
    )
    assert profile is not None
    used = 4 * 1024**3
    q_stat = quota_status(profile, used, now.date())
    report = evaluate_contract(profile, usage_bytes=used, now=now)
    ev = Evidence(report=report)
    panel = build_contract_panel(profile, report, current_medium="mobile")

    payload = ReportPayload(
        generated_at=now,
        profile=profile,
        evidence=ev,
        panel=panel,
        speed_samples=[],
        ping_data=[(now, None, 45.0)],  # só externo presente, sem gateway
        external_ip="8.8.8.8",
        network_label="Dados móveis",
        network_kind="mobile",
        is_mobile=True,
        quota_status=q_stat,
        quota_measured_bytes=used,
    )
    out_pdf, warnings = build_consumer_report_pdf(payload, tmp_path / "mobile.pdf")
    assert warnings == []
    reader = _pdf_reader(out_pdf)
    _assert_a4(reader)
    text = _extract_text(reader)
    assert "varedura" not in text.lower()
    assert "717/2019" not in text
    # Régua não brasileira: o aviso não cita o regulador do Brasil.
    assert t("pdf.private_notice_generic") in text
    assert "ANATEL" not in text
    assert t("pdf.sec_quota") in text
    assert "8.8.8.8" in text  # externo exibido mesmo sem gateway


def test_measure_only_report_in_english(tmp_path):
    pytest.importorskip("reportlab")
    pytest.importorskip("matplotlib")

    prev_lang = get_language()
    set_language("en")
    try:
        now = datetime.datetime(2026, 11, 28, 14, 0, 0)
        profile = PlanProfile.from_dict(
            {
                "id": "m1",
                "name": "Measure Plan",
                "operadora": "ISP EN",
                "down_mbps": 300,
                "reference_preset": "measure_only",
            }
        )
        assert profile is not None
        speeds = [SpeedSample(now, 150.0, 50.0, 15.0, "Cloudflare", "MIA", profile.id, "ethernet")]
        report = evaluate_contract(profile, speed_samples=speeds, now=now)
        ev = Evidence(report=report)
        panel = build_contract_panel(profile, report, current_medium="ethernet")
        payload = ReportPayload(
            generated_at=now,
            profile=profile,
            evidence=ev,
            panel=panel,
            speed_samples=speeds,
            ping_data=[(now, 4.0, None)],  # só gateway presente
            gateway_ip="10.0.0.1",
            network_label="Ethernet",
            network_kind="ethernet",
        )
        out_pdf, warnings = build_consumer_report_pdf(payload, tmp_path / "en.pdf")
        assert warnings == []
        reader = _pdf_reader(out_pdf)
        _assert_a4(reader)
        text = _extract_text(reader)
        assert "varedura" not in text.lower()
        assert "CONNECTION QUALITY TECHNICAL REPORT" in text
        assert "MEASUREMENT RECORD (NO VERDICT)" in text
        assert "10.0.0.1" in text
        assert "/AcroForm" in reader.trailer["/Root"]
    finally:
        set_language(prev_lang)


def test_missing_matplotlib_produces_chartless_pdf(monkeypatch, tmp_path):
    pytest.importorskip("reportlab")

    real_import = builtins.__import__

    def fake_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "matplotlib" or name.startswith("matplotlib."):
            raise ImportError("No module named 'matplotlib'")
        return real_import(name, globals, locals, fromlist, level)

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(builtins, "__import__", fake_import)

    now = datetime.datetime(2026, 11, 28, 16, 0, 0)
    monkeypatch.setattr(stalker, "full_ping_history", [(now, 5.0, 20.0)])
    out_dir = tmp_path / "nompl"
    stalker._generate_combined_pdf_worker(output_dir=out_dir)

    pdf_path = stalker.get_last_export_path()
    assert pdf_path is not None and Path(pdf_path).is_file()
    msg = stalker.get_export_status() or ""
    assert "matplotlib" in msg.lower()
    text = _extract_text(_pdf_reader(Path(pdf_path)))
    assert t("pdf.no_charts_note") in text
    assert "varedura" not in text.lower()


def test_missing_reportlab_preserves_csvs_and_reports_error(monkeypatch, tmp_path):
    real_import = builtins.__import__

    def fake_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "reportlab" or name.startswith("reportlab."):
            raise ImportError("No module named 'reportlab'")
        return real_import(name, globals, locals, fromlist, level)

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(builtins, "__import__", fake_import)
    now = datetime.datetime(2026, 11, 28, 16, 0, 0)
    monkeypatch.setattr(stalker, "full_ping_history", [(now, 5.0, 20.0)])

    out_dir = tmp_path / "norl"
    stalker._generate_combined_pdf_worker(output_dir=out_dir)

    assert stalker.get_last_export_path() is None
    msg = stalker.get_export_status() or ""
    assert "reportlab" in msg.lower()
    assert list(out_dir.glob("ping_history_*.csv"))
    assert not list(out_dir.glob("*.pdf.tmp"))
    assert json.dumps(msg)  # status serializable


def _simple_payload(preset: str, now: datetime.datetime) -> ReportPayload:
    profile = PlanProfile.from_dict(
        {
            "id": "reg",
            "name": "Plano",
            "operadora": "ISP",
            "down_mbps": 500,
            "up_mbps": 250,
            "reference_preset": preset,
        }
    )
    assert profile is not None
    # Download em 46% e upload em 50% do plano: o pior sentido decide o status.
    speeds = [SpeedSample(now, 230.0, 125.0, 10.0, "Cloudflare", "", profile.id, "ethernet")]
    report = evaluate_contract(profile, speed_samples=speeds, now=now)
    return ReportPayload(
        generated_at=now,
        profile=profile,
        evidence=Evidence(report=report),
        panel=build_contract_panel(profile, report, current_medium="ethernet"),
        speed_samples=speeds,
        ping_data=[(now, 4.0, 20.0)],
        network_label="Cabo (Ethernet)",
        network_kind="ethernet",
        consumer_name="Fulano Teste",
    )


def test_form_fields_sit_inside_the_page_next_to_their_labels(tmp_path):
    pytest.importorskip("reportlab")
    now = datetime.datetime(2026, 11, 28, 14, 0, 0)
    out_pdf, _warnings = build_consumer_report_pdf(
        _simple_payload("br_anatel", now), tmp_path / "form.pdf"
    )
    reader = _pdf_reader(out_pdf)
    rects = {}
    for annotation in reader.pages[-1].get("/Annots", []):
        widget = annotation.get_object()
        rects[str(widget.get("/T"))] = [float(value) for value in widget["/Rect"]]
    assert set(rects) >= {"cliente_nome", "tecnico_nome", "observacoes"}
    # Margem esquerda de 18 mm (~51 pt): nenhum campo colado na borda da folha.
    assert all(rect[0] >= 50 and rect[2] <= 596 for rect in rects.values()), rects
    # O bloco do consumidor fica na metade de cima; as observações, abaixo dele
    # e acima do rodapé (antes saíam ~300 pt abaixo dos rótulos).
    assert rects["cliente_nome"][1] > 600
    assert rects["cliente_nome"][1] > rects["tecnico_nome"][1] > rects["observacoes"][3]
    assert rects["observacoes"][1] > 150


def test_speed_table_percentage_matches_the_status(tmp_path):
    pytest.importorskip("reportlab")
    now = datetime.datetime(2026, 11, 28, 14, 0, 0)
    out_pdf, _warnings = build_consumer_report_pdf(
        _simple_payload("br_anatel", now), tmp_path / "pct.pdf"
    )
    text = _extract_text(_pdf_reader(out_pdf))
    row = next(line for line in text.splitlines() if "230.0 Mbps" in line)
    assert "46%" in row and "< 80%" in row  # não a média (48%) dos dois sentidos


def test_non_brazilian_reference_has_no_brazilian_regulator_text(tmp_path):
    pytest.importorskip("reportlab")
    from i18n import init as i18n_init

    i18n_init("en")
    now = datetime.datetime(2026, 11, 28, 14, 0, 0)
    out_pdf, _warnings = build_consumer_report_pdf(
        _simple_payload("measure_only", now), tmp_path / "generic.pdf"
    )
    text = _extract_text(_pdf_reader(out_pdf))
    assert "ANATEL" not in text and "Multimedia Communication" not in text
    assert "Cable (Ethernet)" in text and "Cabo" not in text
    assert "Compliant" not in text  # laudo sem veredito não chama nada de conforme

    i18n_init("pt")
    out_pdf, _warnings = build_consumer_report_pdf(
        _simple_payload("br_anatel", now), tmp_path / "br.pdf"
    )
    assert "ANATEL" in _extract_text(_pdf_reader(out_pdf))


def test_dates_follow_the_report_language(tmp_path):
    pytest.importorskip("reportlab")
    from i18n import format_datetime
    from i18n import init as i18n_init

    now = datetime.datetime(2026, 4, 3, 14, 5, 0)  # 3 de abril: 03/04 é ambíguo
    assert format_datetime(now, "%d/%m/%Y %H:%M") == "03/04/2026 14:05"
    out_pdf, _warnings = build_consumer_report_pdf(
        _simple_payload("br_anatel", now), tmp_path / "pt.pdf"
    )
    assert "03/04/2026" in _extract_text(_pdf_reader(out_pdf))

    i18n_init("en")
    assert format_datetime(now, "%d/%m/%Y %H:%M") == "2026-04-03 14:05"
    assert format_datetime(now, "%d/%m %H:%M") == "04-03 14:05"
    out_pdf, _warnings = build_consumer_report_pdf(
        _simple_payload("measure_only", now), tmp_path / "en.pdf"
    )
    reader = _pdf_reader(out_pdf)
    text = _extract_text(reader)
    assert "2026-04-03" in text and "03/04/2026" not in text
    fields = reader.get_fields() or {}
    assert str(fields["cliente_data"].get("/V")) == "2026-04-03"
