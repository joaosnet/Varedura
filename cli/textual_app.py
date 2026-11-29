"""Textual application shell for Varedura."""

from __future__ import annotations

import datetime
from pathlib import Path
import sys
import threading
from collections import deque
from concurrent.futures import ThreadPoolExecutor

from rich.console import Console
from rich.text import Text
from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, Grid, Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import (
    Button,
    Checkbox,
    DataTable,
    Digits,
    Footer,
    Header,
    Input,
    Label,
    OptionList,
    ProgressBar,
    RichLog,
    Select,
    Sparkline,
    Static,
    Switch,
    TabbedContent,
    TabPane,
)
from textual.widgets.option_list import Option

from cli.richlog import DailyLogWriter
from cli.textual_cameras import CAMERAS_CSS, CamerasMixin
from cli.layout import NARROW, columns_for, layout_tier
from cli.textual_contract import CONTRACT_CSS, ContractMixin
from cli.textual_plans import PLANS_CSS, PlansMixin
from cli.theme import THEMES, theme_name
from cli.textual_termux import TERMUX_CSS, TermuxMixin
from cli.textual_termux_keys import TermuxKeysMixin
from cli.ui_shared import (
    CLEANUP_GROUPS,
    CLEANUP_STEPS,
    QUICK_CLEANUP_KEYS,
    anatel_minimums,
    build_cleanup_status_panel,
    build_dashboard_status,
    build_ports_summary,
    build_settings_status_table,
    build_tool_option,
    cleanup_label_key,
    format_duration,
    get_cleanup_steps,
    is_mcp_configured,
    load_consumer_info,
    load_git_autoupdate_pref,
    load_network_config,
    run_cleanup_steps,
    save_cleanup_steps,
    load_dark_theme_pref,
    save_dark_theme_pref,
    save_export_dir_pref,
    save_git_autoupdate_pref,
    save_network_config,
    selected_cleanup_keys,
    toggle_mcp_config,
)
from i18n import (
    get_language,
    get_supported_languages,
    set_language,
    t,
)
from monitor.network_health import compute_health_score
from varedura import termux_env, updater


def _cleanup_checkbox_id(step_key: str) -> str:
    return f"cleanup-{step_key.replace('_', '-')}"


class RichRenderable(Static):
    """Static widget that displays Rich renderables."""


class TargetPingCard(Vertical):
    """Reusable graph card for a secondary or temporary ping target."""

    def __init__(self, slot: int) -> None:
        super().__init__(id=f"target-ping-card-{slot}", classes="ping-card target-card")
        self.target_id: str | None = None
        self.display = False

    def compose(self) -> ComposeResult:
        yield Label("", classes="card-title target-card-title")
        yield Label("--", classes="card-value target-card-value")
        yield Digits("--", classes="ping-digits target-card-digits")
        yield Label("", classes="card-unit target-card-unit")
        yield Sparkline([], classes="target-card-spark", summary_function=max)
        yield Label("", classes="card-stats target-card-stats")

    def update_view(
        self,
        *,
        target_id: str,
        title: str,
        latency: float | None,
        method_status: str,
        history: list[float],
        statistics: str,
        color_class: str,
    ) -> None:
        self.target_id = target_id
        self.display = True
        try:
            title_widget = self.query_one(".target-card-title", Label)
            digits = self.query_one(".target-card-digits", Digits)
            unit = self.query_one(".target-card-unit", Label)
            spark = self.query_one(".target-card-spark", Sparkline)
            stats = self.query_one(".target-card-stats", Label)
            value = self.query_one(".target-card-value", Label)
            title_widget.update(title)
            digits.update("--" if latency is None else f"{latency:.0f}")
            value.update("--" if latency is None else f"{latency:.0f} ms")
            unit.update(method_status)
            spark.data = history or [0.0]
            stats.update(statistics)
            for widget in (digits, spark, value):
                widget.remove_class("ping-ok", "ping-warn", "ping-bad", "ping-timeout")
                widget.add_class(color_class)
        except Exception:
            # A slot may receive data in the same refresh in which it mounts;
            # the next monitor tick will paint it normally.
            pass

    def clear_target(self) -> None:
        self.target_id = None
        self.display = False


class ShutdownScreen(ModalScreen):
    """Overlay de encerramento: mostra o que está sendo finalizado + barra.

    Ao montar, dispara o worker de encerramento do app (para evitar tocar nos
    widgets antes de existirem). O app fecha quando o worker termina.
    """

    def compose(self) -> ComposeResult:
        with Vertical(id="shutdown-box"):
            yield Label(t("shutdown.title"), id="shutdown-title")
            yield Label(t("shutdown.step_network"), id="shutdown-step")
            yield ProgressBar(total=100, show_eta=False, id="shutdown-bar")

    def on_mount(self) -> None:
        self.app._run_shutdown()

    def set_step(self, label: str) -> None:
        try:
            self.query_one("#shutdown-step", Label).update(label)
        except Exception:
            pass

    def set_progress(self, pct: int) -> None:
        try:
            self.query_one("#shutdown-bar", ProgressBar).update(progress=pct)
        except Exception:
            pass


