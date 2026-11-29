import asyncio

import pytest

from cli import ui_shared
from cli.textual_app import ShutdownScreen, TargetPingCard, VareduraTextualApp
from i18n import get_language, init as i18n_init
from monitor.port_scanner import PortInfo, PortScannerState, ProcessConnections
from textual.containers import Grid, VerticalScroll
from textual.widgets import DataTable, Digits, ProgressBar, Sparkline, TabbedContent


@pytest.fixture(autouse=True)
def isolated_ui_prefs(monkeypatch, tmp_path):
    monkeypatch.setattr(ui_shared, "PREFS_FILE", tmp_path / "prefs.json")
    monkeypatch.setattr(ui_shared, "MCP_CONFIG_FILE", tmp_path / ".vscode" / "mcp.json")

    import i18n

    monkeypatch.setattr(i18n, "_PREFS_FILE", tmp_path / "lang.json")
    i18n_init("en")
    # Most UI tests exercise established-user flows.  First-run onboarding has
    # dedicated coverage below and must not intercept unrelated pilot clicks.
    ui_shared.save_network_config(
        {
            "network_schema_version": 3,
            "target_onboarding_completed": True,
            "selected_target_ids": ["cloudflare_ipv4"],
            "primary_target_id": "cloudflare_ipv4",
            "custom_targets": [],
        }
    )
    yield
    i18n_init("en")


async def wait_until(predicate, pilot, attempts: int = 30) -> None:
    for _ in range(attempts):
        await pilot.pause()
        if predicate():
            return
        await asyncio.sleep(0.01)
    raise AssertionError("condition was not reached")


@pytest.mark.asyncio
async def test_textual_dashboard_renders_and_menu_switches_to_cleanup():
    app = VareduraTextualApp()

    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()

        tabs = app.query_one("#main-tabs", TabbedContent)
        assert tabs.active == "dashboard"

        await pilot.press("down", "enter")
        await pilot.pause()

        assert tabs.active == "docker"


@pytest.mark.asyncio
async def test_textual_settings_save_autoupdate_and_language():
    app = VareduraTextualApp()

    async with app.run_test(size=(100, 60)) as pilot:
        await pilot.pause()
        app.query_one("#main-tabs", TabbedContent).active = "settings"
        await pilot.pause()

        app.query_one("#git-autoupdate-switch").value = False
        app.query_one("#language-select").value = "pt"
        # The settings form scrolls; bring the save button into view first.
        app.query_one("#save-settings").scroll_visible(animate=False)
        await pilot.pause()
        await pilot.click("#save-settings")
        await pilot.pause()

        assert ui_shared.load_git_autoupdate_pref() is False
        assert get_language() == "pt"


@pytest.mark.asyncio
async def test_textual_network_settings_detect_and_apply(monkeypatch):
    import monitor.netinfo as netinfo
    import monitor.stalker as stalker
    from monitor.speed_tester import speed_config
    from textual.widgets import Input

    monkeypatch.setattr(netinfo, "detect_default_gateway", lambda: "10.1.2.3")

    app = VareduraTextualApp()
    async with app.run_test(size=(100, 60)) as pilot:
        await pilot.pause()
        # Autodetected gateway is applied to the live config and prefilled.
        assert stalker.config.gateway_ip == "10.1.2.3"

        app.query_one("#main-tabs", TabbedContent).active = "settings"
        # O formulário de planos é grande: espera a aba terminar de montar.
        await wait_until(lambda: "settings" in app._hydrated_tabs, pilot)
        await pilot.pause()
        assert app.query_one("#net-gateway", Input).value == "10.1.2.3"

        app.query_one("#net-threshold", Input).value = "175"
        app.query_one("#net-down", Input).value = "300"
        app.query_one("#save-settings").scroll_visible(animate=False)
        await pilot.pause()
        await pilot.click("#save-settings")
        await pilot.pause()

        assert stalker.config.lag_threshold_ms == 175
        assert speed_config.velocidade_contratada_down == 300.0


@pytest.mark.asyncio
async def test_textual_cleanup_preferences_are_saved():
    app = VareduraTextualApp()

    async with app.run_test(size=(100, 60)) as pilot:
        await pilot.pause()
        app.query_one("#main-tabs", TabbedContent).active = "docker"
        await pilot.pause()

        app.query_one("#cleanup-containers").value = False
        app.query_one("#save-cleanup").scroll_visible(animate=False)
        await pilot.pause()
        await pilot.click("#save-cleanup")
        await pilot.pause()

        assert ui_shared.get_cleanup_steps()["containers"] is False


@pytest.mark.asyncio
async def test_textual_ports_view_populates_in_network_tab(monkeypatch):
    """The merged ports view (formerly the standalone Scanner tab) fills the
    network ports table with one row per listening TCP/UDP port."""
    fake_state = PortScannerState(
        listening_tcp=[PortInfo(443, 123, "python.exe", "TCP", "0.0.0.0")],
        listening_udp=[PortInfo(5353, 456, "svchost.exe", "UDP", "127.0.0.1")],
        top_connections=[ProcessConnections(111, "chrome.exe", 3, 42.0, "running")],
        total_tcp=1,
        total_udp=1,
        total_established=2,
        last_scan_time="12:00:00",
    )

    _patch_network(monkeypatch)
    import monitor.port_scanner as scanner
    import monitor.stalker as stalker

    monkeypatch.setattr(scanner, "run_full_scan", lambda: fake_state)
    # Scan on the very first tick (which renders immediately) so the ports table
    # fills without cranking the interval (a fast interval races with teardown).
    monkeypatch.setattr(stalker.config, "port_scan_interval", 1, raising=False)

    app = VareduraTextualApp()
    async with app.run_test(size=(120, 45)) as pilot:
        await pilot.pause()
        app.query_one("#main-tabs", TabbedContent).active = "network"
        await wait_until(lambda: bool(list(app.query("#network-subtabs"))), pilot)
        app.query_one("#network-subtabs", TabbedContent).active = "net-ports-tab"
        await pilot.pause()

        await wait_until(
            lambda: app.query_one("#network-ports-table", DataTable).row_count == 2,
            pilot,
        )
        # Merged processes view also fills from get_top_network_hogs.
        assert app.query_one("#network-procs-table", DataTable).row_count >= 1


