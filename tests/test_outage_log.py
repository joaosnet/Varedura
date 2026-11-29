"""Evidência persistente: quedas, amostras de qualidade e chamados."""

from __future__ import annotations

import datetime

from monitor import auto_speed, tickets
from monitor.outage_log import (
    SCOPE_ISP,
    SCOPE_LOCAL,
    OutageTracker,
    QualityAggregator,
    QualitySample,
    load_quality_samples,
    monitored_seconds,
    record_quality_sample,
    summarize_pings,
)
from monitor.plan_profiles import ActiveNetwork, NetworkKind, PlanProfile

T0 = datetime.datetime(2026, 11, 20, 14, 0, 0)


def _at(seconds: float) -> datetime.datetime:
    return T0 + datetime.timedelta(seconds=seconds)


def test_outage_opens_after_consecutive_failures_and_closes_on_reply(tmp_path):
    tracker = OutageTracker(tmp_path / "outages.json", open_after=5)
    assert tracker.observe(_at(0), external_ok=True) == ""
    events = [tracker.observe(_at(1 + i), external_ok=False, gateway_ok=True) for i in range(5)]
    assert events == ["", "", "", "", "opened"]
    assert tracker.observe(_at(40), external_ok=False, gateway_ok=True) == ""
    assert tracker.observe(_at(61), external_ok=True) == "closed"

    (outage,) = tracker.outages(now=_at(100))
    assert outage.scope == SCOPE_ISP
    assert outage.start == _at(1)  # começa na primeira falha, não na quinta
    assert outage.seconds(_at(100)) == 60.0


def test_gateway_down_is_a_local_outage(tmp_path):
    tracker = OutageTracker(tmp_path / "outages.json", open_after=1)
    assert tracker.observe(_at(0), external_ok=False, gateway_ok=False) == "opened"
    assert tracker.outages(now=_at(10))[0].scope == SCOPE_LOCAL


def test_short_blip_is_not_an_outage(tmp_path):
    tracker = OutageTracker(tmp_path / "outages.json", open_after=5)
    for i in range(4):
        tracker.observe(_at(i), external_ok=False)
    assert tracker.observe(_at(5), external_ok=True) == ""
    assert tracker.outages(now=_at(10)) == []


def test_open_outage_is_capped_when_monitoring_stopped(tmp_path):
    path = tmp_path / "outages.json"
    OutageTracker(path, open_after=1).observe(_at(0), external_ok=False, gateway_ok=True)
    # Dois dias depois, outro processo: a queda vale só até a última observação.
    later = _at(2 * 86400)
    (outage,) = OutageTracker(path).outages(now=later)
    assert outage.seconds(later) == 0.0
    fresh = OutageTracker(path, open_after=1)
    assert fresh.observe(later, external_ok=True) == "closed"
    assert fresh.outages(now=later)[0].end == _at(0)


def test_quality_samples_round_trip_and_monitored_time(tmp_path):
    path = tmp_path / "quality.jsonl"
    record_quality_sample(QualitySample(_at(0), 20.5, 3.2, 0.0, 10, "fibra", "ethernet"), path)
    record_quality_sample(QualitySample(_at(60), None, 0.0, 100.0, 10, "fibra", "ethernet"), path)
    record_quality_sample(QualitySample(_at(1800), 25.0, 1.0, 0.0, 10, "outro", "wifi"), path)
    path.write_text(path.read_text(encoding="utf-8") + "lixo\n", encoding="utf-8")

    samples = load_quality_samples(path=path)
    assert len(samples) == 3 and samples[1].latency_ms is None
    assert len(load_quality_samples(profile_id="fibra", path=path)) == 2
    # Duas amostras no mesmo intervalo de 15 min contam uma vez só.
    assert monitored_seconds(samples, _at(0), _at(3600)) == 1800.0


def test_summarize_and_aggregate_pings():
    assert summarize_pings([]) == (None, 0.0, 0.0)
    latency, jitter, loss = summarize_pings([10.0, 20.0, None, 30.0])
    assert (latency, loss) == (20.0, 25.0) and jitter > 0
    assert summarize_pings([None, None]) == (None, 0.0, 100.0)

    aggregator = QualityAggregator(window_seconds=10)
    assert aggregator.add(_at(0), 10.0) is None
    assert aggregator.add(_at(5), None) is None
    sample = aggregator.add(_at(10), 30.0, profile_id="fibra", network_kind="ethernet")
    assert (sample.latency_ms, sample.probes, round(sample.loss_pct, 1)) == (20.0, 3, 33.3)
    assert aggregator.add(_at(11), 10.0) is None  # janela nova


