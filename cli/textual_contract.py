"""Painel "Contrato" da aba Rede: adaptador Textual do view-model.

Toda a regra vive em ``monitor/contract_compliance.py`` e o texto pronto em
``monitor/contract_view.py``; aqui só se desenha ``ContractPanelState`` e se
encaminham as ações (registrar chamado, abrir o WhatsApp da operadora).
"""

from __future__ import annotations

import datetime
import time

from textual import work
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.markup import escape
from textual.widgets import Button, DataTable, Label, Static

from i18n import t
from varedura import termux_env

CONTRACT_CSS = """
#contract-pane { height: auto; }
#contract-overall { width: 100%; height: auto; padding: 0 1; text-style: bold; }
#contract-overall.st-ok { color: $success; }
#contract-overall.st-below { color: $error; }
#contract-overall.st-warn, #contract-overall.st-pending { color: $warning; }
#contract-overall.st-no_data, #contract-overall.st-info { color: $text-muted; }
#contract-subtitle, #contract-notes {
    color: $text-muted; width: 100%; height: auto; padding: 0 1;
}
#contract-rows, #contract-outages, #contract-adapters {
    height: auto; padding: 0 1; margin-top: 1;
}
#contract-tickets-table { height: auto; max-height: 12; }
"""

# Situação lógica -> variável de cor do tema (nunca cor fixa).
_STATUS_COLOR = {
    "ok": "$success",
    "below": "$error",
    "warn": "$warning",
    "pending": "$warning",
    "no_data": "$text-muted",
    "info": "$primary",
}
_STATUSES = tuple(_STATUS_COLOR)
OUTAGE_NOTIFY_COOLDOWN = 300.0