@pytest.mark.asyncio
async def test_textual_scanner_menu_option_opens_network_ports(monkeypatch):
    """The legacy 'Port Scanner' menu entry now jumps to the network ports view."""
    _patch_network(monkeypatch)
    app = VareduraTextualApp()

    async with app.run_test(size=(120, 45)) as pilot:
        await pilot.pause()
        app.query_one("#tool-menu").focus()
        # Move to the third tool option ("Port Scanner") and select it.
        await pilot.press("down", "down", "enter")
        await pilot.pause()

        assert app.query_one("#main-tabs", TabbedContent).active == "network"
        assert (
            app.query_one("#network-subtabs", TabbedContent).active == "net-ports-tab"
        )


def _patch_network(monkeypatch):
    """Make the network worker deterministic and offline."""
    import monitor.netinfo as netinfo
    import monitor.stalker as stalker
    import monitor.speed_tester as speed_tester
    import monitor.port_scanner as scanner
    import monitor.ping_scheduler as ping_scheduler
    from monitor.ping_targets import PingProbeResult, PingStatus
    import time

    monkeypatch.setattr(netinfo, "detect_default_gateway", lambda: "192.168.1.1")
    monkeypatch.setattr(stalker, "run_ping", lambda host: 12.0)

    def fake_probe(self, target, generation, cancel_event):
        started = time.monotonic()
        return PingProbeResult(
            target_id=target.id,
            generation=generation,
            host=target.host,
            status=PingStatus.SUCCESS,
            latency_ms=12.0,
            started_monotonic=started,
            completed_monotonic=started + 0.001,
        )

    monkeypatch.setattr(ping_scheduler.PingScheduler, "_run_probe", fake_probe)
    monkeypatch.setattr(
        stalker, "get_top_network_hogs", lambda: [(111, "chrome.exe", 3 * 1024 * 1024)]
    )
    monkeypatch.setattr(speed_tester, "start_continuous_testing", lambda: None)
    monkeypatch.setattr(speed_tester, "stop_continuous_testing", lambda: None)
    monkeypatch.setattr(
        speed_tester.ContinuousSpeedTester,
        "get_stats_snapshot",
        lambda self: {
            "results_by_provider": {},
            "is_testing": False,
            "current_provider": "",
            "progress_mbps": 0.0,
            "progress_phase": "",
            "test_count": 0,
            "last_error": None,
        },
    )
    monkeypatch.setattr(scanner, "run_full_scan", lambda: PortScannerState())


@pytest.mark.asyncio
async def test_textual_network_tab_updates(monkeypatch):
    _patch_network(monkeypatch)
    app = VareduraTextualApp()

    async with app.run_test(size=(120, 45)) as pilot:
        await pilot.pause()
        app.query_one("#main-tabs", TabbedContent).active = "network"
        await pilot.pause()

        # Widgets exist
        assert app.query_one("#gateway-digits", Digits)
        assert app.query_one("#external-spark", Sparkline)

        # Tab activation auto-starts monitoring; ensure a tick rendered.
        await wait_until(
            lambda: app.query_one("#gateway-digits", Digits).value == "12",
            pilot,
        )
        assert app.query_one("#network-procs-table", DataTable).row_count >= 1

        app.query_one("#network-stop").disabled is False
        await pilot.click("#network-stop")
        await wait_until(lambda: not app.network_running, pilot)


@pytest.mark.asyncio
async def test_textual_network_health_card_updates(monkeypatch):
    _patch_network(monkeypatch)
    app = VareduraTextualApp()
    async with app.run_test(size=(140, 50)) as pilot:
        await pilot.pause()
        app.query_one("#main-tabs", TabbedContent).active = "network"
        await pilot.pause()
        await wait_until(
            lambda: app.query_one("#health-digits", Digits).value not in ("", "--"),
            pilot,
        )
        assert (
            int(app.query_one("#health-digits", Digits).value) >= 80
        )  # 12ms ping -> top tier


@pytest.mark.asyncio
async def test_textual_docker_reward_and_achievement(monkeypatch):
    class FakeCleaner:
        def __init__(self, console=None):
            self.console = console
            self.daily_log_writer = None
            self.total_space_saved = 6.0

        def docker_cleanup(self, prune_only=None, steps=None):
            return True

        def stop_docker_wsl(self):
            return True

        def configure_wsl_sparse(self):
            return True

        def compact_vhdx_files(self):
            return True

        def cleanup_temp_files(self):
            return True

        def cleanup_recycle_bin(self):
            return True

    import docker_cleaner.core as core

    monkeypatch.setattr(core, "WSLDockerCleaner", FakeCleaner)
    app = VareduraTextualApp()
    async with app.run_test(size=(100, 60)) as pilot:
        await pilot.pause()
        app.query_one("#main-tabs", TabbedContent).active = "docker"
        await pilot.pause()
        app.query_one("#run-cleanup").scroll_visible(animate=False)
        await pilot.pause()
        await pilot.click("#run-cleanup")
        await wait_until(lambda: not app.cleanup_running, pilot)

        assert app.query_one("#cleanup-freed", Digits).value == "6.0"