def test_scheduled_quality_burst_records_sample_and_outage(monkeypatch):
    from monitor import outage_log, ping_targets

    answers = {"1.1.1.1": None, "8.8.8.8": None, "192.168.0.1": 2.0}

    class Result:
        def __init__(self, latency):
            self.latency_ms = latency
            self.status = (
                ping_targets.PingStatus.SUCCESS
                if latency is not None
                else ping_targets.PingStatus.TIMEOUT
            )

    monkeypatch.setattr(
        ping_targets, "probe_ping", lambda host, **_kwargs: Result(answers[host])
    )
    network = ActiveNetwork(NetworkKind.ETHERNET, "", "192.168.0.1")
    profile = PlanProfile(id="fibra", name="Fibra")

    outcome = auto_speed.sample_quality(network, profile, probes=4)
    assert outcome == {"status": "ok", "loss": 100.0, "outage": "opened"}
    (sample,) = outage_log.load_quality_samples()
    assert sample.latency_ms is None and sample.network_kind == "ethernet"
    (outage,) = outage_log.load_outages()
    assert outage.scope == SCOPE_ISP and outage.end is None

    answers["1.1.1.1"] = 18.0
    assert auto_speed.sample_quality(network, profile, probes=4)["outage"] == "closed"
    # Dados móveis: nunca gasta franquia com a rajada.
    mobile = ActiveNetwork(NetworkKind.MOBILE)
    assert auto_speed.sample_quality(mobile, profile) == {"status": "skipped"}


def test_peak_only_skips_tests_outside_the_reference_window():
    profile = PlanProfile(id="fibra", name="Fibra", down_mbps=500)
    network = ActiveNetwork(NetworkKind.ETHERNET, "", "192.168.0.1")
    night = datetime.datetime(2026, 11, 20, 3, 0).timestamp()
    outcome = auto_speed.run_scheduled(
        network=network, profile=profile, minutes=60, now=night, peak_only=True
    )
    assert outcome == {"status": "off_peak"}


def test_tickets_add_resolve_reopen_and_delete(tmp_path):
    path = tmp_path / "tickets.json"
    first = tickets.add_ticket(
        channel="whatsapp", reason="internet lenta", profile_id="fibra",
        opened=datetime.datetime(2026, 11, 20, 9, 30), path=path,
    )
    tickets.add_ticket(
        channel="canal-invalido", protocol="2026-123", profile_id="outro",
        opened=datetime.datetime(2026, 11, 21, 9, 30), path=path,
    )
    assert first.protocol == "" and first.status == tickets.STATUS_OPEN
    assert [t.channel for t in tickets.load_tickets(path=path)] == ["whatsapp", "other"]
    assert len(tickets.load_tickets(profile_id="fibra", path=path)) == 1

    assert tickets.resolve_ticket(first.id, path=path)
    (resolved,) = tickets.load_tickets(profile_id="fibra", path=path)
    assert resolved.status == tickets.STATUS_RESOLVED and resolved.resolved
    assert tickets.resolve_ticket(first.id, path=path)  # reabre
    assert tickets.load_tickets(profile_id="fibra", path=path)[0].status == tickets.STATUS_OPEN

    assert tickets.delete_ticket(first.id, path=path)
    assert not tickets.delete_ticket("inexistente", path=path)
    assert len(tickets.load_tickets(path=path)) == 1


def test_outage_tracker_closes_external_outage_via_mtime_and_aggregator_flushes(tmp_path):
    import os

    path = tmp_path / "outages.json"
    tui_tracker = OutageTracker(path, open_after=5)
    assert tui_tracker.observe(_at(0), external_ok=True) == ""

    # Outro processo (cron) abre queda enquanto a TUI já tinha _last_touch.
    cron_tracker = OutageTracker(path, open_after=1)
    assert cron_tracker.observe(_at(10), external_ok=False, gateway_ok=True) == "opened"
    # Garante avanço observável de mtime_ns em sistemas de arquivo com granularidade grossa.
    st = path.stat()
    os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000))

    assert tui_tracker.observe(_at(70), external_ok=True) == "closed"
    (closed,) = tui_tracker.outages(now=_at(80))
    assert closed.end == _at(70)

    agg = QualityAggregator(window_seconds=300)
    assert agg.flush() is None
    assert agg.add(_at(0), 12.0, profile_id="p1", network_kind="ethernet") is None
    assert agg.add(_at(5), 14.0, profile_id="p1", network_kind="ethernet") is None
    # Mudança de network_kind fecha a janela anterior imediatamente.
    flushed = agg.add(_at(10), 40.0, profile_id="p1", network_kind="wifi")
    assert flushed is not None
    assert (flushed.probes, flushed.profile_id, flushed.network_kind) == (2, "p1", "ethernet")
    # Janela parcial restante é encerrada via flush().
    tail = agg.flush(now=_at(20))
    assert tail is not None
    assert (tail.probes, tail.latency_ms, tail.network_kind, tail.timestamp) == (
        1,
        40.0,
        "wifi",
        _at(20),
    )
    assert agg.flush() is None