class ContractMixin:
    """Conformidade contratual do plano ativo na aba Rede."""

    def _init_contract_state(self) -> None:
        self._contract_evidence = None
        self._contract_ticket_ids: list[str] = []
        self._quality_aggregator = None
        self._outage_notified = False
        self._last_outage_notif_ts = 0.0

    # -- layout --------------------------------------------------------------
    def _compose_contract_tab(self) -> ComposeResult:
        with Vertical(id="contract-pane"):
            with Horizontal(classes="button-row"):
                yield Button(t("contract.btn_refresh"), id="contract-refresh")
                yield Button(t("contract.btn_whatsapp"), id="contract-whatsapp")
                yield Button(t("contract.btn_ticket"), id="contract-ticket")
            yield Label(t("contract.loading"), id="contract-overall")
            yield Label("", id="contract-subtitle")
            yield Static("", id="contract-adapters")
            yield Static("", id="contract-rows")
            yield Static("", id="contract-notes")
            yield Static("", id="contract-outages")
            yield Label(t("contract.tickets_title"), classes="section-title")
            yield DataTable(id="contract-tickets-table")
            with Horizontal(classes="button-row"):
                yield Button(t("contract.btn_ticket_resolve"), id="contract-ticket-resolve")
                yield Button(
                    t("contract.btn_ticket_delete"),
                    id="contract-ticket-delete",
                    variant="error",
                )

    def _setup_contract_table(self) -> None:
        table = self.query_one("#contract-tickets-table", DataTable)
        table.cursor_type = "row"
        table.add_columns(
            t("contract.ticket_col_when"),
            t("contract.ticket_channel"),
            t("contract.ticket_protocol"),
            t("contract.ticket_col_status"),
            t("contract.ticket_reason"),
        )

    # -- dados ---------------------------------------------------------------
    def _refresh_contract_panel(self) -> None:
        """Recarrega as evidências em segundo plano (lê arquivos do usuário)."""
        if "network" not in getattr(self, "_hydrated_tabs", ()):
            return
        self._load_contract_bg()

    @work(thread=True, exclusive=True, group="contract-panel")
    def _load_contract_bg(self) -> None:
        from monitor.contract_view import build_contract_panel, build_report
        from monitor.netinfo import list_network_adapters

        profile = self._active_profile
        network = self._active_network
        try:
            evidence = build_report(
                profile,
                usage_bytes=self._mobile_usage_bytes,
                link_mbps=self._wired_link_mbps(),
            )
            state = build_contract_panel(
                profile,
                evidence.report,
                current_medium=network.kind.value if network is not None else "",
                adapters=list_network_adapters(),
            )
        except Exception as exc:  # arquivo corrompido etc.: o painel não derruba a aba
            self.call_from_thread(self._render_contract_error, str(exc)[:120])
            return
        self.call_from_thread(self._render_contract, state, evidence)

    def _wired_link_mbps(self) -> float:
        """Velocidade do link só quando a rede ativa é cabeada (senão 0)."""
        network = self._active_network
        if network is None or network.kind.value != "ethernet":
            return 0.0
        return float(getattr(network, "link_mbps", 0.0) or 0.0)

    def _render_contract_error(self, message: str) -> None:
        try:
            self.query_one("#contract-overall", Label).update(
                t("contract.load_failed", error=message)
            )
        except Exception:
            pass

    def _render_contract(self, state, evidence) -> None:
        from monitor.contract_view import outage_lines

        self._contract_evidence = evidence
        try:
            overall = self.query_one("#contract-overall", Label)
        except Exception:
            return  # aba ainda não montada
        overall.remove_class(*(f"st-{name}" for name in _STATUSES))
        adapter_lines = [
            f"[b {_STATUS_COLOR.get(row.status, '$text-muted')}]"
            f"{'●' if row.active else '○'}[/] {escape(row.text)}"
            for row in state.adapters
        ]
        self.query_one("#contract-adapters", Static).update(
            "\n".join([f"[b]{escape(t('contract.adapters_title'))}[/]", *adapter_lines])
            if adapter_lines
            else ""
        )
        if not state.has_plan:
            overall.update(state.title)
            self.query_one("#contract-subtitle", Label).update(state.subtitle)
            for selector in ("#contract-rows", "#contract-notes", "#contract-outages"):
                self.query_one(selector, Static).update("")
            self._render_contract_tickets(())
            return
        overall.add_class(f"st-{state.overall}")
        overall.update(f"{state.title}: {state.overall_label}")
        self.query_one("#contract-subtitle", Label).update(state.subtitle)

        blocks = []
        for row in state.rows:
            color = _STATUS_COLOR.get(row.status, "$text-muted")
            lines = [f"[b {color}]●[/] [b]{escape(row.label)}[/] — [{color}]{escape(row.status_label)}[/]"]
            if row.required:
                lines.append(f"   [dim]{escape(t('contract.col_required'))}:[/] {escape(row.required)}")
            if row.measured:
                lines.append(f"   [dim]{escape(t('contract.col_measured'))}:[/] {escape(row.measured)}")
            blocks.append("\n".join(lines))
        self.query_one("#contract-rows", Static).update(
            "\n".join(blocks) if blocks else escape(t("contract.no_rows"))
        )
        self.query_one("#contract-notes", Static).update(
            "\n".join(f"• {escape(note)}" for note in state.notes)
        )
        outages = outage_lines(evidence.outages)[:8]
        self.query_one("#contract-outages", Static).update(
            "\n".join([f"[b]{escape(t('contract.pdf_outages'))}[/]", *map(escape, outages)])
            if outages
            else ""
        )
        self.query_one("#contract-whatsapp", Button).disabled = not state.can_whatsapp
        self._render_contract_tickets(evidence.tickets)

    def _render_contract_tickets(self, tickets) -> None:
        from monitor.tickets import STATUS_OPEN

        table = self.query_one("#contract-tickets-table", DataTable)
        table.clear()
        ordered = sorted(tickets, key=lambda item: item.opened_at, reverse=True)
        self._contract_ticket_ids = [ticket.id for ticket in ordered]
        for ticket in ordered:
            table.add_row(
                ticket.opened_at.strftime("%d/%m %H:%M"),
                t(f"contract.channel_{ticket.channel}"),
                ticket.protocol or "—",
                t(
                    "contract.ticket_open"
                    if ticket.status == STATUS_OPEN
                    else "contract.ticket_resolved"
                ),
                ticket.reason[:60],
            )

    # -- quedas e amostras de qualidade (vindas do monitor de ping) ----------
    def _contract_observe_ping(
        self, latency_ms: float | None, gateway_ok: bool | None, target_label: str
    ) -> None:
        """Repassa o ping do alvo principal ao núcleo e reage a quedas."""
        from monitor.outage_log import (
            QualityAggregator,
            get_outage_tracker,
            record_quality_sample,
        )

        when = datetime.datetime.now()
        profile = self._active_profile
        network = self._active_network
        profile_id = profile.id if profile is not None else ""
        kind = network.kind.value if network is not None else ""
        if self._quality_aggregator is None:
            self._quality_aggregator = QualityAggregator()
        sample = self._quality_aggregator.add(
            when, latency_ms, profile_id=profile_id, network_kind=kind
        )
        if sample is not None:
            record_quality_sample(sample)
        event = get_outage_tracker().observe(
            when,
            external_ok=latency_ms is not None,
            gateway_ok=gateway_ok,
            profile_id=profile_id,
            network_kind=kind,
        )
        if event == "opened":
            self._outage_notified = True
            self._safe_network_log(
                f"[bold red]{t('network.notif_outage_title')}[/] "
                f"{t('network.notif_outage_body', target=target_label)}"
            )
            now = time.monotonic()
            if termux_env.is_termux() and (
                self._last_outage_notif_ts <= 0.0
                or now - self._last_outage_notif_ts >= OUTAGE_NOTIFY_COOLDOWN
            ):
                self._last_outage_notif_ts = now
                self._notify_termux_bg(
                    t("network.notif_outage_title"),
                    t("network.notif_outage_body", target=target_label),
                    notif_id="varedura-net",
                    vibrate=True,
                )
        elif event == "closed" or (latency_ms is not None and self._outage_notified):
            was_notified = self._outage_notified
            self._outage_notified = False
            body = t(
                "network.notif_recovered_body", target=target_label, ms=latency_ms or 0
            )
            self._safe_network_log(
                f"[green]{t('network.notif_recovered_title')}[/] {body}"
            )
            if was_notified and termux_env.is_termux():
                self._notify_termux_bg(
                    t("network.notif_recovered_title"), body, notif_id="varedura-net"
                )
            self._refresh_contract_panel()

    def _contract_flush_quality(self) -> None:
        """Persiste a janela parcial de qualidade em aberto, se houver."""
        agg = getattr(self, "_quality_aggregator", None)
        if agg is None:
            return
        sample = agg.flush()
        if sample is not None:
            from monitor.outage_log import record_quality_sample

            record_quality_sample(sample)

    @work(thread=True, exclusive=False, group="termux-notify")
    def _notify_termux_bg(
        self,
        title: str,
        body: str,
        *,
        notif_id: str = "varedura-net",
        vibrate: bool = False,
    ) -> None:
        termux_env.send_termux_notification(
            title,
            body,
            notif_id=notif_id,
            vibrate=vibrate,
        )

    def _safe_network_log(self, message: str) -> None:
        try:
            self._network_log(message)
        except Exception:
            pass

    # -- ações ---------------------------------------------------------------
    def _contract_handle_button(self, button_id: str | None) -> bool:
        handler = {
            "contract-refresh": self._refresh_contract_panel,
            "contract-ticket": self._contract_new_ticket,
            "contract-whatsapp": self._contract_open_whatsapp,
            "contract-ticket-resolve": lambda: self._contract_ticket_action("resolve"),
            "contract-ticket-delete": lambda: self._contract_ticket_action("delete"),
        }.get(button_id or "")
        if handler is None:
            return False
        handler()
        return True

    def _contract_new_ticket(self, channel: str = "whatsapp", reason: str = "") -> None:
        if self._active_profile is None:
            self.notify(t("contract.no_plan"), severity="warning")
            return
        from cli.network_ui import TicketScreen

        self.push_screen(TicketScreen(channel=channel, reason=reason), self._contract_save_ticket)

    def _contract_save_ticket(self, data: dict | None) -> None:
        profile = self._active_profile
        if not data or profile is None:
            return
        from monitor.tickets import add_ticket

        try:
            add_ticket(profile_id=profile.id, **data)
        except OSError as exc:
            self.notify(t("contract.load_failed", error=str(exc)[:80]), severity="error")
            return
        self.notify(t("contract.ticket_saved"))
        self._refresh_contract_panel()

    def _contract_ticket_action(self, action: str) -> None:
        from monitor.tickets import delete_ticket, resolve_ticket

        table = self.query_one("#contract-tickets-table", DataTable)
        index = table.cursor_row
        if index is None or not 0 <= index < len(self._contract_ticket_ids):
            self.notify(t("contract.ticket_select"), severity="warning")
            return
        ticket_id = self._contract_ticket_ids[index]
        (delete_ticket if action == "delete" else resolve_ticket)(ticket_id)
        self._refresh_contract_panel()

    def _contract_open_whatsapp(self) -> None:
        """Abre a conversa com a operadora já com o resumo; quem envia é o usuário."""
        from monitor.contract_view import complaint_text
        from monitor.tickets import whatsapp_link

        profile = self._active_profile
        evidence = self._contract_evidence
        if profile is None or evidence is None:
            self.notify(t("contract.no_plan"), severity="warning")
            return
        link = whatsapp_link(profile.whatsapp, complaint_text(profile, evidence))
        if not link:
            self.notify(t("contract.whatsapp_missing"), severity="warning")
            return
        self._open_whatsapp_bg(link)

    @work(thread=True, exclusive=True, group="open-whatsapp")
    def _open_whatsapp_bg(self, link: str) -> None:
        ok = termux_env.open_file_or_url(link)
        self.call_from_thread(self._finish_open_whatsapp, ok)

    def _finish_open_whatsapp(self, ok: bool) -> None:
        if not ok:
            self.notify(t("contract.whatsapp_failed"), severity="error")
            return
        self.notify(t("contract.whatsapp_opened"))
        self._contract_new_ticket("whatsapp", t("contract.ticket_default_reason"))