@pytest.mark.asyncio
async def test_textual_network_option_activates_tab_without_modal(monkeypatch):
    _patch_network(monkeypatch)
    app = VareduraTextualApp()

    async with app.run_test(size=(120, 45)) as pilot:
        await pilot.pause()
        # First option in the tool menu is "network".
        app.query_one("#tool-menu").focus()
        await pilot.press("enter")
        await pilot.pause()

        assert app.query_one("#main-tabs", TabbedContent).active == "network"
        assert len(app.screen_stack) == 1  # no modal pushed


@pytest.mark.asyncio
async def test_first_run_requires_selection_before_external_monitoring(monkeypatch):
    from cli.network_ui import TargetPickerScreen
    from textual.widgets import Select, SelectionList

    ui_shared.PREFS_FILE.unlink(missing_ok=True)
    import monitor.netinfo as netinfo

    monkeypatch.setattr(netinfo, "detect_default_gateway", lambda: None)
    app = VareduraTextualApp()
    async with app.run_test(size=(120, 50)) as pilot:
        await wait_until(lambda: isinstance(app.screen, TargetPickerScreen), pilot)
        assert not app.network_running
        assert app._ping_scheduler is None

        picker = app.screen
        picker.query_one("#target-list", SelectionList).select("cloudflare_ipv4")
        await pilot.pause()
        picker.query_one("#target-primary", Select).value = "cloudflare_ipv4"
        await pilot.click("#target-save")
        await wait_until(lambda: len(app.screen_stack) == 1, pilot)

        config = ui_shared.load_network_config()
        assert config["target_onboarding_completed"] is True
        assert config["selected_target_ids"] == ["cloudflare_ipv4"]
        # Saving on the dashboard does not itself start background pings.
        assert not app.network_running


@pytest.mark.asyncio
async def test_hidden_tabs_are_composed_only_when_opened():
    app = VareduraTextualApp()
    async with app.run_test(size=(120, 50)) as pilot:
        await pilot.pause()
        assert not list(app.query("#network-pane"))
        assert not list(app.query("#cleanup-config"))

        app.query_one("#main-tabs", TabbedContent).active = "network"
        await wait_until(lambda: bool(list(app.query("#network-pane"))), pilot)
        assert not list(app.query("#cleanup-config"))


@pytest.mark.asyncio
async def test_network_monitor_does_not_auto_start_bandwidth_test(monkeypatch):
    _patch_network(monkeypatch)
    import monitor.speed_tester as speed_module

    monkeypatch.setattr(speed_module, "speed_tester", None)
    app = VareduraTextualApp()
    async with app.run_test(size=(120, 50)) as pilot:
        await pilot.pause()
        app.query_one("#main-tabs", TabbedContent).active = "network"
        await wait_until(lambda: app.network_running, pilot)
        await pilot.pause()
        assert speed_module.speed_tester is None


def test_speed_worker_is_prepared_before_schedule_and_can_cancel_immediately(
    monkeypatch,
):
    import monitor.speed_tester as speed_module
    from monitor.speed_tester import ContinuousSpeedTester, SpeedTestConfig

    tester = ContinuousSpeedTester(SpeedTestConfig())
    events = []
    original_prepare = tester.prepare_single_test

    def prepare():
        events.append("prepare")
        return original_prepare()

    monkeypatch.setattr(tester, "prepare_single_test", prepare)
    monkeypatch.setattr(speed_module, "get_speed_tester", lambda: tester)

    class Widget:
        disabled = False

    class FakeApp:
        _speed_test_active = False
        start_button = Widget()
        cancel_button = Widget()

        def query_one(self, selector, *_args):
            return (
                self.start_button
                if selector == "#network-speed-start"
                else self.cancel_button
            )

        def _network_log(self, _message):
            pass

        def _run_speed_test_once(self, *, prepared=False):
            events.append(("worker", prepared))

    app = FakeApp()
    VareduraTextualApp._start_speed_test(app)
    assert events == ["prepare", ("worker", True)]

    VareduraTextualApp._cancel_speed_test(app)
    assert tester.run_once(prepared=True) is None
    assert tester.get_stats_snapshot()["last_error"] == "Teste cancelado"


def test_additional_targets_do_not_update_primary_health_sparkline():
    app = VareduraTextualApp()
    health = {"score": 90, "monitor_s": 1.0}

    app._render_ping_update(health, {}, record=False)
    assert list(app._score_hist) == []
    app._render_ping_update(health, {}, record=True)
    assert list(app._score_hist) == [90.0]