class VareduraTextualApp(
    ContractMixin,
    PlansMixin,
    TermuxKeysMixin,
    TermuxMixin,
    CamerasMixin,
    App[str | None],
):
    """Main Textual TUI for Varedura."""

    CSS = (
        """
    Screen {
        layout: vertical;
    }

    Header {
        dock: top;
    }

    Footer {
        dock: bottom;
    }

    TabbedContent {
        height: 1fr;
    }

    .pane {
        height: 1fr;
        padding: 1;
    }

    #dashboard-grid {
        height: 1fr;
    }

    #dashboard-left {
        width: 42%;
        min-width: 34;
        padding-right: 1;
    }

    #dashboard-right {
        width: 1fr;
    }

    #dash-quick-actions {
        layout: grid;
        grid-size: 2;
        grid-gutter: 1;
        height: auto;
        margin-bottom: 1;
    }

    #dash-quick-actions Button {
        width: 100%;
        height: auto;
        min-height: 3;
    }

    #dashboard-grid.mobile-narrow {
        layout: vertical;
        overflow-y: auto;
        overflow-x: hidden;
    }

    #dashboard-grid.mobile-narrow #dashboard-left {
        width: 100%;
        min-width: 0;
        height: auto;
        padding-right: 0;
        margin-bottom: 1;
    }

    #dashboard-grid.mobile-narrow #dashboard-right {
        width: 100%;
        height: auto;
        min-height: 8;
    }

    #dashboard-grid.mobile-narrow #tool-menu {
        height: auto;
        max-height: 18;
    }

    #dashboard-grid.mobile-narrow #dashboard-log {
        height: 8;
        min-height: 6;
    }

    Screen.mobile-narrow .pane {
        padding: 0 1;
    }

    Screen.mobile-narrow .form-row {
        layout: vertical;
        height: auto;
    }

    Screen.mobile-narrow .form-row > Label {
        width: 100%;
    }

    Screen.mobile-narrow .form-row > Input,
    Screen.mobile-narrow .form-row > Select {
        width: 100%;
    }

    Screen.mobile-narrow .form-row > Button {
        margin-left: 0;
        margin-top: 1;
        width: 100%;
    }

    Screen.mobile-narrow .button-row {
        layout: vertical;
        height: auto;
    }

    Screen.mobile-narrow .button-row Button {
        width: 100%;
        margin-right: 0;
        margin-bottom: 1;
    }

    #tool-menu {
        height: 1fr;
        border: solid $primary;
    }

    #dashboard-summary,
    #cleanup-summary,
    #settings-status,
    #network-ports-summary {
        height: auto;
        margin-bottom: 1;
    }

    RichLog {
        height: 1fr;
        border: solid $primary;
        padding: 0 1;
    }

    /* Controles sem função no Android/Termux (League of Legends é só desktop;
       o MCP configura o VS Code): ficam no DOM, mas ocultos. */
    Screen.is-android .desktop-only {
        display: none;
    }

    /* Textos de apoio quebram linha em vez de serem cortados. */
    .hint-text,
    #git-token-status,
    #mcp-status,
    #net-target-summary {
        width: 1fr;
        height: auto;
        color: $text-muted;
    }

    .section-title {
        text-style: bold;
        color: $accent;
        height: auto;
        margin-bottom: 1;
    }

    .form-row {
        height: auto;
        margin-bottom: 1;
    }

    .form-row > Label {
        width: 28;
        content-align: left middle;
    }

    .form-row > Input {
        width: 1fr;
    }

    .form-row > Button {
        margin-left: 1;
        width: auto;
    }

    .button-row {
        height: auto;
        margin-top: 1;
        margin-bottom: 1;
    }

    .button-row Button {
        margin-right: 1;
    }

    /* Etapas de limpeza: grade responsiva — o número de colunas é ajustado à
       largura disponível em on_resize (classes cols-2 / cols-3). */
    .step-grid {
        layout: grid;
        grid-size: 1;
        grid-gutter: 0 2;
        height: auto;
        margin-bottom: 1;
    }
    .step-grid.cols-2 { grid-size: 2; }
    .step-grid.cols-3 { grid-size: 3; }

    #cleanup-config {
        height: 1fr;
    }

    #cleanup-log {
        height: 10;
    }

    #cleanup-top {
        height: auto;
        margin-bottom: 1;
    }

    #cleanup-reward {
        width: 1fr;
        height: auto;
        content-align: center middle;
    }

    #cleanup-reward .ping-digits {
        color: $success;
    }

    #cleanup-progress {
        height: 1;
        margin-bottom: 1;
    }

    DataTable {
        height: 1fr;
    }

    #network-controls {
        layout: grid;
        grid-size: 1;
        grid-columns: 1fr;
        grid-rows: 3;
        grid-gutter: 0 1;
        height: auto;
        margin-bottom: 1;
    }

    #network-controls Button {
        width: 100%;
    }

    #network-controls #network-status {
        content-align: left middle;
        width: 100%;
        height: 3;
    }

    #network-controls.cols-2 { grid-size: 2; }
    #network-controls.cols-3 { grid-size: 3; }
    #network-controls.cols-4 { grid-size: 4; }

    .lazy-pane {
        height: 1fr;
        align: center middle;
    }

    #network-pane {
        width: 100%;
        overflow-x: hidden;
        overflow-y: auto;
    }

    #network-subtabs {
        height: 22;
        min-height: 14;
        margin-top: 1;
    }

    #network-diagnosis {
        height: auto;
        min-height: 3;
        border: solid $surface-lighten-2;
        padding: 0 1;
        margin-bottom: 1;
    }

    #repair-actions {
        layout: grid;
        grid-size: 1;
        grid-columns: 1fr;
        grid-rows: 3;
        grid-gutter: 0 1;
        height: auto;
        margin-bottom: 1;
    }

    #repair-actions Button {
        width: 100%;
    }

    #repair-actions.cols-2 { grid-size: 2; }
    #repair-actions.cols-3 { grid-size: 3; }

    #network-cards {
        layout: grid;
        grid-size: 1;
        grid-columns: 1fr;
        grid-rows: 12;
        grid-gutter: 1;
        height: auto;
        margin-bottom: 1;
    }

    #network-cards.cols-2 { grid-size: 2; }
    #network-cards.cols-3 { grid-size: 3; }

    .ping-card {
        width: 100%;
        height: 12;
        border: round $primary;
        padding: 0 1;
    }

    .card-title {
        text-style: bold;
        color: $accent;
        height: 2;
        max-height: 2;
    }

    .ping-digits {
        height: 3;
        color: $success;
    }

    .card-unit,
    .card-stats {
        height: 1;
        color: $text-muted;
    }

    .ping-card Sparkline {
        height: 3;
    }

    .target-card-stats {
        height: 2;
        max-height: 2;
    }

    .ping-ok {
        color: $success;
    }

    .ping-warn {
        color: $warning;
    }

    .ping-bad {
        color: $error;
    }

    .ping-timeout {
        color: $error;
        text-style: bold;
    }

    /* ---- Modo compacto (faixa estreita) ----------------------------------
       Botões de 1 linha e cards de ping em 2 linhas, para os dados caberem na
       primeira tela de um celular em retrato. */
    .card-value {
        display: none;
    }

    Screen.mobile-narrow Button {
        border: none;
        height: 1;
        min-height: 1;
    }

    Screen.mobile-narrow #dash-quick-actions Button {
        min-height: 1;
    }

    Screen.mobile-narrow #network-controls,
    Screen.mobile-narrow #repair-actions {
        grid-rows: 1;
        grid-gutter: 1 1;
    }

    Screen.mobile-narrow #network-controls #network-status {
        height: 1;
    }

    Screen.mobile-narrow #network-cards {
        grid-rows: 2;
        grid-gutter: 1;
    }

    Screen.mobile-narrow .ping-card {
        layout: grid;
        grid-size: 3 2;
        grid-columns: 1fr 9 16;
        grid-rows: 1 1;
        grid-gutter: 0 1;
        height: 2;
        border: none;
        padding: 0;
    }

    Screen.mobile-narrow .ping-card .ping-digits,
    Screen.mobile-narrow .ping-card .card-unit {
        display: none;
    }

    Screen.mobile-narrow .ping-card .card-value {
        display: block;
        width: 100%;
        height: 1;
        text-align: right;
        text-style: bold;
    }

    Screen.mobile-narrow .ping-card .card-title {
        height: 1;
        max-height: 1;
    }

    Screen.mobile-narrow .ping-card Sparkline {
        height: 1;
    }

    Screen.mobile-narrow .ping-card .card-stats {
        column-span: 3;
        height: 1;
        max-height: 1;
    }

    ShutdownScreen {
        align: center middle;
    }
    #shutdown-box {
        width: 64;
        max-width: 90%;
        height: auto;
        border: thick $primary;
        background: $panel;
        padding: 2 4;
    }
    #shutdown-title {
        text-style: bold;
        color: $accent;
        width: 1fr;
        text-align: center;
        margin-bottom: 1;
    }
    #shutdown-step {
        color: $text-muted;
        width: 1fr;
        text-align: center;
        margin-bottom: 1;
    }
    #shutdown-bar {
        width: 1fr;
        align-horizontal: center;
    }
    """
        + CAMERAS_CSS
        + TERMUX_CSS
        + PLANS_CSS
        + CONTRACT_CSS
    )

    BINDINGS = [
        Binding("q", "quit", t("textual.bind_quit"), show=True),
        Binding("d", "toggle_dark", t("textual.bind_dark"), show=True),
        Binding("s", "show_settings", t("textual.bind_settings"), show=True),
        Binding("r", "rescan_ports", t("textual.bind_scan"), show=True),
        Binding("p", "capture_screenshot", t("screenshot.bind_label"), show=True),
        Binding("escape", "dashboard", t("textual.bind_dashboard"), show=True),
        Binding("f12", "toggle_keyboard_page", t("termux.bind_kbd_page"), show=False),
        Binding("delete", "cam_del_regiao", t("rtsp.bind_del"), show=False),
        Binding("l", "cam_log", t("rtsp.bind_log"), show=False),
    ]

    TOOL_IDS = ("network", "docker", "termux", "settings")

    def __init__(self) -> None:
        super().__init__()
        self.cleanup_running = False
        self.network_running = False
        self._network_stop = threading.Event()
        self._network_tick = 0
        self._net_local_stats = None
        self._net_external_stats = None
        self._target_stats: dict[str, object] = {}
        self._target_latest: dict[str, object] = {}
        self._network_config = load_network_config()
        if termux_env.is_android() and not self._network_config.get(
            "target_onboarding_completed", False
        ):
            self._network_config["league_auto_detect"] = False
        self._network_history = None
        self._ping_scheduler = None
        self._target_map: dict[str, object] = {}
        self._primary_target_id: str | None = None
        self._league_detector = None
        self._league_detector_generation = 0
        self._league_target = None
        self._league_endpoint = None
        self._league_detection_state = "waiting"
        self._diagnosis_report = None
        self._repair_actions: dict[str, object] = {}
        self._pending_app_ca_file = ""
        self._diagnostic_cancel = threading.Event()
        self._diagnostic_active = False
        self._speed_test_active = False
        self._network_run_generation = 0
        self._net_pool: ThreadPoolExecutor | None = None
        self._net_scan_failed = False
        # Força um port scan no próximo tick do worker (tecla "r" / botão).
        self._force_scan = False
        # Último top de conexões/RAM por processo (atualiza nos ticks de scan),
        # usado para enriquecer a tabela de processos entre varreduras.
        self._last_top_connections: list = []
        # Poller leve sempre ativo do dashboard (memória/tráfego + ping rápido).
        self._dash_stop = threading.Event()
        self._dash_stats: dict = {}
        # Aba ativa rastreada por atributo (thread-safe) para o poller decidir,
        # sem tocar na árvore de widgets de fora da thread de UI.
        self._active_tab = "dashboard"
        # Timers periódicos (criados em on_mount, parados em on_unmount).
        self._dashboard_timer = None
        self._health_streak_s: float = 0.0
        self._score_hist: deque[float] = deque(maxlen=100)
        self._last_screenshot_path: Path | None = None
        self._last_export_path: Path | None = None
        self._export_poll_timer = None
        self._auto_speed_timer = None
        self._storage_access_requested = False
        self._storage_access_lock = threading.Lock()
        self._last_outage_notif_ts: float = 0.0
        self._init_termux_keys_state()
        # Estado da aba Termux e aba Câmeras (RTSP), fundidas via mixins.
        self._init_termux_state()
        self._init_plans_state()
        self._init_contract_state()
        for theme in THEMES:
            self.register_theme(theme)
        self.theme = theme_name(load_dark_theme_pref())
        self._init_cameras_state()
        self._shutting_down = False
        self._shutdown_screen = None
        self._hydrated_tabs = {"dashboard"}
        self._hydrating_tabs: set[str] = set()
        self._onboarding_open = False

    def action_toggle_dark(self) -> None:
        """Alterna entre o tema escuro e o claro do Varedura e lembra a escolha."""
        dark = not self.current_theme.dark
        self.theme = theme_name(dark)
        save_dark_theme_pref(dark)

    def _default_sub_title(self) -> str:
        # Em tela estreita o subtítulo só seria cortado ("Monitor de Sistema & Fer…").
        return "" if layout_tier(self.size.width) == NARROW else t("menu.subtitle")

    def compose(self) -> ComposeResult:
        self.title = "Varedura"
        self.sub_title = t("menu.subtitle")
        yield Header(show_clock=True)
        with TabbedContent(initial="dashboard", id="main-tabs"):
            with TabPane(t("textual.tab_dashboard"), id="dashboard"):
                yield from self._compose_dashboard()
            if termux_env.should_show_docker_tab():
                with TabPane(t("textual.tab_cleanup"), id="docker"):
                    yield Vertical(
                        Label(t("textual.loading")),
                        id="docker-lazy-host",
                        classes="lazy-pane",
                    )
            with TabPane(t("textual.tab_network"), id="network"):
                yield Vertical(
                    Label(t("textual.loading")),
                    id="network-lazy-host",
                    classes="lazy-pane",
                )
            with TabPane(t("rtsp.tab_cameras"), id="cameras"):
                yield Vertical(
                    Label(t("textual.loading")),
                    id="cameras-lazy-host",
                    classes="lazy-pane",
                )
            if termux_env.is_termux():
                with TabPane(t("termux.tab_title"), id="termux"):
                    yield Vertical(
                        Label(t("textual.loading")),
                        id="termux-lazy-host",
                        classes="lazy-pane",
                    )
            with TabPane(t("textual.tab_settings"), id="settings"):
                yield Vertical(
                    Label(t("textual.loading")),
                    id="settings-lazy-host",
                    classes="lazy-pane",
                )
        yield Footer()

    def _compose_dashboard(self) -> ComposeResult:
        is_tmx = termux_env.is_termux()
        menu_options = [
            Option(
                build_tool_option(t("menu.option_1"), t("menu.desc_1"), "green"),
                id="network",
            ),
        ]
        if termux_env.should_show_docker_tab():
            menu_options.append(
                Option(
                    build_tool_option(t("menu.option_2"), t("menu.desc_2"), "cyan"),
                    id="docker",
                )
            )
        menu_options.extend(
            [
                Option(
                    build_tool_option(t("menu.option_3"), t("menu.desc_3"), "yellow"),
                    id="scanner",
                ),
                Option(
                    build_tool_option(
                        t("rtsp.tab_cameras"), t("rtsp.menu_desc"), "red"
                    ),
                    id="cameras",
                ),
            ]
        )
        if is_tmx:
            menu_options.append(
                Option(
                    build_tool_option(
                        t("termux.menu_title"), t("termux.menu_desc"), "blue"
                    ),
                    id="termux",
                )
            )
        menu_options.extend(
            [
                Option(Text(""), disabled=True),
                Option(
                    build_tool_option(
                        t("menu.option_settings"),
                        t("menu.desc_settings"),
                        "magenta",
                    ),
                    id="settings",
                ),
            ]
        )

        with Horizontal(id="dashboard-grid", classes="pane"):
            with Vertical(id="dashboard-left"):
                yield RichRenderable(
                    build_dashboard_status(
                        get_language(),
                        self._network_status_snapshot(),
                        android_telemetry=self._termux_last_telemetry,
                        plan_text=self._plan_status_text(prefix=False),
                    ),
                    id="dashboard-summary",
                )
                if is_tmx:
                    yield Label(t("termux.dash_actions"), classes="section-title")
                    with Grid(id="dash-quick-actions"):
                        yield Button(
                            t("textual.tab_network"),
                            id="dash-btn-network",
                            variant="primary",
                        )
                        yield Button(t("rtsp.tab_cameras"), id="dash-btn-cameras")
                        yield Button(t("termux.tab_title"), id="dash-btn-termux")
                        if termux_env.has_claro_suite():
                            yield Button(
                                t("termux.subtab_claro"), id="dash-btn-claro"
                            )
                        yield Button(
                            t("screenshot.btn_capture"), id="dash-btn-screenshot"
                        )
                        yield Button(
                            t("textual.tab_settings"), id="dash-btn-settings"
                        )
                yield OptionList(*menu_options, id="tool-menu")
            with Vertical(id="dashboard-right"):
                yield RichLog(
                    id="dashboard-log", highlight=True, markup=True, wrap=True
                )

    def _compose_cleanup(self) -> ComposeResult:
        steps = get_cleanup_steps()
        with Vertical(classes="pane"):
            # Scrollable configuration area.
            with VerticalScroll(id="cleanup-config"):
                yield Label(t("cleanup_prefs.title"), classes="section-title")
                with Horizontal(id="cleanup-top"):
                    with Vertical(id="cleanup-reward"):
                        yield Label(
                            t("cleanup_prefs.freed_label"), classes="card-title"
                        )
                        yield Digits("0.0", id="cleanup-freed", classes="ping-digits")
                        yield Label("GB", classes="card-unit")
                with Horizontal(classes="button-row"):
                    yield Button(t("cleanup_prefs.preset_quick"), id="preset-quick")
                    yield Button(t("cleanup_prefs.preset_deep"), id="preset-deep")
                yield RichRenderable(
                    build_cleanup_status_panel(steps), id="cleanup-summary"
                )
                for group_key, icon, keys in CLEANUP_GROUPS:
                    yield Label(f"{icon} {t(group_key)}", classes="section-title")
                    with Container(classes="step-grid"):
                        for key in keys:
                            yield Checkbox(
                                t(cleanup_label_key(key)),
                                value=steps.get(key, False),
                                id=_cleanup_checkbox_id(key),
                            )
            # Fixed action + status + progress + log (always visible).
            with Horizontal(classes="button-row"):
                yield Button(
                    t("textual.cleanup_run"), id="run-cleanup", variant="primary"
                )
                yield Button(t("textual.cleanup_save"), id="save-cleanup")
            yield Label(t("textual.ready"), id="cleanup-status")
            yield ProgressBar(total=100, id="cleanup-progress")
            yield RichLog(id="cleanup-log", highlight=True, markup=True, wrap=True)

    def _compose_network(self) -> ComposeResult:
        with VerticalScroll(classes="pane", id="network-pane"):
            with Grid(id="network-controls"):
                yield Button(
                    t("textual.network_start"), id="network-start", variant="primary"
                )
                yield Button(
                    t("textual.network_stop"), id="network-stop", disabled=True
                )
                yield Button(t("network.targets_button"), id="network-targets")
                yield Button(t("network.diagnose_button"), id="network-diagnose")
                yield Button(
                    t("network.cancel_button"),
                    id="network-diagnose-cancel",
                    disabled=True,
                )
                yield Button(t("textual.network_rescan"), id="network-rescan")
                yield Button(t("textual.network_export"), id="network-export")
                yield Button(t("network.btn_share_report"), id="network-share")
                yield Label(t("textual.network_idle"), id="network-status")
            yield Label(self._plan_status_text(), id="network-plan-status")
            with Grid(id="network-cards"):
                with Vertical(classes="ping-card", id="health-card"):
                    yield Label(t("game.health_title"), classes="card-title")
                    yield Label("--", id="health-value", classes="card-value")
                    yield Digits("--", id="health-digits", classes="ping-digits")
                    yield Label("", id="health-tier", classes="card-unit")
                    yield Sparkline([], id="health-spark", summary_function=max)
                    yield Label("", id="health-streak", classes="card-stats")
                with Vertical(classes="ping-card", id="gateway-card"):
                    yield Label(t("stalker.graph_gateway"), classes="card-title")
                    yield Label("--", id="gateway-value", classes="card-value")
                    yield Digits("--", id="gateway-digits", classes="ping-digits")
                    yield Label("ms", classes="card-unit")
                    yield Sparkline([], id="gateway-spark", summary_function=max)
                    yield Label("", id="gateway-stats", classes="card-stats")
                with Vertical(classes="ping-card", id="external-card"):
                    yield Label(
                        t("stalker.graph_external"),
                        id="external-title",
                        classes="card-title",
                    )
                    yield Label("--", id="external-value", classes="card-value")
                    yield Digits("--", id="external-digits", classes="ping-digits")
                    yield Label("ms", classes="card-unit")
                    yield Sparkline([], id="external-spark", summary_function=max)
                    yield Label("", id="external-stats", classes="card-stats")
                for slot in range(5):
                    yield TargetPingCard(slot)
            yield Static(t("network.diagnosis_idle"), id="network-diagnosis")
            yield Grid(id="repair-actions")
            with TabbedContent(initial="net-speed-tab", id="network-subtabs"):
                with TabPane(t("textual.network_speed"), id="net-speed-tab"):
                    with Vertical():
                        with Horizontal(classes="button-row"):
                            yield Button(
                                t("network.speed_start"), id="network-speed-start"
                            )
                            yield Button(
                                t("network.cancel_button"),
                                id="network-speed-cancel",
                                disabled=True,
                            )
                        yield Label("", id="network-speed-summary", classes="hint-text")
                        yield DataTable(id="network-speed-table")
                with TabPane(t("contract.tab"), id="net-contract-tab"):
                    yield from self._compose_contract_tab()
                with TabPane(t("textual.network_ports"), id="net-ports-tab"):
                    with Vertical():
                        yield Label(t("ports.waiting"), id="network-ports-summary")
                        yield DataTable(id="network-ports-table")
                with TabPane(t("textual.network_processes"), id="net-procs-tab"):
                    yield DataTable(id="network-procs-table")
                with TabPane(t("textual.network_events"), id="net-log-tab"):
                    yield RichLog(
                        id="network-log", highlight=True, markup=True, wrap=True
                    )

    @staticmethod
    def _target_selection_summary(config: dict) -> str:
        try:
            from monitor.ping_targets import TargetSelection

            selection = TargetSelection.from_config(config)
        except Exception:
            return t("network.no_targets")
        if not selection.targets:
            return t("network.no_targets")
        names = [
            f"{'★ ' if target.id == selection.primary_target_id else ''}{target.label}"
            for target in selection.targets
        ]
        return ", ".join(names)

    @staticmethod
    def _format_git_token_status() -> str:
        _, source = updater.resolve_github_token()
        if source != "none":
            return f"{t('updater.token_status_label')}: {t('updater.token_configured', source=source)}"
        return f"{t('updater.token_status_label')}: {t('updater.token_missing')}"

    def _compose_settings(self) -> ComposeResult:
        lang_names = {"pt": t("lang.pt"), "en": t("lang.en")}
        language_options = [
            (lang_names.get(code, code), code) for code in get_supported_languages()
        ]
        git_auto = load_git_autoupdate_pref()
        with VerticalScroll(classes="pane"):
            yield Label(t("settings.title"), classes="section-title")
            yield RichRenderable(
                build_settings_status_table(get_language(), git_autoupdate=git_auto),
                id="settings-status",
            )
            with Horizontal(classes="form-row"):
                yield Label(t("settings.option_lang"))
                yield Select(
                    language_options, value=get_language(), id="language-select"
                )

            yield Label(t("updater.section_title"), classes="section-title")
            with Horizontal(classes="form-row"):
                yield Label(t("updater.autoupdate_label"))
                yield Switch(value=git_auto, id="git-autoupdate-switch")
            yield Label(self._format_git_token_status(), id="git-token-status")
            yield Label(t("updater.token_hint"), classes="hint-text")
            with Horizontal(classes="button-row"):
                yield Button(t("updater.btn_update_now"), id="git-update-now")
                yield Button(t("screenshot.btn_capture"), id="settings-screenshot")

            net = self._network_config
            yield Label(t("settings.network_title"), classes="section-title")
            with Horizontal(classes="form-row"):
                yield Label(t("settings.net_gateway"))
                yield Input(value=str(net["gateway_ip"]), id="net-gateway")
                yield Button(t("settings.net_detect"), id="net-detect-gateway")
            with Horizontal(classes="form-row"):
                yield Label(t("network.targets_label"))
                yield Label(
                    self._target_selection_summary(net), id="net-target-summary"
                )
                yield Button(t("network.targets_button"), id="settings-network-targets")
            with Horizontal(classes="form-row desktop-only"):
                yield Label(t("network.league_auto"))
                yield Switch(
                    value=False
                    if termux_env.is_android()
                    else bool(net.get("league_auto_detect", True)),
                    id="league-auto-switch",
                )
            with Horizontal(classes="form-row desktop-only"):
                yield Label(t("network.export_full_ip"))
                yield Switch(
                    value=bool(net.get("include_full_ip_exports", False)),
                    id="export-full-ip-switch",
                )
            with Horizontal(classes="form-row"):
                yield Label(t("network.app_ca_file"))
                yield Input(
                    value=str(net.get("app_ca_file", "")),
                    placeholder=t("network.app_ca_hint"),
                    id="app-ca-file",
                )
            with Horizontal(classes="form-row"):
                yield Label(t("settings.net_threshold"))
                yield Input(
                    value=str(net["lag_threshold_ms"]),
                    id="net-threshold",
                    type="integer",
                )
            yield from self._compose_plan_settings()

            with Horizontal(classes="button-row"):
                yield Button(
                    t("textual.settings_save"), id="save-settings", variant="primary"
                )
                yield Button(t("mcp.option"), id="toggle-mcp", classes="desktop-only")
            yield Label(
                t("mcp.status_on") if is_mcp_configured() else t("mcp.status_off"),
                id="mcp-status",
                classes="desktop-only",
            )

    def _apply_mobile_layout(self, width: int) -> None:
        tier = layout_tier(width)
        narrow = tier == NARROW
        main_screen = self.screen_stack[0] if self.screen_stack else self.screen
        try:
            main_screen.set_class(termux_env.is_android(), "is-android")
        except Exception:
            pass
        if self.sub_title in ("", t("menu.subtitle")):
            self.sub_title = "" if narrow else t("menu.subtitle")
        try:
            footer = self.query_one(Footer)
            footer.compact = narrow
            footer.show_command_palette = not narrow
        except Exception:
            pass
        try:
            # ``mobile-narrow`` liga o modo compacto; ``bp-*`` expõe a faixa ao CSS.
            main_screen.set_class(narrow, "mobile-narrow")
            for name in ("narrow", "medium", "wide"):
                main_screen.set_class(tier == name, f"bp-{name}")
        except Exception:
            pass
        try:
            self.query_one("#dashboard-grid").set_class(narrow, "mobile-narrow")
        except Exception:
            pass

    def on_mount(self) -> None:
        self._apply_mobile_layout(self.size.width)
        if layout_tier(self.size.width) == NARROW and termux_env.is_termux():
            try:
                self.query_one("#dashboard-grid").scroll_home(animate=False)
            except Exception:
                pass
        else:
            self.query_one("#tool-menu", OptionList).focus()
        self._write_dashboard_log(t("textual.ready"))
        self._dashboard_timer = self.set_interval(2.0, self._refresh_dashboard_status)
        # Startup invariant: the first refresh happens before gateway discovery,
        # subprocesses, network traffic, or construction of hidden tab widgets.
        self.call_after_refresh(self._after_first_refresh)

    def _after_first_refresh(self) -> None:
        self._initialize_network_after_ready()
        self._run_dashboard_poller()
        self.set_timer(0.15, self._maybe_show_target_onboarding)
        if termux_env.is_termux() and load_git_autoupdate_pref():
            self._run_git_autoupdate_bg()
        if termux_env.is_termux():
            self._termux_keys_start()
        if self._auto_speed_timer is None:
            self._auto_speed_timer = self.set_interval(60.0, self._auto_speed_tick)

    @work(thread=True, exclusive=True, group="git-update")
    def _run_git_autoupdate_bg(self) -> None:
        result = updater.update_repository(force=False)
        status = updater.get_repo_status() if "termux" in self._hydrated_tabs else None
        self.call_from_thread(self._on_git_autoupdate_result, result, status)

    def _on_git_autoupdate_result(
        self, result, repo_status: dict | None = None
    ) -> None:
        if result.status == "updated":
            self.notify(
                t(
                    "updater.notif_body",
                    count=result.commits_pulled,
                    branch=result.branch,
                ),
                title=t("updater.notif_title"),
            )
            self._write_dashboard_log(
                f"[green]{t('updater.status_updated', count=result.commits_pulled)}[/]"
            )
        if repo_status is not None and "termux" in self._hydrated_tabs:
            try:
                self._apply_termux_git_status(repo_status)
            except Exception:
                pass

    async def _hydrate_tab(self, tab_id: str) -> None:
        """Compose an expensive tab only on its first activation."""
        if tab_id in self._hydrated_tabs or tab_id in self._hydrating_tabs:
            return
        host = self.query_one(f"#{tab_id}-lazy-host", Vertical)
        self._hydrating_tabs.add(tab_id)
        try:
            await host.remove_children()
            composers = {
                "docker": self._compose_cleanup,
                "network": self._compose_network,
                "cameras": self._compose_cameras,
                "termux": self._compose_termux,
                "settings": self._compose_settings,
            }
            await host.mount_compose(composers[tab_id]())
            host.remove_class("lazy-pane")
            self._hydrated_tabs.add(tab_id)
            self._hydrating_tabs.discard(tab_id)
            # Nested TabbedContent mounts its own panes on the next refresh.
            self.call_after_refresh(self._finish_tab_hydration, tab_id)
        except Exception:
            self._hydrating_tabs.discard(tab_id)
            self._hydrated_tabs.discard(tab_id)
            raise

    def _apply_docker_responsive_layout(self, width: int) -> None:
        cols = columns_for("step-grid", width)
        for grid in self.query(".step-grid"):
            grid.set_class(cols == 2, "cols-2")
            grid.set_class(cols == 3, "cols-3")

    def _finish_tab_hydration(self, tab_id: str) -> None:
        if tab_id == "docker":
            self._apply_docker_responsive_layout(self.size.width)
        elif tab_id == "network":
            self._setup_network_tables()
            self._setup_contract_table()
            self._refresh_contract_panel()
            self._render_target_cards()
            self._apply_network_responsive_layout(self.size.width)
            if (
                self._network_config.get("target_onboarding_completed", False)
                and self._active_tab == "network"
                and not self.network_running
            ):
                self._start_network()
        elif tab_id == "cameras":
            self._cameras_on_mount()
            self._maybe_render_cameras()
        elif tab_id == "termux":
            self._termux_on_mount()
        elif tab_id == "settings":
            self._refresh_target_selection_labels()
            self._load_auto_speed_status_bg()

    def _network_status_snapshot(self) -> dict:
        """Cheap live snapshot of the network monitor for the dashboard."""
        snapshot: dict = {
            "running": self.network_running,
            "gateway_ip": str(self._network_config.get("gateway_ip", "") or ""),
            "lag_threshold_ms": int(
                self._network_config.get("lag_threshold_ms", 100) or 100
            ),
        }
        if self._net_local_stats is not None and self._net_local_stats.history:
            snapshot["local_ms"] = self._net_local_stats.history[-1]
        if self._net_external_stats is not None and self._net_external_stats.history:
            snapshot["ext_ms"] = self._net_external_stats.history[-1]
        if "gateway_ms" in self._dash_stats:
            snapshot.setdefault("local_ms", self._dash_stats["gateway_ms"])
        return snapshot

    def _refresh_dashboard_status(self) -> None:
        """Update the dashboard status panel with live data."""
        try:
            self.query_one("#dashboard-summary", RichRenderable).update(
                build_dashboard_status(
                    get_language(),
                    self._network_status_snapshot(),
                    self._dash_stats,
                    android_telemetry=self._termux_last_telemetry,
                    plan_text=self._plan_status_text(prefix=False),
                )
            )
        except Exception:
            pass
        self._update_plan_status_label()

    @work(thread=True, exclusive=False)
    def _run_dashboard_poller(self) -> None:
        """Always-on lightweight poll: system memory/traffic + a quick gateway
        ping (only when the heavy network monitor is not already running)."""
        from monitor.port_scanner import get_system_network_stats
        from monitor.ping_targets import PingStatus, probe_ping

        loops = 0
        while not self._dash_stop.is_set():
            try:
                stats = dict(get_system_network_stats() or {})
            except Exception:
                stats = {}
            try:
                self._poll_plan_usage()
                loops += 1
                if loops % 10 == 0:  # ~30 s: detecta troca entre Wi-Fi e dados
                    from monitor.netinfo import detect_active_network

                    self.call_from_thread(
                        self._on_active_network, detect_active_network()
                    )
            except Exception:
                pass
            if termux_env.is_termux() and self._active_tab == "dashboard":
                try:
                    self._termux_last_telemetry = termux_env.collect_android_telemetry()
                except Exception:
                    pass
            # Ping the gateway only when the dashboard is the visible tab and the
            # heavy monitor isn't already collecting samples — no point spawning
            # ping subprocesses for a panel nobody is looking at.
            if self._active_tab == "dashboard" and not self.network_running:
                try:
                    gateway = str(
                        self._network_config.get("gateway_ip", "") or ""
                    ).strip()
                    if gateway:
                        result = probe_ping(gateway, timeout_seconds=1.25)
                        stats["gateway_ms"] = (
                            result.latency_ms
                            if result.status is PingStatus.SUCCESS
                            else None
                        )
                except Exception:
                    pass
            self._dash_stats = stats
            self._dash_stop.wait(timeout=3.0)

    @work(thread=True, exclusive=True)
    def _initialize_network_after_ready(self) -> None:
        """Resolve local-only state after the first frame, without persisting it."""
        detected = None
        if not str(self._network_config.get("gateway_ip", "")).strip():
            from monitor.netinfo import detect_default_gateway

            detected = detect_default_gateway()
        active_network = None
        try:
            from monitor.netinfo import detect_active_network

            active_network = detect_active_network()
        except Exception:
            pass
        self.call_from_thread(
            self._finish_network_initialization, detected, active_network
        )

    def _finish_network_initialization(
        self, detected: str | None, active_network=None
    ) -> None:
        cfg = dict(self._network_config)
        merged_gateway = False
        if detected and not str(cfg.get("gateway_ip", "")).strip():
            cfg["gateway_ip"] = detected
            self._network_config = cfg
            merged_gateway = True
        if active_network is not None:
            self._on_active_network(active_network)
        self._apply_network_config(cfg)
        if merged_gateway and detected:
            self._write_dashboard_log(t("settings.net_gateway_detected", ip=detected))
            if "settings" in self._hydrated_tabs:
                try:
                    self.query_one("#net-gateway", Input).value = detected
                except Exception:
                    pass

    def _apply_network_config(self, cfg: dict) -> None:
        """Push the config dict onto the live stalker/speed singletons."""
        try:
            import monitor.stalker as stalker_mod
            from monitor.ping_targets import TargetSelection

            stalker_mod.config.gateway_ip = str(cfg.get("gateway_ip", "") or "").strip()
            selection = TargetSelection.from_config(cfg)
            stalker_mod.config.external_ip = (
                selection.primary_target.host if selection.primary_target else ""
            )
            stalker_mod.config.lag_threshold_ms = int(cfg["lag_threshold_ms"])
        except Exception:
            pass
        # O plano ativo (perfil) é a única fonte da velocidade contratada.
        self._refresh_active_plan()

    def action_show_settings(self) -> None:
        self.query_one("#main-tabs", TabbedContent).active = "settings"

    def action_dashboard(self) -> None:
        self.query_one("#main-tabs", TabbedContent).active = "dashboard"

    def action_quit(self) -> None:
        """Encerra deixando claro o que está sendo finalizado.

        Se nada pesado estiver em andamento, fecha na hora. Caso contrário,
        mostra uma tela de encerramento com barra de progresso enquanto para os
        monitores, o teste de velocidade (Chrome/Selenium) e os players.
        """
        if self._shutting_down:
            return
        stalker_mod = sys.modules.get("monitor.stalker")
        export_running = bool(
            stalker_mod is not None and stalker_mod.is_export_running()
        )
        if not (
            self.network_running
            or self.cleanup_running
            or self._auto_speed_running
            or self._players
            or self._speed_test_active
            or self._diagnostic_active
            or export_running
        ):
            self.exit()
            return
        self._shutting_down = True
        self._shutdown_screen = ShutdownScreen()
        self.push_screen(self._shutdown_screen)

    @work(thread=True)
    def _run_shutdown(self) -> None:
        """Finaliza os recursos em background, atualizando a barra, e fecha."""
        screen = self._shutdown_screen
        steps = (
            (t("shutdown.step_network"), self._sd_stop_monitors),
            (t("shutdown.step_speed"), self._sd_stop_speed),
            (t("shutdown.step_players"), self._sd_close_resources),
        )
        total = len(steps)
        for i, (label, action) in enumerate(steps, 1):
            if screen is not None:
                self.call_from_thread(screen.set_step, label)
            try:
                action()
            except Exception:
                pass
            if screen is not None:
                self.call_from_thread(screen.set_progress, int(i / total * 100))
        if screen is not None:
            self.call_from_thread(screen.set_step, t("shutdown.step_done"))
        self.call_from_thread(self.exit)

    def _sd_stop_monitors(self) -> None:
        self._network_run_generation += 1
        self._league_detector_generation += 1
        self._network_stop.set()
        self._dash_stop.set()
        self._diagnostic_cancel.set()
        self._termux_keys_stop()
        try:
            self._contract_flush_quality()
        except Exception:
            pass
        try:
            usage_mod = sys.modules.get("monitor.data_usage")
            if usage_mod is not None:
                usage_mod.get_usage_tracker().flush()
        except Exception:
            pass
        if self._ping_scheduler is not None:
            self._ping_scheduler.stop(wait=False)
            self._ping_scheduler = None
        if self._league_detector is not None:
            self._league_detector.stop(wait=False)
            self._league_detector = None

    def _sd_stop_speed(self) -> None:
        from monitor.speed_tester import stop_continuous_testing

        stop_continuous_testing()

    def _sd_close_resources(self) -> None:
        stalker_mod = sys.modules.get("monitor.stalker")
        if stalker_mod is not None and stalker_mod.is_export_running():
            wait_fn = getattr(stalker_mod, "wait_for_export", None)
            if callable(wait_fn):
                try:
                    wait_fn(10.0)
                except Exception:
                    pass
        for proc in list(self._players):
            try:
                if proc.poll() is None:
                    proc.terminate()
            except Exception:
                pass
        if self._net_pool is not None:
            try:
                self._net_pool.shutdown(wait=False)
            except Exception:
                pass

    @work(thread=True, exclusive=False, group="open-file")
    def _open_file_bg(self, path: str) -> None:
        termux_env.open_file_or_url(path)

    def action_capture_screenshot(self) -> Path | None:
        """Capture native Textual SVG screenshot and companion text summary."""
        out_dir = Path("exports") / "screenshots"
        try:
            out_dir.mkdir(parents=True, exist_ok=True)
            stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            svg_path = out_dir / f"varedura_{stamp}.svg"
            txt_path = svg_path.with_suffix(".txt")
            svg_data = self.export_screenshot()
            svg_path.write_text(svg_data, encoding="utf-8")

            snap = self._network_status_snapshot()
            lines = [
                f"timestamp: {datetime.datetime.now().isoformat(timespec='seconds')}",
                f"active_tab: {self._active_tab}",
                f"network_running: {snap.get('running', False)}",
                f"gateway_ip: {snap.get('gateway_ip') or '—'}",
                f"gateway_ms: {snap.get('local_ms') if snap.get('local_ms') is not None else '—'}",
                f"external_ms: {snap.get('ext_ms') if snap.get('ext_ms') is not None else '—'}",
            ]
            if self._termux_last_telemetry is not None:
                tel = self._termux_last_telemetry
                lines.extend(
                    [
                        f"battery_pct: {tel.battery_pct if tel.battery_pct is not None else '—'}",
                        f"wifi_ip: {tel.wifi_ip or '—'}",
                        f"mobile_ip: {tel.mobile_ip or '—'}",
                    ]
                )
            txt_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            self._last_screenshot_path = svg_path
            self.notify(t("screenshot.saved", path=str(svg_path)))
            self._write_dashboard_log(f"[green]{t('screenshot.saved', path=str(svg_path))}[/]")
            if termux_env.is_termux():
                self._open_file_bg(str(svg_path))
            return svg_path
        except Exception as exc:
            self.notify(t("screenshot.failed", error=str(exc)), severity="error")
            return None

    def action_toggle_keyboard_page(self) -> None:
        """Switch Termux extra-keys page via ~/.claro_suite/termux_page_switcher.py."""
        self._toggle_keyboard_page_bg()

    @work(thread=True, exclusive=True, group="termux-kbd-page")
    def _toggle_keyboard_page_bg(self) -> None:
        ok, msg = termux_env.toggle_keyboard_page()
        if ok:
            # O alternador regrava a barra inteira: recoloca a tecla de teclado.
            self._termux_keys_reinstall()
        self.call_from_thread(self._finish_toggle_keyboard_page, ok, msg)

    def _finish_toggle_keyboard_page(self, ok: bool, msg: str) -> None:
        if ok:
            self.notify(t("termux.kbd_switched"))
        else:
            self.notify(msg, severity="warning")

    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool | None:
        return True

    def _switch_main_tab(self, tab_id: str, subtab_id: str | None = None) -> None:
        # Clear focus off dashboard buttons before hiding the dashboard TabPane
        # so Textual does not refocus a sibling button and bounce back.
        self.set_focus(None)
        self.query_one("#main-tabs", TabbedContent).active = tab_id
        if subtab_id:
            self.set_timer(0.05, lambda: self._activate_termux_subtab(subtab_id))

    async def action_rescan_ports(self) -> None:
        """Jump to the network ports view and force a fresh scan next tick."""
        tabs = self.query_one("#main-tabs", TabbedContent)
        if tabs.active != "network":
            tabs.active = "network"
        await self._hydrate_tab("network")
        self.set_timer(0.05, self._activate_ports_subtab)
        # Start the monitor first if paused (it resets the flag), then request a
        # scan on the very next tick.
        if not self.network_running:
            self._start_network()
        self._force_scan = True
        self.notify(t("textual.network_rescan"))

    def _activate_ports_subtab(self, attempt: int = 0) -> None:
        try:
            self.query_one("#network-subtabs", TabbedContent).active = "net-ports-tab"
        except Exception:
            if attempt < 10:
                self.set_timer(0.1, lambda: self._activate_ports_subtab(attempt + 1))

    def _activate_termux_subtab(self, subtab_id: str, attempt: int = 0) -> None:
        try:
            self.query_one("#termux-subtabs", TabbedContent).active = subtab_id
        except Exception:
            if attempt < 15:
                self.set_timer(
                    0.1, lambda: self._activate_termux_subtab(subtab_id, attempt + 1)
                )

    @on(OptionList.OptionSelected, "#tool-menu")
    def on_tool_selected(self, event: OptionList.OptionSelected) -> None:
        option_id = str(event.option_id or "")
        # The legacy "Port Scanner" menu entry now opens the live ports view
        # inside the Network tab (the standalone scanner tab was merged in).
        if option_id == "scanner":
            self.query_one("#main-tabs", TabbedContent).active = "network"
            self.set_timer(0.05, self._activate_ports_subtab)
            return
        if option_id in {"network", "docker", "cameras", "termux", "settings"}:
            self.query_one("#main-tabs", TabbedContent).active = option_id

    @on(TabbedContent.TabActivated, "#main-tabs")
    async def on_main_tab_activated(self, event: TabbedContent.TabActivated) -> None:
        self._active_tab = event.pane.id or self._active_tab
        if event.pane.id in {"docker", "network", "cameras", "termux", "settings"}:
            await self._hydrate_tab(event.pane.id)

    def on_data_table_row_selected(self, event) -> None:
        self._cameras_on_row_selected(event)

    def on_descendant_focus(self, event) -> None:
        self._cameras_on_focus(event)

    def on_worker_state_changed(self, event) -> None:
        self._cameras_on_worker_state(event)

    def on_resize(self, event) -> None:
        width = event.size.width
        self._apply_mobile_layout(width)
        self._termux_on_resize(width)
        self._cameras_on_resize(width)
        self._apply_network_responsive_layout(width)
        # Etapas de limpeza: nº de colunas conforme a largura disponível.
        self._apply_docker_responsive_layout(width)

    def _apply_network_responsive_layout(self, width: int) -> None:
        """Reflow network controls and cards without assuming a terminal size."""

        if "network" not in self._hydrated_tabs:
            return
        card_columns = columns_for("network-cards", width)
        control_columns = columns_for("network-controls", width)
        repair_columns = columns_for("repair-actions", width)
        for selector, columns, maximum in (
            ("#network-cards", card_columns, 3),
            ("#network-controls", control_columns, 4),
            ("#repair-actions", repair_columns, 3),
        ):
            try:
                widget = self.query_one(selector)
            except Exception:
                continue
            for value in range(2, maximum + 1):
                widget.set_class(columns == value, f"cols-{value}")

    def on_unmount(self) -> None:
        # Sinaliza a parada do worker de rede (que encerra o ThreadPoolExecutor
        # no seu finally) e para os timers periódicos para que não disparem
        # durante o teardown da aplicação.
        self._network_stop.set()
        self._network_run_generation += 1
        self._league_detector_generation += 1
        self._dash_stop.set()
        self._diagnostic_cancel.set()
        self._termux_keys_stop()
        try:
            self._contract_flush_quality()
        except Exception:
            pass
        try:
            usage_mod = sys.modules.get("monitor.data_usage")
            if usage_mod is not None:
                usage_mod.get_usage_tracker().flush()
        except Exception:
            pass
        if self._ping_scheduler is not None:
            self._ping_scheduler.stop(wait=False)
            self._ping_scheduler = None
        if self._league_detector is not None:
            self._league_detector.stop(wait=False)
            self._league_detector = None
        if self._speed_test_active:
            try:
                from monitor.speed_tester import stop_continuous_testing

                stop_continuous_testing()
            except Exception:
                pass
        self._termux_on_unmount()
        self._cameras_on_unmount()
        if self._dashboard_timer is not None:
            self._dashboard_timer.stop()
            self._dashboard_timer = None
        if self._auto_speed_timer is not None:
            self._auto_speed_timer.stop()
            self._auto_speed_timer = None
        if self._export_poll_timer is not None:
            self._export_poll_timer.stop()
            self._export_poll_timer = None

    @on(Button.Pressed)
    def on_button_pressed(self, event: Button.Pressed) -> None:
        button_id = event.button.id
        if self._plans_handle_button(button_id) or self._contract_handle_button(
            button_id
        ):
            return
        if button_id == "dash-btn-network":
            self._switch_main_tab("network")
        elif button_id == "dash-btn-cameras":
            self._switch_main_tab("cameras")
        elif button_id == "dash-btn-termux":
            self._switch_main_tab("termux")
        elif button_id == "dash-btn-claro":
            self._switch_main_tab("termux", subtab_id="termux-claro")
        elif button_id in {"dash-btn-screenshot", "settings-screenshot"}:
            self.action_capture_screenshot()
        elif button_id == "dash-btn-settings":
            self._switch_main_tab("settings")
        elif button_id == "save-settings":
            self._save_settings()
        elif button_id == "git-update-now":
            self._manual_git_update()
        elif button_id == "toggle-mcp":
            self._toggle_mcp()
        elif button_id == "save-cleanup":
            self._save_cleanup_preferences()
        elif button_id == "run-cleanup":
            self._start_cleanup()
        elif button_id == "network-start":
            self._start_network()
        elif button_id == "network-stop":
            self._stop_network()
        elif button_id in {"network-targets", "settings-network-targets"}:
            self._open_target_picker(onboarding=False)
        elif button_id == "network-diagnose":
            self._run_network_diagnosis()
        elif button_id == "network-diagnose-cancel":
            self._cancel_network_diagnosis()
        elif button_id == "network-speed-start":
            self._start_speed_test()
        elif button_id == "network-speed-cancel":
            self._cancel_speed_test()
        elif button_id == "network-rescan":
            self.action_rescan_ports()
        elif button_id == "network-export":
            self._export_network_report()
        elif button_id == "network-share":
            self._share_network_report()
        elif button_id == "net-detect-gateway":
            self._detect_gateway()
        elif button_id == "preset-quick":
            self._apply_cleanup_preset(QUICK_CLEANUP_KEYS)
        elif button_id == "preset-deep":
            self._apply_cleanup_preset([key for key, _l, _d in CLEANUP_STEPS])
        elif button_id and button_id.startswith("repair-action-"):
            self._confirm_repair_action(button_id)
        elif self._termux_handle_button(button_id or ""):
            return
        else:
            # Camera tab buttons (network cards, scans, credentials, etc.).
            self._cameras_handle_button(button_id or "")

    @work(thread=True, exclusive=True, group="git-update")
    def _manual_git_update(self) -> None:
        self.call_from_thread(self.notify, t("updater.status_checking"))
        result = updater.update_repository(force=True)
        status = updater.get_repo_status()
        self.call_from_thread(self._finish_manual_git_update, result, status)

    def _finish_manual_git_update(self, result, repo_status: dict) -> None:
        if "termux" in self._hydrated_tabs:
            self._apply_termux_git_status(repo_status)
        if result.status == "updated":
            self.notify(t("updater.status_updated", count=result.commits_pulled))
        elif result.status == "up_to_date":
            self.notify(t("updater.status_up_to_date"))
        elif result.status == "dirty":
            self.notify(t("updater.status_dirty"), severity="warning")
        elif result.status == "cooldown":
            self.notify(t("updater.status_cooldown"))
        else:
            self.notify(
                t("updater.status_error", error=result.message or "error"),
                severity="error",
            )

    def _apply_cleanup_preset(self, enabled_keys: list[str]) -> None:
        wanted = set(enabled_keys)
        for key, _label_key, _default in CLEANUP_STEPS:
            self.query_one(f"#{_cleanup_checkbox_id(key)}", Checkbox).value = (
                key in wanted
            )
        self._refresh_cleanup_summary()

    def _refresh_cleanup_summary(self) -> None:
        try:
            self.query_one("#cleanup-summary", RichRenderable).update(
                build_cleanup_status_panel(self._cleanup_form_steps())
            )
        except Exception:
            pass

    @on(Checkbox.Changed)
    def on_cleanup_checkbox_changed(self, event: Checkbox.Changed) -> None:
        """Keep the cleanup summary in sync the moment a step is toggled."""
        if (event.checkbox.id or "").startswith("cleanup-"):
            self._refresh_cleanup_summary()

    @on(Switch.Changed)
    def on_switch_changed(self, event: Switch.Changed) -> None:
        switch_id = event.switch.id or ""
        if switch_id == "git-autoupdate-switch":
            self._refresh_live_settings_status()
        elif switch_id.startswith("sw-termux-"):
            self._termux_handle_switch(switch_id, bool(event.value))
        elif switch_id == "auto-speed-cron":
            self._auto_speed_switch_changed(bool(event.value))

    @on(Select.Changed, "#language-select")
    def on_language_select_changed(self, event: Select.Changed) -> None:
        self._refresh_live_settings_status()

    def _refresh_live_settings_status(self) -> None:
        """Reflect the current (unsaved) settings form in the status panel."""
        try:
            git_auto = bool(self.query_one("#git-autoupdate-switch", Switch).value)
            lang = self.query_one("#language-select", Select).value
            if not isinstance(lang, str):
                lang = get_language()
            self.query_one("#settings-status", RichRenderable).update(
                build_settings_status_table(lang, git_autoupdate=git_auto)
            )
        except Exception:
            pass

    def _maybe_show_target_onboarding(self) -> None:
        from monitor.ping_targets import TargetSelection, target_by_id

        selection = TargetSelection.from_config(self._network_config)
        if not selection.onboarding_completed or not selection.targets:
            if termux_env.is_termux():
                defaults = tuple(
                    t_item
                    for t_item in (
                        target_by_id("cloudflare_ipv4"),
                        target_by_id("google_ipv4"),
                    )
                    if t_item is not None
                )
                if defaults:
                    default_selection = TargetSelection(
                        targets=defaults,
                        primary_target_id=defaults[0].id,
                        league_auto_detect=not termux_env.is_android(),
                        onboarding_completed=True,
                    )
                    updated = dict(self._network_config)
                    updated.update(default_selection.to_config())
                    save_network_config(updated)
                    self._network_config = load_network_config()
                    self._apply_network_config(self._network_config)
                    self._refresh_target_selection_labels()
                    return
            self._open_target_picker(onboarding=True)

    def _open_target_picker(self, *, onboarding: bool) -> None:
        if self._onboarding_open:
            return
        from cli.network_ui import TargetPickerScreen

        self._onboarding_open = True
        self.push_screen(
            TargetPickerScreen(self._network_config, onboarding=onboarding),
            self._on_targets_selected,
        )

    def _on_targets_selected(self, selection_config: dict | None) -> None:
        self._onboarding_open = False
        if selection_config is None:
            if not self._network_config.get("target_onboarding_completed", False):
                self._write_dashboard_log(t("network.onboarding_deferred"))
            return
        updated = dict(self._network_config)
        updated.update(selection_config)
        save_network_config(updated)
        self._network_config = load_network_config()
        self._apply_network_config(self._network_config)
        self._refresh_target_selection_labels()
        self._render_target_cards()
        self._reconfigure_ping_scheduler()
        self._sync_league_detector()
        if self._active_tab == "network" and not self.network_running:
            self._start_network()
        self.notify(t("network.targets_saved"))

    def _refresh_target_selection_labels(self) -> None:
        summary = self._target_selection_summary(self._network_config)
        try:
            self.query_one("#net-target-summary", Label).update(summary)
            self.query_one("#league-auto-switch", Switch).value = bool(
                self._network_config.get("league_auto_detect", True)
            )
        except Exception:
            pass

    def _run_network_diagnosis(self) -> None:
        if "network" not in self._hydrated_tabs:
            return
        self._diagnostic_cancel.clear()
        self._diagnostic_active = True
        self.query_one("#network-diagnose", Button).disabled = True
        self.query_one("#network-diagnose-cancel", Button).disabled = False
        self.query_one("#network-diagnosis", Static).update(
            t("network.diagnosis_running")
        )
        self._diagnose_network_worker()

    def _cancel_network_diagnosis(self) -> None:
        if not self._diagnostic_active:
            return
        self._diagnostic_cancel.set()
        self.query_one("#network-diagnose-cancel", Button).disabled = True
        self.query_one("#network-diagnosis", Static).update(
            t("network.diagnosis_cancelling")
        )

    @work(thread=True, exclusive=True)
    def _diagnose_network_worker(self) -> None:
        try:
            from monitor.network_diagnostics import (
                DiagnosticOptions,
                diagnose_network,
            )

            report = diagnose_network(
                options=DiagnosticOptions(
                    ca_file=str(self._network_config.get("app_ca_file", "") or "")
                    or None
                ),
                cancel_event=self._diagnostic_cancel,
            )
            self.call_from_thread(self._finish_network_diagnosis, report, None)
        except Exception as exc:
            self.call_from_thread(self._finish_network_diagnosis, None, str(exc))

    def _finish_network_diagnosis(self, report, error: str | None) -> None:
        self._diagnostic_active = False
        try:
            self.query_one("#network-diagnose", Button).disabled = False
            self.query_one("#network-diagnose-cancel", Button).disabled = True
        except Exception:
            pass
        if error or report is None:
            self.query_one("#network-diagnosis", Static).update(
                t("network.diagnosis_failed", error=error or "unknown")
            )
            return
        self._diagnosis_report = report
        evidence = "\n".join(f"• {item.message}" for item in report.evidence[:4])
        self.query_one("#network-diagnosis", Static).update(
            f"[bold]{t(f'network.state_{report.state.value}')}[/] "
            f"({t(f'network.confidence_{report.confidence.value}')})\n"
            f"{report.summary}\n{evidence}"
        )
        if self._ping_scheduler is not None:
            from monitor.network_diagnostics import NetworkState, ProbeKind

            self._ping_scheduler.set_route_available(report.snapshot.route_present)
            https_probe = report.probe(ProbeKind.HTTPS)
            self._ping_scheduler.set_alternative_connectivity_healthy(
                report.state in {NetworkState.ONLINE, NetworkState.ONLINE_MANAGED}
                and bool(https_probe and https_probe.succeeded)
            )
        self.run_worker(
            self._show_repair_actions(report), exclusive=True, group="repair-actions"
        )

    async def _show_repair_actions(self, report) -> None:
        from monitor.network_repairs import list_repair_actions, list_repair_guidance

        actions = list_repair_actions(
            report,
            app_ca_file=(
                self._pending_app_ca_file
                or str(self._network_config.get("app_ca_file", "") or "")
                or None
            ),
        )
        container = self.query_one("#repair-actions", Grid)
        await container.remove_children()
        self._repair_actions = {}
        buttons = []
        for index, action in enumerate(actions):
            button_id = f"repair-action-{index}"
            self._repair_actions[button_id] = action
            label = action.title
            if not action.eligible and action.blocked_reason:
                label = f"{label} ({action.blocked_reason})"
            buttons.append(Button(label, id=button_id, disabled=not action.eligible))
        if buttons:
            await container.mount(*buttons)
        guidance = list_repair_guidance(report)
        if guidance:
            self._network_log(f"[dim]{guidance[0].title}: {guidance[0].explanation}[/]")

    def _confirm_repair_action(self, button_id: str) -> None:
        action = self._repair_actions.get(button_id)
        if action is None:
            return
        from cli.network_ui import RepairConfirmationScreen

        self.push_screen(
            RepairConfirmationScreen(action),
            lambda confirmed: self._on_repair_confirmed(action, confirmed),
        )

    def _on_repair_confirmed(self, action, confirmed: bool) -> None:
        if not confirmed or self._diagnosis_report is None:
            return
        self._diagnostic_cancel.clear()
        self._diagnostic_active = True
        self.query_one("#network-diagnose", Button).disabled = True
        self.query_one("#network-diagnose-cancel", Button).disabled = False
        self._execute_repair_worker(action, self._diagnosis_report)

    @work(thread=True, exclusive=True)
    def _execute_repair_worker(self, action, report) -> None:
        try:
            from monitor.network_diagnostics import (
                DiagnosticOptions,
                collect_network_snapshot,
                diagnose_network,
            )
            from monitor.network_repairs import RepairExecutor

            ca_file = getattr(action, "ca_file", None) or str(
                self._network_config.get("app_ca_file", "") or ""
            )
            executor = RepairExecutor(
                post_test=lambda: diagnose_network(
                    options=DiagnosticOptions(ca_file=ca_file or None),
                    cancel_event=self._diagnostic_cancel,
                ),
                preflight_snapshot=lambda: collect_network_snapshot(
                    timeout=2.5,
                    cancel_event=self._diagnostic_cancel,
                ),
            )
            result = executor.execute(
                action,
                report,
                confirmed=True,
                cancel_event=self._diagnostic_cancel,
            )
            self.call_from_thread(self._finish_repair, result, None)
        except Exception as exc:
            self.call_from_thread(self._finish_repair, None, str(exc))

    def _finish_repair(self, result, error: str | None) -> None:
        self._diagnostic_active = False
        self.query_one("#network-diagnose", Button).disabled = False
        self.query_one("#network-diagnose-cancel", Button).disabled = True
        if error or result is None:
            self._network_log(
                f"[red]{t('network.repair_failed', error=error or 'unknown')}[/]"
            )
            return
        color = "green" if result.succeeded else "yellow"
        self._network_log(f"[{color}]{result.action.title}: {result.message}[/]")
        if result.succeeded and result.app_ca_file:
            updated = dict(self._network_config)
            updated["app_ca_file"] = result.app_ca_file
            save_network_config(updated)
            self._network_config = load_network_config()
            self._pending_app_ca_file = ""
        if result.post_report is not None:
            self._finish_network_diagnosis(result.post_report, None)

    def _detect_gateway(self) -> None:
        self._detect_gateway_bg()

    @work(thread=True, exclusive=True, group="detect-gateway")
    def _detect_gateway_bg(self) -> None:
        from monitor.netinfo import detect_default_gateway

        detected = detect_default_gateway()
        self.call_from_thread(self._finish_detect_gateway, detected)

    def _finish_detect_gateway(self, detected: str | None) -> None:
        if detected:
            try:
                self.query_one("#net-gateway", Input).value = detected
            except Exception:
                pass
            self.notify(t("settings.net_gateway_detected", ip=detected))
        else:
            self.notify(t("settings.net_gateway_not_found"), severity="warning")

    def _save_settings(self) -> None:
        git_auto = bool(self.query_one("#git-autoupdate-switch", Switch).value)
        selected_language = self.query_one("#language-select", Select).value
        if not self._save_network_settings():
            return
        save_git_autoupdate_pref(git_auto)
        prev_language = get_language()
        lang_changed = False
        if isinstance(selected_language, str) and selected_language != prev_language:
            set_language(selected_language)
            lang_changed = True
        self.sub_title = self._default_sub_title()
        self._refresh_status_renderables()
        self.notify(t("textual.settings_saved"))
        if lang_changed:
            self.notify(t("settings.lang_restart_hint"))
        self._write_dashboard_log(t("textual.settings_saved"))

    def _save_network_settings(self) -> bool:
        """Read the network form, validate, persist and apply it."""
        cfg = dict(self._network_config)
        cfg["gateway_ip"] = self.query_one("#net-gateway", Input).value.strip()
        try:
            cfg["lag_threshold_ms"] = int(
                self.query_one("#net-threshold", Input).value or 0
            )
        except ValueError:
            self.notify(t("settings.net_invalid"), severity="error")
            return False
        if cfg["lag_threshold_ms"] <= 0:
            self.notify(t("settings.net_invalid"), severity="error")
            return False
        if not self._plans_collect_into(cfg):
            return False
        cfg["league_auto_detect"] = bool(
            self.query_one("#league-auto-switch", Switch).value
        )
        cfg["include_full_ip_exports"] = bool(
            self.query_one("#export-full-ip-switch", Switch).value
        )
        candidate_ca = self.query_one("#app-ca-file", Input).value.strip()
        active_ca = str(self._network_config.get("app_ca_file", "") or "")
        if not candidate_ca:
            cfg["app_ca_file"] = ""
            self._pending_app_ca_file = ""
        elif candidate_ca == active_ca:
            cfg["app_ca_file"] = active_ca
        else:
            # A newly supplied CA remains a non-persistent candidate until the
            # policy-aware repair confirmation validates it for app-only use.
            cfg["app_ca_file"] = active_ca
            self._pending_app_ca_file = candidate_ca
            self.notify(t("network.ca_pending_confirmation"), severity="warning")
        save_network_config(cfg)
        self._network_config = cfg
        self._apply_network_config(cfg)
        self._plans_after_save()
        self._sync_league_detector()
        return True

    def _toggle_mcp(self) -> None:
        for style, message in toggle_mcp_config():
            self._write_dashboard_log(f"[{style}]{message}[/]")
        self.query_one("#mcp-status", Label).update(
            t("mcp.status_on") if is_mcp_configured() else t("mcp.status_off")
        )
        self._refresh_status_renderables()

    def _cleanup_form_steps(self) -> dict[str, bool]:
        steps: dict[str, bool] = {}
        for key, _label_key, _default in CLEANUP_STEPS:
            steps[key] = bool(
                self.query_one(f"#{_cleanup_checkbox_id(key)}", Checkbox).value
            )
        return steps

    def _save_cleanup_preferences(self) -> dict[str, bool]:
        steps = self._cleanup_form_steps()
        save_cleanup_steps(steps)
        self._refresh_status_renderables()
        self.query_one("#cleanup-status", Label).update(t("cleanup_prefs.saved"))
        self.notify(t("cleanup_prefs.saved"))
        return steps

    def _start_cleanup(self) -> None:
        if self.cleanup_running:
            return
        steps = self._save_cleanup_preferences()
        enabled = selected_cleanup_keys(steps)
        if not enabled:
            message = t("menu.no_steps_enabled")
            self.query_one("#cleanup-status", Label).update(message)
            self.notify(message, severity="warning")
            return
        self._run_cleanup_worker(enabled)

    @work(thread=True, exclusive=True)
    def _run_cleanup_worker(self, step_keys: list[str]) -> None:
        self.call_from_thread(self._set_cleanup_running, True)

        def ui_write(line: str) -> None:
            self.call_from_thread(self._write_cleanup_log, line)

        writer = DailyLogWriter(ui_write=ui_write)
        rich_console = Console(file=writer, width=100)

        def progress(completed: int, total: int, label: str) -> None:
            self.call_from_thread(
                self._update_cleanup_progress, completed, total, label
            )

        try:
            success, failures, freed = run_cleanup_steps(
                step_keys, rich_console, progress
            )
            self.call_from_thread(self._finish_cleanup, success, failures, freed)
        except Exception as exc:
            self.call_from_thread(self._finish_cleanup, False, [str(exc)], 0.0)
        finally:
            writer.close()
            self.call_from_thread(self._set_cleanup_running, False)

    def _set_cleanup_running(self, running: bool) -> None:
        self.cleanup_running = running
        self.query_one("#run-cleanup", Button).disabled = running
        self.query_one("#save-cleanup", Button).disabled = running

    def _write_cleanup_log(self, line: str) -> None:
        self.query_one("#cleanup-log", RichLog).write(line)

    def _update_cleanup_progress(self, completed: int, total: int, label: str) -> None:
        bar = self.query_one("#cleanup-progress", ProgressBar)
        bar.total = max(total, 1)
        bar.progress = min(completed, max(total, 1))
        self.query_one("#cleanup-status", Label).update(label)

    def _finish_cleanup(
        self, success: bool, failures: list[str], freed: float = 0.0
    ) -> None:
        if success:
            message = t("textual.cleanup_success")
            severity = "information"
        else:
            detail = (
                ", ".join(failures)
                if failures
                else t("menu.error_during_cleanup", error="")
            )
            message = t("menu.error_during_cleanup", error=detail)
            severity = "error"
        self.query_one("#cleanup-status", Label).update(message)
        self._write_cleanup_log(message)
        self.notify(message, severity=severity)
        self.query_one("#cleanup-freed", Digits).update(f"{freed:.1f}")
        if success:
            self._refresh_dashboard_status()

    def _setup_network_tables(self) -> None:
        speed_table = self.query_one("#network-speed-table", DataTable)
        speed_table.cursor_type = "row"
        speed_table.add_columns(
            t("network.speed_when"),
            t("stalker.speed_provider"),
            t("stalker.speed_download"),
            t("stalker.speed_upload"),
            t("stalker.speed_ping"),
            t("network.speed_medium"),
        )

        ports_table = self.query_one("#network-ports-table", DataTable)
        ports_table.cursor_type = "row"
        ports_table.zebra_stripes = True
        ports_table.add_columns(
            t("ports.col_service"),
            t("ports.col_app"),
            t("ports.col_explain"),
            t("ports.col_exposure"),
            t("ports.col_port"),
        )

        procs_table = self.query_one("#network-procs-table", DataTable)
        procs_table.cursor_type = "row"
        procs_table.zebra_stripes = True
        procs_table.add_columns(
            t("ports.col_app"),
            t("ports.col_conns"),
            t("ports.col_ram"),
            t("stalker.pid_col"),
        )

    @staticmethod
    def _target_jitter(values: list[float]) -> float | None:
        if len(values) < 2:
            return None
        return sum(
            abs(current - previous) for previous, current in zip(values, values[1:])
        ) / (len(values) - 1)

    @staticmethod
    def _target_trend(values: list[float]) -> str:
        if len(values) < 4:
            return "—"
        width = min(5, len(values) // 2)
        previous = sum(values[-2 * width : -width]) / width
        current = sum(values[-width:]) / width
        tolerance = max(1.0, previous * 0.05)
        if current > previous + tolerance:
            return "↑"
        if current < previous - tolerance:
            return "↓"
        return "→"

    @staticmethod
    def _live_target_label(target) -> str:
        if target.category.value == "league_match":
            return f"{target.label} — {target.host}"
        if target.id == "lol_br1_api":
            return f"{target.label} — {t('network.lol_br1_short_warning')}"
        return target.label

    def _render_target_cards(self) -> None:
        if "network" not in self._hydrated_tabs:
            return
        desired: list[tuple[object, str]] = []
        snapshots = self._ping_scheduler.snapshot() if self._ping_scheduler else ()
        if snapshots:
            desired = [
                (snapshot.target, snapshot.role.value)
                for snapshot in snapshots
                if snapshot.role.value not in {"gateway", "primary"}
            ]
        else:
            try:
                from monitor.ping_targets import TargetSelection

                selection = TargetSelection.from_config(self._network_config)
                desired = [
                    (target, "secondary")
                    for target in selection.targets
                    if target.id != selection.primary_target_id
                ]
            except Exception:
                desired = []
            if self._league_target is not None:
                desired.append((self._league_target, "league"))

        # Preserve scheduler order while protecting against duplicate IDs.
        unique: list[tuple[object, str]] = []
        seen: set[str] = set()
        for target, role in desired:
            if target.id not in seen:
                seen.add(target.id)
                unique.append((target, role))

        slots = list(self.query(TargetPingCard))
        threshold = int(self._network_config.get("lag_threshold_ms", 100))
        for slot, item in zip(slots, [*unique, *([None] * len(slots))]):
            if item is None:
                slot.clear_target()
                continue
            target, role = item
            stats = self._target_stats.get(target.id)
            history = list(getattr(stats, "history", ()))
            valid = [value for value in history if value is not None]
            loss = (
                (100.0 * (len(history) - len(valid)) / len(history))
                if history
                else None
            )
            result = self._target_latest.get(target.id)
            latency = getattr(result, "latency_ms", None)
            status = getattr(getattr(result, "status", None), "value", "waiting")
            role_icon = {
                "league": "🎮 ",
                "secondary": "◈ ",
            }.get(role, "")
            jitter = self._target_jitter(valid)
            method = str(getattr(result, "method", "icmp")).upper()
            if role == "league" and self._league_endpoint is not None:
                method = "ICMP+UDP"
            minimum = "—" if not valid else f"{min(valid):.0f}"
            average = "—" if not valid else f"{sum(valid) / len(valid):.0f}"
            maximum = "—" if not valid else f"{max(valid):.0f}"
            jitter_text = "—" if jitter is None else f"{jitter:.0f}"
            loss_text = "—" if loss is None else f"{loss:.0f}%"
            trend = self._target_trend(valid)
            statistics = (
                f"{t('network.col_min')} {minimum} · "
                f"{t('network.col_avg')} {average} · "
                f"{t('network.col_max')} {maximum}\n"
                f"{t('network.col_jitter')} {jitter_text} · "
                f"{t('network.col_loss')} {loss_text} · {trend}"
            )
            if latency is None:
                color_class = (
                    "ping-warn"
                    if status in {"waiting", "icmp_filtered"}
                    else "ping-timeout"
                )
            elif latency > threshold:
                color_class = "ping-bad"
            elif latency > threshold * 0.7:
                color_class = "ping-warn"
            else:
                color_class = "ping-ok"
            status_label = (
                t("network.status_waiting")
                if status == "waiting"
                else t(f"network.ping_status_{status}")
            )
            slot.update_view(
                target_id=target.id,
                title=f"{role_icon}{self._live_target_label(target)}",
                latency=latency,
                method_status=f"{method} · {status_label}",
                history=valid,
                statistics=statistics,
                color_class=color_class,
            )

    def _friendly_process(self, name: str) -> Text:
        """Translate the scanner's raw process labels for display."""
        if not name or name == "N/A":
            return Text(t("scanner.unknown"), style="dim")
        if name == "Acesso Negado":
            return Text(t("scanner.access_denied"), style="dim")
        return Text(name, style="green")

    def _render_ports_table(self, scan_state) -> None:
        """Render the lay-friendly ports view: service, app, what-it-does,
        visibility chip and the raw port/proto. Exposed ports float to the top."""
        from monitor.port_catalog import classify_exposure, describe_port, is_exposed

        table = self.query_one("#network-ports-table", DataTable)
        table.clear()
        ports = list(scan_state.listening_tcp) + list(scan_state.listening_udp)

        def sort_key(p):
            label_key, _ = describe_port(p.porta, p.protocolo)
            unknown = label_key in ("port.unknown", "port.ephemeral")
            return (not is_exposed(p.endereco), unknown, p.porta)

        ports.sort(key=sort_key)
        for p in ports[:50]:
            label_key, expl_key = describe_port(p.porta, p.protocolo)
            chip_key, color = classify_exposure(p.endereco)
            table.add_row(
                Text(t(label_key, porta=p.porta), style="bold"),
                self._friendly_process(p.processo),
                Text(t(expl_key), style="dim"),
                Text(t(chip_key), style=color),
                Text(f"{p.porta}/{p.protocolo}", style="dim"),
            )
        self.query_one("#network-ports-summary", Label).update(
            build_ports_summary(scan_state)
        )

    def _render_procs_table(self, procs) -> None:
        """Render the merged processes view: active connections (live every tick)
        enriched with RAM from the latest port scan, matched by process name."""
        table = self.query_one("#network-procs-table", DataTable)
        table.clear()
        ram_by_name = {
            pc.nome: pc.memoria_mb
            for pc in self._last_top_connections
            if pc.memoria_mb > 0
        }
        for pid, name, raw in procs:
            conns = raw // (1024 * 1024)
            ram = ram_by_name.get(name)
            ram_str = f"{ram:.0f} MB" if ram else "—"
            table.add_row(self._friendly_process(name), str(conns), ram_str, str(pid))

    # ------------------------------------------------------------------ #
    # Network Stalker tab                                                 #
    # ------------------------------------------------------------------ #
    def _start_network(self) -> None:
        if self.network_running:
            return
        from monitor.network_history import NetworkSessionHistory
        from monitor.ping_scheduler import PingScheduler
        from monitor.ping_targets import (
            PingTarget,
            TargetCategory,
            TargetSelection,
        )
        from monitor.stalker import PingStats

        selection = TargetSelection.from_config(self._network_config)
        if not selection.targets:
            self.notify(t("network.choose_one_target"), severity="warning")
            self._open_target_picker(onboarding=True)
            return

        self._net_local_stats = PingStats()
        self._net_external_stats = PingStats()
        self._target_stats = {target.id: PingStats() for target in selection.targets}
        self._target_latest = {}
        self._target_map = {target.id: target for target in selection.targets}
        self._primary_target_id = selection.primary_target_id
        self._network_history = NetworkSessionHistory()
        gateway = None
        gateway_host = str(self._network_config.get("gateway_ip", "") or "").strip()
        if gateway_host:
            try:
                gateway = PingTarget(
                    "gateway",
                    t("stalker.graph_gateway"),
                    gateway_host,
                    TargetCategory.GATEWAY,
                    ephemeral=True,
                )
                self._target_map[gateway.id] = gateway
                self._target_stats[gateway.id] = self._net_local_stats
            except ValueError:
                gateway = None
        self._target_stats[selection.primary_target_id] = self._net_external_stats
        self._ping_scheduler = PingScheduler()
        self._ping_scheduler.configure(selection, gateway_target=gateway)
        self._ping_scheduler.set_route_available(gateway is not None)
        self._net_pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="net-aux")
        self._network_tick = 0
        self._force_scan = False
        self._last_top_connections = []
        self._outage_notified = False
        self._quality_aggregator = None
        self._health_streak_s = 0.0
        stop_event = threading.Event()
        self._network_stop = stop_event
        self._network_run_generation += 1
        run_generation = self._network_run_generation
        self._set_network_running(True)
        self._ping_scheduler.start(
            lambda result: self.call_from_thread(
                self._accept_ping_result, result, run_generation
            )
        )
        if selection.league_auto_detect and not termux_env.is_android():
            from monitor.league_detector import LeagueMatchDetector

            self._league_detector_generation += 1
            detector_generation = self._league_detector_generation
            self._league_detector = LeagueMatchDetector()
            self._league_detector.start(
                lambda result: self.call_from_thread(
                    self._accept_league_detection,
                    result,
                    run_generation,
                    detector_generation,
                )
            )
        self._run_network_worker(stop_event, run_generation, self._net_pool)

    def _stop_network(self) -> None:
        self._network_run_generation += 1
        self._league_detector_generation += 1
        self._network_stop.set()
        try:
            self._contract_flush_quality()
        except Exception:
            pass
        scheduler, self._ping_scheduler = self._ping_scheduler, None
        if scheduler is not None:
            scheduler.stop(wait=False)
        detector, self._league_detector = self._league_detector, None
        if detector is not None:
            detector.stop(wait=False)
        self._set_network_running(False)

    def _reconfigure_ping_scheduler(self) -> None:
        if self._ping_scheduler is None:
            return
        from monitor.ping_targets import PingTarget, TargetCategory, TargetSelection
        from monitor.stalker import PingStats

        selection = TargetSelection.from_config(self._network_config)
        if not selection.targets:
            self._stop_network()
            return
        gateway = None
        gateway_host = str(self._network_config.get("gateway_ip", "") or "").strip()
        if gateway_host:
            try:
                gateway = PingTarget(
                    "gateway",
                    t("stalker.graph_gateway"),
                    gateway_host,
                    TargetCategory.GATEWAY,
                    ephemeral=True,
                )
            except ValueError:
                gateway = None
        self._target_map = {target.id: target for target in selection.targets}
        if gateway is not None:
            self._target_map[gateway.id] = gateway
        if self._league_target is not None:
            self._target_map[self._league_target.id] = self._league_target
        for target_id in self._target_map:
            self._target_stats.setdefault(target_id, PingStats())
        self._primary_target_id = selection.primary_target_id
        self._ping_scheduler.configure(
            selection,
            gateway_target=gateway,
            league_target=self._league_target,
        )
        self._render_target_cards()

    def _sync_league_detector(self) -> None:
        if not self.network_running:
            return
        enabled = (not termux_env.is_android()) and bool(
            self._network_config.get("league_auto_detect", True)
        )
        if enabled and self._league_detector is None:
            from monitor.league_detector import LeagueMatchDetector

            run_generation = self._network_run_generation
            self._league_detector_generation += 1
            detector_generation = self._league_detector_generation
            self._league_detector = LeagueMatchDetector()
            self._league_detector.start(
                lambda result: self.call_from_thread(
                    self._accept_league_detection,
                    result,
                    run_generation,
                    detector_generation,
                )
            )
        elif not enabled and self._league_detector is not None:
            self._league_detector_generation += 1
            self._league_detector.stop(wait=False)
            self._league_detector = None
            self._league_endpoint = None
            self._league_target = None
            self._reconfigure_ping_scheduler()

    def _set_network_running(self, running: bool) -> None:
        self.network_running = running
        try:
            self.query_one("#network-start", Button).disabled = running
            self.query_one("#network-stop", Button).disabled = not running
            self.query_one("#network-status", Label).update(
                t("textual.network_monitoring") if running else t("textual.network_idle")
            )
        except Exception:
            pass

    @staticmethod
    def _ping_status_class(ms, threshold: int) -> str:
        if ms is None:
            return "ping-timeout"
        if ms > threshold:
            return "ping-bad"
        if ms > threshold * 0.7:
            return "ping-warn"
        return "ping-ok"

    @work(thread=True, exclusive=False)
    def _run_network_worker(
        self,
        stop_event: threading.Event,
        run_generation: int,
        pool: ThreadPoolExecutor | None,
    ) -> None:
        import monitor.stalker as stalker_mod
        from monitor.stalker import config as stalker_config
        from monitor.port_scanner import run_full_scan

        self.call_from_thread(
            self._network_log, f"[dim]{t('stalker.monitoring_started')}[/]"
        )

        try:
            while not stop_event.is_set():
                f_procs = pool.submit(stalker_mod.get_top_network_hogs)
                self._network_tick += 1
                do_scan = (
                    self._network_tick % stalker_config.port_scan_interval == 0
                    or self._force_scan
                )
                self._force_scan = False
                f_scan = pool.submit(run_full_scan) if do_scan else None

                procs = self._future_result(f_procs) or []

                scan_state = None
                if f_scan is not None:
                    try:
                        scan_state = f_scan.result()
                        self._net_scan_failed = False
                    except Exception as exc:
                        # Surface the failure once (not every cycle) so a broken
                        # scan does not look like a silently empty ports table.
                        if not self._net_scan_failed:
                            self._net_scan_failed = True
                            self.call_from_thread(
                                self._network_log,
                                f"[yellow]{t('stalker.port_scan_error', error=exc)}[/]",
                            )

                try:
                    import monitor.speed_tester as speed_module

                    speed_snapshot = (
                        speed_module.speed_tester.get_stats_snapshot()
                        if speed_module.speed_tester is not None
                        else {}
                    )
                except Exception:
                    speed_snapshot = {}

                self.call_from_thread(
                    self._render_auxiliary_network,
                    procs,
                    scan_state,
                    speed_snapshot,
                )
                stop_event.wait(timeout=stalker_config.interval)
        finally:
            if pool is not None:
                pool.shutdown(wait=False)
            self.call_from_thread(self._on_network_worker_exit, run_generation)

    def _on_network_worker_exit(self, run_generation: int) -> None:
        if run_generation == self._network_run_generation and self.network_running:
            self._set_network_running(False)

    @staticmethod
    def _future_result(future):
        try:
            return future.result()
        except Exception:
            return None

    def _accept_ping_result(self, result, run_generation: int | None = None) -> None:
        """Consume one generation-checked scheduler result on the UI thread."""
        if not self.network_running or (
            run_generation is not None
            and run_generation != self._network_run_generation
        ):
            return
        from monitor.ping_targets import PingStatus

        target = self._target_map.get(result.target_id)
        if target is None:
            return
        self._target_latest[result.target_id] = result
        stats = self._target_stats.get(result.target_id)
        value = result.latency_ms if result.status is PingStatus.SUCCESS else None
        if stats is not None:
            stats.add(value)

        endpoint = (
            self._league_endpoint
            if result.target_id.startswith("league_match_")
            else None
        )
        if self._network_history is not None:
            self._network_history.add_result(
                result,
                target,
                remote_port=getattr(endpoint, "port", None),
                session_id=getattr(endpoint, "session_id", None),
            )

        try:
            import monitor.stalker as stalker_mod

            if result.target_id == "gateway":
                stalker_mod.local_stats.add(value)
            elif result.target_id == self._primary_target_id:
                stalker_mod.external_stats.add(value)
                gateway_result = self._target_latest.get("gateway")
                stalker_mod.record_ping_sample(
                    datetime.datetime.now(),
                    getattr(gateway_result, "latency_ms", None),
                    value,
                )
        except Exception:
            pass

        speed_snapshot = {}
        try:
            import monitor.speed_tester as speed_module

            if speed_module.speed_tester is not None:
                speed_snapshot = speed_module.speed_tester.get_stats_snapshot()
        except Exception:
            pass

        threshold = int(self._network_config.get("lag_threshold_ms", 100))
        compliant, best_down = self._speed_compliance(speed_snapshot)
        primary_result = self._target_latest.get(self._primary_target_id or "")
        primary_history = list(self._net_external_stats.history)
        if getattr(primary_result, "status", None) is PingStatus.ICMP_FILTERED:
            primary_history = [item for item in primary_history if item is not None]
        score, tier, color = compute_health_score(
            list(self._net_local_stats.history),
            primary_history,
            threshold,
            compliant,
        )
        primary_ms = getattr(primary_result, "latency_ms", None)
        ok = primary_ms is not None and primary_ms <= threshold
        if result.target_id == self._primary_target_id:
            self._health_streak_s = (self._health_streak_s + 1.0) if ok else 0.0
            if result.status not in {PingStatus.CANCELLED, PingStatus.ICMP_FILTERED}:
                gateway_result = self._target_latest.get("gateway")
                self._contract_observe_ping(
                    value,
                    None
                    if gateway_result is None
                    else getattr(gateway_result, "latency_ms", None) is not None,
                    target.label,
                )
        streak_s = self._health_streak_s
        health = {
            "score": score,
            "tier": tier,
            "color": color,
            "streak_s": streak_s,
            "ping": primary_ms,
            "best_down": best_down,
            "compliant": compliant,
            "monitor_s": 1.0,
        }
        if result.target_id in {"gateway", self._primary_target_id}:
            if result.status is PingStatus.ICMP_FILTERED:
                self._network_log(f"[yellow]{t('network.icmp_filtered')}[/]")
            elif value is not None and value > threshold:
                self._network_log(f"[yellow]{t('stalker.alert_ext_lag', ms=value)}[/]")
        self._render_ping_update(
            health,
            speed_snapshot,
            record=result.target_id == self._primary_target_id,
        )

    def _render_ping_update(
        self, health: dict, speed_snapshot: dict, *, record: bool = True
    ) -> None:
        if record:
            self._score_hist.append(float(health.get("score", 0)))
        if self._active_tab != "network":
            return
        self._render_health_card(health)
        gateway_result = self._target_latest.get("gateway")
        self._render_ping_card(
            "gateway",
            getattr(gateway_result, "latency_ms", None),
            self._net_local_stats,
            int(self._network_config.get("lag_threshold_ms", 100)),
        )
        self._render_target_detail_card()
        self._render_target_cards()
        self._render_speed_table(speed_snapshot)

    def _render_target_detail_card(self) -> None:
        if "network" not in self._hydrated_tabs:
            return
        # This card is permanently the selected primary. Secondary and League
        # targets have independent cards and must never replace it.
        target_id = self._primary_target_id
        target = self._target_map.get(target_id or "")
        stats = self._target_stats.get(target_id or "")
        if target is None or stats is None:
            return
        result = self._target_latest.get(target_id or "")
        self.query_one("#external-title", Label).update(self._live_target_label(target))
        self._render_ping_card(
            "external",
            getattr(result, "latency_ms", None),
            stats,
            int(self._network_config.get("lag_threshold_ms", 100)),
        )

    def _accept_league_detection(
        self,
        result,
        run_generation: int | None = None,
        detector_generation: int | None = None,
    ) -> None:
        if (
            run_generation is not None
            and run_generation != self._network_run_generation
        ):
            return
        if detector_generation is not None and (
            detector_generation != self._league_detector_generation
            or not bool(self._network_config.get("league_auto_detect", True))
        ):
            return
        from monitor.league_detector import LeagueDetectorState

        self._league_detection_state = result.state.value
        endpoint = result.endpoint
        if result.state is LeagueDetectorState.ENDED or (
            endpoint is None
            and result.state
            in {
                LeagueDetectorState.ACTIVE_PENDING,
                LeagueDetectorState.AMBIGUOUS,
                LeagueDetectorState.PERMISSION_DENIED,
            }
        ):
            had_target = self._league_target is not None
            self._league_endpoint = None
            self._league_target = None
            if had_target:
                self._reconfigure_ping_scheduler()
        elif endpoint is not None:
            target = endpoint.to_ping_target()
            if self._league_target != target:
                self._league_endpoint = endpoint
                self._league_target = target
                self._reconfigure_ping_scheduler()
        if "network" in self._hydrated_tabs:
            detail = result.detail or result.state.value
            prefix = (
                "[yellow]"
                if result.state
                in {
                    LeagueDetectorState.PERMISSION_DENIED,
                    LeagueDetectorState.AMBIGUOUS,
                }
                else "[dim]"
            )
            self._network_log(f"{prefix}League: {detail}[/]")
            self._render_target_cards()

    def _render_auxiliary_network(self, procs, scan_state, speed_snapshot) -> None:
        if scan_state is not None:
            self._last_top_connections = list(scan_state.top_connections)
        if self._active_tab != "network":
            return
        if scan_state is not None:
            self._render_ports_table(scan_state)
        self._render_procs_table(procs)
        self._render_speed_table(speed_snapshot or {})

    @staticmethod
    def _apply_status_class(widgets, cls: str) -> None:
        """Swap the ping-status colour class on a set of widgets."""
        for widget in widgets:
            widget.remove_class("ping-ok", "ping-warn", "ping-bad", "ping-timeout")
            widget.add_class(cls)

    def _render_ping_card(self, prefix: str, ms, stats, threshold: int) -> None:
        digits = self.query_one(f"#{prefix}-digits", Digits)
        spark = self.query_one(f"#{prefix}-spark", Sparkline)
        value = self.query_one(f"#{prefix}-value", Label)
        digits.update("--" if ms is None else f"{ms:.0f}")
        value.update("--" if ms is None else f"{ms:.0f} ms")
        spark.data = [v if v is not None else 0.0 for v in stats.history]

        has_data = stats.min_ms is not None
        self.query_one(f"#{prefix}-stats", Label).update(
            t(
                "textual.network_card_stats",
                min=f"{stats.min_ms:.0f}" if has_data else "--",
                avg=f"{stats.avg_ms:.0f}" if has_data else "--",
                max=f"{stats.max_ms:.0f}" if has_data else "--",
                threshold=threshold,
            )
        )

        self._apply_status_class(
            (digits, spark, value), self._ping_status_class(ms, threshold)
        )

    @staticmethod
    def _speed_compliance(snapshot: dict) -> tuple[bool | None, float]:
        """Return (ANATEL-compliant?, best download Mbps) from a speed snapshot."""
        results = (snapshot or {}).get("results_by_provider", {})
        if not results:
            return None, 0.0
        min_down, min_up = anatel_minimums()
        best_down = 0.0
        valid_samples: list[tuple[float, float]] = []
        for result in results.values():
            try:
                down = float(result.download_mbps)
                up = float(result.upload_mbps)
            except (ValueError, TypeError, AttributeError):
                continue
            best_down = max(best_down, down)
            valid_samples.append((down, up))
        if min_down <= 0 and min_up <= 0:
            return None, best_down
        if not valid_samples:
            return None, 0.0
        compliant = False
        for down, up in valid_samples:
            down_ok = min_down <= 0 or down >= min_down
            # Providers that do not measure upload report 0; ignore up == 0.
            up_ok = min_up <= 0 or up <= 0 or up >= min_up
            if down_ok and up_ok:
                compliant = True
        return compliant, best_down

    def _render_health_card(self, health: dict) -> None:
        digits = self.query_one("#health-digits", Digits)
        score = int(health.get("score", 0))
        tier = str(health.get("tier", "—"))
        color = str(health.get("color", "dim"))
        digits.update(str(score))
        health_value = self.query_one("#health-value", Label)
        health_value.update(f"{score} · {tier}")
        self.query_one("#health-spark", Sparkline).data = list(self._score_hist) or [
            0.0
        ]
        self.query_one("#health-tier", Label).update(
            Text(f"{tier}", style=f"bold {color}")
        )

        streak_s = float(health.get("streak_s", 0.0))
        self.query_one("#health-streak", Label).update(
            t("game.streak", time=format_duration(streak_s))
        )

        cls = "ping-ok" if score >= 75 else "ping-warn" if score >= 45 else "ping-bad"
        self._apply_status_class(
            (digits, self.query_one("#health-spark", Sparkline), health_value), cls
        )

    def _render_speed_table(self, snapshot: dict) -> None:
        """Histórico de medições do plano ativo (manuais, automáticas e do cron)."""
        table = self.query_one("#network-speed-table", DataTable)
        table.clear()

        # Referência: `percentual_minimo`% da velocidade do plano (0 = sem referência).
        min_down, min_up = anatel_minimums()

        if snapshot.get("is_testing"):
            current = str(snapshot.get("current_provider", "") or "...")[:14]
            phase = snapshot.get("progress_phase", "")
            progress = snapshot.get("progress_mbps", 0.0) or 0.0
            now_label = t("network.speed_now")
            if phase == "download" and progress > 0:
                table.add_row(
                    now_label,
                    current,
                    f"{progress:.0f} Mbps",
                    t("stalker.speed_downloading"),
                    "...",
                    "",
                )
            elif phase == "upload":
                table.add_row(
                    now_label, current, "ok", t("stalker.speed_uploading"), "...", ""
                )
            else:
                table.add_row(
                    now_label, current, t("stalker.speed_connecting"), "...", "...", ""
                )

        samples = self._speed_history_samples()
        for sample in samples[:40]:
            # Medição que não vale para o contrato (ex.: Wi-Fi) fica sem veredito.
            counted = self._speed_sample_counts(sample)
            down = Text(
                f"{sample.down_mbps:.0f} Mbps",
                style="dim"
                if not counted
                else ""
                if min_down <= 0
                else ("green" if sample.down_mbps >= min_down else "bold red"),
            )
            if sample.up_mbps > 0:
                up = Text(
                    f"{sample.up_mbps:.0f} Mbps",
                    style="dim"
                    if not counted
                    else ""
                    if min_up <= 0
                    else ("green" if sample.up_mbps >= min_up else "bold red"),
                )
            else:
                up = Text("—", style="dim")  # upload não medido pelo provedor
            ping = f"{sample.ping_ms:.0f} ms" if sample.ping_ms > 0 else "—"
            table.add_row(
                sample.timestamp.strftime("%d/%m %H:%M"),
                (sample.provider or "—")[:14],
                down,
                up,
                ping,
                self._speed_medium_label(sample),
            )

        if not samples and not snapshot.get("is_testing"):
            error = snapshot.get("last_error")
            if error:
                table.add_row("-", "-", Text(str(error)[:24], style="red"), "-", "-", "")
            else:
                table.add_row("...", "...", t("stalker.speed_waiting"), "...", "...", "")
        try:
            self.query_one("#network-speed-summary", Label).update(
                self._speed_summary_text(samples)
            )
        except Exception:
            pass

    def _start_speed_test(self) -> None:
        button = self.query_one("#network-speed-start", Button)
        if button.disabled or self._speed_test_active:
            return
        try:
            from monitor.speed_tester import get_speed_tester

            tester = get_speed_tester()
            if not tester.prepare_single_test():
                return
        except Exception as exc:
            self._network_log(f"[yellow]{exc}[/]")
            return
        self._speed_test_active = True
        button.disabled = True
        self.query_one("#network-speed-cancel", Button).disabled = False
        self._network_log(f"[cyan]{t('network.speed_started')}[/]")
        self._run_speed_test_once(prepared=True)

    def _cancel_speed_test(self) -> None:
        if not self._speed_test_active:
            return
        try:
            from monitor.speed_tester import get_speed_tester

            get_speed_tester().cancel_current_test()
        except Exception:
            pass
        self.query_one("#network-speed-cancel", Button).disabled = True
        self._network_log(f"[yellow]{t('network.speed_cancelling')}[/]")

    @work(thread=True, exclusive=True)
    def _run_speed_test_once(self, *, prepared: bool = False) -> None:
        try:
            from monitor.speed_tester import get_speed_tester

            tester = get_speed_tester()
            result = tester.run_once(prepared=prepared)
            snapshot = tester.get_stats_snapshot()
            self.call_from_thread(self._finish_speed_test, result, snapshot, None)
        except Exception as exc:
            self.call_from_thread(self._finish_speed_test, None, {}, str(exc))

    def _finish_speed_test(self, result, snapshot: dict, error: str | None) -> None:
        self._speed_test_active = False
        try:
            self.query_one("#network-speed-start", Button).disabled = False
            self.query_one("#network-speed-cancel", Button).disabled = True
        except Exception:
            pass
        if result is not None:
            self._record_speed_result(result)  # antes de redesenhar o histórico
            self._refresh_contract_panel()
        self._render_speed_table(snapshot)
        if result is not None:
            self._network_log(
                f"[green]{t('network.speed_finished', provider=result.provider_name)}[/]"
            )
        else:
            detail = error or snapshot.get("last_error") or t("network.speed_failed")
            self._network_log(f"[yellow]{detail}[/]")

    def _export_network_report(self) -> None:
        """Gera o laudo de conformidade (PDF) e o CSV de ping por destino."""
        if not termux_env.is_android():
            from cli.network_ui import ExportDestinationScreen

            self.push_screen(ExportDestinationScreen(), self._on_export_destination)
            return
        self._execute_network_export(output_dir=None)

    def _on_export_destination(self, destination: Path | None) -> None:
        if destination is None:
            return
        save_export_dir_pref(str(destination))
        self._execute_network_export(output_dir=destination)

    def _execute_network_export(self, output_dir: Path | None = None) -> None:
        import monitor.stalker as stalker_mod
        from monitor import data_usage, outage_log, tickets

        self._contract_flush_quality()
        full_ips = bool(self._network_config.get("include_full_ip_exports", False))
        has_ping = self._network_history is not None and bool(
            self._network_history.snapshot()
        )
        self._refresh_active_plan()
        profile = self._active_profile
        pid = profile.id if profile is not None else None
        session_samples = data_usage.samples_for_report(profile)
        has_persisted = bool(
            session_samples
            or outage_log.load_quality_samples(profile_id=pid)
            or outage_log.load_outages(profile_id=pid)
            or (
                profile is not None
                and (tickets.load_tickets(profile_id=profile.id) or profile.has_quota)
            )
        )
        consumer = load_consumer_info()
        network_kind = (
            self._active_network.kind.value if self._active_network is not None else ""
        )
        stalker_mod.set_report_context(
            target_rows=self._network_history.summary_rows(include_full_ips=full_ips)
            if has_ping
            else [],
            usage_bytes=self._mobile_usage_bytes,
            has_data=has_ping or has_persisted,
            link_mbps=self._wired_link_mbps(),
            session_samples=session_samples,
            network_kind=network_kind,
            consumer_name=consumer["name"],
            consumer_document=consumer["document"],
        )
        message = stalker_mod.export_combined_report(output_dir=output_dir)
        if not stalker_mod.is_export_running():
            self.notify(message, severity="warning")
            return
        self._last_export_path = None
        self._network_log(f"[cyan]{t('network.export_started')}[/]")
        if has_ping:
            self._run_network_export(output_dir=output_dir)
        if self._export_poll_timer is not None:
            self._export_poll_timer.stop()
        self._export_poll_timer = self.set_interval(0.5, self._poll_export_status)

    @work(thread=True, exclusive=True)
    def _run_network_export(self, output_dir: Path | None = None) -> None:
        """CSV detalhado por destino; o PDF sai pelo laudo de conformidade."""
        try:
            stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            base_dir = Path(output_dir) if output_dir is not None else Path("exports")
            csv_path = self._network_history.export_csv(
                base_dir / f"ping_targets_{stamp}.csv",
                include_full_ips=bool(
                    self._network_config.get("include_full_ip_exports", False)
                ),
            )
            self.call_from_thread(self._finish_network_export, (csv_path, None), None)
        except Exception as exc:
            self.call_from_thread(self._finish_network_export, None, str(exc))

    def _finish_network_export(self, paths, error: str | None) -> None:
        if error:
            message = t("network.export_failed", error=error)
            self._network_log(f"[red]{message}[/]")
            self.notify(message, severity="error")
            return
        csv_path, pdf_path = paths
        current = self._last_export_path
        if pdf_path is not None or current is None or current.suffix != ".pdf":
            # Não troca o PDF do laudo (se já pronto) pelo CSV no "Compartilhar".
            self._last_export_path = Path(pdf_path or csv_path)
        if pdf_path is None:
            self._network_log(f"[green]{t('network.export_csv_finished', csv=str(csv_path))}[/]")
            self._publish_exports([Path(csv_path)])
            return
        message = t("network.export_finished", csv=str(csv_path), pdf=str(pdf_path))
        self._network_log(f"[green]{message}[/]")
        self.notify(message)

    def _share_network_report(self) -> None:
        target = self._last_export_path
        if target is None or not Path(target).exists():
            self.notify(t("network.share_empty"), severity="warning")
            return
        self._share_network_report_bg(Path(target))

    @work(thread=True, exclusive=True, group="share-report")
    def _share_network_report_bg(self, target: Path) -> None:
        if termux_env.is_termux():
            ok = termux_env.share_file(target, title="Varedura")
        else:
            ok = termux_env.open_file_or_url(str(target))
        self.call_from_thread(self._finish_share_network_report, target, ok)

    def _finish_share_network_report(self, target: Path, ok: bool) -> None:
        if ok:
            self.notify(t("network.shared_ok", path=str(target)))
        else:
            self.notify(
                t("network.export_failed", error="share unavailable"), severity="warning"
            )

    def _poll_export_status(self) -> None:
        from monitor.stalker import get_export_status, get_last_export_path

        status = get_export_status()
        if not status:
            return
        if self._export_poll_timer is not None:
            self._export_poll_timer.stop()
            self._export_poll_timer = None
        pdf_path = get_last_export_path()
        if pdf_path:
            self._last_export_path = Path(pdf_path)
        self._network_log(status)
        self.notify(status)
        if pdf_path:
            # Os CSVs do laudo saem com o mesmo carimbo de tempo do PDF.
            stamp = Path(pdf_path).stem.removeprefix("relatorio_formal_")
            extras = sorted(Path(pdf_path).parent.glob(f"*_history_{stamp}.csv"))
            self._publish_exports([Path(pdf_path), *extras], open_first=True)

    @work(thread=True, exclusive=False, group="export-publish")
    def _publish_exports(self, paths: list[Path], open_first: bool = False) -> None:
        """Android: copia os relatórios para Documentos/Varedura; abre o PDF ao concluir."""
        published: list[Path | None] = []
        if termux_env.is_android():
            published = [termux_env.publish_export(path) for path in paths]
            done = [item for item in published if item is not None]
            if done:
                message = t(
                    "network.export_published", count=len(done), folder=str(done[0].parent)
                )
                self.call_from_thread(self._network_log, f"[green]{message}[/]")
                self.call_from_thread(self.notify, message)
            else:
                should_request = False
                with self._storage_access_lock:
                    if not self._storage_access_requested:
                        self._storage_access_requested = True
                        should_request = True
                if should_request:
                    termux_env.request_storage_access()
                    self.call_from_thread(
                        self.notify,
                        t("network.export_storage_hint"),
                        severity="warning",
                        timeout=12,
                    )
        if open_first and paths:
            target = (published[0] if published else None) or paths[0]
            termux_env.open_file_or_url(str(target))

    def _network_log(self, message) -> None:
        self.query_one("#network-log", RichLog).write(message)

    def _refresh_status_renderables(self) -> None:
        git_auto = load_git_autoupdate_pref()
        language = get_language()
        self._refresh_dashboard_status()
        if "settings" in self._hydrated_tabs:
            try:
                self.query_one("#settings-status", RichRenderable).update(
                    build_settings_status_table(language, git_autoupdate=git_auto)
                )
            except Exception:
                pass
        if "docker" in self._hydrated_tabs:
            try:
                self.query_one("#cleanup-summary", RichRenderable).update(
                    build_cleanup_status_panel(get_cleanup_steps())
                )
            except Exception:
                pass

    def _write_dashboard_log(self, message) -> None:
        self.query_one("#dashboard-log", RichLog).write(message)


def run_textual_app() -> None:
    """Run the Textual app."""
    VareduraTextualApp().run()
