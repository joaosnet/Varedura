"""Isolamento global: nenhum teste grava o consumo/histórico reais do usuário."""

from __future__ import annotations

import pytest

from monitor.netinfo import detect_active_network as REAL_DETECT_ACTIVE_NETWORK  # noqa: F401


@pytest.fixture(autouse=True)
def _isolated_plan_storage(monkeypatch, tmp_path_factory):
    from monitor import data_usage

    base = tmp_path_factory.mktemp("plan-storage")

    # Idioma: nenhum teste lê ou grava a preferência real do usuário, e todos
    # começam em português (quem precisa de inglês troca dentro do teste).
    import i18n

    monkeypatch.setattr(i18n, "_PREFS_FILE", base / "lang.json")
    i18n.init("pt")
    monkeypatch.setattr(data_usage, "USAGE_FILE", base / "usage.json")
    monkeypatch.setattr(data_usage, "SPEED_HISTORY_FILE", base / "speed.jsonl")
    monkeypatch.setattr(data_usage, "_tracker", None)

    from monitor import auto_speed

    monkeypatch.setattr(auto_speed, "STATE_FILE", base / "auto_speed.json")
    # Nenhum teste consulta ou altera o Agendador de Tarefas / crontab reais.
    monkeypatch.setattr(auto_speed, "is_background_enabled", lambda: False)
    monkeypatch.setattr(
        auto_speed, "set_background_enabled", lambda enabled: (True, "stub")
    )

    # Nenhum teste sonda a rede real da máquina (netsh/ip/termux-*). Quem testa
    # a detecção usa ``REAL_DETECT_ACTIVE_NETWORK`` com ``_run`` mockado.
    from monitor import netinfo
    from monitor.plan_profiles import ActiveNetwork

    monkeypatch.setattr(netinfo, "detect_active_network", lambda: ActiveNetwork())
    monkeypatch.setattr(netinfo, "list_network_adapters", lambda: [])

    # Evidências do contrato (amostras de qualidade, quedas e chamados).
    from monitor import outage_log, tickets

    monkeypatch.setattr(outage_log, "QUALITY_FILE", base / "quality.jsonl")
    monkeypatch.setattr(outage_log, "OUTAGE_FILE", base / "outages.json")
    monkeypatch.setattr(outage_log, "_tracker", None)
    monkeypatch.setattr(tickets, "TICKETS_FILE", base / "tickets.json")

    # Nunca altera o ~/.termux/termux.properties real nem abre diálogos nativos.
    from varedura import termux_env

    monkeypatch.setattr(
        termux_env, "termux_properties_path", lambda: base / "termux.properties"
    )
    monkeypatch.setattr(termux_env, "has_native_dialog", lambda: False)
    yield