def test_target_card_statistics_include_jitter_and_trend():
    assert VareduraTextualApp._target_jitter([10.0, 20.0, 15.0]) == 7.5
    assert VareduraTextualApp._target_trend([10.0, 10.0, 20.0, 20.0]) == "↑"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("size", "card_columns", "control_columns"),
    [((55, 18), 1, 2), ((90, 26), 2, 3), ((145, 42), 3, 4)],
)
async def test_network_cards_reflow_for_any_terminal_size(
    size, card_columns, control_columns
):
    ui_shared.save_network_config(
        {
            "network_schema_version": 3,
            "target_onboarding_completed": True,
            "selected_target_ids": [
                "cloudflare_ipv4",
                "google_ipv4",
                "quad9_ipv4",
            ],
            "primary_target_id": "cloudflare_ipv4",
            "custom_targets": [],
        }
    )
    app = VareduraTextualApp()
    app._after_first_refresh = lambda: None
    app._start_network = lambda: None

    async with app.run_test(size=size) as pilot:
        await pilot.pause()
        app.query_one("#main-tabs", TabbedContent).active = "network"
        await wait_until(lambda: "network" in app._hydrated_tabs, pilot)
        await pilot.pause()

        pane = app.query_one("#network-pane", VerticalScroll)
        cards = app.query_one("#network-cards")
        controls = app.query_one("#network-controls")
        visible_targets = [card for card in app.query(TargetPingCard) if card.display]

        assert len(app.query("#network-targets-table")) == 0
        assert [card.target_id for card in visible_targets] == [
            "google_ipv4",
            "quad9_ipv4",
        ]
        assert cards.has_class(f"cols-{card_columns}") == (card_columns > 1)
        assert controls.has_class(f"cols-{control_columns}") == (control_columns > 1)
        if size[1] == 18:
            assert pane.max_scroll_y > 0


@pytest.mark.asyncio
async def test_diagnosis_renders_repair_actions_inside_responsive_grid(monkeypatch):
    import monitor.network_repairs as repairs

    monkeypatch.setattr(repairs, "list_repair_actions", lambda report, **kwargs: ())
    monkeypatch.setattr(repairs, "list_repair_guidance", lambda report: ())
    app = VareduraTextualApp()
    app._after_first_refresh = lambda: None
    app._start_network = lambda: None

    async with app.run_test(size=(90, 26)) as pilot:
        await pilot.pause()
        app.query_one("#main-tabs", TabbedContent).active = "network"
        await wait_until(lambda: "network" in app._hydrated_tabs, pilot)
        await pilot.pause()

        await app._show_repair_actions(object())

        assert isinstance(app.query_one("#repair-actions"), Grid)


def test_callback_from_previous_network_run_is_discarded():
    app = VareduraTextualApp()
    app.network_running = True
    app._network_run_generation = 2
    app._accept_ping_result(object(), run_generation=1)
    assert app._target_latest == {}


@pytest.mark.asyncio
async def test_textual_dashboard_poller_populates_system_stats(monkeypatch):
    """The always-on lightweight poller fills system stats without the heavy
    network monitor running."""
    import monitor.port_scanner as scanner
    import monitor.stalker as stalker

    monkeypatch.setattr(stalker, "run_ping", lambda host: 12.0)
    monkeypatch.setattr(
        scanner,
        "get_system_network_stats",
        lambda: {
            "memoria_percent": 55.0,
            "memoria_usada_gb": 8.0,
            "memoria_total_gb": 16.0,
            "bytes_enviados_mb": 100.0,
            "bytes_recebidos_mb": 200.0,
        },
    )

    app = VareduraTextualApp()
    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()
        await wait_until(
            lambda: app._dash_stats.get("memoria_percent") == 55.0,
            pilot,
        )


@pytest.mark.asyncio
async def test_textual_cleanup_summary_is_reactive(monkeypatch):
    """Toggling a cleanup checkbox refreshes the summary immediately."""
    import cli.textual_app as ta

    calls = []
    original = ta.build_cleanup_status_panel
    monkeypatch.setattr(
        ta,
        "build_cleanup_status_panel",
        lambda steps=None: calls.append(steps) or original(steps),
    )

    app = VareduraTextualApp()
    async with app.run_test(size=(100, 60)) as pilot:
        await pilot.pause()
        app.query_one("#main-tabs", TabbedContent).active = "docker"
        await pilot.pause()
        calls.clear()
        checkbox = app.query_one("#cleanup-containers")
        checkbox.value = not checkbox.value
        await pilot.pause()
        assert calls, "toggling a checkbox should rebuild the cleanup summary"


@pytest.mark.asyncio
async def test_textual_settings_status_is_reactive(monkeypatch):
    """Flipping the git autoupdate switch updates the settings status live (pre-save)."""
    import cli.textual_app as ta

    calls = []
    original = ta.build_settings_status_table
    monkeypatch.setattr(
        ta,
        "build_settings_status_table",
        lambda lang, git_autoupdate=None: calls.append((lang, git_autoupdate))
        or original(lang, git_autoupdate=git_autoupdate),
    )

    app = VareduraTextualApp()
    async with app.run_test(size=(100, 60)) as pilot:
        await pilot.pause()
        app.query_one("#main-tabs", TabbedContent).active = "settings"
        await pilot.pause()
        calls.clear()
        switch = app.query_one("#git-autoupdate-switch")
        switch.value = not switch.value
        await pilot.pause()
        assert calls, "toggling the git autoupdate switch should refresh the status panel"


