"""Conformidade contratual: núcleo puro e view-model."""

from __future__ import annotations

import datetime
from dataclasses import asdict

from monitor.contract_compliance import (
    BELOW,
    INFO,
    NO_DATA,
    OK,
    PENDING,
    WARN,
    evaluate_contract,
    fidelity_status,
    reference_for,
)
from monitor.contract_view import build_contract_panel, complaint_text, Evidence
from monitor.outage_log import SCOPE_ISP, SCOPE_LOCAL, Outage, QualitySample
from monitor.plan_profiles import PlanKind, PlanProfile, SpeedSample
from monitor.tickets import Ticket, whatsapp_link

NOW = datetime.datetime(2026, 11, 28, 20, 0)
FIBRA = PlanProfile.from_dict(
    {
        "id": "fibra",
        "name": "Fibra 500",
        "operadora": "Provedor Teste",
        "plano": "Fibra 500",
        "down_mbps": 500,
        "up_mbps": 250,
        "contract_date": "2026-06-05",
        "fidelity_months": 12,
        "fidelity_benefit": 1199.18,
        "monthly_price": 119.90,
        "promo_price": 99.90,
        "whatsapp": "+55 (11) 99999-0000",
    }
)
PREPAID = PlanProfile(
    id="sim",
    name="Pré-pago 30 dias",
    kind=PlanKind.MOBILE,
    quota_gb=10,
    cycle_start="2026-11-10",
    cycle_days=30,
)


def _speed(day: int, hour: int, down: float, up: float, net: str = "ethernet", provider=""):
    return SpeedSample(
        datetime.datetime(2026, 11, day, hour, 0), down, up, 10, provider, "", "fibra", net
    )


def _status(report, check_id: str) -> str | None:
    check = report.check(check_id)
    return check.status if check else None


def test_fixed_plan_defaults_to_wired_rule_and_normalizes_whatsapp():
    assert FIBRA.wired_only is True
    assert FIBRA.whatsapp == "5511999990000"
    # Plano móvel nunca recebe a regra de cabo, nem se vier gravada.
    mobile = PlanProfile.from_dict({"name": "Chip", "kind": "mobile", "wired_only": True})
    assert mobile.wired_only is False


def test_only_wired_tests_count_for_the_verdict():
    samples = [_speed(20, 11, 480, 240), _speed(21, 15, 460, 230)]
    wifi = [_speed(22, 12, 90, 40, "wifi"), _speed(23, 13, 80, 30, "")]
    report = evaluate_contract(FIBRA, speed_samples=samples + wifi, now=NOW)

    assert _status(report, "download") == OK
    assert _status(report, "upload") == OK
    assert report.check("download").values["samples"] == 2
    other = report.check("other_media")
    assert other.status == INFO and other.values["samples"] == 2
    assert report.overall == OK

    # Só Wi-Fi: nenhuma medição vale, então não há veredito (nem "conforme").
    only_wifi = evaluate_contract(FIBRA, speed_samples=wifi, now=NOW)
    assert _status(only_wifi, "download") == NO_DATA
    assert only_wifi.overall == NO_DATA


def test_average_and_instant_limits_per_direction():
    # Média 400 (80%) passa, mas uma medição abaixo de 40% (200) reprova.
    samples = [_speed(20, 11, 650, 240), _speed(21, 15, 150, 230)]
    report = evaluate_contract(FIBRA, speed_samples=samples, now=NOW)
    download = report.check("download")
    assert download.status == BELOW and download.values["violations"] == 1
    assert _status(report, "upload") == OK
    assert report.overall == BELOW