@pytest.mark.asyncio
async def test_textual_cleanup_worker_uses_fake_cleaner(monkeypatch):
    calls = []

    class FakeCleaner:
        def __init__(self, console=None):
            self.console = console
            self.daily_log_writer = None

        def docker_cleanup(self, prune_only=None, steps=None):
            calls.append(("docker_cleanup", prune_only, steps))
            self.console.print(f"cleanup {prune_only}")
            return True

        def stop_docker_wsl(self):
            calls.append(("stop_docker_wsl", None, None))
            return True

        def configure_wsl_sparse(self):
            calls.append(("configure_wsl_sparse", None, None))
            return True

        def compact_vhdx_files(self):
            calls.append(("compact_vhdx_files", None, None))
            return True

        def cleanup_temp_files(self):
            calls.append(("cleanup_temp_files", None, None))
            return True

        def cleanup_recycle_bin(self):
            calls.append(("cleanup_recycle_bin", None, None))
            return True

    import docker_cleaner.core as core

    monkeypatch.setattr(core, "WSLDockerCleaner", FakeCleaner)
    app = VareduraTextualApp()

    async with app.run_test(size=(100, 60)) as pilot:
        await pilot.pause()
        app.query_one("#main-tabs", TabbedContent).active = "docker"
        await pilot.pause()
        app.query_one("#run-cleanup").scroll_visible(animate=False)
        await pilot.pause()
        await pilot.click("#run-cleanup")

        await wait_until(
            lambda: not app.cleanup_running and bool(calls),
            pilot,
        )

        progress = app.query_one("#cleanup-progress", ProgressBar)
        assert progress.progress == progress.total
        assert [call[1] for call in calls[:5]] == [
            "containers",
            "images",
            "volumes",
            "networks",
            "builder",
        ]


def test_shutdown_stop_monitors_sets_events():
    app = VareduraTextualApp()
    app._sd_stop_monitors()
    assert app._network_stop.is_set()
    assert app._dash_stop.is_set()


def test_shutdown_close_resources_terminates_players():
    app = VareduraTextualApp()

    class FakeProc:
        def __init__(self):
            self.terminated = False

        def poll(self):
            return None  # ainda vivo

        def terminate(self):
            self.terminated = True

    proc = FakeProc()
    app._players = [proc]
    app._sd_close_resources()
    assert proc.terminated


@pytest.mark.asyncio
async def test_quit_exits_immediately_when_idle():
    app = VareduraTextualApp()
    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()
        # Nada pesado rodando -> sai na hora, sem tela de encerramento.
        app.action_quit()
        assert app._shutting_down is False
        assert not any(isinstance(s, ShutdownScreen) for s in app.screen_stack)


@pytest.mark.asyncio
async def test_quit_shows_shutdown_screen_when_busy(monkeypatch):
    _patch_network(monkeypatch)
    # Não deixa o worker fechar o app; só queremos verificar a tela.
    monkeypatch.setattr(VareduraTextualApp, "_run_shutdown", lambda self: None)
    app = VareduraTextualApp()
    async with app.run_test(size=(120, 45)) as pilot:
        await pilot.pause()
        app.query_one("#main-tabs", TabbedContent).active = "network"
        await wait_until(lambda: app.network_running, pilot)
        app.action_quit()
        await pilot.pause()
        assert app._shutting_down is True
        assert any(isinstance(s, ShutdownScreen) for s in app.screen_stack)


@pytest.mark.asyncio
async def test_capture_screenshot_saves_svg_and_txt(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    app = VareduraTextualApp()
    app._after_first_refresh = lambda: None

    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()
        svg_path = app.action_capture_screenshot()
        assert svg_path is not None
        assert svg_path.exists()
        assert svg_path.suffix == ".svg"
        assert "<svg" in svg_path.read_text(encoding="utf-8")
        txt_path = svg_path.with_suffix(".txt")
        assert txt_path.exists()
        txt_body = txt_path.read_text(encoding="utf-8")
        assert "active_tab: dashboard" in txt_body
        assert app._last_screenshot_path == svg_path


@pytest.mark.asyncio
async def test_network_export_without_pdf_and_share_button(monkeypatch, tmp_path):
    _patch_network(monkeypatch)
    csv_path = tmp_path / "ping_targets.csv"
    csv_path.write_text("timestamp_utc,target_id\n", encoding="utf-8")
    shared: list[str] = []
    monkeypatch.setattr(
        "varedura.termux_env.open_file_or_url",
        lambda target: shared.append(target) or True,
    )

    app = VareduraTextualApp()
    async with app.run_test(size=(120, 45)) as pilot:
        await pilot.pause()
        app.query_one("#main-tabs", TabbedContent).active = "network"
        await wait_until(lambda: "network" in app._hydrated_tabs, pilot)
        await pilot.pause()

        app._finish_network_export((csv_path, None), None)
        assert app._last_export_path == csv_path

        await pilot.click("#network-share")
        await wait_until(lambda: shared == [str(csv_path)], pilot)


@pytest.mark.asyncio
async def test_settings_creates_mobile_plan_and_shows_quota(monkeypatch):
    from monitor.plan_profiles import ActiveNetwork, NetworkKind, profiles_from_prefs
    from textual.widgets import Input, Label, Select

    app = VareduraTextualApp()
    async with app.run_test(size=(100, 60)) as pilot:
        await pilot.pause()
        app.query_one("#main-tabs", TabbedContent).active = "settings"
        await wait_until(lambda: "settings" in app._hydrated_tabs, pilot)
        await pilot.pause()

        app.query_one("#plan-name", Input).value = "Chip pré"
        app.query_one("#plan-kind", Select).value = "mobile"
        app.query_one("#plan-quota", Input).value = "10"
        app.query_one("#plan-cycle-days", Input).value = "15"
        await pilot.pause()
        assert app._save_network_settings() is True
        await pilot.pause()

        (profile,) = profiles_from_prefs(
            ui_shared.load_network_config()["plan_profiles"]
        )
        assert (profile.name, profile.quota_gb, profile.cycle_days) == ("Chip pré", 10, 15)
        assert profile.match_kind == "mobile" and profile.cycle_start

        # Em Wi-Fi o plano móvel não é aplicado; em dados móveis, sim.
        app._on_active_network(ActiveNetwork(NetworkKind.WIFI, "Casa", "192.168.0.1"))
        assert app._active_profile is None
        app._on_active_network(ActiveNetwork(NetworkKind.MOBILE, interface="rmnet0"))
        assert app._active_profile == profile
        assert "10 GB" in app._plan_status_text()

        app.query_one("#plan-cycle-days", Input).value = "0"
        assert app._save_network_settings() is False
        assert isinstance(app.query_one("#plan-binding", Label), Label)


@pytest.mark.asyncio
async def test_contract_form_and_panel_follow_the_active_plan(monkeypatch):
    import datetime

    from monitor import data_usage, outage_log, tickets
    from monitor.plan_profiles import (
        ActiveNetwork,
        NetworkKind,
        SpeedSample,
        profiles_from_prefs,
    )
    from textual.widgets import Button, Input, Label, Static, Switch

    opened: list[str] = []
    from varedura import termux_env

    monkeypatch.setattr(
        termux_env, "open_file_or_url", lambda target: opened.append(target) or True
    )

    app = VareduraTextualApp()
    app._start_network = lambda: None
    async with app.run_test(size=(100, 60)) as pilot:
        await pilot.pause()
        app.query_one("#main-tabs", TabbedContent).active = "settings"
        await wait_until(lambda: "settings" in app._hydrated_tabs, pilot)
        await pilot.pause()

        for selector, value in {
            "#plan-name": "Fibra 500",
            "#net-down": "500",
            "#net-up": "250",
            "#plan-whatsapp": "+55 11 99999-0000",
            "#plan-contract-date": "2026-06-05",
            "#plan-fidelity-months": "12",
            "#plan-fidelity-benefit": "1199.18",
            "#plan-promo-price": "99.90",
        }.items():
            app.query_one(selector, Input).value = value
        assert app.query_one("#plan-wired-only", Switch).value is True
        assert app._save_network_settings() is True
        await pilot.pause()

        (profile,) = profiles_from_prefs(ui_shared.load_network_config()["plan_profiles"])
        assert profile.whatsapp == "5511999990000" and profile.wired_only
        assert (profile.fidelity_months, profile.fidelity_benefit) == (12, 1199.18)

        app.query_one("#plan-contract-date", Input).value = "05/06/2026"
        assert app._save_network_settings() is False  # data inválida não é gravada
        app.query_one("#plan-contract-date", Input).value = "2026-06-05"

        now = datetime.datetime.now()
        for hours, down, net in ((2, 120.0, "ethernet"), (1, 480.0, "wifi")):
            data_usage.record_speed_sample(
                SpeedSample(
                    now - datetime.timedelta(hours=hours), down, 240.0, 12,
                    "Speedtest.net", "srv", profile.id, net,
                )
            )
        app._on_active_network(ActiveNetwork(NetworkKind.ETHERNET, "", "192.168.0.1"))
        assert app._active_profile == profile

        app.query_one("#main-tabs", TabbedContent).active = "network"
        await wait_until(lambda: "network" in app._hydrated_tabs, pilot)
        await wait_until(lambda: app._contract_evidence is not None, pilot)
        await pilot.pause()

        overall = app.query_one("#contract-overall", Label)
        assert overall.has_class("st-below")  # 120 de 500 Mbps por cabo
        rows = str(app.query_one("#contract-rows", Static).render())
        assert "Download" in rows and "Lock-in" in rows
        report = app._contract_evidence.report
        assert report.check("download").values["samples"] == 1  # o Wi-Fi não conta
        assert report.check("other_media").values["samples"] == 1
        # A tabela de velocidade mostra o meio de cada medição.
        speed_table = app.query_one("#network-speed-table", DataTable)
        app._render_speed_table({})
        assert len(speed_table.columns) == 6

        # Fora do ar: cinco falhas abrem a queda; a resposta seguinte fecha.
        for _ in range(5):
            app._contract_observe_ping(None, True, "Cloudflare")
        assert outage_log.load_outages()[0].end is None
        app._contract_observe_ping(20.0, True, "Cloudflare")
        assert outage_log.load_outages()[0].end is not None

        # WhatsApp: abre a conversa com o resumo e oferece registrar o chamado.
        assert not app.query_one("#contract-whatsapp", Button).disabled
        app._contract_open_whatsapp()
        await wait_until(lambda: bool(opened), pilot)
        assert opened and opened[0].startswith("https://wa.me/5511999990000?text=")
        await wait_until(lambda: app.screen.__class__.__name__ == "TicketScreen", pilot)
        app.screen.query_one("#ticket-protocol", Input).value = "2026-0001"
        app.screen.query_one("#ticket-save", Button).press()
        await wait_until(lambda: len(tickets.load_tickets()) == 1, pilot)
        (ticket,) = tickets.load_tickets(profile_id=profile.id)
        assert (ticket.channel, ticket.protocol) == ("whatsapp", "2026-0001")
        await wait_until(lambda: app._contract_ticket_ids == [ticket.id], pilot)

        app._contract_ticket_action("resolve")
        assert tickets.load_tickets()[0].status == tickets.STATUS_RESOLVED


def test_ui_shared_atomic_prefs_corrupt_guard_and_anatel_zero(monkeypatch, tmp_path):
    import json
    from monitor.speed_tester import speed_config

    prefs = ui_shared.PREFS_FILE
    prefs.write_text("{broken json", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        ui_shared.update_prefs(lambda d: d.__setitem__("x", 1))
    assert prefs.read_text(encoding="utf-8") == "{broken json"

    prefs.unlink()
    ui_shared.save_consumer_info("Maria Silva", "123.456.789-00")
    assert ui_shared.load_consumer_info() == {
        "name": "Maria Silva",
        "document": "123.456.789-00",
    }
    ui_shared.save_export_dir_pref(str(tmp_path / "custom_out"))
    assert ui_shared.load_export_dir_pref() == str(tmp_path / "custom_out")

    old_pct = speed_config.percentual_minimo
    try:
        speed_config.percentual_minimo = 0.0
        assert ui_shared.anatel_minimums() == (0.0, 0.0)
        assert VareduraTextualApp._speed_compliance(
            {
                "results_by_provider": {
                    "cf": type("R", (), {"download_mbps": 120.0, "upload_mbps": 0.0})()
                }
            }
        ) == (None, 120.0)
        speed_config.percentual_minimo = 80.0
        old_down, old_up = (
            speed_config.velocidade_contratada_down,
            speed_config.velocidade_contratada_up,
        )
        speed_config.velocidade_contratada_down = 100.0
        speed_config.velocidade_contratada_up = 50.0
        try:
            # up == 0 must be ignored rather than failing upload compliance
            assert VareduraTextualApp._speed_compliance(
                {
                    "results_by_provider": {
                        "cf": type("R", (), {"download_mbps": 90.0, "upload_mbps": 0.0})()
                    }
                }
            ) == (True, 90.0)
        finally:
            speed_config.velocidade_contratada_down = old_down
            speed_config.velocidade_contratada_up = old_up
    finally:
        speed_config.percentual_minimo = old_pct


@pytest.mark.asyncio
async def test_settings_consumer_fields_range_validation_and_language_guard(monkeypatch):
    from monitor.plan_profiles import profiles_from_prefs
    from textual.widgets import Input, Select

    app = VareduraTextualApp()
    async with app.run_test(size=(100, 60)) as pilot:
        await pilot.pause()
        app.query_one("#main-tabs", TabbedContent).active = "settings"
        await wait_until(lambda: "settings" in app._hydrated_tabs, pilot)
        await pilot.pause()

        app.query_one("#consumer-name", Input).value = "João Souza"
        app.query_one("#consumer-document", Input).value = "111.222.333-44"
        app.query_one("#plan-name", Input).value = "Fibra Casa"
        app.query_one("#plan-contract-number", Input).value = "CTR-9988"
        app.query_one("#plan-installation-address", Input).value = "Rua A, 100"
        app.query_one("#plan-due-day", Input).value = "35"
        app.query_one("#language-select", Select).value = "pt"

        # Invalid plan field must abort _save_settings BEFORE changing language
        app._save_settings()
        assert get_language() == "en"

        # Invalid fidelity_months and ref percentage also fail validation
        app.query_one("#plan-due-day", Input).value = "10"
        app.query_one("#plan-fidelity-months", Input).value = "150"
        assert app._save_network_settings() is False
        app.query_one("#plan-fidelity-months", Input).value = "12"
        app.query_one("#plan-ref-avg", Input).value = "120"
        assert app._save_network_settings() is False
        app.query_one("#plan-ref-avg", Input).value = "80"

        app._save_settings()
        assert get_language() == "pt"
        assert ui_shared.load_consumer_info() == {
            "name": "João Souza",
            "document": "111.222.333-44",
        }
        (profile,) = profiles_from_prefs(
            ui_shared.load_network_config()["plan_profiles"]
        )
        assert profile.contract_number == "CTR-9988"
        assert profile.installation_address == "Rua A, 100"


@pytest.mark.asyncio
async def test_rescan_shortcut_before_hydration_and_repair_actions_no_dup(monkeypatch):
    import types

    import monitor.network_repairs as repairs

    _patch_network(monkeypatch)
    fake_action = types.SimpleNamespace(
        title="Flush DNS", eligible=True, blocked_reason=""
    )
    monkeypatch.setattr(repairs, "list_repair_actions", lambda report, **kw: (fake_action,))
    monkeypatch.setattr(repairs, "list_repair_guidance", lambda report: ())

    app = VareduraTextualApp()
    async with app.run_test(size=(120, 45)) as pilot:
        await pilot.pause()
        # Trigger 'r' while still on dashboard before network tab hydration
        await pilot.press("r")
        await wait_until(lambda: "network" in app._hydrated_tabs, pilot)
        await wait_until(lambda: app.network_running, pilot)

        # Calling _show_repair_actions twice must not raise DuplicateIds
        await app._show_repair_actions(object())
        await app._show_repair_actions(object())
        assert len(app.query("#repair-action-0")) == 1


@pytest.mark.asyncio
async def test_desktop_export_dialog_persisted_evidence_and_auto_open(monkeypatch, tmp_path):
    import datetime
    from pathlib import Path
    import monitor.stalker as stalker_mod
    from monitor import data_usage
    from monitor.plan_profiles import SpeedSample
    from textual.widgets import Input

    _patch_network(monkeypatch)
    out_dir = tmp_path / "laudos"
    pdf_file = out_dir / "relatorio_formal_test.pdf"

    data_usage.record_speed_sample(
        SpeedSample(datetime.datetime.now(), 200.0, 100.0, 10.0, "cf", "srv", "", "ethernet")
    )

    captured: dict = {}
    opened: list[str] = []

    def fake_set_ctx(**kwargs):
        captured["ctx"] = kwargs

    def fake_export(full_history=False, output_dir=None):
        captured["output_dir"] = output_dir
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        pdf_file.write_bytes(b"%PDF-1.4\n")
        return "ok"

    monkeypatch.setattr(stalker_mod, "set_report_context", fake_set_ctx)
    monkeypatch.setattr(stalker_mod, "export_combined_report", fake_export)
    monkeypatch.setattr(stalker_mod, "is_export_running", lambda: True)
    monkeypatch.setattr(stalker_mod, "get_export_status", lambda: "PDF ok")
    monkeypatch.setattr(stalker_mod, "get_last_export_path", lambda: str(pdf_file))
    monkeypatch.setattr(
        "varedura.termux_env.open_file_or_url",
        lambda path: opened.append(path) or True,
    )

    ui_shared.save_consumer_info("Ana Lima", "999.888.777-66")

    app = VareduraTextualApp()
    app._start_network = lambda: None
    async with app.run_test(size=(120, 45)) as pilot:
        await pilot.pause()
        app.query_one("#main-tabs", TabbedContent).active = "network"
        await wait_until(lambda: "network" in app._hydrated_tabs, pilot)

        app._export_network_report()
        await wait_until(
            lambda: app.screen.__class__.__name__ == "ExportDestinationScreen", pilot
        )
        app.screen.query_one("#export-dir-input", Input).value = str(out_dir)
        await pilot.click("#export-confirm")
        await wait_until(lambda: "output_dir" in captured, pilot)

        assert captured["output_dir"] == out_dir
        assert captured["ctx"]["has_data"] is True
        assert captured["ctx"]["consumer_name"] == "Ana Lima"
        assert captured["ctx"]["consumer_document"] == "999.888.777-66"
        assert ui_shared.load_export_dir_pref() == str(out_dir)
        await wait_until(lambda: opened == [str(pdf_file)], pilot)


def test_startup_merge_and_pause_resume_generation_guard():
    app = VareduraTextualApp()
    app._network_config["gateway_ip"] = "10.0.0.1"
    app._finish_network_initialization("192.168.1.1", None)
    assert app._network_config["gateway_ip"] == "10.0.0.1"

    app.network_running = True
    app._network_run_generation = 2
    app._on_network_worker_exit(1)
    assert app.network_running is True
    app._on_network_worker_exit(2)
    assert app.network_running is False


def test_new_plan_defaults_follow_the_app_language():
    from cli.textual_plans import _default_preset
    from i18n import t

    i18n_init("pt")
    assert (_default_preset(), t("plans.currency_default")) == ("br_anatel", "R$")
    i18n_init("en")
    assert (_default_preset(), t("plans.currency_default")) == ("custom", "$")


@pytest.mark.asyncio
@pytest.mark.parametrize("size", [(80, 24), (60, 30), (120, 45)])
async def test_target_picker_keeps_list_and_buttons_visible(size):
    app = VareduraTextualApp()
    app._start_network = lambda: None
    async with app.run_test(size=size) as pilot:
        await pilot.pause()
        app._open_target_picker(onboarding=False)
        await wait_until(lambda: app.screen.__class__.__name__ == "TargetPickerScreen", pilot)
        await pilot.pause()
        options = app.screen.query_one("#target-list")
        # Em janela baixa a lista ficava sem altura nenhuma.
        assert options.size.height >= 5 and options.option_count > 5
        height = size[1]
        for button_id in ("#target-save", "#target-cancel"):
            region = app.screen.query_one(button_id).region
            assert region.height > 0 and 0 <= region.y and region.bottom <= height


@pytest.mark.asyncio
async def test_ping_results_do_not_rebuild_unchanged_widgets(monkeypatch):
    from monitor.ping_targets import PingProbeResult, PingStatus

    app = VareduraTextualApp()
    app._start_network = lambda: None
    async with app.run_test(size=(120, 45)) as pilot:
        await pilot.pause()
        app.query_one("#main-tabs", TabbedContent).active = "network"
        await wait_until(lambda: "network" in app._hydrated_tabs, pilot)
        monkeypatch.setattr(app, "_run_network_worker", lambda *a, **k: None)
        monkeypatch.setattr(app, "_contract_observe_ping", lambda *a, **k: None)
        VareduraTextualApp._start_network(app)
        await pilot.pause()

        table = app.query_one("#network-speed-table", DataTable)
        clears = {"speed": 0, "flush": 0}
        original_clear = table.clear
        monkeypatch.setattr(
            table,
            "clear",
            lambda *a, **k: clears.__setitem__("speed", clears["speed"] + 1)
            or original_clear(*a, **k),
        )
        original_flush = app._flush_ping_render
        monkeypatch.setattr(
            app,
            "_flush_ping_render",
            lambda: clears.__setitem__("flush", clears["flush"] + 1) or original_flush(),
        )

        primary = app._primary_target_id

        async def burst() -> None:
            for index in range(30):
                app._accept_ping_result(
                    PingProbeResult(
                        primary, 0, "1.1.1.1", PingStatus.SUCCESS, 0.0, 0.0,
                        latency_ms=20.0 + index % 3,
                    )
                )
            await pilot.pause()
            await pilot.pause()

        await burst()  # primeira rajada: pode desenhar a tabela uma vez
        first = dict(clears)
        assert 1 <= first["flush"] <= 3 and first["speed"] <= 1
        await burst()
        # 30 resultados no mesmo quadro viram poucos redesenhos, e a tabela de
        # velocidade (sem dado novo) não é refeita.
        assert clears["flush"] - first["flush"] <= 3
        assert clears["speed"] == first["speed"]
        assert app.query_one("#external-value").render() is not None
        assert "2" in str(app.query_one("#external-value").render())