def test_proof_test_set_needs_distinct_slots_and_days():
    same_hour = [_speed(20, 11, 480, 240) for _ in range(12)]
    report = evaluate_contract(FIBRA, speed_samples=same_hour, now=NOW)
    assert _status(report, "test_set") == PENDING
    assert report.check("test_set").values["tests"] == 1

    spread = [
        _speed(18 + index // 4, 10 + index, 480, 240, provider="BrasilBandaLarga")
        for index in range(10)
    ]
    report = evaluate_contract(FIBRA, speed_samples=spread, now=NOW)
    check = report.check("test_set")
    assert check.status == OK
    assert check.values["tests"] == 10 and check.values["official"] == 10


def test_quality_limits_use_the_peak_window_and_wired_samples():
    def sample(hour: int, latency: float, loss: float = 0.0, net: str = "ethernet"):
        return QualitySample(
            datetime.datetime(2026, 11, 20, hour, 0), latency, 5.0, loss, 300, "fibra", net
        )

    good = [sample(10 + index, 20.0) for index in range(10)]
    # Fora da janela (03h) e por Wi-Fi: ruins, mas não entram na conta.
    ignored = [sample(3, 500.0, 50.0), sample(12, 500.0, 50.0, "wifi")]
    report = evaluate_contract(FIBRA, quality_samples=good + ignored, now=NOW)
    assert _status(report, "latency") == OK
    assert _status(report, "loss") == OK
    assert report.check("latency").values["samples"] == 10

    bad = [sample(10 + index, 200.0, 10.0) for index in range(10)]
    report = evaluate_contract(FIBRA, quality_samples=bad, now=NOW)
    assert _status(report, "latency") == BELOW
    assert _status(report, "loss") == BELOW
    assert _status(report, "jitter") == OK


def test_availability_counts_only_isp_outages_over_monitored_time():
    start = datetime.datetime(2026, 11, 20, 0, 0)
    # 40 intervalos de 15 min monitorados = 10 h.
    quality = [
        QualitySample(start + datetime.timedelta(minutes=15 * i), 20.0, 2.0, 0.0, 10, "fibra", "ethernet")
        for i in range(40)
    ]
    isp = Outage(start, start + datetime.timedelta(hours=1), SCOPE_ISP, "fibra")
    local = Outage(
        start + datetime.timedelta(hours=2),
        start + datetime.timedelta(hours=5),
        SCOPE_LOCAL,
        "fibra",
    )
    report = evaluate_contract(FIBRA, quality_samples=quality, outages=[isp, local], now=NOW)
    check = report.check("availability")
    assert check.status == BELOW
    assert check.values["outages"] == 1
    assert round(check.values["pct"], 1) == 90.0  # 1 h fora em 10 h monitoradas
    assert check.values["credit"] > 0

    # Sem tempo monitorado suficiente não se afirma disponibilidade.
    report = evaluate_contract(FIBRA, quality_samples=quality[:2], now=NOW)
    assert _status(report, "availability") == NO_DATA


def test_fidelity_fine_follows_the_contract_table():
    first = fidelity_status(FIBRA, datetime.date(2026, 6, 10))
    assert (first.months_left, first.fine) == (12, 1199.18)
    last = fidelity_status(FIBRA, datetime.date(2027, 5, 20))
    assert last.months_left == 1 and last.fine == 99.93
    done = fidelity_status(FIBRA, datetime.date(2027, 6, 5))
    assert not done.active and done.fine == 0.0
    assert done.end == datetime.date(2027, 6, 5)


def test_prepaid_plan_shows_only_quota_and_validity():
    report = evaluate_contract(PREPAID, usage_bytes=4 * 1024**3, now=NOW)
    assert [check.id for check in report.checks] == ["quota", "validity"]
    assert _status(report, "quota") == OK
    over = evaluate_contract(PREPAID, usage_bytes=11 * 1024**3, now=NOW)
    assert _status(over, "quota") == BELOW
    ending = evaluate_contract(
        PREPAID, usage_bytes=0, now=datetime.datetime(2026, 12, 8, 12, 0)
    )
    assert _status(ending, "validity") == WARN


def test_plan_without_optional_fields_never_reports_empty_compliance():
    bare = PlanProfile(id="bare", name="Só nome")
    report = evaluate_contract(bare, now=NOW)
    ids = {check.id for check in report.checks}
    assert not ids & {"download", "upload", "test_set", "quota", "fidelity", "tickets"}
    assert all(check.status == NO_DATA for check in report.checks)
    assert report.overall == NO_DATA
    assert evaluate_contract(None, now=NOW).checks == ()


def test_measure_only_preset_never_judges():
    plan = PlanProfile.from_dict(
        {"name": "Medir", "down_mbps": 500, "up_mbps": 250, "reference_preset": "measure_only"}
    )
    samples = [
        SpeedSample(NOW - datetime.timedelta(days=1), 10, 5, profile_id=plan.id, network_kind="ethernet")
    ]
    report = evaluate_contract(plan, speed_samples=samples, now=NOW)
    assert _status(report, "download") == INFO
    assert report.check("test_set") is None
    assert report.overall == INFO


def test_custom_limits_override_the_preset():
    plan = PlanProfile.from_dict(
        {"name": "Custom", "down_mbps": 100, "reference_preset": "custom", "ref_avg_pct": 95}
    )
    preset, reference = reference_for(plan)
    assert preset.id == "custom"
    assert (reference.avg_min_pct, reference.instant_min_pct) == (95.0, 40.0)
    samples = [
        SpeedSample(NOW - datetime.timedelta(days=1), 90, 0, profile_id=plan.id, network_kind="ethernet")
    ]
    assert _status(evaluate_contract(plan, speed_samples=samples, now=NOW), "download") == BELOW


def test_link_slower_than_plan_is_flagged():
    report = evaluate_contract(FIBRA, link_mbps=100, now=NOW)
    assert _status(report, "link_speed") == WARN
    assert evaluate_contract(FIBRA, link_mbps=1000, now=NOW).check("link_speed") is None


def test_panel_state_is_plain_data_and_whatsapp_text_has_no_personal_data():
    samples = [_speed(20, 11, 120, 240), _speed(21, 15, 110, 230)]
    tickets = [
        Ticket("tk_1", "2026-11-22T10:00", "whatsapp", "", "lento", "open", "", "fibra")
    ]
    report = evaluate_contract(FIBRA, speed_samples=samples, tickets=tickets, now=NOW)
    state = build_contract_panel(FIBRA, report)
    data = asdict(state)  # serializável: pronto para outra interface ou API
    assert data["overall"] == BELOW and data["can_whatsapp"]
    rows = {row["id"]: row for row in data["rows"]}
    assert "400" in rows["download"]["required"]
    assert rows["tickets"]["status"] == WARN
    assert rows["fidelity"]["measured"]

    text = complaint_text(FIBRA, Evidence(report, (), tuple(tickets)))
    assert "Fibra 500" in text and "Download" in text
    assert "@" not in text and "CPF" not in text
    link = whatsapp_link(FIBRA.whatsapp, text)
    assert link.startswith("https://wa.me/5511999990000?text=")
    assert " " not in link
    assert whatsapp_link("123") == ""


def test_panel_without_plan_asks_for_one():
    state = build_contract_panel(None, evaluate_contract(None, now=NOW))
    assert not state.has_plan and state.subtitle


def test_evaluate_contract_without_cycle_start_includes_samples_at_now():
    plan = PlanProfile(id="nocycle", name="Fibra", down_mbps=500, up_mbps=250)
    speed_at_now = SpeedSample(NOW, 490, 240, 10, "Cloudflare", "", "nocycle", "ethernet")
    quality_at_now = [
        QualitySample(NOW, 15.0, 2.0, 0.0, 10, "nocycle", "ethernet") for _ in range(4)
    ]
    report = evaluate_contract(
        plan, speed_samples=[speed_at_now], quality_samples=quality_at_now, now=NOW
    )
    assert _status(report, "download") == OK
    assert _status(report, "latency") == OK


def test_complaint_text_never_leaks_personal_or_contract_fields():
    plan = PlanProfile.from_dict(
        {
            "id": "priv",
            "name": "Fibra 500",
            "down_mbps": 500,
            "contract_number": "CONTRATO-SIGILOSO-9988",
            "installation_address": "Rua Privada 42, Apto 101",
            "whatsapp": "5591999999999",
        }
    )
    assert plan is not None
    report = evaluate_contract(plan, speed_samples=[_speed(20, 11, 100, 50)], now=NOW)
    text = complaint_text(plan, Evidence(report))
    assert "CONTRATO-SIGILOSO-9988" not in text
    assert "Rua Privada 42" not in text
